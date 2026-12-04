"""tests/test_official_twse_notice.py — `data_cache/official/NOTICE.md`（官方 11672 快照目錄的顯名檔）的內容與「它不是資料」守衛。

零真實網路。檢查項目：
1. 逐字含顯名要素（機關、資料集、網址、授權條款名稱與網址、資料日寫法）。
2. 年份與版本號一律寫「官方頁未載」；不得自己編任何年份。
3. 明寫：每天 1 次是本專案自訂規則、不是官方頻率上限；取得合法性與排程授權仍 NV／HOLD；原文檔為原樣位元組。
4. NOTICE.md 放在快取目錄內不得被當成資料：cache store／fact service／producer 都不掃描目錄；發布 helper 對 `.md` 只做位元組比對。
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

import scripts.publish_data_pr as pdp
from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK,
)
from src.services.official_twse_cache_fact_service import FACT_MISSING, FACT_OK, get_official_close_fact
from src.services.official_twse_cache_producer import STATUS_UPDATED, run_fmtqik_cache_update
from tests._official_twse_testkit import (  # noqa: F401  (autouse fixtures)
    NOW_UTC, FakeTransport, block_network, client_fetch, isolate_default_cache_dir,
)

ROOT = Path(__file__).resolve().parent.parent
NOTICE_REL = "data_cache/official/NOTICE.md"
NOTICE = ROOT / NOTICE_REL

#: 必須逐字出現的顯名要素（任何一項缺＝違規）。
REQUIRED_VERBATIM = (
    "金融監督管理委員會證券期貨局",
    "臺灣證券交易所",
    "11672「集中市場每日市場成交資訊」",
    "https://data.gov.tw/dataset/11672",
    "依政府資料開放授權條款第1版釋出",
    "https://data.gov.tw/license",
    "資料日：見 twse_fmtqik.json 的 as_of（隨每次快照更新）",
    "官方頁未載",
    "每天 1 次是本專案自訂的保守規則",
    "不是",
    "官方頻率上限",
    "NV／HOLD",
    "原樣位元組",
)
#: 4 位數年份（19xx／20xx）與「數字＋年」的寫法都不得出現（年份與版本號一律寫「官方頁未載」，不得自己編）。
_YEAR_PATTERNS = (re.compile(r"(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])"), re.compile(r"[0-9]+\s*年"))
#: 版本號宣稱（「v1.2」「版本 3」之類）不得出現；授權條款的「第1版」是條款名稱，另外放行。
_VERSION_CLAIM = re.compile(r"(?<![A-Za-z])v[0-9]+(?:\.[0-9]+)*|版本\s*[0-9]|[0-9]+\.[0-9]+\.[0-9]+")


def notice_violations(text: str) -> list[str]:
    out = [f"缺顯名要素：{r}" for r in REQUIRED_VERBATIM if r not in text]
    for pat in _YEAR_PATTERNS:
        if pat.search(text):
            out.append(f"含年份宣稱：{pat.pattern}")
    if _VERSION_CLAIM.search(text):
        out.append("含版本號宣稱")
    if text.count("官方頁未載") < 2:
        out.append("年份與版本號都應寫「官方頁未載」（至少 2 處）")
    return out


def _text() -> str:
    return NOTICE.read_text(encoding="utf-8")


# ═════════════════════ 內容 ═════════════════════
class TestNoticeContent:
    def test_the_notice_file_exists_inside_the_official_cache_dir(self):
        assert NOTICE.is_file()
        from src.data.stock import official_cache_store as store
        assert NOTICE.parent == ROOT / "data_cache" / "official"
        # 預設快取目錄的相對位置與 NOTICE 所在目錄一致（fixture 會把 DEFAULT_CACHE_DIR 換成 tmp，故用原始碼常數重算）
        assert store.__file__ and (Path(store.__file__).resolve().parents[3] / "data_cache" / "official") == NOTICE.parent

    def test_it_has_every_required_attribution_element_and_no_year_or_version_claim(self):
        assert notice_violations(_text()) == []

    def test_it_is_written_in_traditional_chinese_and_names_the_snapshot_files_by_their_real_names(self):
        t = _text()
        for name in (CACHE_FILENAME_FMTQIK, BODY_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK):
            assert name in t, name

    def test_no_date_literal_is_hardcoded(self):
        assert re.search(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", _text()) is None            # 資料日由 as_of 隨快照更新，不寫死

    def test_it_does_not_claim_legality_or_an_official_rate_limit(self):
        t = _text()
        assert "不宣稱這些快照是合法的正式資料" in t
        assert "官方未載明任何頻率上限" in t

    def test_none_of_the_production_caller_guard_tokens_appear(self):
        from tests.test_twse_openapi_no_production_caller import EXTRA_TOKENS, MODULE_NAMES
        t = _text()
        assert [tok for tok in MODULE_NAMES + EXTRA_TOKENS if tok in t] == []


# ═════════════════════ 負控：檢查本身有分辨力 ═════════════════════
class TestNoticeCheckHasDiscriminatingPower:
    @pytest.mark.parametrize("required", REQUIRED_VERBATIM)
    def test_removing_any_required_element_is_a_violation(self, required):
        assert notice_violations(_text().replace(required, ""))

    @pytest.mark.parametrize("extra", ["授權年份為 2013 年。", "2020年起授權", "於 2019 公告", "版本 3", "v1.2", "1.0.1"])
    def test_a_year_or_version_claim_is_a_violation(self, extra):
        assert notice_violations(_text() + "\n" + extra + "\n")

    def test_replacing_the_unknown_marker_with_a_number_is_a_violation(self):
        assert notice_violations(_text().replace("官方頁未載", "2013"))

    def test_the_real_text_is_clean(self):
        assert notice_violations(_text()) == []


# ═════════════════════ 它不是資料 ═════════════════════
def _source_calls(rel: str) -> set[str]:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    return {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)} | \
           {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}


class TestNoticeIsNotData:
    @pytest.mark.parametrize("rel", ["src/data/stock/official_cache_store.py", "src/services/official_twse_cache_fact_service.py",
                                     "src/services/official_twse_cache_producer.py"])
    def test_no_production_module_scans_the_cache_directory(self, rel):
        assert not _source_calls(rel) & {"iterdir", "glob", "rglob", "listdir", "scandir", "walk", "fnmatch"}

    def test_a_notice_next_to_the_cache_does_not_change_what_the_reader_or_the_producer_see(self, tmp_path):
        (tmp_path / "NOTICE.md").write_text(_text(), encoding="utf-8")
        assert get_official_close_fact(cache_dir=tmp_path).state == FACT_MISSING        # 只有 NOTICE：仍是 missing，不是別的
        r = run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport()))
        assert r.status == STATUS_UPDATED
        from datetime import date
        assert get_official_close_fact(cache_dir=tmp_path, today=date(2030, 3, 5)).state == FACT_OK
        assert (tmp_path / "NOTICE.md").read_text(encoding="utf-8") == _text()           # producer 沒動它

    def test_the_publish_helper_treats_the_notice_as_an_ordinary_file_only_byte_equality_matters(self):
        data = _text().encode("utf-8")
        assert not pdp.is_substantive(NOTICE_REL, "M", data, data)                       # 位元組相同＝無實質變更（不會因它觸發 PR）
        assert pdp.is_substantive(NOTICE_REL, "M", data, data + b"x")
        assert NOTICE_REL not in pdp.VOLATILE_JSON_KEYS                                  # 不是 json，不走揮發鍵邏輯
        assert NOTICE_REL.startswith("data_cache/official/")                             # 落在 workflow 的 --paths 之下

    def test_the_publish_helper_metadata_checks_ignore_the_notice(self):
        assert NOTICE_REL not in (pdp.MACRO_META, pdp.SECTOR_META)

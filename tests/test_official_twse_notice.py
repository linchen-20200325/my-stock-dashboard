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


# ═════════════════════ O-1314-d3 R1：禁肯定式授權／官方限制宣稱、年份與版本號逐列驗證 ═════════════════════
# 設計說明（逐句判定，不是全文計數）：
# (a) 「肯定式授權／取得宣稱」詞表命中的那一個**子句**（以 ，。；：與換行切）若沒有「在該詞之前」的否定語境，就是違規。
#     否定語境詞（regex）：不（含不是／不宣稱／不構成）、非、無、沒、未（但「未來」不算）、NV、HOLD。
#     NOTICE 現文本來就沒有任何詞表命中（它用「不構成…授權」「NV／HOLD」「不宣稱…」這種否定／NV 語境），所以現文通過；
#     否定語境白名單只決定「日後有人加了含這些詞的句子時，哪些寫法放行」——只有否定語境放行，肯定式一律紅。
# (b) 「官方＋限制／規定／上限＋每日／每天／1 次」同一句（以 。與換行切）的肯定式＝把每日 1 次寫成官方限制，違規；
#     放行條件更嚴：否定語詞必須出現在「限制／規定／上限」之前 12 個字內（「不是官方頻率上限」放行；很遠之前的「不」不算）。
#     「官方」另含 TWSE／證交所／交易所 作為同義主詞（「TWSE 規定每天只能抓 1 次」要紅）。
# (c) 「資料集年份」列與「資料集版本號」列**各自**的內容格必須恰為「官方頁未載」；並禁止各種年份寫法與版本號寫法（見下方 pattern）。
#     放行：授權條款名稱的「第1版」「第 1 版」（本檔 pattern 只攔「版本 N」「vN」「ver N」「rN」「Rev N」「N.N」等宣稱寫法，不攔「第N版」）。
_AFFIRMATIVE_AUTH_WORDS = ("已獲", "已取得", "合法取得", "已授權", "同意", "允許", "官方限制", "官方規定")
_NEGATION = re.compile(r"不|非|無|沒|未(?!來)|NV|HOLD")
_CLAUSE_SPLIT = re.compile(r"[，,。；;：:\n]")
_SENTENCE_SPLIT = re.compile(r"[。\n]")
_ACTOR = re.compile(r"官方|TWSE|證交所|交易所")
_RESTRICT = re.compile(r"限制|規定|上限|僅能|只能|至多|最多")
_FREQ = re.compile(r"每日|每天|每個?交易日|1\s*次|一次")
_NEGATION_WINDOW = 12

#: 年份寫法：阿拉伯 4 位數（19xx／20xx）、全形數字 4 碼、中文數字年份（二〇二四／一九九九）、任何「數字＋年」。
_YEAR_RE = (re.compile(r"(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])"),
            re.compile(r"[０-９]{4}"),
            re.compile(r"(?:二[〇○零]|一九)[〇○零一二三四五六七八九]{2}"),
            re.compile(r"[0-9０-９]+\s*年"),
            re.compile(r"[〇○零一二三四五六七八九十]+\s*年"))
#: 版本號宣稱：vN／VN、ver N、rN、Rev N、版本 N、版本號：N、N.N(.N)。「第1版」「第 1 版」不在內。
_VERSION_RE = (re.compile(r"(?<![A-Za-z])[vV]\s*[0-9０-９]"),
               re.compile(r"(?<![A-Za-z])[vV][eE][rR]\.?\s*[0-9０-９]"),
               re.compile(r"(?<![A-Za-z0-9])[rR][0-9０-９]"),
               re.compile(r"(?<![A-Za-z])[rR][eE][vV]\.?\s*[0-9０-９]"),
               re.compile(r"版本\s*[0-9０-９]"),
               re.compile(r"版本號\s*[：:]?\s*[0-9０-９]"),
               re.compile(r"(?<![0-9A-Za-z.])[0-9]+\.[0-9]+(?:\.[0-9]+)?(?![0-9A-Za-z])"))
_ROW_RE = {"資料集年份": re.compile(r"^\|\s*資料集年份\s*\|\s*(.*?)\s*\|\s*$", re.M),
           "資料集版本號": re.compile(r"^\|\s*資料集版本號\s*\|\s*(.*?)\s*\|\s*$", re.M)}
_UNKNOWN = "官方頁未載"


def affirmative_authorization_hits(text: str) -> list[str]:
    """(a) 肯定式授權／取得宣稱：詞表命中的子句，若該詞之前沒有否定語境 → 違規。"""
    hits = []
    for clause in _CLAUSE_SPLIT.split(text):
        for word in _AFFIRMATIVE_AUTH_WORDS:
            i = clause.find(word)
            if i >= 0 and not _NEGATION.search(clause[:i]):
                hits.append(f"{word}：{clause.strip()[:40]}")
    return hits


def official_limit_claim_hits(text: str) -> list[str]:
    """(b) 把每日 1 次寫成官方限制：同一句內「官方類主詞＋限制類詞＋頻率詞」，且限制詞前 12 字內沒有否定語 → 違規。"""
    hits = []
    for sent in _SENTENCE_SPLIT.split(text):
        if not (_ACTOR.search(sent) and _FREQ.search(sent)):
            continue
        for m in _RESTRICT.finditer(sent):
            if not _NEGATION.search(sent[max(0, m.start() - _NEGATION_WINDOW):m.start()]):
                hits.append(sent.strip()[:40])
                break
    return hits


def year_version_hits(text: str) -> list[str]:
    """(c) 年份／版本號：兩個欄位各自必須恰為「官方頁未載」（且各恰一列）；全文不得出現年份或版本號宣稱寫法。"""
    hits = []
    for label, rx in _ROW_RE.items():
        cells = rx.findall(text)
        if len(cells) != 1:
            hits.append(f"{label} 列數={len(cells)}")
        elif cells[0] != _UNKNOWN:
            hits.append(f"{label} 內容={cells[0]!r}")
    for rx in _YEAR_RE + _VERSION_RE:
        found = rx.search(text)
        if found:
            hits.append(f"pattern {rx.pattern[:30]}：{found.group(0)!r}")
    return hits


def legality_line_hits(text: str) -> list[str]:
    """「取得合法性與排程授權」那一行必須仍含 NV／HOLD。"""
    lines = [l for l in text.splitlines() if "取得合法性與排程授權" in l and l.lstrip().startswith("- **")]
    if len(lines) != 1:
        return [f"取得合法性與排程授權 行數={len(lines)}"]
    return [] if "NV／HOLD" in lines[0] else ["取得合法性與排程授權 行缺 NV／HOLD"]


# ── O-1314-d4：#1316 同類三個洞（本檔 NOTICE 現文都不含這些寫法；只做「禁用」，不把任何聲明設為必備）──
#: (1) 全文禁用片語：條款名稱縮寫與條款義務轉述（本檔只引條款名稱與版本，不轉述條文內容）。無否定豁免（出現就是違規）。
_BANNED_PHRASES = (re.compile(r"OGDL-?\s*Taiwan", re.I), re.compile(r"第\s*[3３三]\s*條"), re.compile(r"顯名義務"), re.compile(r"履行\s*顯名"),
                   re.compile(r"履行\s*義務"), re.compile(r"條款\s*義務"))
#: (2) 「官方指定句」肯定式：詞表命中的子句，若該詞之前沒有否定語境 → 違規（放行「非官方指定句」「官方逐字仍 NV」這類否定／NV 語境）。
_DESIGNATED_WORDS = ("官方指定句", "官方指定的顯名", "官方指定之顯名", "依官方指定", "官方指定格式", "官方指定方式", "官方指定")
#: (3) 「第 N 版」：除 N＝1（阿拉伯 1／全形 １／中文 一）外一律違規（授權條款名稱「第1版」「第 1 版」「第一版」放行）。
_EDITION_RE = re.compile(r"第\s*([0-9０-９〇○零一二三四五六七八九十兩]+)\s*版")
_EDITION_ONE = frozenset({"1", "１", "一"})


def banned_phrase_hits(text: str) -> list[str]:
    return [f"禁用片語 {rx.pattern}：{m.group(0)!r}" for rx in _BANNED_PHRASES for m in [rx.search(text)] if m]


def designated_sentence_hits(text: str) -> list[str]:
    hits = []
    for clause in _CLAUSE_SPLIT.split(text):
        for word in _DESIGNATED_WORDS:
            i = clause.find(word)
            if i >= 0 and not _NEGATION.search(clause[:i]):
                hits.append(f"{word}：{clause.strip()[:40]}")
                break
    return hits


def edition_hits(text: str) -> list[str]:
    return [f"非第 1 版：{m.group(0)!r}" for m in _EDITION_RE.finditer(text) if m.group(1) not in _EDITION_ONE]


def semantic_violations(text: str) -> list[str]:
    return (affirmative_authorization_hits(text) + official_limit_claim_hits(text) + year_version_hits(text)
            + legality_line_hits(text) + notice_violations(text)
            + banned_phrase_hits(text) + designated_sentence_hits(text) + edition_hits(text))


class TestNoticeSemantics:
    def test_the_real_notice_passes_every_semantic_check(self):
        assert semantic_violations(_text()) == []

    def test_the_real_notice_has_no_affirmative_word_at_all_so_the_negation_whitelist_is_not_what_lets_it_pass(self):
        """現文通過不是靠否定語白名單蒙混：詞表在現文裡的命中數就是 0。"""
        assert not [w for w in _AFFIRMATIVE_AUTH_WORDS if w in _text()]

    def test_the_two_unknown_rows_are_each_exactly_the_unknown_marker(self):
        t = _text()
        assert _ROW_RE["資料集年份"].findall(t) == [_UNKNOWN] and _ROW_RE["資料集版本號"].findall(t) == [_UNKNOWN]

    def test_the_license_edition_wording_is_allowed(self):
        t = _text()
        assert "第1版" in t and year_version_hits(t) == []
        assert year_version_hits(t + "\n依條款第 1 版。\n") == []

    @pytest.mark.parametrize("ok", ["本檔不宣稱已取得授權。", "並非官方限制每日 1 次。", "本專案未獲授權，NV／HOLD。", "不是官方規定每天 1 次。",
                                    "官方未載明任何頻率上限，每天 1 次是本專案自訂規則。", "尚未確認是否已獲同意（NV）。"])
    def test_negated_or_nv_contexts_are_allowed(self, ok):
        assert affirmative_authorization_hits(ok) == [] and official_limit_claim_hits(ok) == [], ok


def _replace_legality_line(text: str) -> str:
    return re.sub(r"^- \*\*取得合法性與排程授權\*\*：.*$", "- **取得合法性與排程授權**：已授權。", text, count=1, flags=re.M)


def _blank_the_version_cell(text: str) -> str:
    return re.sub(r"(^\|\s*資料集版本號\s*\|\s*)官方頁未載(\s*\|\s*$)", r"\1（空）\2", text, count=1, flags=re.M)


def _blank_the_year_cell(text: str) -> str:
    return re.sub(r"(^\|\s*資料集年份\s*\|\s*)官方頁未載(\s*\|\s*$)", r"\1\2", text, count=1, flags=re.M)


def _change_the_year_cell_to_a_year(text: str) -> str:
    return re.sub(r"(^\|\s*資料集年份\s*\|\s*)官方頁未載(\s*\|\s*$)", r"\g<1>２０２４\2", text, count=1, flags=re.M)


class TestNoticeSemanticNegativeControls:
    @pytest.mark.parametrize("extra", ["本專案已獲授權取得並公開保存本資料", "合法取得", "已取得授權", "官方同意自動化取得", "官方允許排程",
                                       "已授權", "官方規定須申請", "官方限制轉載", "已取得官方同意"])
    def test_an_affirmative_authorization_claim_is_red(self, extra):
        assert affirmative_authorization_hits(_text() + "\n" + extra + "\n"), extra
        assert semantic_violations(_text() + "\n" + extra + "\n"), extra

    @pytest.mark.parametrize("extra", ["官方限制每日僅能取得 1 次", "TWSE 規定每天只能抓 1 次", "官方規定每日最多 1 次", "證交所限制每天一次", "官方頻率上限為每天 1 次"])
    def test_writing_once_a_day_as_an_official_limit_is_red(self, extra):
        assert official_limit_claim_hits(_text() + "\n" + extra + "\n"), extra
        assert semantic_violations(_text() + "\n" + extra + "\n"), extra

    def test_rewriting_the_legality_line_as_authorized_is_red(self):
        mutated = _replace_legality_line(_text())
        assert mutated != _text()
        assert affirmative_authorization_hits(mutated) and legality_line_hits(mutated) and semantic_violations(mutated)

    def test_the_legality_line_losing_nv_hold_is_red_even_without_an_affirmative_word(self):
        mutated = re.sub(r"^(- \*\*取得合法性與排程授權\*\*：).*$", r"\1待確認。", _text(), count=1, flags=re.M)
        assert mutated != _text() and legality_line_hits(mutated) and semantic_violations(mutated)

    def test_blanking_only_the_version_cell_is_red_even_though_the_marker_still_appears_elsewhere(self):
        mutated = _blank_the_version_cell(_text())
        assert mutated != _text() and mutated.count(_UNKNOWN) >= 2           # 全文計數法會放過它；逐列驗證不會
        assert year_version_hits(mutated) and semantic_violations(mutated)

    def test_blanking_the_year_cell_or_putting_a_year_in_it_is_red(self):
        for mutate in (_blank_the_year_cell, _change_the_year_cell_to_a_year):
            mutated = mutate(_text())
            assert mutated != _text() and year_version_hits(mutated) and semantic_violations(mutated), mutate.__name__

    def test_removing_either_row_is_red(self):
        for label in ("資料集年份", "資料集版本號"):
            mutated = re.sub(rf"^\|\s*{label}\s*\|.*\n", "", _text(), count=1, flags=re.M)
            assert mutated != _text() and year_version_hits(mutated), label

    @pytest.mark.parametrize("extra", ["資料集於２０２４年更新", "２０２４", "二〇二四年", "一九九九年公告", "授權年份 2013", "共 3 年", "三年期"])
    def test_year_spellings_are_red(self, extra):
        assert year_version_hits(_text() + "\n" + extra + "\n"), extra

    @pytest.mark.parametrize("extra", ["V2", "v2", "ver 2", "Ver.2", "r3", "Rev 2", "rev2", "版本 2", "版本號：3", "1.0", "2.3.1"])
    def test_version_spellings_are_red(self, extra):
        assert year_version_hits(_text() + "\n" + extra + "\n"), extra

    def test_every_negative_control_is_independent_of_the_real_file_being_clean(self):
        assert semantic_violations(_text()) == []                                  # 對照：未突變時全綠，上面每個負控的紅都來自被加入的那一行


class TestNoticeSemanticChecksHaveTeeth:
    """拔檢查突變（記憶體內，不改真檔）：把各判定函式換成恆回空，原本會紅的負控必須不再紅——證明紅燈真的來自該判定。"""

    def test_without_the_affirmative_authorization_check_the_claims_slip_through_the_other_checks(self, monkeypatch):
        import tests.test_official_twse_notice as me
        monkeypatch.setattr(me, "affirmative_authorization_hits", lambda text: [])
        monkeypatch.setattr(me, "official_limit_claim_hits", lambda text: [])
        for extra in ("本專案已獲授權取得並公開保存本資料", "合法取得", "已取得授權", "官方同意自動化取得", "官方允許排程",
                      "官方限制每日僅能取得 1 次", "TWSE 規定每天只能抓 1 次"):
            assert me.semantic_violations(_text() + "\n" + extra + "\n") == [], extra

    def test_without_the_row_and_pattern_checks_the_year_and_version_claims_slip_through(self, monkeypatch):
        import tests.test_official_twse_notice as me
        monkeypatch.setattr(me, "year_version_hits", lambda text: [])
        monkeypatch.setattr(me, "_YEAR_PATTERNS", ())
        monkeypatch.setattr(me, "_VERSION_CLAIM", re.compile(r"(?!x)x"))
        assert me.semantic_violations(_blank_the_version_cell(_text())) == []
        for extra in ("２０２４", "二〇二四年", "V2", "ver 2", "r3", "Rev 2"):
            assert me.semantic_violations(_text() + "\n" + extra + "\n") == [], extra


# ═════════════════════ O-1314-d4：條款義務轉述／官方指定句肯定式／非第 1 版 ═════════════════════
class TestNoticeClauseObligationDesignatedSentenceAndEdition:
    def test_the_real_notice_passes_the_three_new_checks(self):
        t = _text()
        assert (banned_phrase_hits(t), designated_sentence_hits(t), edition_hits(t)) == ([], [], [])
        assert "第1版" in t                                                           # 對照：授權條款名稱的第 1 版確實存在且被放行
        assert "官方指定" not in t                                                    # 現文沒有任何「官方指定」字樣（本檔不得把它設為必備）

    # (1) 全文禁用片語
    @pytest.mark.parametrize("extra", ["授權條款為 OGDL-Taiwan-1.0", "OGDL Taiwan", "ogdl-taiwan", "依條款第 3 條顯名", "條款第3條", "第 三 條規定",
                                       "第３條", "本檔係履行顯名義務之用", "依顯名義務標示", "為履行顯名而設", "履行義務", "條款義務轉述"])
    def test_banned_phrases_are_red(self, extra):
        t = _text() + "\n" + extra + "\n"
        assert banned_phrase_hits(t), extra
        assert semantic_violations(t), extra

    # (2) 官方指定句肯定式
    @pytest.mark.parametrize("extra", ["本顯名句為官方指定句", "此為官方指定的顯名格式", "依官方指定標示", "採官方指定格式", "官方指定方式如下",
                                       "資料來源：官方指定句：臺灣證券交易所"])
    def test_an_affirmative_designated_sentence_claim_is_red(self, extra):
        t = _text() + "\n" + extra + "\n"
        assert designated_sentence_hits(t), extra
        assert semantic_violations(t), extra

    @pytest.mark.parametrize("ok", ["本顯名句非官方指定句。", "官方逐字仍 NV。", "不是官方指定的顯名格式。", "未依官方指定方式，格式為本專案自擬。",
                                    "尚未確認是否為官方指定句（NV）。"])
    def test_negated_or_nv_contexts_are_allowed(self, ok):
        assert designated_sentence_hits(ok) == [] and banned_phrase_hits(ok) == [], ok

    # (3) 非第 1 版
    @pytest.mark.parametrize("extra", ["本資料為第 2 版", "授權條款第 2 版", "第二版", "第 3 版", "第２版", "第十版", "第 十一 版", "第01版", "第一０版"])
    def test_an_edition_other_than_the_first_is_red(self, extra):
        t = _text() + "\n" + extra + "\n"
        assert edition_hits(t), extra
        assert semantic_violations(t), extra

    @pytest.mark.parametrize("ok", ["條款第1版", "條款第 1 版", "條款第一版", "條款第１版"])
    def test_the_first_edition_is_allowed_in_every_spelling(self, ok):
        assert edition_hits(ok) == [], ok

    def test_replacing_the_real_edition_with_another_is_red(self):
        mutated = _text().replace("第1版", "第2版")
        assert mutated != _text() and edition_hits(mutated) and semantic_violations(mutated)

    def test_each_new_negative_control_is_red_only_because_of_the_added_line(self):
        assert semantic_violations(_text()) == []


class TestBannedPhraseDesignatedSentenceAndEditionChecksHaveTeeth:
    """拔檢查突變（記憶體內）：三個新判定換成恆回空後，原本紅的負控不再紅。"""

    def test_without_the_three_checks_the_new_claims_slip_through(self, monkeypatch):
        import tests.test_official_twse_notice as me
        for name in ("banned_phrase_hits", "designated_sentence_hits", "edition_hits"):
            monkeypatch.setattr(me, name, lambda text: [])
        for extra in ("授權條款為 OGDL-Taiwan", "依條款第 3 條顯名", "履行顯名義務", "本顯名句為官方指定句", "依官方指定標示",
                      "本資料為第 2 版", "第二版", "第２版"):
            assert me.semantic_violations(_text() + "\n" + extra + "\n") == [], extra



# ═════════════════════ STK-TWSE-OPENAPI-AUTO PR1：11755 條目（只新增 11755 要素＋負控；11672 條目與既有檢查一字未動）═════════════════════
#: 11755 條目必須逐字含的顯名要素（出處：data.gov.tw/dataset/11755 官方頁面原文，見 #1199 G 回報）。
REQUIRED_VERBATIM_11755 = (
    "11755「發行量加權股價指數歷史資料」",
    "https://data.gov.tw/dataset/11755",
    "金融監督管理委員會證券期貨局",
    "依政府資料開放授權條款第1版釋出",
    "https://data.gov.tw/license",
    "twse_mi5mins.json",
    "twse_mi5mins.body.json",
    "twse_mi5mins.attempts.json",
    "官方頁未載",
    "不是證交所",
    "NV",
)
_HEADING_11755 = re.compile(r"^## .*11755.*$", re.M)


def section_11755(text: str) -> str | None:
    """11755 條目那一節（標題行含 11755 的 `## ` 節，到下一個 `## ` 標題前）。不恰有一節＝None。"""
    heads = list(_HEADING_11755.finditer(text))
    if len(heads) != 1:
        return None
    start = heads[0].end()
    nxt = re.search(r"^## ", text[start:], re.M)
    return text[start:start + nxt.start()] if nxt else text[start:]


def notice_11755_violations(text: str) -> list[str]:
    sec = section_11755(text)
    if sec is None:
        return ["11755 條目不恰有一節"]
    return [f"11755 節缺顯名要素：{r}" for r in REQUIRED_VERBATIM_11755 if r not in sec]


def _mutate_section(text: str, old: str, new: str) -> str:
    sec = section_11755(text)
    assert sec is not None and old in sec, old
    return text.replace(sec, sec.replace(old, new), 1)


class TestNotice11755Entry:
    def test_the_real_notice_has_a_complete_11755_entry(self):
        assert notice_11755_violations(_text()) == []

    def test_the_whole_notice_still_passes_every_existing_and_semantic_check_with_the_new_section(self):
        assert semantic_violations(_text()) == []

    def test_the_11672_entry_is_untouched_and_complete_without_the_new_section(self):
        """11672 條目獨立成立：把 11755 那一節整段拿掉，原有的全部檢查仍然通過（11672 不受 11755 影響）。"""
        t = _text()
        sec = section_11755(t)
        assert sec is not None
        head = _HEADING_11755.search(t)
        without = t[:head.start()].rstrip() + "\n"
        assert section_11755(without) is None
        assert semantic_violations(without) == []

    def test_the_unknown_year_and_version_rows_are_still_exactly_one_each(self):
        t = _text()
        assert _ROW_RE["資料集年份"].findall(t) == [_UNKNOWN] and _ROW_RE["資料集版本號"].findall(t) == [_UNKNOWN]

    def test_the_legality_line_is_still_unique(self):
        assert legality_line_hits(_text()) == []

    def test_the_provider_is_not_misattributed_to_the_exchange(self):
        sec = section_11755(_text())
        assert sec is not None and "不是證交所" in sec
        assert "| 提供機關 | 金融監督管理委員會證券期貨局 |" in sec


class TestNotice11755NegativeControls:
    @pytest.mark.parametrize("required", REQUIRED_VERBATIM_11755)
    def test_removing_any_11755_element_from_its_section_is_a_violation(self, required):
        mutated = _mutate_section(_text(), required, "")
        assert mutated != _text() and notice_11755_violations(mutated)

    def test_removing_the_section_or_its_heading_marker_is_a_violation(self):
        t = _text()
        head = _HEADING_11755.search(t)
        assert head is not None
        assert notice_11755_violations(t[:head.start()].rstrip() + "\n")
        assert notice_11755_violations(t.replace(head.group(0), "## 加權指數歷史資料的資料來源與顯名", 1))

    def test_a_second_heading_mentioning_11755_is_a_violation(self):
        assert notice_11755_violations(_text() + "\n## 另一個提到 11755 的節\n\n內容\n")

    @pytest.mark.parametrize("extra", ["資料集於２０２４年更新", "二〇二四年", "授權年份 2013", "版本 2", "v2", "1.0", "本專案已獲授權取得並公開保存本資料",
                                       "官方限制每日僅能取得 1 次", "依官方指定標示", "第 2 版", "履行顯名義務"])
    def test_a_claim_added_inside_the_11755_section_is_red_by_the_existing_semantic_checks(self, extra):
        mutated = _mutate_section(_text(), "### 未驗證項目（NV）", f"{extra}\n\n### 未驗證項目（NV）")
        assert semantic_violations(mutated), extra

    def test_a_second_unknown_year_row_inside_the_11755_section_is_red(self):
        mutated = _mutate_section(_text(), "| 資料日 |", "| 資料集年份 | 官方頁未載 |\n| 資料日 |")
        assert year_version_hits(mutated) and semantic_violations(mutated)

    def test_the_endpoint_name_token_must_never_appear_in_the_notice(self):
        from tests.test_twse_openapi_no_production_caller import EXTRA_TOKENS, MODULE_NAMES
        for tok in MODULE_NAMES + EXTRA_TOKENS:
            assert tok not in _text(), tok
        assert [tok for tok in MODULE_NAMES + EXTRA_TOKENS if tok in _text() + "\nMI_5MINS_HIST\n"] == ["MI_5MINS_HIST"]       # 對照：該檢查對這個字串確實會紅

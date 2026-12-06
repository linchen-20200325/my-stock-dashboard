"""tests/test_official_twse_mi5mins_producer.py — STK-TWSE-OPENAPI-AUTO PR1：11755 姊妹 producer、日快照（F）、顯名條目 fail-closed、CLI 端點失敗語意（G10／G11）。

⚠️ **零真實網路**：全部走假 transport（以真的 L1 client 包假 transport）或直接注入假 `fetch`；socket 層全攔（autouse）。
⚠️ 測試資料全為假造的遠期合成日期／整數樣數值；不含任何真實官方回應。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.data.stock.official_cache_store as store
import src.services.official_twse_cache_producer as p1
import src.services.official_twse_mi5mins_cache_producer as p2
from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK, NOTICE_FILENAME, READ_OK, LedgerEntry, append_ledger, claim_taipei_day,
    read_cache, read_ledger,
)
from src.data.stock.twse_openapi_client import URL_MI_5MINS_HIST, OpenApiFetch
from tests._official_twse_testkit import (  # noqa: F401  (autouse fixtures: block_network, isolate_default_cache_dir)
    DEFAULT_BODY, NOW_AT_1700_UTC, NOW_BEFORE_1700_UTC, NOW_NEXT_DAY_UTC, NOW_SATURDAY_UTC, NOW_UTC, FakeTransport, RaisingTransport,
    block_network, body_of, client_fetch, drop_mutant, isolate_default_cache_dir, load_mutant,
)

ROOT = Path(__file__).resolve().parent.parent
P2_REL = "src/services/official_twse_mi5mins_cache_producer.py"
NOTICE_REAL = (ROOT / "data_cache" / "official" / "NOTICE.md").read_text(encoding="utf-8")
DAY = "2030-03-05"
NEXT_DAY = "2030-03-06"


def ohlc_row(roc_date: str, *, o="100.0", h="110.0", low="90.0", c="105.0") -> dict:
    return {"Date": roc_date, "OpeningIndex": o, "HighestIndex": h, "LowestIndex": low, "ClosingIndex": c}


OHLC_BODY = body_of([ohlc_row("1190304"), ohlc_row("1190305", c="106.5")])
OHLC_BODY_NEXT = body_of([ohlc_row("1190304"), ohlc_row("1190305", c="106.5"), ohlc_row("1190306", c="107.25")])


def _run(tmp_path, transport, now=NOW_UTC, **kw):
    kw.setdefault("notice_text", NOTICE_REAL)
    return p2.run_mi5mins_cache_update(now=now, cache_dir=tmp_path, fetch=client_fetch(transport, now_utc=now), **kw)


def _ledger(tmp_path):
    return read_ledger(p2.LEDGER_FILENAME_MI5MINS, cache_dir=tmp_path)


def _outcomes(tmp_path) -> list[str]:
    return [e.outcome for e in _ledger(tmp_path).entries]


def _files(tmp_path) -> list[str]:
    return sorted(p.name for p in tmp_path.iterdir())


def _snap(day: str) -> str:
    return p2.snapshot_filename(p2.SNAPSHOT_STEM_MI5MINS, day)


class CountingFetch:
    """直接注入的假 `fetch`（不經 L1 client／冷卻）：記錄每次被呼叫的端點。"""

    def __init__(self, ok: bool = True, body: bytes = OHLC_BODY, error_code: str | None = None, now: datetime = NOW_UTC):
        self.ok, self.body, self.error_code, self.now = ok, body, error_code, now
        self.calls: list = []

    def __call__(self, endpoint_id):
        self.calls.append(endpoint_id)
        if self.ok:
            return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=self.body, fetched_at=self.now, error_code=None)
        return OpenApiFetch(endpoint_id=endpoint_id, ok=False, body=None, fetched_at=self.now, error_code=self.error_code)


# ═════════════════════ 成功路徑 ═════════════════════
class TestSuccessfulRun:
    def test_first_run_writes_latest_meta_body_ledger_and_the_day_snapshot_with_one_get(self, tmp_path):
        t = FakeTransport(body=OHLC_BODY)
        r = _run(tmp_path, t)
        assert (r.status, r.attempted, r.wrote_cache, r.ledger_recorded, r.outcome, r.exit_code, r.snapshot) == (
            "updated", True, True, True, "ok", 0, "created")
        assert t.calls == [URL_MI_5MINS_HIST]                                                     # 恰一次 GET，且是 11755 的允許清單 URL
        assert _files(tmp_path) == sorted([p2.BODY_FILENAME_MI5MINS, p2.CACHE_FILENAME_MI5MINS, p2.LEDGER_FILENAME_MI5MINS, _snap(DAY)])
        assert (tmp_path / p2.BODY_FILENAME_MI5MINS).read_bytes() == OHLC_BODY                    # 原樣位元組
        assert (tmp_path / _snap(DAY)).read_bytes() == OHLC_BODY
        assert _outcomes(tmp_path) == ["in_flight", "ok"]

    def test_the_meta_file_fields(self, tmp_path):
        _run(tmp_path, FakeTransport(body=OHLC_BODY))
        meta = read_cache(p2.CACHE_FILENAME_MI5MINS, cache_dir=tmp_path)
        assert meta.state == READ_OK
        d = meta.data
        assert set(d) == {"schema", "endpoint_id", "source", "dataset", "url", "fetched_at", "as_of", "n_rows", "body_sha256", "body_bytes", "body_file"}
        assert d["schema"] == p2.SCHEMA_MI5MINS_CACHE == "official-twse-mi5mins-cache/1"
        assert d["dataset"] == "data.gov.tw:dataset:11755"
        assert d["url"] == p2.URL_MI5MINS_RECORDED == URL_MI_5MINS_HIST                          # 紀錄字串與 L1 允許清單 URL 相等（釘住不漂移）
        assert d["as_of"] == "2030-03-05" and d["n_rows"] == 2
        assert d["body_sha256"] == hashlib.sha256(OHLC_BODY).hexdigest() and d["body_bytes"] == len(OHLC_BODY)
        assert d["body_file"] == p2.BODY_FILENAME_MI5MINS and "body_text" not in d
        assert d["endpoint_id"] == "mi_5mins_hist"

    def test_the_default_cache_dir_is_used_when_none_is_injected(self):
        """測試的 autouse fixture 會把預設目錄換成拋棄式目錄；這裡只證明不傳 cache_dir 也走得通（含顯名檔讀取）。"""
        (store.DEFAULT_CACHE_DIR / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, fetch=client_fetch(FakeTransport(body=OHLC_BODY)))
        assert r.status == "updated" and (store.DEFAULT_CACHE_DIR / p2.CACHE_FILENAME_MI5MINS).is_file()

    def test_snapshot_filenames_are_flat_dated_and_pass_the_store_filename_rule(self):
        for stem in (p2.SNAPSHOT_STEM_FMTQIK, p2.SNAPSHOT_STEM_MI5MINS):
            name = p2.snapshot_filename(stem, DAY)
            assert name == f"twse_{stem}.snapshot.{DAY}.body.json" and "/" not in name
            assert store._checked_name(name) == name
        for bad_stem, bad_day in (("x", DAY), ("fmtqik", "2030-3-5"), ("fmtqik", "../x"), ("mi5mins", ""), ("mi5mins", "20300305xx")):
            with pytest.raises(ValueError):
                p2.snapshot_filename(bad_stem, bad_day)


# ═════════════════════ 每端點每台北日 ≤1 次；兩端點各自、互不相擋 ═════════════════════
class TestOneGetPerTaipeiDayPerEndpoint:
    def test_two_runs_on_the_same_day_make_exactly_one_get(self, tmp_path):
        t = FakeTransport(body=OHLC_BODY)
        assert _run(tmp_path, t).status == "updated"
        r2 = _run(tmp_path, t)
        assert (r2.status, r2.attempted, r2.prior_outcome) == ("already_attempted_today", False, "ok")
        assert t.gets == 1 and _outcomes(tmp_path) == ["in_flight", "ok"]

    def test_the_next_day_gets_once_more_and_adds_a_new_day_snapshot_without_touching_the_old_one(self, tmp_path):
        t = FakeTransport(body=OHLC_BODY)
        _run(tmp_path, t)
        t2 = FakeTransport(body=OHLC_BODY_NEXT)
        r = _run(tmp_path, t2, now=NOW_NEXT_DAY_UTC)
        assert r.status == "updated" and t2.gets == 1
        assert (tmp_path / _snap(DAY)).read_bytes() == OHLC_BODY and (tmp_path / _snap(NEXT_DAY)).read_bytes() == OHLC_BODY_NEXT
        assert (tmp_path / p2.BODY_FILENAME_MI5MINS).read_bytes() == OHLC_BODY_NEXT              # 最新檔跟著更新；日快照各自獨立

    def test_both_endpoints_each_get_once_on_the_same_day_and_never_block_each_other(self, tmp_path):
        (tmp_path / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        t1, t2 = FakeTransport(body=DEFAULT_BODY), FakeTransport(body=OHLC_BODY)
        r1 = p1.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t1))
        r2 = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t2))
        assert (r1.status, r2.status) == ("updated", "updated") and (t1.gets, t2.gets) == (1, 1)
        for _ in range(2):                                                                         # 再各跑兩輪：都不再打
            assert p1.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t1)).status == "already_attempted_today"
            assert p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t2)).status == "already_attempted_today"
        assert (t1.gets, t2.gets) == (1, 1)
        assert {LEDGER_FILENAME_FMTQIK, p2.LEDGER_FILENAME_MI5MINS} <= set(_files(tmp_path))      # 各自一本帳本
        assert [e.outcome for e in read_ledger(cache_dir=tmp_path).entries] == ["in_flight", "ok"]
        assert _outcomes(tmp_path) == ["in_flight", "ok"]

    def test_the_two_endpoints_use_different_claim_scopes(self, tmp_path):
        assert claim_taipei_day(DAY, cache_dir=tmp_path) is True                                   # FMTQIK 範圍先被認領
        t = FakeTransport(body=OHLC_BODY)
        assert _run(tmp_path, t).status == "updated" and t.gets == 1                               # 11755 不受影響
        names = sorted(p.name for p in store.CLAIM_DIR.iterdir())
        assert any(n.startswith(".official_twse_mi5mins_claim_") for n in names)
        assert any(n.startswith(".official_twse_fmtqik_claim_") for n in names)

    def test_the_claim_blocks_a_second_run_of_the_same_endpoint_even_without_a_ledger(self, tmp_path):
        assert claim_taipei_day(DAY, cache_dir=tmp_path, endpoint=p2.CLAIM_ENDPOINT_MI5MINS) is True
        t = FakeTransport(body=OHLC_BODY)
        r = _run(tmp_path, t)
        assert r.status == "claimed_by_other" and r.exit_code == 2 and t.gets == 0 and _files(tmp_path) == []

    def test_a_ledger_that_changed_after_the_claim_blocks_the_get_and_releases_the_claim(self, tmp_path, monkeypatch):
        t = FakeTransport(body=OHLC_BODY)
        real = p2.claim_taipei_day

        def claim_then_someone_writes(*a, **k):
            ok = real(*a, **k)
            append_ledger(LedgerEntry(taipei_day=DAY, attempted_at="x", outcome="ok"), p2.LEDGER_FILENAME_MI5MINS, cache_dir=tmp_path)
            return ok
        monkeypatch.setattr(p2, "claim_taipei_day", claim_then_someone_writes)
        r = _run(tmp_path, t)
        assert (r.status, r.prior_outcome, r.exit_code) == ("ledger_changed_after_claim", "ok", 2) and t.gets == 0
        monkeypatch.setattr(p2, "claim_taipei_day", real)
        assert claim_taipei_day(DAY, cache_dir=tmp_path, endpoint=p2.CLAIM_ENDPOINT_MI5MINS) is True   # 已釋放


# ═════════════════════ 顯名條目 fail-closed（c7447849480；11672 不受影響）═════════════════════
def _assert_nothing_was_done(tmp_path, t, r):
    assert (r.status, r.attempted, r.exit_code) == ("notice_unverified", False, 2)
    assert t.gets == 0
    assert [n for n in _files(tmp_path) if n != NOTICE_FILENAME] == []                             # 沒有帳本、沒有快取、沒有日快照、沒有 tmp（顯名檔是測試自己放的）
    assert not store.CLAIM_DIR.exists() or [p for p in store.CLAIM_DIR.iterdir() if "mi5mins" in p.name] == []     # 也沒有認領


class TestNoticeGateFailsClosed:
    def test_no_notice_file_in_the_cache_dir(self, tmp_path):
        t = FakeTransport(body=OHLC_BODY)
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
        _assert_nothing_was_done(tmp_path, t, r)

    def test_a_notice_file_with_the_complete_section_lets_it_through(self, tmp_path):
        (tmp_path / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        t = FakeTransport(body=OHLC_BODY)
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
        assert r.status == "updated" and t.gets == 1

    def test_the_real_repo_notice_attests_11755(self):
        assert p2.notice_attests_11755(NOTICE_REAL) is True

    def test_the_required_elements_are_pinned_exactly(self):
        """O-1342 (a)3：必備要素元組逐字釘死（上面的參數化測試是對常數本身迭代，常數被改小時它會跟著變小而不會紅）。少一項、多一項、改一個字、換順序都必須紅。"""
        assert p2.NOTICE_SECTION_REQUIRED == (
            "11755「發行量加權股價指數歷史資料」",
            "https://data.gov.tw/dataset/11755",
            "金融監督管理委員會證券期貨局",
            "依政府資料開放授權條款第1版釋出",
            "https://data.gov.tw/license",
        )
        assert isinstance(p2.NOTICE_SECTION_REQUIRED, tuple) and p2.NOTICE_HEADING_MARKER == "11755"

    @pytest.mark.parametrize("label,old,new", [
        ("drop_the_license_url", '    "https://data.gov.tw/license",\n', ""),
        ("drop_the_agency", '    "金融監督管理委員會證券期貨局",\n', ""),
        ("loosen_the_license_name", "依政府資料開放授權條款第1版釋出", "政府資料開放授權條款"),
        ("add_an_element", '    "https://data.gov.tw/license",\n', '    "https://data.gov.tw/license",\n    "extra",\n'),
    ])
    def test_changing_the_required_elements_is_detected_by_the_pin(self, label, old, new):
        mod = load_mutant(P2_REL, old, new, name=f"p2_mutant_pin_{label}")
        try:
            assert mod.NOTICE_SECTION_REQUIRED != p2.NOTICE_SECTION_REQUIRED, label
        finally:
            drop_mutant(f"p2_mutant_pin_{label}")

    @pytest.mark.parametrize("item", p2.NOTICE_SECTION_REQUIRED)
    def test_removing_any_required_element_from_the_section_stops_everything(self, tmp_path, item):
        head = next(i for i, l in enumerate(NOTICE_REAL.splitlines()) if l.startswith("## ") and "11755" in l)
        lines = NOTICE_REAL.splitlines()
        end = next((i for i in range(head + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        section = "\n".join(lines[head + 1:end])
        assert item in section
        mutated = "\n".join(lines[:head + 1]) + "\n" + section.replace(item, "") + "\n" + "\n".join(lines[end:])
        assert p2.notice_attests_11755(mutated) is False
        (tmp_path / NOTICE_FILENAME).write_text(mutated, encoding="utf-8")
        t = FakeTransport(body=OHLC_BODY)
        _assert_nothing_was_done(tmp_path, t, p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t)))

    def test_a_notice_with_only_the_11672_entry_stops_everything(self, tmp_path):
        head = next(i for i, l in enumerate(NOTICE_REAL.splitlines()) if l.startswith("## ") and "11755" in l)
        only_11672 = "\n".join(NOTICE_REAL.splitlines()[:head]) + "\n"
        (tmp_path / NOTICE_FILENAME).write_text(only_11672, encoding="utf-8")
        t = FakeTransport(body=OHLC_BODY)
        _assert_nothing_was_done(tmp_path, t, p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t)))

    def test_11755_words_outside_a_11755_heading_do_not_count(self, tmp_path):
        text = "# 標題\n\n" + "\n".join(p2.NOTICE_SECTION_REQUIRED) + "\n\n## 別的節\n"
        assert p2.notice_attests_11755(text) is False
        assert p2.notice_attests_11755("## 別的節\n" + "\n".join(p2.NOTICE_SECTION_REQUIRED)) is False                # 標題不含 11755

    def test_two_headings_mentioning_11755_are_ambiguous_and_fail_closed(self):
        assert p2.notice_attests_11755(NOTICE_REAL + "\n## 另一個提到 11755 的節\n") is False

    @pytest.mark.parametrize("bad", [None, 5, b"bytes", "", "   \n"])
    def test_non_text_or_empty_notice_content_is_unverified(self, bad):
        assert p2.notice_attests_11755(bad) is False

    def test_an_undecodable_or_unreadable_notice_file_stops_everything(self, tmp_path):
        (tmp_path / NOTICE_FILENAME).write_bytes(b"\xff\xfe\x00\x00bad")
        t = FakeTransport(body=OHLC_BODY)
        _assert_nothing_was_done(tmp_path, t, p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t)))
        (tmp_path / NOTICE_FILENAME).unlink()
        (tmp_path / NOTICE_FILENAME).mkdir()
        t2 = FakeTransport(body=OHLC_BODY)
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t2))
        assert r.status == "notice_unverified" and t2.gets == 0 and sorted(p.name for p in tmp_path.iterdir()) == [NOTICE_FILENAME]

    def test_a_dry_run_reports_the_gate_not_would_fetch(self, tmp_path):
        t = FakeTransport(body=OHLC_BODY)
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t), dry_run=True)
        _assert_nothing_was_done(tmp_path, t, r)

    def test_the_gate_stops_it_even_with_an_empty_ledger_and_a_free_claim_and_a_good_fetch(self, tmp_path):
        """防線是顯名條目本身：帳本空、認領空、取數會成功——只因缺條目就整個停。"""
        f = CountingFetch()
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, notice_text="no entry")
        assert r.status == "notice_unverified" and f.calls == [] and _files(tmp_path) == []

    def test_11672_is_not_affected_by_a_missing_11755_entry(self, tmp_path):
        """同一個目錄、完全沒有 NOTICE：FMTQIK producer 照常取得並存檔（它的路徑不讀 NOTICE）。"""
        t1 = FakeTransport(body=DEFAULT_BODY)
        r1 = p1.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t1))
        assert r1.status == "updated" and t1.gets == 1
        t2 = FakeTransport(body=OHLC_BODY)
        r2 = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t2))
        assert r2.status == "notice_unverified" and t2.gets == 0
        assert LEDGER_FILENAME_FMTQIK in _files(tmp_path) and p2.LEDGER_FILENAME_MI5MINS not in _files(tmp_path)

    def test_the_time_gate_still_comes_first(self, tmp_path):
        for now in (NOW_BEFORE_1700_UTC, NOW_SATURDAY_UTC):
            r = p2.run_mi5mins_cache_update(now=now, cache_dir=tmp_path, fetch=CountingFetch())
            assert r.status == "not_yet_published" and r.exit_code == 0
        assert _files(tmp_path) == []


# ═════════════════════ 失敗處理 ═════════════════════
class TestFailures:
    def test_rejected_403_records_the_attempt_and_writes_no_data(self, tmp_path):
        t = FakeTransport(status=403, body=b"forbidden")
        r = _run(tmp_path, t)
        assert (r.status, r.outcome, r.exit_code, r.attempted, r.wrote_cache) == ("rejected", "rejected", 1, True, False)
        assert t.gets == 1 and _outcomes(tmp_path) == ["in_flight", "rejected"]
        assert _files(tmp_path) == [p2.LEDGER_FILENAME_MI5MINS]                                     # 只有帳本：沒有快取、沒有日快照
        assert _run(tmp_path, t).status == "already_attempted_today" and t.gets == 1

    def test_429_is_rejected_too(self, tmp_path):
        r = _run(tmp_path, FakeTransport(status=429, body=b"slow down"))
        assert (r.status, r.outcome) == ("rejected", "rejected")

    def test_transient_error_is_fetch_failed_and_not_retried(self, tmp_path):
        t = RaisingTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.outcome, r.exit_code) == ("fetch_failed", "transient", 1)
        assert t.gets == 1 and _files(tmp_path) == [p2.LEDGER_FILENAME_MI5MINS]

    def test_5xx_is_fetch_failed_not_rejected(self, tmp_path):
        r = _run(tmp_path, FakeTransport(status=503, body=b"x"))
        assert (r.status, r.outcome) == ("fetch_failed", "transient")

    @pytest.mark.parametrize("body,status,code", [(b"[]", "no_data", "no_data"), (b"not json", "invalid_data", "invalid_data"),
                                                  (body_of([ohlc_row("1190304", h="80.0")]), "invalid_data", "invalid_data"),
                                                  (body_of([{"Date": "1190304"}]), "invalid_data", "invalid_data")])
    def test_unusable_data_only_touches_the_ledger_and_no_snapshot_is_written(self, tmp_path, body, status, code):
        r = _run(tmp_path, FakeTransport(body=body))
        assert (r.status, r.outcome, r.exit_code, r.wrote_cache, r.snapshot) == (status, code, 1, False, None)
        assert _files(tmp_path) == [p2.LEDGER_FILENAME_MI5MINS] and _outcomes(tmp_path) == ["in_flight", code]

    def test_a_failure_keeps_the_previous_latest_files_and_adds_no_snapshot(self, tmp_path):
        _run(tmp_path, FakeTransport(body=OHLC_BODY))
        before = {n: (tmp_path / n).read_bytes() for n in (p2.BODY_FILENAME_MI5MINS, p2.CACHE_FILENAME_MI5MINS)}
        r = _run(tmp_path, FakeTransport(body=b"garbage"), now=NOW_NEXT_DAY_UTC)
        assert r.status == "invalid_data"
        assert {n: (tmp_path / n).read_bytes() for n in before} == before
        assert _snap(NEXT_DAY) not in _files(tmp_path) and _snap(DAY) in _files(tmp_path)

    def test_a_missing_day_is_never_filled_from_another_day(self, tmp_path):
        _run(tmp_path, FakeTransport(body=OHLC_BODY))
        _run(tmp_path, FakeTransport(status=403, body=b"x"), now=NOW_NEXT_DAY_UTC)
        snaps = [n for n in _files(tmp_path) if ".snapshot." in n]
        assert snaps == [_snap(DAY)]                                                                # 次日沒取到＝沒有次日的檔，不複製、不外推

    def test_the_final_ledger_record_failure_is_reported_not_success(self, tmp_path, monkeypatch):
        real = p2.append_ledger
        state = {"n": 0}

        def flaky(entry, *a, **k):
            state["n"] += 1
            if state["n"] >= 2:
                raise OSError("disk full (fake)")
            return real(entry, *a, **k)
        monkeypatch.setattr(p2, "append_ledger", flaky)
        r = _run(tmp_path, FakeTransport(body=OHLC_BODY))
        assert (r.status, r.exit_code, r.wrote_cache, r.ledger_recorded) == ("ledger_record_failed", 2, True, False)

    def test_a_write_ahead_failure_does_not_get_and_releases_the_claim(self, tmp_path, monkeypatch):
        def boom(*a, **k):
            raise OSError("fake")
        monkeypatch.setattr(p2, "append_ledger", boom)
        t = FakeTransport(body=OHLC_BODY)
        r = _run(tmp_path, t)
        assert (r.status, r.exit_code) == ("ledger_write_failed", 2) and t.gets == 0
        monkeypatch.undo()
        assert claim_taipei_day(DAY, cache_dir=tmp_path, endpoint=p2.CLAIM_ENDPOINT_MI5MINS) is True

    def test_a_corrupt_ledger_fails_closed_without_a_get(self, tmp_path):
        (tmp_path / p2.LEDGER_FILENAME_MI5MINS).write_text("{not json", encoding="utf-8")
        t = FakeTransport(body=OHLC_BODY)
        r = _run(tmp_path, t)
        assert (r.status, r.exit_code) == ("ledger_unreadable", 2) and t.gets == 0

    def test_a_ledger_day_later_than_now_is_a_clock_regression(self, tmp_path):
        append_ledger(LedgerEntry(taipei_day="2030-03-09", attempted_at="x", outcome="ok"), p2.LEDGER_FILENAME_MI5MINS, cache_dir=tmp_path)
        t = FakeTransport(body=OHLC_BODY)
        r = _run(tmp_path, t)
        assert (r.status, r.exit_code) == ("clock_regressed", 2) and t.gets == 0


# ═════════════════════ 日快照（F）write-once ═════════════════════
class TestDaySnapshots:
    def test_an_existing_day_file_is_never_overwritten(self, tmp_path):
        (tmp_path / _snap(DAY)).write_bytes(b"manual-or-earlier")
        r = _run(tmp_path, FakeTransport(body=OHLC_BODY))
        assert (r.status, r.snapshot, r.exit_code) == ("updated", "exists", 0)
        assert (tmp_path / _snap(DAY)).read_bytes() == b"manual-or-earlier"
        assert (tmp_path / p2.BODY_FILENAME_MI5MINS).read_bytes() == OHLC_BODY                      # 最新檔仍照常更新

    def test_a_snapshot_write_failure_is_not_success(self, tmp_path, monkeypatch):
        def boom(*a, **k):
            raise OSError("no hard links (fake)")
        monkeypatch.setattr(p2, "write_bytes_once", boom)
        r = _run(tmp_path, FakeTransport(body=OHLC_BODY))
        assert (r.status, r.exit_code, r.reason, r.snapshot, r.wrote_cache) == ("cache_write_failed", 2, "snapshot_write_failed", "failed", True)
        assert _outcomes(tmp_path) == ["in_flight", "cache_write_failed"] and _snap(DAY) not in _files(tmp_path)

    def test_the_snapshot_equals_the_latest_body_bytes_so_the_hash_in_the_meta_matches_it(self, tmp_path):
        _run(tmp_path, FakeTransport(body=OHLC_BODY))
        meta = read_cache(p2.CACHE_FILENAME_MI5MINS, cache_dir=tmp_path).data
        assert hashlib.sha256((tmp_path / _snap(DAY)).read_bytes()).hexdigest() == meta["body_sha256"]

    def test_the_snapshot_is_named_by_the_data_date_as_of_not_by_the_fetch_day(self, tmp_path):
        """O-1342（B1 設計 c7434291201 `<as_of>`）：取數日 DAY 拿到的最後一列資料日是前一天 → 檔名是資料日，不是取數日。"""
        prior_day_body = body_of([ohlc_row("1190301"), ohlc_row("1190304", c="104.0")])
        r = _run(tmp_path, FakeTransport(body=prior_day_body))
        assert (r.status, r.snapshot, r.as_of, r.taipei_day) == ("updated", "created", "2030-03-04", DAY)
        assert [n for n in _files(tmp_path) if ".snapshot." in n] == [_snap("2030-03-04")]
        assert _snap(DAY) not in _files(tmp_path)

    def test_a_non_trading_weekday_with_the_same_data_date_does_not_duplicate_or_overwrite_the_snapshot(self, tmp_path):
        """休市平日：取數日 NEXT_DAY ≠ as_of（資料日沒前進）。同一份原文不以另一個日期重複寫入；既有日檔原樣不動；其餘（最新檔、帳本）照常。"""
        t1 = FakeTransport(body=OHLC_BODY)
        assert _run(tmp_path, t1).snapshot == "created"
        first_bytes = (tmp_path / _snap(DAY)).read_bytes()
        t2 = FakeTransport(body=OHLC_BODY)
        r = _run(tmp_path, t2, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.snapshot, r.as_of, r.taipei_day, t2.gets) == ("updated", "exists", DAY, NEXT_DAY, 1)
        assert [n for n in _files(tmp_path) if ".snapshot." in n] == [_snap(DAY)]                    # 沒有以取數日（NEXT_DAY）為名的重複檔
        assert (tmp_path / _snap(DAY)).read_bytes() == first_bytes
        assert _outcomes(tmp_path) == ["in_flight", "ok", "in_flight", "ok"]                           # 帳本照常記每個台北日的嘗試

    def test_a_revised_body_for_an_already_seen_data_date_keeps_the_first_seen_snapshot(self, tmp_path):
        _run(tmp_path, FakeTransport(body=OHLC_BODY))
        revised = body_of([ohlc_row("1190304"), ohlc_row("1190305", c="999.0", h="999.5")])
        r = _run(tmp_path, FakeTransport(body=revised), now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.snapshot, r.as_of) == ("updated", "exists", DAY)
        assert (tmp_path / _snap(DAY)).read_bytes() == OHLC_BODY and (tmp_path / p2.BODY_FILENAME_MI5MINS).read_bytes() == revised

    def test_the_dry_run_writes_no_snapshot_and_makes_no_get(self, tmp_path):
        f = CountingFetch()
        r = p2.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, dry_run=True, notice_text=NOTICE_REAL)
        assert r.status == "dry_run_would_fetch" and f.calls == [] and _files(tmp_path) == [] and r.exit_code == 0


class TestFmtqikDaySnapshot:
    def _prime(self, tmp_path):
        r = p1.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=DEFAULT_BODY)))
        assert r.status == "updated"
        return r

    def test_creates_the_flat_dated_copy_of_the_latest_body_once(self, tmp_path):
        self._prime(tmp_path)
        name = p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY)
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_CREATED
        assert (tmp_path / name).read_bytes() == DEFAULT_BODY == (tmp_path / BODY_FILENAME_FMTQIK).read_bytes()
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_EXISTS

    def test_an_existing_day_file_is_not_overwritten_even_if_the_latest_body_changed_since(self, tmp_path):
        self._prime(tmp_path)
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_CREATED
        p1.run_fmtqik_cache_update(now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=body_of([{**json.loads(DEFAULT_BODY)[0]}, {**json.loads(DEFAULT_BODY)[1]}, {"Date": "1190306", "TradeVolume": "1100", "TradeValue": "2100", "Transaction": "31", "TAIEX": "40020.5", "Change": "9.75"}])), now_utc=NOW_NEXT_DAY_UTC))
        # 最新檔的資料日已前進到 NEXT_DAY：再要求替舊資料日（DAY）補快照＝來源與要求的資料日不符 → fail closed、不寫；既有日檔原樣不動
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_SOURCE_INVALID
        assert (tmp_path / p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY)).read_bytes() == DEFAULT_BODY

    def test_the_same_as_of_again_never_overwrites_even_if_the_bytes_differ(self, tmp_path):
        """同一個資料日第二次看到（內容位元組不同的修訂版）：日檔維持第一次看到的原文（first-seen；PIT），回 EXISTS。"""
        self._prime(tmp_path)
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_CREATED
        revised = body_of([*json.loads(DEFAULT_BODY)[:1], {**json.loads(DEFAULT_BODY)[1], "TAIEX": "40011.5"}])
        r = p1.run_fmtqik_cache_update(now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=revised), now_utc=NOW_NEXT_DAY_UTC))
        assert r.status == "updated" and r.as_of == DAY
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_EXISTS
        assert (tmp_path / p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY)).read_bytes() == DEFAULT_BODY != revised

    def test_a_mismatching_as_of_is_source_invalid_and_writes_nothing(self, tmp_path):
        """O-1342：日快照以資料日為鍵；要求的資料日與最新中繼檔的 `as_of` 不符（含「用取數日當資料日」）＝fail closed，不寫。"""
        self._prime(tmp_path)
        for wrong in (NEXT_DAY, "2030-03-04", "2030-03-06"):
            assert p2.snapshot_fmtqik_day(wrong, cache_dir=tmp_path) == p2.SNAPSHOT_SOURCE_INVALID
        assert [n for n in _files(tmp_path) if ".snapshot." in n] == []

    def test_a_latest_body_that_does_not_match_the_meta_hash_is_never_snapshotted(self, tmp_path):
        self._prime(tmp_path)
        (tmp_path / BODY_FILENAME_FMTQIK).write_bytes(DEFAULT_BODY + b" ")
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_SOURCE_INVALID
        assert p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY) not in _files(tmp_path)

    def test_missing_files_or_a_bad_day_are_source_invalid(self, tmp_path):
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_SOURCE_INVALID
        self._prime(tmp_path)
        (tmp_path / CACHE_FILENAME_FMTQIK).unlink()
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_SOURCE_INVALID
        assert p2.snapshot_fmtqik_day("not-a-day", cache_dir=tmp_path) == p2.SNAPSHOT_SOURCE_INVALID

    def test_a_write_error_is_reported_as_failed(self, tmp_path, monkeypatch):
        self._prime(tmp_path)

        def boom(*a, **k):
            raise OSError("fake")
        monkeypatch.setattr(p2, "write_bytes_once", boom)
        assert p2.snapshot_fmtqik_day(DAY, cache_dir=tmp_path) == p2.SNAPSHOT_FAILED


class TestSnapshotDateFollowsTheCliAsOf:
    """O-1342：CLI 以第一端點「本輪結果的資料日 as_of」補寫 FMTQIK 日快照（不是取數日）。"""

    def test_a_holiday_weekday_rerun_writes_no_second_snapshot_for_either_endpoint(self, tmp_path, capsys):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 0
        before = {n: (tmp_path / n).read_bytes() for n in _files(tmp_path) if ".snapshot." in n}
        assert sorted(before) == sorted([p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY), _snap(DAY)])
        capsys.readouterr()
        h.t1, h.t2, h.now = FakeTransport(body=DEFAULT_BODY), FakeTransport(body=OHLC_BODY), NOW_NEXT_DAY_UTC     # 下一個平日，資料日沒前進（休市）
        assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 1)
        out = capsys.readouterr().out
        assert _statuses(out) == ["status=updated", "status=exists", "status=updated"] and "as_of=2030-03-05" in out
        assert {n: (tmp_path / n).read_bytes() for n in _files(tmp_path) if ".snapshot." in n} == before     # 不新增、不改動

    def test_the_snapshot_line_names_the_as_of_not_the_fetch_day(self, tmp_path, capsys):
        body = body_of([row_fmtqik("1190301"), row_fmtqik("1190304")])
        h = Harness(tmp_path, first=FakeTransport(body=body), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 0
        out = capsys.readouterr().out
        assert "official_twse_snapshot endpoint=fmtqik as_of=2030-03-04 status=created" in out
        assert p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, "2030-03-04") in _files(tmp_path)
        assert p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY) not in _files(tmp_path)


def row_fmtqik(roc_date: str) -> dict:
    from tests._official_twse_testkit import row
    return row(roc_date)


# ═════════════════════ 常數／結果型別 ═════════════════════
class TestConstantsAndResult:
    def test_the_time_constants_equal_the_fmtqik_producers_so_they_cannot_drift(self):
        assert p2.PUBLISH_AFTER_TAIPEI_HOUR == p1.PUBLISH_AFTER_TAIPEI_HOUR == 17
        assert p2.FIRST_WEEKEND_WEEKDAY == p1.FIRST_WEEKEND_WEEKDAY == 5
        from shared.official_twse_cache_constants import TAIPEI_TZ
        assert TAIPEI_TZ == p1._TAIPEI_TZ

    def test_the_status_and_exit_code_tables_cover_the_fmtqik_ones_plus_the_notice_gate(self):
        assert set(p1.EXIT_CODE_BY_STATUS) | {"notice_unverified"} == set(p2.EXIT_CODE_BY_STATUS)
        for k, v in p1.EXIT_CODE_BY_STATUS.items():
            assert p2.EXIT_CODE_BY_STATUS[k] == v, k
        assert p2.EXIT_CODE_BY_STATUS["notice_unverified"] == 2
        assert p2.Mi5minsResult(status="something_new").exit_code == 2

    def test_the_filenames_are_distinct_from_the_fmtqik_ones_and_pass_the_store_rule(self):
        mine = {p2.CACHE_FILENAME_MI5MINS, p2.BODY_FILENAME_MI5MINS, p2.LEDGER_FILENAME_MI5MINS}
        assert mine.isdisjoint({CACHE_FILENAME_FMTQIK, BODY_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK})
        for n in mine:
            assert store._checked_name(n) == n

    def test_the_core_rejects_a_naive_now(self, tmp_path):
        with pytest.raises(ValueError):
            p2.run_mi5mins_cache_update(now=datetime(2030, 3, 5, 10, 0), cache_dir=tmp_path, fetch=CountingFetch())

    def test_the_boundaries_of_the_time_gate(self, tmp_path):
        assert p2.run_mi5mins_cache_update(now=NOW_BEFORE_1700_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL).status == "not_yet_published"
        assert p2.run_mi5mins_cache_update(now=NOW_AT_1700_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL, dry_run=True).status == "dry_run_would_fetch"
        assert p2.run_mi5mins_cache_update(now=NOW_SATURDAY_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL).status == "not_yet_published"


# ═════════════════════ 突變：拿掉防線，場景必須轉紅 ═════════════════════
def _gate_scenario(mod, tmp_path) -> bool:
    heading_only = "## 11755 的顯名\n（沒有任何要素）\n"
    elements_outside_the_section = "## 11755 的顯名\n\n## 別的節\n" + "\n".join(p2.NOTICE_SECTION_REQUIRED) + "\n"
    for text in ("no entry here", heading_only, elements_outside_the_section):
        f = CountingFetch()
        r = mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, notice_text=text)
        if not (f.calls == [] and _files(tmp_path) == [] and r.status == "notice_unverified"):
            return False
    return True


def _scope_scenario(mod, tmp_path) -> bool:
    store.claim_taipei_day(DAY, cache_dir=tmp_path)                                                # FMTQIK 範圍先被認領
    f = CountingFetch()
    r = mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, notice_text=NOTICE_REAL)
    return r.status == "updated" and len(f.calls) == 1


def _write_once_scenario(mod, tmp_path) -> bool:
    (tmp_path / _snap(DAY)).write_bytes(b"earlier")
    mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL)
    return (tmp_path / _snap(DAY)).read_bytes() == b"earlier"


def _ledger_gate_scenario(mod, tmp_path) -> bool:
    f = CountingFetch()
    real = mod.claim_taipei_day
    mod.claim_taipei_day = lambda *a, **k: True                                                    # 隔離出「帳本」這一道防線
    try:
        for _ in range(2):
            mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, notice_text=NOTICE_REAL)
    finally:
        mod.claim_taipei_day = real
    return len(f.calls) == 1


def _claim_scenario(mod, tmp_path) -> bool:
    f = CountingFetch()
    real = mod.append_ledger
    mod.append_ledger = lambda *a, **k: ()                                                         # 隔離出「認領」這一道防線（帳本形同虛設）
    try:
        for _ in range(2):
            mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, notice_text=NOTICE_REAL)
    finally:
        mod.append_ledger = real
    return len(f.calls) == 1


def _failure_keeps_old_scenario(mod, tmp_path) -> bool:
    mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL)
    before = (tmp_path / p2.BODY_FILENAME_MI5MINS).read_bytes()
    mod.run_mi5mins_cache_update(now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path, fetch=CountingFetch(body=b"garbage", now=NOW_NEXT_DAY_UTC), notice_text=NOTICE_REAL)
    return (tmp_path / p2.BODY_FILENAME_MI5MINS).read_bytes() == before and _snap(NEXT_DAY) not in _files(tmp_path)


def _write_ahead_scenario(mod, tmp_path) -> bool:
    seen: list[list[str]] = []

    def fetch(endpoint_id):
        seen.append([e.outcome for e in read_ledger(p2.LEDGER_FILENAME_MI5MINS, cache_dir=tmp_path).entries])
        return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=OHLC_BODY, fetched_at=NOW_UTC, error_code=None)
    mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=fetch, notice_text=NOTICE_REAL)
    return seen == [["in_flight"]]


def _dry_run_scenario(mod, tmp_path) -> bool:
    f = CountingFetch()
    mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, dry_run=True, notice_text=NOTICE_REAL)
    return f.calls == [] and _files(tmp_path) == []


def _hour_scenario(mod, tmp_path) -> bool:
    f = CountingFetch()
    mod.run_mi5mins_cache_update(now=NOW_BEFORE_1700_UTC, cache_dir=tmp_path, fetch=f, notice_text=NOTICE_REAL)
    return f.calls == []


def _snapshot_failure_scenario(mod, tmp_path) -> bool:
    def boom(*a, **k):
        raise OSError("fake")
    real = mod.write_bytes_once
    mod.write_bytes_once = boom
    try:
        r = mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL)
    finally:
        mod.write_bytes_once = real                                                                 # 真模組的屬性一定要還原，否則污染後面的測試
    return r.status == "cache_write_failed"


def _corrupt_ledger_scenario(mod, tmp_path) -> bool:
    (tmp_path / p2.LEDGER_FILENAME_MI5MINS).write_text("{bad", encoding="utf-8")
    f = CountingFetch()
    r = mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f, notice_text=NOTICE_REAL)
    return f.calls == [] and r.status == "ledger_unreadable"


def _holiday_scenario(mod, tmp_path) -> bool:
    """O-1342：資料日（as_of）沒前進的下一個平日（休市）再取一次：同一份原文**不得**以取數日為名重複寫入日快照。"""
    mod.run_mi5mins_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=CountingFetch(), notice_text=NOTICE_REAL)
    mod.run_mi5mins_cache_update(now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path, fetch=CountingFetch(now=NOW_NEXT_DAY_UTC), notice_text=NOTICE_REAL)
    return [n for n in _files(tmp_path) if ".snapshot." in n] == [_snap(DAY)]


_SCENARIOS = [_gate_scenario, _scope_scenario, _write_once_scenario, _holiday_scenario, _ledger_gate_scenario, _claim_scenario, _failure_keeps_old_scenario,
              _write_ahead_scenario, _dry_run_scenario, _hour_scenario, _snapshot_failure_scenario, _corrupt_ledger_scenario]


class TestProducer2Mutations:
    @pytest.mark.parametrize("scenario", _SCENARIOS)
    def test_the_real_module_passes_every_scenario(self, tmp_path, scenario):
        assert scenario(p2, tmp_path) is True

    @pytest.mark.parametrize("label,scenario,old,new", [
        ("notice_gate_removed", _gate_scenario, "    if not notice_attests_11755(notice):\n", "    if False:\n"),
        ("notice_gate_accepts_anything_nonempty", _gate_scenario, "    if not notice_attests_11755(notice):\n", "    if not notice:\n"),
        ("gate_only_checks_the_heading", _gate_scenario, "    return all(item in section for item in NOTICE_SECTION_REQUIRED)\n", "    return True\n"),
        ("gate_reads_the_whole_text_not_the_section", _gate_scenario, "    section = \"\\n\".join(lines[start:end])\n", "    section = notice_text\n"),
        ("claim_scope_dropped", _scope_scenario, "claimed = claim_taipei_day(day_iso, cache_dir=cache_dir, endpoint=CLAIM_ENDPOINT_MI5MINS)",
         "claimed = claim_taipei_day(day_iso, cache_dir=cache_dir)"),
        ("snapshot_overwrites", _write_once_scenario, "        created = write_bytes_once(body, snapshot_filename(stem, as_of), cache_dir=cache_dir)\n",
         "        write_bytes_atomic(body, snapshot_filename(stem, as_of), cache_dir=cache_dir)\n        created = True\n"),
        ("snapshot_named_by_fetch_day_not_as_of", _holiday_scenario, '_write_day_snapshot(SNAPSHOT_STEM_MI5MINS, meta["as_of"], body, cache_dir)',
         "_write_day_snapshot(SNAPSHOT_STEM_MI5MINS, day_iso, body, cache_dir)"),
        ("same_day_check_removed", _ledger_gate_scenario, "    if same_day:\n", "    if False:\n"),
        ("claim_removed", _claim_scenario, "    if not claimed:\n        return Mi5minsResult(status=STATUS_CLAIMED_BY_OTHER, taipei_day=day_iso)\n", ""),
        ("cache_written_on_invalid_data", _failure_keeps_old_scenario, "    if result.error_code is not None:", "    if False:"),
        ("write_ahead_removed", _write_ahead_scenario, "append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=OUTCOME_IN_FLIGHT), LEDGER_FILENAME_MI5MINS, cache_dir=cache_dir)",
         "None"),
        ("dry_run_ignored", _dry_run_scenario, "    if dry_run:\n        return Mi5minsResult(status=STATUS_DRY_RUN, taipei_day=day_iso)\n", ""),
        ("hour_gate_removed", _hour_scenario, "or taipei.hour < PUBLISH_AFTER_TAIPEI_HOUR", ""),
        ("snapshot_failure_swallowed", _snapshot_failure_scenario, "    if snapshot == SNAPSHOT_FAILED:", "    if False:"),
        ("corrupt_ledger_treated_as_empty", _corrupt_ledger_scenario, "    if ledger.state == READ_CORRUPT:", "    if False:"),
    ])
    def test_removing_a_defence_turns_the_scenario_red(self, tmp_path, label, scenario, old, new):
        mod = load_mutant(P2_REL, old, new, name=f"p2_mutant_{label}")
        try:
            try:
                ok = scenario(mod, tmp_path)
            except Exception:                  # 防線被拿掉後連場景本身都炸＝同樣是「紅」
                ok = False
            assert ok is False, label
        finally:
            drop_mutant(f"p2_mutant_{label}")


# ═════════════════════ CLI：端點失敗語意（G11）═════════════════════
def _load_script():
    spec = importlib.util.spec_from_file_location("update_official_twse_cache_script_g11", ROOT / "scripts" / "update_official_twse_cache.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Harness:
    """用真的兩支 producer（假 transport）跑 CLI 的 production 路徑；記錄每個端點實際 GET 次數。"""

    def __init__(self, tmp_path, *, first: FakeTransport, second: FakeTransport, now=NOW_UTC):
        self.tmp_path, self.t1, self.t2, self.now = tmp_path, first, second, now
        (tmp_path / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        self.script = _load_script()

    def run(self, *args: str) -> int:
        def r1(*, dry_run):
            return p1.run_fmtqik_cache_update(now=self.now, cache_dir=self.tmp_path, fetch=client_fetch(self.t1, now_utc=self.now), dry_run=dry_run)

        def r2(*, dry_run):
            return p2.run_mi5mins_cache_update(now=self.now, cache_dir=self.tmp_path, fetch=client_fetch(self.t2, now_utc=self.now), dry_run=dry_run)

        def snap(day):
            return p2.snapshot_fmtqik_day(day, cache_dir=self.tmp_path)
        return self.script.main(list(args), runner=r1, mi5mins_runner=r2, snapshot=snap)


def _statuses(out: str) -> list[str]:
    """每一行摘要裡的 `status=...` 欄（日快照那一行也有 status 欄）。"""
    import re
    return [re.search(r"\bstatus=\S+", l).group(0) for l in out.strip().splitlines()]


class TestEndpointFailureSemantics:
    def test_both_endpoints_succeed_each_get_once_and_both_day_snapshots_exist(self, tmp_path, capsys):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 0
        assert (h.t1.gets, h.t2.gets) == (1, 1)
        assert _statuses(capsys.readouterr().out) == ["status=updated", "status=created", "status=updated"]
        assert {p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY), _snap(DAY)} <= set(_files(tmp_path))
        assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 1)                                   # 同日再跑：各自不再打

    @pytest.mark.parametrize("status", [403, 429])
    def test_the_first_endpoint_refused_stops_the_second_for_the_day(self, tmp_path, capsys, status):
        h = Harness(tmp_path, first=FakeTransport(status=status, body=b"no"), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 1
        assert (h.t1.gets, h.t2.gets) == (1, 0)
        out = capsys.readouterr().out
        assert _statuses(out) == ["status=rejected", "status=skipped_other_endpoint_stopped"]
        assert p2.LEDGER_FILENAME_MI5MINS not in _files(tmp_path)                                  # 第二端點沒有被記帳（沒打、沒嘗試）
        for _ in range(2):                                                                         # 同日再跑兩輪：兩端點都不再打
            assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 0)
        assert "skipped_other_endpoint_stopped" in capsys.readouterr().out

    @pytest.mark.parametrize("status", [403, 429])
    def test_the_second_endpoint_refused_is_recorded_and_the_first_endpoint_data_stands(self, tmp_path, capsys, status):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(status=status, body=b"no"))
        assert h.run() == 1
        assert (h.t1.gets, h.t2.gets) == (1, 1)
        assert _statuses(capsys.readouterr().out) == ["status=updated", "status=created", "status=rejected"]
        assert _outcomes(tmp_path) == ["in_flight", "rejected"]
        assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 1)

    def test_a_connection_level_failure_on_the_first_endpoint_also_stops_the_day(self, tmp_path, capsys):
        h = Harness(tmp_path, first=RaisingTransport(), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 1 and (h.t1.gets, h.t2.gets) == (1, 0)
        assert _statuses(capsys.readouterr().out) == ["status=fetch_failed", "status=skipped_other_endpoint_stopped"]

    def test_a_stop_recorded_earlier_the_same_day_still_stops_the_second_endpoint_on_a_rerun(self, tmp_path, capsys):
        """第一次跑時第一端點被拒、第二端點因此沒打；之後同一天再跑（ledger 上的 prior_outcome＝rejected）仍不得去打第二端點。"""
        h = Harness(tmp_path, first=FakeTransport(status=403, body=b"no"), second=FakeTransport(body=OHLC_BODY))
        h.run()
        capsys.readouterr()
        assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 0)
        assert _statuses(capsys.readouterr().out) == ["status=already_attempted_today", "status=skipped_other_endpoint_stopped"]

    @pytest.mark.parametrize("bad", [b"[]", b"garbage", body_of([{"Date": "1190304"}])])
    def test_unusable_first_endpoint_data_marks_only_that_endpoint_and_the_second_still_runs(self, tmp_path, capsys, bad):
        h = Harness(tmp_path, first=FakeTransport(body=bad), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 1                                                                          # 第一端點缺值＝退出碼 1；第二端點成功不蓋掉它
        assert (h.t1.gets, h.t2.gets) == (1, 1)
        assert _statuses(capsys.readouterr().out)[0] in ("status=no_data", "status=invalid_data")
        assert _outcomes(tmp_path) == ["in_flight", "ok"]
        assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 1)

    @pytest.mark.parametrize("bad", [b"[]", b"garbage", body_of([ohlc_row("1190304", h="1.0")])])
    def test_unusable_second_endpoint_data_marks_only_that_endpoint(self, tmp_path, capsys, bad):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=bad))
        assert h.run() == 1
        assert (h.t1.gets, h.t2.gets) == (1, 1)
        assert _statuses(capsys.readouterr().out)[:2] == ["status=updated", "status=created"]
        assert _snap(DAY) not in _files(tmp_path)                                                    # 缺值就是缺值：沒有 11755 的日快照
        assert p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY) in _files(tmp_path)

    def test_a_missing_notice_entry_costs_only_the_second_endpoint_and_turns_the_run_red(self, tmp_path, capsys):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        (tmp_path / NOTICE_FILENAME).unlink()
        assert h.run() == 2
        assert (h.t1.gets, h.t2.gets) == (1, 0)
        assert _statuses(capsys.readouterr().out) == ["status=updated", "status=created", "status=notice_unverified"]
        assert p2.LEDGER_FILENAME_MI5MINS not in _files(tmp_path)

    def test_the_dry_run_touches_nothing_and_still_reports_both_endpoints(self, tmp_path, capsys):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert h.run("--dry-run") == 0
        assert (h.t1.gets, h.t2.gets) == (0, 0) and _files(tmp_path) == [NOTICE_FILENAME]
        assert _statuses(capsys.readouterr().out) == ["status=dry_run_would_fetch", "status=dry_run_would_fetch"]

    def test_the_exit_code_is_the_larger_of_the_two_and_a_snapshot_failure_is_never_swallowed(self, tmp_path, capsys):
        script = _load_script()
        ok1 = p1.ProducerResult(status="updated", taipei_day=DAY, attempted=True, outcome="ok", wrote_cache=True, as_of=DAY)
        ok2 = p2.Mi5minsResult(status="rejected", taipei_day=DAY, attempted=True, outcome="rejected")
        assert script.main([], runner=lambda *, dry_run: ok1, mi5mins_runner=lambda *, dry_run: ok2, snapshot=lambda d: "created") == 1
        assert script.main([], runner=lambda *, dry_run: ok1, mi5mins_runner=lambda *, dry_run: p2.Mi5minsResult(status="updated"), snapshot=lambda d: "failed") == 2
        assert script.main([], runner=lambda *, dry_run: ok1, mi5mins_runner=lambda *, dry_run: p2.Mi5minsResult(status="updated"), snapshot=lambda d: "source_invalid") == 2

    def test_an_injected_first_runner_alone_keeps_the_old_single_endpoint_behavior(self, capsys):
        script = _load_script()
        assert script.main([], runner=lambda *, dry_run: p1.ProducerResult(status="updated")) == 0
        assert len(capsys.readouterr().out.strip().splitlines()) == 1

    def test_the_summary_lines_carry_no_remote_text(self, tmp_path, capsys):
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        h.run()
        out = capsys.readouterr().out
        assert "http" not in out and "openapi" not in out.lower() and "11755" not in out


class _ProductionRig:
    """O-1342 M1：不注入任何 runner／snapshot，跑 CLI 的 **production 預設路徑**（＝workflow 實際跑的那條）。
    只在網路層與時鐘換成假的：兩支 producer 模組的 `fetch_endpoint`（改走真 L1 client＋假 transport）與 `_current_utc`；快取目錄走 autouse fixture 換成的拋棄式預設目錄。
    ⚠️ 零真實網路（socket 層另有 autouse 全攔）。"""

    def __init__(self, monkeypatch, *, first: FakeTransport, second: FakeTransport, now=NOW_UTC, with_notice: bool = True):
        self.t1, self.t2, self.cache = first, second, store.DEFAULT_CACHE_DIR
        monkeypatch.setattr(p1, "_current_utc", lambda: now)
        monkeypatch.setattr(p2, "_current_utc", lambda: now)
        monkeypatch.setattr(p1, "fetch_endpoint", client_fetch(first, now_utc=now))
        monkeypatch.setattr(p2, "fetch_endpoint", client_fetch(second, now_utc=now))
        if with_notice:
            (self.cache / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")

    def files(self) -> list[str]:
        return sorted(p.name for p in self.cache.iterdir())


class TestProductionDefaultPath:
    def test_the_default_run_fetches_and_stores_both_endpoints_and_both_day_snapshots(self, monkeypatch, capsys):
        rig = _ProductionRig(monkeypatch, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert _load_script().main([]) == 0
        assert (rig.t1.gets, rig.t2.gets) == (1, 1)                                                   # 兩個端點各恰一次 GET
        assert rig.t1.calls != rig.t2.calls and rig.t2.calls == [URL_MI_5MINS_HIST]
        assert _statuses(capsys.readouterr().out) == ["status=updated", "status=created", "status=updated"]
        assert set(rig.files()) == {NOTICE_FILENAME, BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK,
                                    p2.BODY_FILENAME_MI5MINS, p2.CACHE_FILENAME_MI5MINS, p2.LEDGER_FILENAME_MI5MINS,
                                    p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY), _snap(DAY)}
        assert (rig.cache / p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY)).read_bytes() == DEFAULT_BODY
        assert (rig.cache / _snap(DAY)).read_bytes() == OHLC_BODY
        assert _load_script().main([]) == 0 and (rig.t1.gets, rig.t2.gets) == (1, 1)                  # 同日再跑：各自不再打

    def test_the_default_dry_run_fetches_and_writes_nothing_for_either_endpoint(self, monkeypatch, capsys):
        rig = _ProductionRig(monkeypatch, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert _load_script().main(["--dry-run"]) == 0
        assert (rig.t1.gets, rig.t2.gets) == (0, 0) and rig.files() == [NOTICE_FILENAME]
        assert _statuses(capsys.readouterr().out) == ["status=dry_run_would_fetch", "status=dry_run_would_fetch"]

    def test_the_default_run_stops_the_second_endpoint_after_a_403_on_the_first(self, monkeypatch, capsys):
        rig = _ProductionRig(monkeypatch, first=FakeTransport(status=403, body=b"no"), second=FakeTransport(body=OHLC_BODY))
        assert _load_script().main([]) == 1 and (rig.t1.gets, rig.t2.gets) == (1, 0)
        assert _statuses(capsys.readouterr().out) == ["status=rejected", "status=skipped_other_endpoint_stopped"]
        assert [n for n in rig.files() if ".snapshot." in n] == []

    def test_the_default_run_without_the_11755_notice_entry_costs_only_the_second_endpoint(self, monkeypatch, capsys):
        rig = _ProductionRig(monkeypatch, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY), with_notice=False)
        assert _load_script().main([]) == 2 and (rig.t1.gets, rig.t2.gets) == (1, 0)
        assert _statuses(capsys.readouterr().out) == ["status=updated", "status=created", "status=notice_unverified"]

    def test_an_injected_runner_alone_is_not_the_production_path(self, monkeypatch):
        """對照：只注入第一個 runner → 不是 production（只跑第一端點；不會碰任何網路層替身）。"""
        rig = _ProductionRig(monkeypatch, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert _load_script().main([], runner=lambda *, dry_run: p1.ProducerResult(status="updated")) == 0
        assert (rig.t1.gets, rig.t2.gets) == (0, 0)


class TestProductionDefaultPathHasTeeth:
    """O-1342 M1 的突變：production 預設路徑上的兩個關鍵選擇被拿掉，上面的場景必須轉紅（這裡驗證「轉紅」本身）。"""

    @staticmethod
    def _run_mutant(monkeypatch, old: str, new: str, name: str):
        mod = load_mutant("scripts/update_official_twse_cache.py", old, new, name=name)
        try:
            rig = _ProductionRig(monkeypatch, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
            code = mod.main([])
            return rig, code
        finally:
            drop_mutant(name)

    def test_production_never_fetching_11755_is_detected(self, monkeypatch):
        rig, code = self._run_mutant(monkeypatch, "    run_second = run_mi5mins_cache_update if production else mi5mins_runner\n",
                                     "    run_second = None if production else mi5mins_runner\n", "cli_prod_mutant_no11755")
        assert rig.t2.gets == 0 and _snap(DAY) not in rig.files()                                    # 原場景要求 (1, 1) 與 11755 日快照存在 → 紅

    def test_production_never_writing_the_fmtqik_day_snapshot_is_detected(self, monkeypatch):
        rig, code = self._run_mutant(monkeypatch, "    take_snapshot = snapshot_fmtqik_day if (production and snapshot is None) else snapshot\n",
                                     "    take_snapshot = None\n", "cli_prod_mutant_nosnap")
        assert p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY) not in rig.files()                 # 原場景要求該檔存在 → 紅
        assert rig.t2.gets == 1                                                                      # 其餘行為未變：只有這一個選擇被拿掉

    def test_production_detection_broken_is_detected(self, monkeypatch):
        rig, code = self._run_mutant(monkeypatch, "    production = runner is None and mi5mins_runner is None\n", "    production = False\n", "cli_prod_mutant_notprod")
        assert rig.t2.gets == 0 and p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY) not in rig.files()


class TestCarryOfSameDayStops:
    """O-1342 (a)1／(a)4：同日重跑時，第一端點先前的失敗／被拒結果（帳本的 prior_outcome）也算「當日已停」；`ledger_changed_after_claim` 同樣屬於承接狀態。"""

    @pytest.mark.parametrize("prior", ["rejected", "transient", "refused"])
    def test_a_stop_outcome_left_by_an_earlier_run_the_same_day_still_stops_the_second_endpoint(self, tmp_path, capsys, prior):
        (tmp_path / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        append_ledger(LedgerEntry(taipei_day=DAY, attempted_at="x", outcome=prior), LEDGER_FILENAME_FMTQIK, cache_dir=tmp_path)
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (0, 0)
        assert _statuses(capsys.readouterr().out) == ["status=already_attempted_today", "status=skipped_other_endpoint_stopped"]
        assert p2.LEDGER_FILENAME_MI5MINS not in _files(tmp_path)

    def test_a_real_transient_failure_then_a_rerun_the_same_day_never_touches_the_second_endpoint(self, tmp_path, capsys):
        h = Harness(tmp_path, first=RaisingTransport(), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 1 and (h.t1.gets, h.t2.gets) == (1, 0)
        assert _outcomes_of(tmp_path, LEDGER_FILENAME_FMTQIK) == ["in_flight", "transient"]
        capsys.readouterr()
        for _ in range(2):
            assert h.run() == 0 and (h.t1.gets, h.t2.gets) == (1, 0)
        assert _statuses(capsys.readouterr().out)[:2] == ["status=already_attempted_today", "status=skipped_other_endpoint_stopped"]

    @pytest.mark.parametrize("prior", ["ok", "no_data", "invalid_data", "in_flight", "cache_write_failed"])
    def test_a_non_stop_outcome_left_earlier_the_same_day_does_not_stop_the_second_endpoint(self, tmp_path, prior):
        """對照組（不過停）：同日已有嘗試但不是被拒／連線層失敗 → 第二端點照常（這些只是該端點自己的缺值／狀態）。"""
        (tmp_path / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        append_ledger(LedgerEntry(taipei_day=DAY, attempted_at="x", outcome=prior), LEDGER_FILENAME_FMTQIK, cache_dir=tmp_path)
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        h.run()
        assert (h.t1.gets, h.t2.gets) == (0, 1)

    def test_the_carry_status_set_is_pinned_and_includes_ledger_changed_after_claim(self):
        """(a)4：`_CARRY_STATUSES` 精確等於這兩個狀態（`ledger_changed_after_claim`＝認領後別的行程已寫帳，其 prior_outcome 與 `already_attempted_today` 同義）；
        FMTQIK／11755 兩支 producer 的對應狀態常數與此字串逐字相同（不漂移）。"""
        script = _load_script()
        assert script._CARRY_STATUSES == frozenset({"already_attempted_today", "ledger_changed_after_claim"})
        assert script._STOP_PRIOR_OUTCOMES == frozenset({"rejected", "transient", "refused"})
        assert script._STOP_STATUSES == frozenset({"rejected", "fetch_failed"})
        assert p1.STATUS_LEDGER_CHANGED_AFTER_CLAIM == p2.STATUS_LEDGER_CHANGED_AFTER_CLAIM == "ledger_changed_after_claim"
        assert p1.STATUS_ALREADY_ATTEMPTED == p2.STATUS_ALREADY_ATTEMPTED == "already_attempted_today"

    @pytest.mark.parametrize("prior,expected", [("rejected", True), ("transient", True), ("refused", True), ("ok", False), ("no_data", False), ("invalid_data", False), (None, False)])
    @pytest.mark.parametrize("status", ["already_attempted_today", "ledger_changed_after_claim"])
    def test_day_is_stopped_by_the_prior_outcome_for_both_carry_statuses(self, status, prior, expected):
        script = _load_script()
        for result_type in (p1.ProducerResult, p2.Mi5minsResult):
            assert script.day_is_stopped(result_type(status=status, prior_outcome=prior)) is expected

    def test_other_statuses_with_a_prior_outcome_do_not_stop_the_day(self):
        script = _load_script()
        for status in ("updated", "no_data", "invalid_data", "dry_run_would_fetch", "claimed_by_other", "ledger_unreadable"):
            assert script.day_is_stopped(p1.ProducerResult(status=status, prior_outcome="rejected")) is False, status
        for status in ("rejected", "fetch_failed"):
            assert script.day_is_stopped(p1.ProducerResult(status=status)) is True, status

    def test_ledger_changed_after_claim_with_a_stop_outcome_really_stops_the_second_endpoint(self, tmp_path, capsys, monkeypatch):
        """端到端：第一端點認領後發現別的行程已寫入「rejected」→ 回 `ledger_changed_after_claim`（退出碼 2）＋第二端點不取數。"""
        (tmp_path / NOTICE_FILENAME).write_text(NOTICE_REAL, encoding="utf-8")
        real = p1.claim_taipei_day

        def claim_then_someone_records_a_rejection(*a, **k):
            ok = real(*a, **k)
            append_ledger(LedgerEntry(taipei_day=DAY, attempted_at="x", outcome="rejected"), LEDGER_FILENAME_FMTQIK, cache_dir=tmp_path)
            return ok
        monkeypatch.setattr(p1, "claim_taipei_day", claim_then_someone_records_a_rejection)
        h = Harness(tmp_path, first=FakeTransport(body=DEFAULT_BODY), second=FakeTransport(body=OHLC_BODY))
        assert h.run() == 2 and (h.t1.gets, h.t2.gets) == (0, 0)
        assert _statuses(capsys.readouterr().out) == ["status=ledger_changed_after_claim", "status=skipped_other_endpoint_stopped"]

    def test_dropping_ledger_changed_after_claim_from_the_carry_set_is_detected(self, tmp_path):
        """負控：把它從 `_CARRY_STATUSES` 拿掉 → 上面的端到端場景會讓第二端點被打到（原場景要求 0 次）。"""
        mod = load_mutant("scripts/update_official_twse_cache.py", '_CARRY_STATUSES = frozenset({"already_attempted_today", "ledger_changed_after_claim"})',
                          '_CARRY_STATUSES = frozenset({"already_attempted_today"})', name="cli_mutant_nocarry2")
        try:
            result = p1.ProducerResult(status="ledger_changed_after_claim", prior_outcome="rejected")
            assert mod.day_is_stopped(result) is False                                              # 突變後不再視為已停；真模組為 True（上面的參數化測試已鎖）
            assert _load_script().day_is_stopped(result) is True
        finally:
            drop_mutant("cli_mutant_nocarry2")


def _outcomes_of(tmp_path, ledger_name: str) -> list[str]:
    return [e.outcome for e in read_ledger(ledger_name, cache_dir=tmp_path).entries]


class TestEndpointFailureSemanticsHaveTeeth:
    """把 CLI 的各條防線拿掉（記憶體內，不改真檔），原本會紅的場景必須轉紅。"""

    @staticmethod
    def _mutant(old: str, new: str, name: str):
        mod = load_mutant("scripts/update_official_twse_cache.py", old, new, name=name)
        return mod

    def _drive(self, mod, tmp_path, first, second):
        h = Harness(tmp_path, first=first, second=second)
        h.script = mod
        return h

    def test_without_the_stop_rule_the_second_endpoint_would_be_fetched_after_a_403(self, tmp_path):
        mod = self._mutant("    if day_is_stopped(first):\n", "    if False:\n", "cli_mutant_nostop")
        try:
            h = self._drive(mod, tmp_path, FakeTransport(status=403, body=b"no"), FakeTransport(body=OHLC_BODY))
            h.run()
            assert h.t2.gets == 1                                                                    # 突變後第二端點被打到了＝原場景（0 次）會紅
        finally:
            drop_mutant("cli_mutant_nostop")

    def test_without_the_prior_outcome_carry_a_rerun_would_fetch_the_second_endpoint(self, tmp_path):
        mod = self._mutant("    return status in _CARRY_STATUSES and getattr(result, \"prior_outcome\", None) in _STOP_PRIOR_OUTCOMES\n",
                           "    return False\n", "cli_mutant_nocarry")
        try:
            h = self._drive(mod, tmp_path, FakeTransport(status=403, body=b"no"), FakeTransport(body=OHLC_BODY))
            h.run()
            h.run()
            assert h.t2.gets == 1                                                                    # 第一輪就停了；第二輪因為沒讀到 prior_outcome 而去打第二端點
        finally:
            drop_mutant("cli_mutant_nocarry")

    def test_if_a_parse_failure_also_stopped_the_day_the_second_endpoint_would_be_skipped(self, tmp_path):
        mod = self._mutant('_STOP_STATUSES = frozenset({STATUS_REJECTED, STATUS_FETCH_FAILED})',
                           '_STOP_STATUSES = frozenset({STATUS_REJECTED, STATUS_FETCH_FAILED, "invalid_data", "no_data"})', "cli_mutant_overstop")
        try:
            h = self._drive(mod, tmp_path, FakeTransport(body=b"garbage"), FakeTransport(body=OHLC_BODY))
            h.run()
            assert h.t2.gets == 0                                                                    # 突變後第二端點被誤停＝原場景（1 次）會紅
        finally:
            drop_mutant("cli_mutant_overstop")

    def test_swallowing_the_error_exit_code_is_detected(self, tmp_path):
        mod = self._mutant("    return max(code, second.exit_code)\n", "    return code\n", "cli_mutant_swallow")
        try:
            h = self._drive(mod, tmp_path, FakeTransport(body=DEFAULT_BODY), FakeTransport(status=403, body=b"no"))
            assert h.run() == 0                                                                      # 突變後第二端點的失敗被吞（原本是 1）
        finally:
            drop_mutant("cli_mutant_swallow")

    def test_dropping_the_snapshot_step_is_detected(self, tmp_path):
        mod = self._mutant("    if take_snapshot is not None and not args.dry_run and getattr(first, \"wrote_cache\", False) and first.as_of:\n",
                           "    if False:\n", "cli_mutant_nosnap")
        try:
            h = self._drive(mod, tmp_path, FakeTransport(body=DEFAULT_BODY), FakeTransport(body=OHLC_BODY))
            h.run()
            assert p2.snapshot_filename(p2.SNAPSHOT_STEM_FMTQIK, DAY) not in _files(tmp_path)        # 原場景要求該檔存在
        finally:
            drop_mutant("cli_mutant_nosnap")


# ═════════════════════ 範圍守衛（姊妹 producer 本身）═════════════════════
class TestScopeOfTheSecondProducer:
    @staticmethod
    def _tree():
        import ast
        return ast.parse((ROOT / P2_REL).read_text(encoding="utf-8"))

    def test_it_never_scans_the_cache_directory(self):
        import ast
        tree = self._tree()
        calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)} | \
                {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not calls & {"iterdir", "glob", "rglob", "listdir", "scandir", "walk", "fnmatch"}

    def test_it_never_imports_tests_fixtures_or_ui_or_network_packages(self):
        import ast
        mods = set()
        for n in ast.walk(self._tree()):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        roots = {m.split(".")[0] for m in mods}
        assert not roots & {"tests", "fixtures", "pytest", "conftest", "streamlit", "pandas", "numpy", "requests", "socket", "urllib"}
        text = (ROOT / P2_REL).read_text(encoding="utf-8")
        assert "_official_twse_testkit" not in text and "tests/fixtures" not in text

    def test_it_is_not_exported_through_any_barrel(self):
        assert "official_twse_mi5mins_cache_producer" not in (ROOT / "src/services/__init__.py").read_text(encoding="utf-8")
        assert "official_twse_mi5mins_cache_producer" not in (ROOT / "src/data/stock/__init__.py").read_text(encoding="utf-8")

    def test_the_file_name_does_not_trip_the_fixture_name_ban(self):
        name = Path(P2_REL).name.lower()
        assert not any(k in name for k in ("fmtqik", "mi_5mins", "twse_openapi_fixture", "twse_market_day_fixture"))

    def test_the_workflow_files_never_name_the_module_or_the_endpoint(self):
        for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
            text = wf.read_text(encoding="utf-8")
            assert "official_twse_mi5mins_cache_producer" not in text and "MI_5MINS_HIST" not in text and "fetch_endpoint" not in text, wf.name

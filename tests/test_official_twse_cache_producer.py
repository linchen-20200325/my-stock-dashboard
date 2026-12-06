"""tests/test_official_twse_cache_producer.py — L3 producer（P1 S1）與 CLI 腳本的行為、防重、失敗處理與突變測試。

⚠️ **零真實網路**：全部走假 transport（以真的 L1 client 包假 transport）或直接注入假 `fetch`；socket 層全攔（autouse）。
⚠️ 測試資料全為假造的遠期合成日期／整數樣數值；不含任何真實官方回應。
重點：**兩次執行、同台北日、假 transport → 實際 GET＝1**（`test_two_runs_on_the_same_taipei_day_make_exactly_one_get`）。
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.services.official_twse_cache_producer as producer
from src.data.stock import official_cache_store as store
from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK, SCHEMA_FMTQIK_CACHE, URL_FMTQIK_RECORDED, LedgerEntry, append_ledger,
    read_cache, read_ledger,
)
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK
from src.data.stock.twse_openapi_client import URL_FMTQIK, OpenApiFetch
from src.services.official_twse_cache_producer import run_fmtqik_cache_update
from tests._official_twse_testkit import (  # noqa: F401  (autouse fixtures: block_network, isolate_default_cache_dir)
    DEFAULT_BODY, NOW_AT_1700_UTC, NOW_BEFORE_1700_UTC, NOW_NEXT_DAY_UTC, NOW_SATURDAY_UTC, NOW_UTC, FakeTransport, RaisingTransport,
    block_network, body_of, client_fetch, drop_mutant, isolate_default_cache_dir, load_mutant, row,
)

PRODUCER_REL = "src/services/official_twse_cache_producer.py"
ROOT = Path(__file__).resolve().parent.parent

#: 帶 CRLF、縮排、JSON 數字（含尾端 0）的合成回應：用來證明 body_text 是官方原文逐字（不重排、不改值）。
VERBATIM_BODY = (b'[\r\n  {"Date": "1190304", "TradeVolume": "1000", "TradeValue": "2000", "Transaction": "30", "TAIEX": "40000.50", '
                 b'"Change": "-10.25"},\r\n  {"Date":"1190305","TradeVolume":1000,"TradeValue":2000,"Transaction":30,"TAIEX":40010.70,'
                 b'"Change":10.2}\r\n]\r\n')


def _run(tmp_path, transport, now=NOW_UTC, **kw):
    return run_fmtqik_cache_update(now=now, cache_dir=tmp_path, fetch=client_fetch(transport, now_utc=now), **kw)


def _ledger(tmp_path):
    return read_ledger(cache_dir=tmp_path)


def _outcomes(tmp_path) -> list[str]:
    return [e.outcome for e in _ledger(tmp_path).entries]


def _pair(tmp_path) -> tuple[bytes | None, bytes | None]:
    """(中繼檔位元組, 原文檔位元組)；不存在＝None。"""
    return tuple((tmp_path / n).read_bytes() if (tmp_path / n).is_file() else None for n in (CACHE_FILENAME_FMTQIK, BODY_FILENAME_FMTQIK))  # type: ignore[return-value]


def _fact(tmp_path, today=None):
    from datetime import date
    from src.services.official_twse_cache_fact_service import get_official_close_fact
    return get_official_close_fact(cache_dir=tmp_path, today=today or date(2030, 3, 5))


def _files(tmp_path) -> list[str]:
    return sorted(p.name for p in tmp_path.iterdir())


class CountingFetch:
    """直接注入的假 `fetch`（不經 L1 client／冷卻）：記錄每次被呼叫的端點。"""

    def __init__(self, ok: bool = True, body: bytes = DEFAULT_BODY, error_code: str | None = None, now: datetime = NOW_UTC):
        self.ok, self.body, self.error_code, self.now = ok, body, error_code, now
        self.calls: list = []

    def __call__(self, endpoint_id):
        self.calls.append(endpoint_id)
        if self.ok:
            return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=self.body, fetched_at=self.now, error_code=None)
        return OpenApiFetch(endpoint_id=endpoint_id, ok=False, body=None, fetched_at=self.now, error_code=self.error_code)


# ═════════════════════ 成功路徑與快取檔內容 ═════════════════════
class TestSuccessfulRun:
    def test_first_run_writes_the_cache_and_a_two_step_ledger(self, tmp_path):
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.attempted, r.wrote_cache, r.ledger_recorded, r.outcome, r.exit_code) == (
            producer.STATUS_UPDATED, True, True, True, producer.OUTCOME_OK, 0)
        assert (r.taipei_day, r.as_of, r.n_rows) == ("2030-03-05", "2030-03-05", 2)
        assert t.gets == 1
        assert _files(tmp_path) == sorted([CACHE_FILENAME_FMTQIK, BODY_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK])
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, producer.OUTCOME_OK]

    def test_cache_file_fields(self, tmp_path):
        _run(tmp_path, FakeTransport())
        data = read_cache(cache_dir=tmp_path).data
        assert data == {
            "schema": SCHEMA_FMTQIK_CACHE, "endpoint_id": ENDPOINT_FMTQIK, "source": SOURCE_FMTQIK, "dataset": "data.gov.tw:dataset:11672",
            "url": URL_FMTQIK_RECORDED, "fetched_at": NOW_UTC.isoformat(), "as_of": "2030-03-05", "n_rows": 2,
            "body_sha256": hashlib.sha256(DEFAULT_BODY).hexdigest(), "body_bytes": len(DEFAULT_BODY), "body_file": BODY_FILENAME_FMTQIK}
        assert "body_text" not in data                                           # 中繼檔不含原文

    def test_recorded_url_equals_the_clients_fixed_url(self):
        assert URL_FMTQIK_RECORDED == URL_FMTQIK

    def test_the_body_file_is_the_received_bytes_verbatim_and_the_sha_matches(self, tmp_path):
        _run(tmp_path, FakeTransport(body=VERBATIM_BODY))
        raw = (tmp_path / BODY_FILENAME_FMTQIK).read_bytes()
        assert raw == VERBATIM_BODY                                              # 含 CRLF／縮排／尾端換行／數字尾端 0：逐位元組相同
        meta = read_cache(cache_dir=tmp_path).data
        assert meta["body_sha256"] == hashlib.sha256(VERBATIM_BODY).hexdigest() and meta["body_bytes"] == len(VERBATIM_BODY)
        assert b"40010.70" in raw and b"40000.50" in raw and b"\r\n" in raw
        assert _fact(tmp_path).ok

    def test_the_body_file_is_written_before_the_meta_file(self, tmp_path, monkeypatch):
        order: list[str] = []
        real_body, real_meta = producer.write_bytes_atomic, producer.write_cache_atomic
        monkeypatch.setattr(producer, "write_bytes_atomic", lambda *a, **k: (order.append("body"), real_body(*a, **k))[1])
        monkeypatch.setattr(producer, "write_cache_atomic", lambda *a, **k: (order.append("meta"), real_meta(*a, **k))[1])
        _run(tmp_path, FakeTransport())
        assert order == ["body", "meta"]

    def test_identical_body_bytes_on_a_later_day_leave_the_body_file_byte_identical(self, tmp_path):
        """重抓相同內容：原文檔位元組不變（不產生無意義 diff）；只有中繼檔的 fetched_at 變。"""
        _run(tmp_path, FakeTransport(body=body_of([row("1190305")])), now=NOW_UTC)
        body1, meta1 = (tmp_path / BODY_FILENAME_FMTQIK).read_bytes(), read_cache(cache_dir=tmp_path).data
        later = NOW_NEXT_DAY_UTC
        _run(tmp_path, FakeTransport(body=body_of([row("1190305")])), now=later)
        assert (tmp_path / BODY_FILENAME_FMTQIK).read_bytes() == body1
        meta2 = read_cache(cache_dir=tmp_path).data
        assert {k: v for k, v in meta2.items() if k != "fetched_at"} == {k: v for k, v in meta1.items() if k != "fetched_at"}
        assert meta2["fetched_at"] != meta1["fetched_at"]

    def test_the_transport_was_asked_for_the_fixed_official_url_only(self, tmp_path):
        t = FakeTransport()
        _run(tmp_path, t)
        assert t.calls == [URL_FMTQIK]

    def test_fetched_at_is_the_clients_utc_fetch_time_not_a_publish_time(self, tmp_path):
        """client 的取數時鐘（10:00:07.25）與 producer 注入的 `now`（10:00:00）刻意不同：快取檔的 fetched_at 必須是前者；
        帳本的 attempted_at 才是 producer 的 `now`。（兩者相同時這個測試分不出誰是誰，故刻意拉開。）"""
        client_clock = NOW_UTC + timedelta(seconds=7, microseconds=250000)
        assert client_clock != NOW_UTC
        r = run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=CountingFetch(now=client_clock))
        assert r.status == producer.STATUS_UPDATED
        assert read_cache(cache_dir=tmp_path).data["fetched_at"] == client_clock.isoformat() == "2030-03-05T10:00:07.250000+00:00"
        assert read_cache(cache_dir=tmp_path).data["fetched_at"] != NOW_UTC.isoformat()
        assert [e.attempted_at for e in _ledger(tmp_path).entries] == [NOW_UTC.isoformat()] * 2        # 帳本用的是 producer 的 now

    def test_default_cache_dir_is_used_when_not_injected(self):
        t = FakeTransport()
        run_fmtqik_cache_update(now=NOW_UTC, fetch=client_fetch(t))
        assert read_cache().data["as_of"] == "2030-03-05"
        assert (store.DEFAULT_CACHE_DIR / CACHE_FILENAME_FMTQIK).is_file()


# ═════════════════════ 跨行程防重（核心）═════════════════════
class TestOneGetPerTaipeiDay:
    def test_two_runs_on_the_same_taipei_day_make_exactly_one_get(self, tmp_path):
        t = FakeTransport()
        first = _run(tmp_path, t)
        second = _run(tmp_path, t)                                       # 另一個「行程」：新的 fetch 閉包、同一個 cache_dir（帳本在磁碟上）
        assert t.gets == 1
        assert first.status == producer.STATUS_UPDATED
        assert (second.status, second.attempted, second.prior_outcome, second.exit_code) == (producer.STATUS_ALREADY_ATTEMPTED, False, "ok", 0)

    def test_many_runs_across_the_same_day_still_one_get(self, tmp_path):
        t = FakeTransport()
        for h in range(10, 15):                                          # UTC 10:00～14:00＝台北 18:00～22:00（同一個台北日）
            now = datetime(2030, 3, 5, h, 0, tzinfo=timezone.utc)
            _run(tmp_path, t, now=now)
        assert t.gets == 1

    def test_the_second_run_does_not_touch_any_file(self, tmp_path):
        t = FakeTransport()
        _run(tmp_path, t)
        before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
        _run(tmp_path, t)
        assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before

    def test_the_next_taipei_day_may_fetch_again(self, tmp_path):
        t = FakeTransport()
        _run(tmp_path, t)
        t2 = FakeTransport(body=body_of([row("1190304"), row("1190305"), row("1190306", taiex="40020.5", change="9.75")]))
        r = _run(tmp_path, t2, now=NOW_NEXT_DAY_UTC)
        assert (t.gets, t2.gets, r.status, r.as_of, r.n_rows) == (1, 1, producer.STATUS_UPDATED, "2030-03-06", 3)
        assert read_cache(cache_dir=tmp_path).data["n_rows"] == 3

    def test_taipei_day_not_utc_day_is_the_key(self, tmp_path):
        """台北 2030-03-05 18:00 與 2030-03-06 00:30（UTC 還是 03-05 16:30）：UTC 同日、台北不同日（後者週三 00:30 尚未過 17:00，故不 GET 但也不算同日）。"""
        t = FakeTransport()
        _run(tmp_path, t, now=datetime(2030, 3, 5, 10, 0, tzinfo=timezone.utc))
        late = _run(tmp_path, t, now=datetime(2030, 3, 5, 16, 30, tzinfo=timezone.utc))     # 台北 03-06 00:30
        assert late.status == producer.STATUS_NOT_YET_PUBLISHED and late.taipei_day == "2030-03-06"
        assert t.gets == 1
        again = _run(tmp_path, t, now=datetime(2030, 3, 6, 9, 30, tzinfo=timezone.utc))     # 台北 03-06 17:30＝新的一天
        assert again.status == producer.STATUS_UPDATED and t.gets == 2

    def test_a_different_dir_is_a_different_ledger(self, tmp_path):
        t = FakeTransport()
        _run(tmp_path / "a", t)
        _run(tmp_path / "b", t)
        assert t.gets == 2

    def test_crash_after_get_does_not_allow_a_second_get_the_same_day(self, tmp_path):
        class Boom(RuntimeError):
            pass

        def exploding_fetch(endpoint_id):
            raise Boom()
        with pytest.raises(Boom):
            run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=exploding_fetch)
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT]                  # write-ahead：GET 之前就已記帳
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (t.gets, r.status, r.prior_outcome) == (0, producer.STATUS_ALREADY_ATTEMPTED, producer.OUTCOME_IN_FLIGHT)

    def test_the_default_fetch_path_calls_the_client_exactly_once_with_only_the_endpoint(self, tmp_path, monkeypatch):
        calls: list[tuple] = []

        def spy(*args, **kwargs):
            calls.append((args, kwargs))
            return OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=True, body=DEFAULT_BODY, fetched_at=NOW_UTC, error_code=None)
        monkeypatch.setattr(producer, "fetch_endpoint", spy)
        r = run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path)
        assert calls == [((ENDPOINT_FMTQIK,), {})]
        assert r.status == producer.STATUS_UPDATED

    def test_now_none_reads_the_clock_once_through_the_thin_wrapper(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "_current_utc", lambda: NOW_UTC)
        f = CountingFetch()
        r = run_fmtqik_cache_update(cache_dir=tmp_path, fetch=f)
        assert (r.taipei_day, len(f.calls)) == ("2030-03-05", 1)


# ═════════════════════ 同日原子認領（兩個同時進來的呼叫者）═════════════════════
class SlowFetch(CountingFetch):
    """假 `fetch`：每次呼叫都睡一小段（讓另一個執行緒確實與之重疊），並以鎖保護呼叫計數。"""

    def __init__(self, delay: float = 0.2, **kw):
        super().__init__(**kw)
        self.delay, self._lock = delay, threading.Lock()

    def __call__(self, endpoint_id):
        with self._lock:
            self.calls.append(endpoint_id)
        time.sleep(self.delay)
        return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=self.body, fetched_at=self.now, error_code=None)


def _race_two_threads(mod, tmp_path):
    """兩個 thread、同一 cache_dir、同一台北日同時呼叫 `mod.run_fmtqik_cache_update`。

    為了讓「帳本檢查與 write-ahead 之間沒有鎖」的競態**確定發生**（而不是看運氣），把 `mod.read_ledger` 包一層：
    兩個 thread 都讀完帳本（兩者都看到空帳本）才一起往下走。fetch 另外睡 0.2 秒，確保重疊。→ (結果清單, GET 次數)。"""
    real_read = mod.read_ledger
    gate = threading.Barrier(2, timeout=10)
    seen = threading.local()

    def synced_read(*a, **k):
        got = real_read(*a, **k)
        if not getattr(seen, "synced", False):                       # 只同步每個 thread 的第一次讀帳（認領後的重讀不同步，否則贏家會卡在柵欄）
            seen.synced = True
            gate.wait()
        return got
    fetch = SlowFetch()
    results: list = []
    errors: list = []

    def go():
        try:
            results.append(mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=fetch))
        except BaseException as e:                                            # 任何 thread 內的例外都要讓測試看得見
            errors.append(e)
    mod.read_ledger = synced_read
    try:
        threads = [threading.Thread(target=go) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
    finally:
        mod.read_ledger = real_read
    assert not errors, errors
    return results, len(fetch.calls)


class TestAtomicDayClaim:
    def test_two_overlapping_threads_on_one_cache_dir_make_exactly_one_get(self, tmp_path):
        results, gets = _race_two_threads(producer, tmp_path)
        assert gets == 1
        assert sorted(r.status for r in results) == [producer.STATUS_CLAIMED_BY_OTHER, producer.STATUS_UPDATED]
        loser = next(r for r in results if r.status == producer.STATUS_CLAIMED_BY_OTHER)
        assert (loser.attempted, loser.wrote_cache, loser.exit_code) == (False, False, 2) and loser.exit_code != 0
        winner = next(r for r in results if r.status == producer.STATUS_UPDATED)
        assert (winner.attempted, winner.wrote_cache, winner.ledger_recorded) == (True, True, True)
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, producer.OUTCOME_OK]      # 輸家不寫帳

    def test_the_losers_cli_exit_code_is_non_zero(self, tmp_path):
        script = _load_script()
        results, _ = _race_two_threads(producer, tmp_path)
        loser = next(r for r in results if r.status == producer.STATUS_CLAIMED_BY_OTHER)
        assert script.main([], runner=lambda *, dry_run: loser) != 0

    def test_a_claim_without_a_ledger_entry_blocks_the_get_and_is_not_success(self, tmp_path):
        assert store.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True        # 別人已認領、帳本還沒有記錄
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.exit_code, r.attempted, t.gets) == (producer.STATUS_CLAIMED_BY_OTHER, 2, False, 0)
        assert _files(tmp_path) == []                                                  # 不寫帳、不寫快取

    def test_the_claim_never_lives_inside_the_cache_dir_so_the_publisher_never_sees_it(self, tmp_path):
        _run(tmp_path, FakeTransport())
        assert _files(tmp_path) == sorted([CACHE_FILENAME_FMTQIK, BODY_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK])

    def test_a_claim_of_an_earlier_day_does_not_block_the_next_day(self, tmp_path):
        assert _run(tmp_path, FakeTransport()).status == producer.STATUS_UPDATED
        t = FakeTransport()
        assert _run(tmp_path, t, now=NOW_NEXT_DAY_UTC).status == producer.STATUS_UPDATED and t.gets == 1

    def test_dry_run_and_not_yet_published_do_not_consume_the_claim(self, tmp_path):
        assert _run(tmp_path, FakeTransport(), dry_run=True).status == producer.STATUS_DRY_RUN
        assert _run(tmp_path, FakeTransport(), now=NOW_BEFORE_1700_UTC).status == producer.STATUS_NOT_YET_PUBLISHED
        t = FakeTransport()
        assert _run(tmp_path, t).status == producer.STATUS_UPDATED and t.gets == 1

    def test_a_failure_to_write_the_ahead_entry_releases_the_claim_because_no_get_happened(self, tmp_path, monkeypatch):
        real_append = producer.append_ledger
        monkeypatch.setattr(producer, "append_ledger", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        t = FakeTransport()
        assert _run(tmp_path, t).status == producer.STATUS_LEDGER_WRITE_FAILED and t.gets == 0
        monkeypatch.setattr(producer, "append_ledger", real_append)
        assert _run(tmp_path, t).status == producer.STATUS_UPDATED and t.gets == 1

    def test_an_os_error_while_claiming_is_fail_closed_not_a_win(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "claim_taipei_day", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.exit_code, r.attempted, t.gets) == (producer.STATUS_CLAIM_FAILED, 2, False, 0)
        assert _files(tmp_path) == []

    def test_an_earlier_ledger_attempt_is_reported_as_already_attempted_not_claimed_by_other(self, tmp_path):
        _run(tmp_path, FakeTransport())
        r = _run(tmp_path, FakeTransport())
        assert r.status == producer.STATUS_ALREADY_ATTEMPTED and r.exit_code == 0       # 帳本判定優先於認領


@contextmanager
def _after_claim(mod, action):
    """包裝 `mod.claim_taipei_day`：**真的認領成功後**立刻執行 `action()`（模擬「認領之前讀到的帳本，在認領之後已被別人改掉」的競態）。"""
    real = mod.claim_taipei_day

    def wrapped(*a, **k):
        won = real(*a, **k)
        if won:
            action()
        return won
    mod.claim_taipei_day = wrapped
    try:
        yield
    finally:
        mod.claim_taipei_day = real


class TestLedgerRereadAfterClaim:
    def _prior_good_cache(self, tmp_path):
        """前一個台北日已成功存檔的快取（之後任何失敗都不得動它）。"""
        assert _run(tmp_path, FakeTransport(body=body_of([row("1190304")])), now=NOW_UTC - timedelta(days=1)).status == producer.STATUS_UPDATED
        return (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes()

    def test_a_same_day_entry_appearing_after_the_claim_means_no_get_and_not_success(self, tmp_path):
        before = self._prior_good_cache(tmp_path)
        inject = lambda: append_ledger(LedgerEntry("2030-03-05", "t-other", "ok"), cache_dir=tmp_path)
        t = FakeTransport()
        with _after_claim(producer, inject):
            r = _run(tmp_path, t)
        assert (r.status, r.exit_code, r.attempted, r.wrote_cache, r.prior_outcome, t.gets) == (
            producer.STATUS_LEDGER_CHANGED_AFTER_CLAIM, 2, False, False, "ok", 0)
        assert r.exit_code != 0 and r.status != producer.STATUS_UPDATED
        assert (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes() == before              # 快取未被動
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, producer.OUTCOME_OK, "ok"]   # 前一日兩筆＋注入的一筆；本輪沒有寫 in_flight、沒有多寫
        assert [e.attempted_at for e in _ledger(tmp_path).entries][-1] == "t-other"

    def test_the_claim_is_released_because_no_get_happened(self, tmp_path):
        inject = lambda: append_ledger(LedgerEntry("2030-03-05", "t-other", "ok"), cache_dir=tmp_path)
        with _after_claim(producer, inject):
            assert _run(tmp_path, FakeTransport()).status == producer.STATUS_LEDGER_CHANGED_AFTER_CLAIM
        assert store.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True        # 釋放了：下一個認領者可以成功
        t = FakeTransport()
        store.release_taipei_day_claim("2030-03-05", cache_dir=tmp_path)
        assert _run(tmp_path, t).status == producer.STATUS_ALREADY_ATTEMPTED and t.gets == 0   # 且之後仍被帳本擋住（不會重打）

    def test_a_ledger_that_turns_corrupt_after_the_claim_is_fail_closed(self, tmp_path):
        before = self._prior_good_cache(tmp_path)
        corrupt = lambda: (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(b"{garbage")
        t = FakeTransport()
        with _after_claim(producer, corrupt):
            r = _run(tmp_path, t)
        assert (r.status, r.exit_code, r.attempted, t.gets) == (producer.STATUS_LEDGER_UNREADABLE, 2, False, 0)
        assert (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes() == before
        assert (tmp_path / LEDGER_FILENAME_FMTQIK).read_bytes() == b"{garbage"        # 壞帳本原樣保留，不覆寫
        assert store.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True        # 未 GET → 已釋放

    def test_a_later_day_entry_appearing_after_the_claim_is_a_regressed_clock_and_no_get(self, tmp_path):
        inject = lambda: append_ledger(LedgerEntry("2030-03-06", "t-future", "ok"), cache_dir=tmp_path)
        t = FakeTransport()
        with _after_claim(producer, inject):
            r = _run(tmp_path, t)
        assert (r.status, r.exit_code, t.gets) == (producer.STATUS_CLOCK_REGRESSED, 2, 0)

    def test_an_unchanged_ledger_after_the_claim_proceeds_normally(self, tmp_path):
        t = FakeTransport()
        with _after_claim(producer, lambda: None):
            r = _run(tmp_path, t)
        assert (r.status, t.gets) == (producer.STATUS_UPDATED, 1)


# ═════════════════════ 台北 17:00／週末閘門 ═════════════════════
class TestPublishGate:
    def test_before_1700_taipei_no_get_and_no_ledger(self, tmp_path):
        t = FakeTransport()
        r = _run(tmp_path, t, now=NOW_BEFORE_1700_UTC)
        assert (r.status, r.attempted, r.exit_code) == (producer.STATUS_NOT_YET_PUBLISHED, False, 0)
        assert t.gets == 0 and _files(tmp_path) == []

    def test_exactly_1700_taipei_is_allowed(self, tmp_path):
        t = FakeTransport()
        assert _run(tmp_path, t, now=NOW_AT_1700_UTC).status == producer.STATUS_UPDATED and t.gets == 1

    def test_weekend_no_get_and_no_ledger(self, tmp_path):
        t = FakeTransport()
        r = _run(tmp_path, t, now=NOW_SATURDAY_UTC)
        assert (r.status, t.gets, _files(tmp_path)) == (producer.STATUS_NOT_YET_PUBLISHED, 0, [])
        sunday = datetime(2030, 3, 3, 10, 0, tzinfo=timezone.utc)
        assert _run(tmp_path, t, now=sunday).status == producer.STATUS_NOT_YET_PUBLISHED and t.gets == 0

    def test_not_yet_published_does_not_consume_the_days_attempt(self, tmp_path):
        t = FakeTransport()
        _run(tmp_path, t, now=NOW_BEFORE_1700_UTC)
        assert _run(tmp_path, t, now=NOW_UTC).status == producer.STATUS_UPDATED and t.gets == 1

    def test_the_gate_is_evaluated_in_taipei_time_not_utc(self, tmp_path):
        """UTC 09:00＝台北 17:00（放行）；UTC 08:59＝台北 16:59（擋）。若誤用 UTC 時，UTC 17:00 才放行。"""
        t = FakeTransport()
        assert _run(tmp_path / "x", t, now=datetime(2030, 3, 5, 8, 59, tzinfo=timezone.utc)).status == producer.STATUS_NOT_YET_PUBLISHED
        assert _run(tmp_path / "y", t, now=datetime(2030, 3, 5, 9, 0, tzinfo=timezone.utc)).status == producer.STATUS_UPDATED

    def test_a_non_aware_now_is_a_caller_bug(self, tmp_path):
        for bad in (datetime(2030, 3, 5, 18, 0), "2030-03-05", 5):
            with pytest.raises(ValueError):
                run_fmtqik_cache_update(now=bad, cache_dir=tmp_path, fetch=CountingFetch())     # type: ignore[arg-type]
        assert _files(tmp_path) == []


# ═════════════════════ 帳本 fail closed ═════════════════════
class TestLedgerFailClosed:
    @pytest.mark.parametrize("raw", [b"{garbage", b"", b"[]", b'{"schema":"wrong","entries":[]}',
                                     b'{"schema":"official-attempt-ledger/1","entries":[{"x":1}]}', b"\xff\xfe"])
    def test_corrupt_ledger_means_no_get(self, tmp_path, raw):
        (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(raw)
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.attempted, r.exit_code, t.gets) == (producer.STATUS_LEDGER_UNREADABLE, False, 2, 0)
        assert (tmp_path / LEDGER_FILENAME_FMTQIK).read_bytes() == raw          # 不覆寫壞檔
        assert not (tmp_path / CACHE_FILENAME_FMTQIK).exists()

    def test_unreadable_ledger_path_means_no_get(self, tmp_path):
        (tmp_path / LEDGER_FILENAME_FMTQIK).mkdir()
        t = FakeTransport()
        assert _run(tmp_path, t).status == producer.STATUS_LEDGER_UNREADABLE and t.gets == 0

    def test_a_missing_ledger_is_the_normal_first_run(self, tmp_path):
        t = FakeTransport()
        assert _run(tmp_path, t).status == producer.STATUS_UPDATED and t.gets == 1

    def test_ledger_write_failure_before_the_get_means_no_get(self, tmp_path, monkeypatch):
        def boom(*a, **k):
            raise OSError("disk full (fake)")
        monkeypatch.setattr(producer, "append_ledger", boom)
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.attempted, r.exit_code, t.gets) == (producer.STATUS_LEDGER_WRITE_FAILED, False, 2, 0)
        assert _files(tmp_path) == []

    def test_a_ledger_day_later_than_now_is_a_regressed_clock_and_no_get(self, tmp_path):
        append_ledger(LedgerEntry("2030-03-06", "t", "ok"), cache_dir=tmp_path)
        t = FakeTransport()
        r = _run(tmp_path, t)
        assert (r.status, r.exit_code, t.gets) == (producer.STATUS_CLOCK_REGRESSED, 2, 0)

    def test_entries_of_earlier_days_do_not_block(self, tmp_path):
        append_ledger(LedgerEntry("2030-03-04", "t", "rejected"), cache_dir=tmp_path)
        t = FakeTransport()
        assert _run(tmp_path, t).status == producer.STATUS_UPDATED and t.gets == 1

    def test_ledger_is_capped_at_thirty_entries_across_many_days(self, tmp_path):
        t = FakeTransport()
        day = datetime(2030, 3, 5, 10, 0, tzinfo=timezone.utc)
        n_days = 0
        from datetime import timedelta
        while n_days < 20:
            if day.astimezone(timezone(timedelta(hours=8))).weekday() < 5:
                _run(tmp_path, t, now=day)
                n_days += 1
            day += timedelta(days=1)
        assert t.gets == 20 and len(_ledger(tmp_path).entries) == 30                 # 20 天 × 2 筆＝40 → 只留最新 30


# ═════════════════════ 失敗的處理（記帳、當日停止、不覆寫舊快取）═════════════════════
class TestFailures:
    @pytest.mark.parametrize("status", [403, 429])
    def test_rejected_stops_the_whole_day_and_is_recorded(self, tmp_path, status):
        t = FakeTransport(status=status)
        r = _run(tmp_path, t)
        assert (r.status, r.outcome, r.attempted, r.wrote_cache, r.ledger_recorded, r.exit_code) == (
            producer.STATUS_REJECTED, "rejected", True, False, True, 1)
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, "rejected"]
        again = _run(tmp_path, FakeTransport(), now=datetime(2030, 3, 5, 14, 0, tzinfo=timezone.utc))
        assert again.status == producer.STATUS_ALREADY_ATTEMPTED and again.prior_outcome == "rejected"
        assert t.gets == 1 and not (tmp_path / CACHE_FILENAME_FMTQIK).exists()

    @pytest.mark.parametrize("transport,expected", [(FakeTransport(status=500), "transient"), (FakeTransport(status=503), "transient"),
                                                    (RaisingTransport(), "transient"), (FakeTransport(content_type="text/html"), "rejected")])
    def test_other_fetch_failures_are_recorded_and_retry_only_next_day(self, tmp_path, transport, expected):
        r = _run(tmp_path, transport)
        assert r.status in (producer.STATUS_FETCH_FAILED, producer.STATUS_REJECTED) and r.outcome == expected
        assert (r.attempted, r.wrote_cache, r.ledger_recorded, r.exit_code) == (True, False, True, 1)
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, expected]
        same_day = _run(tmp_path, FakeTransport(), now=datetime(2030, 3, 5, 12, 0, tzinfo=timezone.utc))
        assert same_day.status == producer.STATUS_ALREADY_ATTEMPTED
        good = FakeTransport()
        assert _run(tmp_path, good, now=NOW_NEXT_DAY_UTC).status == producer.STATUS_UPDATED and good.gets == 1

    def test_empty_array_is_no_data_recorded_no_cache_next_day_retry(self, tmp_path):
        t = FakeTransport(body=b"[]")
        r = _run(tmp_path, t)
        assert (r.status, r.outcome, r.wrote_cache, r.exit_code) == (producer.STATUS_NO_DATA, "no_data", False, 1)
        assert not (tmp_path / CACHE_FILENAME_FMTQIK).exists()
        assert _run(tmp_path, t).status == producer.STATUS_ALREADY_ATTEMPTED and t.gets == 1
        assert _run(tmp_path, FakeTransport(), now=NOW_NEXT_DAY_UTC).status == producer.STATUS_UPDATED

    @pytest.mark.parametrize("body", [
        b"not json", b'{"a": 1}', b"[1]", b"\xff\xfe\x00",
        body_of([row("1190305", vol="0")]),                              # 成交量 0＝疑義
        body_of([row("1190305", taiex="")]),                             # 缺值（絕不補 0）
        body_of([row("1190305", taiex="--")]),
        body_of([row("1190305", taiex="-5")]),
        body_of([row("1190305"), row("1190304")]),                       # 非嚴格遞增
        body_of([row("1190305"), row("1190305")]),                       # 重複日期
        body_of([row("1190306")]),                                       # 晚於台北今日
        body_of([row("1190302")]),                                       # 週六
        body_of([{**row("1190305"), "Extra": "1"}]),                     # 未知欄
        b'[{"Date":"1190305","TradeVolume":"1000"}]',                    # 缺欄
    ])
    def test_invalid_data_is_recorded_and_never_cached_and_never_zero_filled(self, tmp_path, body):
        r = _run(tmp_path, FakeTransport(body=body))
        assert (r.status, r.outcome, r.wrote_cache, r.attempted, r.exit_code) == (producer.STATUS_INVALID_DATA, "invalid_data", False, True, 1)
        assert not (tmp_path / CACHE_FILENAME_FMTQIK).exists()
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, "invalid_data"]

    @pytest.mark.parametrize("bad_transport", [FakeTransport(status=403), FakeTransport(status=500), FakeTransport(body=b"[]"),
                                               FakeTransport(body=b"junk"), RaisingTransport()])
    def test_a_failed_next_day_run_never_overwrites_the_previous_good_cache(self, tmp_path, bad_transport):
        _run(tmp_path, FakeTransport(body=VERBATIM_BODY))
        before = _pair(tmp_path)
        r = _run(tmp_path, bad_transport, now=NOW_NEXT_DAY_UTC)
        assert r.status != producer.STATUS_UPDATED and r.wrote_cache is False
        assert _pair(tmp_path) == before                                         # 中繼檔與原文檔都原封不動
        assert before[1] == VERBATIM_BODY

    def test_meta_write_failure_is_recorded_and_leaves_neither_file_when_there_was_no_cache(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "write_cache_atomic", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        r = _run(tmp_path, FakeTransport())
        assert (r.status, r.outcome, r.wrote_cache, r.ledger_recorded, r.exit_code) == (
            producer.STATUS_CACHE_WRITE_FAILED, producer.OUTCOME_CACHE_WRITE_FAILED, False, True, 2)
        assert r.reason == producer.REASON_BODY_RESTORED
        assert _pair(tmp_path) == (None, None)                                   # 新原文已被還原（刪除），沒有「只有原文」的殘檔
        assert _fact(tmp_path).state == "missing"
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT, producer.OUTCOME_CACHE_WRITE_FAILED]

    def test_body_write_failure_is_recorded_and_changes_nothing(self, tmp_path, monkeypatch):
        before = self._prior_good_pair(tmp_path)
        monkeypatch.setattr(producer, "write_bytes_atomic", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        r = _run(tmp_path, FakeTransport())
        assert (r.status, r.wrote_cache, r.exit_code, r.reason) == (producer.STATUS_CACHE_WRITE_FAILED, False, 2, None)
        assert _pair(tmp_path) == before                                         # 兩檔都沒動
        assert _fact(tmp_path, today=__import__("datetime").date(2030, 3, 4)).ok     # 舊的一對仍然有效

    def test_meta_write_failure_restores_the_previous_body_so_the_old_pair_stays_valid(self, tmp_path, monkeypatch):
        """原文已換、中繼寫失敗：盡力還原舊原文 → 舊中繼＋舊原文仍一致、讀取層仍回 ok（舊資料）；這一輪不宣稱成功。"""
        before = self._prior_good_pair(tmp_path)
        monkeypatch.setattr(producer, "write_cache_atomic", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        r = _run(tmp_path, FakeTransport())
        assert (r.status, r.wrote_cache, r.exit_code, r.reason) == (producer.STATUS_CACHE_WRITE_FAILED, False, 2, producer.REASON_BODY_RESTORED)
        assert _pair(tmp_path) == before
        f = _fact(tmp_path, today=__import__("datetime").date(2030, 3, 4))
        assert f.ok and f.result.as_of.isoformat() == "2030-03-04"

    def test_meta_write_failure_and_restore_failure_is_reported_and_the_reader_says_invalid_not_ok(self, tmp_path, monkeypatch):
        """最壞情境：新原文＋舊中繼（還原也失敗）。producer 如實回報；讀取層對這組不一致的檔案回 invalid(sha256_mismatch)，**不是 ok**。"""
        before = self._prior_good_pair(tmp_path)
        monkeypatch.setattr(producer, "write_cache_atomic", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        monkeypatch.setattr(producer, "restore_bytes_atomic", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        r = _run(tmp_path, FakeTransport())
        assert (r.status, r.wrote_cache, r.exit_code, r.reason) == (producer.STATUS_CACHE_WRITE_FAILED, False, 2, producer.REASON_BODY_RESTORE_FAILED)
        meta, body = _pair(tmp_path)
        assert meta == before[0] and body != before[1] and body == DEFAULT_BODY      # 舊中繼＋新原文
        f = _fact(tmp_path)
        assert (f.state, f.reason, f.result) == ("invalid", "sha256_mismatch", None)
        assert not f.ok

    def _prior_good_pair(self, tmp_path):
        """前一個台北日（2030-03-04）已成功存檔的一對檔案；回傳其位元組。"""
        assert _run(tmp_path, FakeTransport(body=body_of([row("1190304")])), now=NOW_UTC - timedelta(days=1)).status == producer.STATUS_UPDATED
        pair = _pair(tmp_path)
        assert pair[0] is not None and pair[1] is not None
        return pair

    def test_the_final_ledger_write_failing_is_reported_as_not_success_and_the_day_stays_blocked(self, tmp_path, monkeypatch):
        """快取已寫入、但最終 `ok` 沒進帳本：不得回 updated／exit 0；帳上仍有 in_flight 且 claim 在，同日再嘗試不 GET。"""
        real_append = producer.append_ledger
        n = {"c": 0}

        def flaky(entry, *a, **k):
            n["c"] += 1
            if n["c"] == 2:                                                # 第 2 次＝最終結果那一筆
                raise OSError("disk full (fake)")
            return real_append(entry, *a, **k)
        monkeypatch.setattr(producer, "append_ledger", flaky)
        r = _run(tmp_path, FakeTransport())
        assert r.status == producer.STATUS_LEDGER_RECORD_FAILED and r.status != producer.STATUS_UPDATED
        assert (r.exit_code, r.wrote_cache, r.ledger_recorded, r.attempted, r.outcome) == (2, True, False, True, producer.OUTCOME_OK)
        assert read_cache(cache_dir=tmp_path).data["as_of"] == "2030-03-05"          # 如實：快取確實已寫入
        assert _outcomes(tmp_path) == [producer.OUTCOME_IN_FLIGHT]                   # 帳上只剩 write-ahead 那一筆
        monkeypatch.setattr(producer, "append_ledger", real_append)
        t2 = FakeTransport()
        assert _run(tmp_path, t2).status == producer.STATUS_ALREADY_ATTEMPTED and t2.gets == 0

    def test_the_final_ledger_write_failing_still_blocks_the_day_even_without_the_in_flight_entry(self, tmp_path, monkeypatch):
        """帳本被清空（只剩 claim 檔）時，同日再嘗試也不會 GET：認領擋住（claimed_by_other，非成功）。"""
        real_append = producer.append_ledger
        n = {"c": 0}

        def flaky(entry, *a, **k):
            n["c"] += 1
            if n["c"] == 2:
                raise OSError("disk full (fake)")
            return real_append(entry, *a, **k)
        monkeypatch.setattr(producer, "append_ledger", flaky)
        assert _run(tmp_path, FakeTransport()).status == producer.STATUS_LEDGER_RECORD_FAILED
        (tmp_path / LEDGER_FILENAME_FMTQIK).unlink()
        t2 = FakeTransport()
        r2 = _run(tmp_path, t2)
        assert (r2.status, r2.exit_code, t2.gets) == (producer.STATUS_CLAIMED_BY_OTHER, 2, 0)

    def test_a_failed_final_record_on_a_failure_path_keeps_the_failure_status_but_says_not_recorded(self, tmp_path, monkeypatch):
        real_append = producer.append_ledger
        n = {"c": 0}

        def flaky(entry, *a, **k):
            n["c"] += 1
            if n["c"] == 2:
                raise OSError("disk full (fake)")
            return real_append(entry, *a, **k)
        monkeypatch.setattr(producer, "append_ledger", flaky)
        r = _run(tmp_path, FakeTransport(status=403))
        assert (r.status, r.ledger_recorded, r.exit_code, r.wrote_cache) == (producer.STATUS_REJECTED, False, 1, False)

    def test_a_contract_violating_fetch_result_is_invalid_not_success(self, tmp_path):
        naive = OpenApiFetch.__new__(OpenApiFetch)                      # 繞過 L1 的建構驗證，模擬「契約被破壞」的假回應
        object.__setattr__(naive, "endpoint_id", ENDPOINT_FMTQIK)
        object.__setattr__(naive, "ok", True)
        object.__setattr__(naive, "body", DEFAULT_BODY)
        object.__setattr__(naive, "fetched_at", datetime(2030, 3, 5, 10, 0))      # naive
        object.__setattr__(naive, "error_code", None)
        object.__setattr__(naive, "from_cooldown", False)
        r = run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=lambda e: naive)
        assert (r.status, r.wrote_cache) == (producer.STATUS_INVALID_DATA, False)
        assert not (tmp_path / CACHE_FILENAME_FMTQIK).exists()


# ═════════════════════ dry run ═════════════════════
class TestDryRun:
    def test_dry_run_never_gets_and_never_writes(self, tmp_path):
        t = FakeTransport()
        r = _run(tmp_path, t, dry_run=True)
        assert (r.status, r.attempted, r.wrote_cache, r.exit_code, t.gets) == (producer.STATUS_DRY_RUN, False, False, 0, 0)
        assert _files(tmp_path) == []

    def test_dry_run_reports_an_earlier_attempt_and_a_corrupt_ledger_without_writing(self, tmp_path):
        append_ledger(LedgerEntry("2030-03-05", "t", "rejected"), cache_dir=tmp_path)
        before = (tmp_path / LEDGER_FILENAME_FMTQIK).read_bytes()
        t = FakeTransport()
        r = _run(tmp_path, t, dry_run=True)
        assert r.status == producer.STATUS_ALREADY_ATTEMPTED and r.prior_outcome == "rejected"
        (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(b"junk")
        assert _run(tmp_path, t, dry_run=True).status == producer.STATUS_LEDGER_UNREADABLE
        assert t.gets == 0
        (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(before)

    def test_dry_run_before_1700_is_not_yet_published(self, tmp_path):
        assert _run(tmp_path, FakeTransport(), now=NOW_BEFORE_1700_UTC, dry_run=True).status == producer.STATUS_NOT_YET_PUBLISHED


# ═════════════════════ 退出碼對映 ═════════════════════
class TestExitCodes:
    def test_every_status_constant_has_an_exit_code(self):
        statuses = {v for k, v in vars(producer).items() if k.startswith("STATUS_")}
        assert statuses == set(producer.EXIT_CODE_BY_STATUS)

    def test_exit_code_groups(self):
        ok = {producer.STATUS_UPDATED, producer.STATUS_NOT_YET_PUBLISHED, producer.STATUS_ALREADY_ATTEMPTED, producer.STATUS_DRY_RUN}
        failed = {producer.STATUS_FETCH_FAILED, producer.STATUS_REJECTED, producer.STATUS_NO_DATA, producer.STATUS_INVALID_DATA}
        closed = {producer.STATUS_LEDGER_UNREADABLE, producer.STATUS_CLOCK_REGRESSED, producer.STATUS_LEDGER_WRITE_FAILED,
                  producer.STATUS_CACHE_WRITE_FAILED, producer.STATUS_CLAIMED_BY_OTHER, producer.STATUS_CLAIM_FAILED,
                  producer.STATUS_LEDGER_RECORD_FAILED, producer.STATUS_LEDGER_CHANGED_AFTER_CLAIM}
        assert {s: producer.EXIT_CODE_BY_STATUS[s] for s in ok} == {s: 0 for s in ok}
        assert {s: producer.EXIT_CODE_BY_STATUS[s] for s in failed} == {s: 1 for s in failed}
        assert {s: producer.EXIT_CODE_BY_STATUS[s] for s in closed} == {s: 2 for s in closed}

    def test_unknown_status_is_fail_closed(self):
        assert producer.ProducerResult(status="something_new").exit_code == 2


# ═════════════════════ CLI 腳本 ═════════════════════
def _load_script():
    spec = importlib.util.spec_from_file_location("update_official_twse_cache_script", ROOT / "scripts" / "update_official_twse_cache.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestScript:
    def test_main_passes_dry_run_and_returns_the_exit_code(self, capsys):
        script = _load_script()
        seen = []

        def runner(*, dry_run):
            seen.append(dry_run)
            return producer.ProducerResult(status=producer.STATUS_REJECTED, taipei_day="2030-03-05", attempted=True, outcome="rejected")
        assert script.main(["--dry-run"], runner=runner) == 1
        assert script.main([], runner=runner) == 1
        assert seen == [True, False]
        out = capsys.readouterr().out
        assert out.count("official_twse_cache status=rejected") == 2
        assert "http" not in out and "openapi" not in out.lower()                    # 不印任何遠端文字／網址

    @pytest.mark.parametrize("status,code", [(producer.STATUS_UPDATED, 0), (producer.STATUS_ALREADY_ATTEMPTED, 0),
                                             (producer.STATUS_LEDGER_UNREADABLE, 2), (producer.STATUS_CLAIMED_BY_OTHER, 2),
                                             (producer.STATUS_CLAIM_FAILED, 2), (producer.STATUS_LEDGER_RECORD_FAILED, 2)])
    def test_exit_codes_pass_through(self, status, code):
        script = _load_script()
        assert script.main([], runner=lambda *, dry_run: producer.ProducerResult(status=status)) == code

    def test_end_to_end_through_the_script_with_fake_transport_makes_one_get(self, tmp_path, capsys):
        script = _load_script()
        t = FakeTransport()

        def runner(*, dry_run):
            return run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t), dry_run=dry_run)
        assert script.main(["--dry-run"], runner=runner) == 0 and t.gets == 0 and _files(tmp_path) == []
        assert script.main([], runner=runner) == 0 and t.gets == 1
        assert script.main([], runner=runner) == 0 and t.gets == 1                   # 同台北日第二次：不再打
        lines = capsys.readouterr().out.strip().splitlines()
        assert [l.split()[1] for l in lines] == ["status=dry_run_would_fetch", "status=updated", "status=already_attempted_today"]

    def test_unknown_flag_is_rejected(self):
        script = _load_script()
        with pytest.raises(SystemExit):
            script.main(["--no-such-flag"], runner=lambda *, dry_run: None)


# ═════════════════════ 範圍守衛 ═════════════════════
def _imports(rel: str) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(ast.parse((ROOT / rel).read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
    return out


#: G7：唯一允許「有 schedule 且跑這支 CLI」的 workflow 檔名（精確；與 `tests/test_cron_workflows_no_direct_push.py::SCHEDULED_DAILY` 互相釘住）。
SCHEDULED_DAILY_WORKFLOW = "publish_official_twse_daily.yml"
_SCRIPT_TOKEN = "update_official_twse_cache"


def _code_only(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))


def schedule_violations(workflows: dict[str, str]) -> list[str]:
    """純函式（`{檔名: 內文}` → 違規清單）。含 `schedule:` 且（含註解的全文）提到這支 CLI 的 workflow，只准是精確的新檔名，
    且該檔須在 `SCHEDULED_DAILY` 並通過每日 workflow 的全部檢查；其餘一律違規。"""
    from tests.test_cron_workflows_no_direct_push import SCHEDULED_DAILY, daily_all_violations
    out: list[str] = []
    for name, text in sorted(workflows.items()):
        if _SCRIPT_TOKEN not in text or "schedule:" not in _code_only(text):
            continue
        if name != SCHEDULED_DAILY_WORKFLOW:
            out.append(f"{name}: 只有 {SCHEDULED_DAILY_WORKFLOW} 可以有 schedule 並跑這支 CLI")
        elif name not in SCHEDULED_DAILY:
            out.append(f"{name}: 不在 SCHEDULED_DAILY")
        else:
            out += [f"{name}: {v}" for v in daily_all_violations(name, text)]
    return out


class TestScheduleExceptionIsASingleExactFile:
    """G7 的負控：其他檔名加 schedule 紅；舊 workflow 加 schedule 紅；新檔未過 G5 紅；新檔不在 SCHEDULED_DAILY 紅。"""

    @staticmethod
    def _real() -> dict[str, str]:
        return {wf.name: wf.read_text(encoding="utf-8") for wf in (ROOT / ".github" / "workflows").glob("*.yml")}

    def test_real_repo_is_clean(self):
        assert schedule_violations(self._real()) == []

    def test_another_filename_with_a_schedule_that_runs_the_script_turns_red(self):
        wfs = self._real()
        wfs["publish_official_twse_daily2.yml"] = wfs[SCHEDULED_DAILY_WORKFLOW]
        assert schedule_violations(wfs)
        wfs = self._real()
        wfs["some_other.yml"] = "on:\n  schedule:\n    - cron: '5 9 * * 1-5'\njobs: {}\n# python scripts/update_official_twse_cache.py\n"
        assert schedule_violations(wfs)

    def test_a_schedule_added_to_the_old_manual_workflow_turns_red(self):
        wfs = self._real()
        old = "on:\n  workflow_dispatch:"
        assert old in wfs["update_official_twse_cache.yml"]
        wfs["update_official_twse_cache.yml"] = wfs["update_official_twse_cache.yml"].replace(old, "on:\n  schedule:\n    - cron: '23 9 * * 1-5'\n  workflow_dispatch:", 1)
        assert schedule_violations(wfs)

    @pytest.mark.parametrize("old,new", [
        ("    - cron: '23 9 * * 1-5'\n", "    - cron: '23 9 * * 1-5'\n    - cron: '41 10 * * 1-5'\n"),
        ("'23 9 * * 1-5'", "'0 9 * * 1-5'"),
        ("default: 'true'", "default: 'false'"),
        ("on:\n  schedule:", "on:\n  push:\n  schedule:"),
    ])
    def test_the_new_file_failing_the_daily_checks_turns_red(self, old, new):
        wfs = self._real()
        assert old in wfs[SCHEDULED_DAILY_WORKFLOW]
        wfs[SCHEDULED_DAILY_WORKFLOW] = wfs[SCHEDULED_DAILY_WORKFLOW].replace(old, new, 1)
        assert schedule_violations(wfs)

    def test_the_new_file_missing_from_scheduled_daily_turns_red(self, monkeypatch):
        import tests.test_cron_workflows_no_direct_push as cron
        monkeypatch.setattr(cron, "SCHEDULED_DAILY", frozenset())
        assert schedule_violations(self._real())

    def test_the_two_constants_are_pinned_to_each_other(self):
        from tests.test_cron_workflows_no_direct_push import SCHEDULED_DAILY
        assert SCHEDULED_DAILY == frozenset({SCHEDULED_DAILY_WORKFLOW})


class TestScope:
    @pytest.mark.parametrize("rel", [PRODUCER_REL, "src/data/stock/official_cache_store.py", "scripts/update_official_twse_cache.py"])
    def test_production_files_never_import_tests_or_fixtures(self, rel):
        assert not [m for m in _imports(rel) if m.split(".")[0] in ("tests", "fixtures", "pytest", "conftest")]
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "_official_twse_testkit" not in text and "tests/fixtures" not in text

    def test_the_producer_has_no_date_or_value_literals(self):
        import re
        text = (ROOT / PRODUCER_REL).read_text(encoding="utf-8")
        assert re.search(r"\b20[0-9]{2}-[01][0-9]-[0-3][0-9]\b", text) is None
        assert re.search(r"\b1[0-9]{2}[01][0-9][0-3][0-9]\b", text) is None

    def test_no_ui_streamlit_pandas_or_network_imports(self):
        assert not {m.split(".")[0] for m in _imports(PRODUCER_REL)} & {"streamlit", "pandas", "numpy", "requests", "socket", "urllib"}

    def test_not_exported_through_any_barrel(self):
        assert "official_twse_cache_producer" not in (ROOT / "src/services/__init__.py").read_text(encoding="utf-8")

    def test_no_workflow_has_a_schedule_that_runs_the_script(self):
        """G7（放寬三處之一，收斂為單一精確檔名）：只有 `publish_official_twse_daily.yml` 可以同時「有 schedule」且「跑這支 CLI」，
        且它必須在 `SCHEDULED_DAILY` 並通過每日 workflow 的全部檢查（G5／G8）；舊的手動 workflow 與任何其他檔一律不得有 schedule。"""
        wfs = {wf.name: wf.read_text(encoding="utf-8") for wf in (ROOT / ".github" / "workflows").glob("*.yml")}
        assert schedule_violations(wfs) == []
        # 空轉防線：新每日 workflow 真的存在、真的有 schedule、真的跑這支 CLI
        assert SCHEDULED_DAILY_WORKFLOW in wfs and "update_official_twse_cache" in wfs[SCHEDULED_DAILY_WORKFLOW]
        assert "schedule:" in _code_only(wfs[SCHEDULED_DAILY_WORKFLOW])
        assert "schedule:" not in _code_only(wfs["update_official_twse_cache.yml"])


# ═════════════════════ 突變：拿掉防線，場景必須轉紅 ═════════════════════
@contextmanager
def _claim_always_wins(mod):
    """暫時讓 `mod` 的認領永遠成功：隔離出「帳本」這一道防線（否則認領會先擋下第二次，讓拿掉帳本檢查的突變看不出差別）。"""
    real = mod.claim_taipei_day
    mod.claim_taipei_day = lambda *a, **k: True
    try:
        yield
    finally:
        mod.claim_taipei_day = real


def _gets_after_two_runs(mod, tmp_path) -> bool:
    t = FakeTransport()
    with _claim_always_wins(mod):
        for _ in range(2):
            mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 1


def _claim_blocks_overlapping_callers(mod, tmp_path) -> bool:
    results, gets = _race_two_threads(mod, tmp_path)
    return gets == 1 and sorted(r.status for r in results) == ["claimed_by_other", "updated"] and all(
        r.exit_code != 0 for r in results if r.status == "claimed_by_other")


def _claim_without_ledger_blocks(mod, tmp_path) -> bool:
    store.claim_taipei_day("2030-03-05", cache_dir=tmp_path)
    t = FakeTransport()
    r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0 and r.status == "claimed_by_other" and r.exit_code != 0


def _fetched_at_is_the_clients(mod, tmp_path) -> bool:
    client_clock = NOW_UTC + timedelta(seconds=7, microseconds=250000)
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=CountingFetch(now=client_clock))
    return read_cache(cache_dir=tmp_path).data["fetched_at"] == client_clock.isoformat()


def _reread_after_claim(mod, tmp_path) -> bool:
    inject = lambda: append_ledger(LedgerEntry("2030-03-05", "t-other", "ok"), cache_dir=tmp_path)
    t = FakeTransport()
    with _after_claim(mod, inject):
        r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0 and r.status == "ledger_changed_after_claim" and r.exit_code != 0


def _reread_corrupt_after_claim(mod, tmp_path) -> bool:
    t = FakeTransport()
    with _after_claim(mod, lambda: (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(b"{garbage")):
        r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0 and r.status == "ledger_unreadable"


def _final_record_failure_is_not_success(mod, tmp_path) -> bool:
    real_append = mod.append_ledger
    n = {"c": 0}

    def flaky(entry, *a, **k):
        n["c"] += 1
        if n["c"] == 2:
            raise OSError("disk full (fake)")
        return real_append(entry, *a, **k)
    mod.append_ledger = flaky
    try:
        r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport()))
    finally:
        mod.append_ledger = real_append
    return r.status != "updated" and r.exit_code != 0 and r.ledger_recorded is False


def _hour_gate(mod, tmp_path) -> bool:
    t = FakeTransport()
    mod.run_fmtqik_cache_update(now=NOW_BEFORE_1700_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0 and _files(tmp_path) == []


def _weekend_gate(mod, tmp_path) -> bool:
    t = FakeTransport()
    mod.run_fmtqik_cache_update(now=NOW_SATURDAY_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0 and _files(tmp_path) == []


def _corrupt_ledger_fail_closed(mod, tmp_path) -> bool:
    (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(b"{garbage")
    t = FakeTransport()
    r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0 and r.status == "ledger_unreadable"


def _crash_blocks_the_day(mod, tmp_path) -> bool:
    def boom(endpoint_id):
        raise RuntimeError("crash")
    with _claim_always_wins(mod):                              # 只驗 write-ahead（帳本）這一道；認領另有自己的場景
        try:
            mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=boom)
        except RuntimeError:
            pass
        t = FakeTransport()
        mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0


def _final_outcome_recorded(mod, tmp_path) -> bool:
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(status=403)))
    return [e.outcome for e in read_ledger(cache_dir=tmp_path).entries] == ["in_flight", "rejected"]


def _clock_regression_blocks(mod, tmp_path) -> bool:
    append_ledger(LedgerEntry("2030-03-06", "t", "ok"), cache_dir=tmp_path)
    t = FakeTransport()
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t))
    return t.gets == 0


def _dry_run_is_inert(mod, tmp_path) -> bool:
    t = FakeTransport()
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(t), dry_run=True)
    return t.gets == 0 and _files(tmp_path) == []


def _verbatim_body_text(mod, tmp_path) -> bool:
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=VERBATIM_BODY)))
    d = read_cache(cache_dir=tmp_path).data
    raw = (tmp_path / BODY_FILENAME_FMTQIK).read_bytes() if (tmp_path / BODY_FILENAME_FMTQIK).is_file() else None
    return (d is not None and raw == VERBATIM_BODY and d["body_sha256"] == hashlib.sha256(VERBATIM_BODY).hexdigest()
            and d["body_bytes"] == len(VERBATIM_BODY))


def _failure_keeps_old_cache(mod, tmp_path) -> bool:
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport()))
    before = _pair(tmp_path)
    mod.run_fmtqik_cache_update(now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=b"junk"), now_utc=NOW_NEXT_DAY_UTC))
    return _pair(tmp_path) == before and before[1] is not None


def _meta_failure_keeps_the_old_pair(mod, tmp_path) -> bool:
    mod.run_fmtqik_cache_update(now=NOW_UTC - timedelta(days=1), cache_dir=tmp_path,
                                fetch=client_fetch(FakeTransport(body=body_of([row("1190304")])), now_utc=NOW_UTC - timedelta(days=1)))
    before = _pair(tmp_path)
    real = mod.write_cache_atomic
    mod.write_cache_atomic = lambda *a, **k: (_ for _ in ()).throw(OSError("fake"))
    try:
        r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport()))
    finally:
        mod.write_cache_atomic = real
    return before[1] is not None and _pair(tmp_path) == before and r.status != "updated" and r.wrote_cache is False and r.exit_code != 0


def _single_get_on_failure(mod, tmp_path) -> bool:
    f = CountingFetch(ok=False, error_code="transient")
    mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=f)
    return len(f.calls) == 1


def _failure_not_recorded_as_success(mod, tmp_path) -> bool:
    r = mod.run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=body_of([row("1190305", taiex="")]))))
    return r.status != "updated" and not (tmp_path / CACHE_FILENAME_FMTQIK).exists()


_SCENARIOS = {
    "same_day_once": _gets_after_two_runs, "hour_gate": _hour_gate, "weekend_gate": _weekend_gate,
    "corrupt_ledger": _corrupt_ledger_fail_closed, "crash_blocks_day": _crash_blocks_the_day, "final_outcome": _final_outcome_recorded,
    "clock_regression": _clock_regression_blocks, "dry_run_inert": _dry_run_is_inert, "verbatim": _verbatim_body_text,
    "failure_keeps_cache": _failure_keeps_old_cache, "single_get_on_failure": _single_get_on_failure,
    "no_cache_on_invalid": _failure_not_recorded_as_success, "claim_overlap": _claim_blocks_overlapping_callers,
    "claim_without_ledger": _claim_without_ledger_blocks, "fetched_at_client": _fetched_at_is_the_clients,
    "final_record_failure": _final_record_failure_is_not_success, "reread_after_claim": _reread_after_claim,
    "reread_corrupt_after_claim": _reread_corrupt_after_claim, "meta_failure_keeps_old_pair": _meta_failure_keeps_the_old_pair,
}
_ANCHOR_RECORD = "append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=outcome), cache_dir=cache_dir)"
_ANCHOR_WRITE_AHEAD = "append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=OUTCOME_IN_FLIGHT), cache_dir=cache_dir)"
_ANCHOR_CALL = "    fetched = fetch(ENDPOINT_FMTQIK) if fetch is not None else fetch_endpoint(ENDPOINT_FMTQIK)\n"


class TestProducerMutations:
    @pytest.mark.parametrize("scenario", sorted(_SCENARIOS))
    def test_the_real_producer_passes_every_scenario(self, tmp_path, scenario):
        assert _SCENARIOS[scenario](producer, tmp_path) is True

    @pytest.mark.parametrize("label,scenario,old,new", [
        ("no_reread_after_claim", "reread_after_claim", "    changed = _ledger_gate(cache_dir, day_iso)\n", "    changed = None\n"),
        ("no_reread_after_claim_corrupt", "reread_corrupt_after_claim", "    changed = _ledger_gate(cache_dir, day_iso)\n", "    changed = None\n"),
        ("no_claim_check", "claim_overlap", "    if not claimed:\n", "    if False:\n"),
        ("no_claim_check_sequential", "claim_without_ledger", "    if not claimed:\n", "    if False:\n"),
        ("fetched_at_is_the_producers_now", "fetched_at_client", 'result.fetched_at.isoformat(),', 'moment_utc.isoformat(),'),
        ("final_record_failure_reported_as_updated", "final_record_failure",
         "    status = STATUS_UPDATED if recorded else STATUS_LEDGER_RECORD_FAILED\n", "    status = STATUS_UPDATED\n"),
        ("ignore_the_ledger", "same_day_once", "    same_day = [e for e in ledger.entries if e.taipei_day == day_iso]\n", "    same_day = []\n"),
        ("relax_1700_gate", "hour_gate", "taipei.hour < PUBLISH_AFTER_TAIPEI_HOUR", "False"),
        ("drop_the_weekend_gate", "weekend_gate", "taipei.weekday() >= FIRST_WEEKEND_WEEKDAY or ", "False or "),
        ("corrupt_ledger_not_fail_closed", "corrupt_ledger", "    if ledger.state == READ_CORRUPT:\n", "    if False:\n"),
        ("no_write_ahead", "crash_blocks_day", _ANCHOR_WRITE_AHEAD, "None"),
        ("final_outcome_not_recorded", "final_outcome", _ANCHOR_RECORD, "None"),
        ("no_clock_regression_check", "clock_regression", "    if any(e.taipei_day > day_iso for e in ledger.entries):\n", "    if False:\n"),
        ("dry_run_ignored", "dry_run_inert", "    if dry_run:\n", "    if False:\n"),
        ("body_text_stripped", "verbatim", "        write_bytes_atomic(body, BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n",
         "        write_bytes_atomic(body.strip(), BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n"),
        ("sha_of_something_else", "verbatim", "hashlib.sha256(body).hexdigest()", "hashlib.sha256(body.strip()).hexdigest()"),
        ("body_text_reserialised", "verbatim", "        write_bytes_atomic(body, BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n",
         '        write_bytes_atomic(json.dumps(json.loads(body.decode("utf-8"))).encode("utf-8"), BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n'),
        ("body_crlf_normalised", "verbatim", "        write_bytes_atomic(body, BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n",
         '        write_bytes_atomic(body.replace(b"\\r\\n", b"\\n"), BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n'),
        ("meta_failure_does_not_restore_the_body", "meta_failure_keeps_old_pair",
         "            restore_bytes_atomic(previous_bytes, BODY_FILENAME_FMTQIK, cache_dir=cache_dir)\n", "            pass\n"),
        ("meta_failure_reported_as_success", "meta_failure_keeps_old_pair", "    if write_failed is not None:\n", "    if False:\n"),
        ("cache_written_even_when_parse_fails", "failure_keeps_cache", "    if result.error_code is not None:", "    if False:"),
        ("cache_written_even_when_parse_fails_2", "no_cache_on_invalid", "    if result.error_code is not None:", "    if False:"),
        ("retry_loop_on_failure", "single_get_on_failure", _ANCHOR_CALL,
         "    for _i in range(3):\n        fetched = fetch(ENDPOINT_FMTQIK) if fetch is not None else fetch_endpoint(ENDPOINT_FMTQIK)\n"
         "        if fetched.ok is True:\n            break\n"),
        ("fetch_failure_treated_as_ok", "final_outcome", "    if fetched.ok is not True:\n", "    if False:\n"),
    ])
    def test_removing_a_defence_turns_the_scenario_red(self, tmp_path, label, scenario, old, new):
        name = f"producer_mutant_{label}"
        mod = load_mutant(PRODUCER_REL, old, new, name=name)
        if label == "body_text_reserialised":
            mod.json = json                                    # 突變版本需要 json；注入以免 NameError 掩蓋「結果不同」的真正訊號
        try:
            try:
                ok = _SCENARIOS[scenario](mod, tmp_path)
            except Exception:                                  # 防線被拿掉後連場景本身都炸＝同樣是「紅」
                ok = False
            assert ok is False, label
        finally:
            drop_mutant(name)

"""tests/test_official_pmi_cache.py — 6100 PMI 的 store（L1）／producer（L3 `ingest`）／reader（L3 fact）的行為、防重、失敗處理與突變測試。

⚠️ **零真實網路**：全部走假 bytes／假 transport；socket 層全攔（autouse）。**本批沒有任何 HTTP 取得**；`transport` 只是注入點。
⚠️ 測試資料全為假造（遠期合成月份／合成數值）；不含任何真實官方回應。
重點：**同台北日 transport 只被呼叫 1 次**（`TestTransportDailyLimit`）、**兩檔不一致 reader 不回 ok**（`TestTwoFileInconsistency`）、
**失敗不覆寫舊快取**（`TestFailureKeepsOldCache`）、突變（`TestMutation`）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.data.macro.official_pmi_store as store
import src.services.official_pmi_cache_fact_service as reader
import src.services.official_pmi_cache_producer as producer
from src.data.macro.official_pmi_csv import parse_pmi_csv
from src.data.stock import official_cache_store as twse_store
from src.data.stock.official_cache_store import LedgerEntry
from src.services.official_pmi_cache_fact_service import get_official_pmi_fact
from src.services.official_pmi_cache_producer import ingest
from tests._official_pmi_testkit import (  # noqa: F401  (autouse fixtures: block_network, isolate_default_dirs)
    DEFAULT_BODY, NEWER_BODY, NOW_NEXT_DAY_UTC, NOW_UTC, OLDER_BODY, TODAY, TODAY_NEXT, CountingTransport, RaisingTransport, block_network,
    csv_body, drop_mutant, isolate_default_dirs, load_mutant,
)

ROOT = Path(__file__).resolve().parent.parent
PRODUCER_REL = "src/services/official_pmi_cache_producer.py"
READER_REL = "src/services/official_pmi_cache_fact_service.py"
STORE_REL = "src/data/macro/official_pmi_store.py"
NEW_FILES = ("src/data/macro/official_pmi_csv.py", STORE_REL, PRODUCER_REL, READER_REL)
SRC = "manual-download"


def _manual(tmp_path, body=DEFAULT_BODY, *, now=NOW_UTC, source=SRC, mod=producer):
    return mod.ingest(body, source, now=now, cache_dir=tmp_path)


def _transport(tmp_path, transport, *, now=NOW_UTC, mod=producer):
    return mod.ingest(transport=transport, now=now, cache_dir=tmp_path)


def _pair(tmp_path) -> tuple[bytes | None, bytes | None]:
    """(中繼檔位元組, 原文檔位元組)；不存在＝None。"""
    out = []
    for name in (store.CACHE_FILENAME, store.BODY_FILENAME):
        p = tmp_path / name
        out.append(p.read_bytes() if p.is_file() else None)
    return out[0], out[1]


def _outcomes(tmp_path) -> list[str]:
    return [e.outcome for e in store.read_attempts(cache_dir=tmp_path).entries]


def _fact(tmp_path, today=TODAY):
    return get_official_pmi_fact(cache_dir=tmp_path, today=today)


def _meta(tmp_path) -> dict:
    return json.loads((tmp_path / store.CACHE_FILENAME).read_text(encoding="utf-8"))


def _write_meta(tmp_path, meta: dict) -> None:
    (tmp_path / store.CACHE_FILENAME).write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def _good_meta(body: bytes = DEFAULT_BODY, **over) -> dict:
    r = parse_pmi_csv(body)
    as_of = r.as_of.isoformat() if r.as_of is not None else "2030-01-01"
    meta = {
        "schema": store.SCHEMA_PMI_CACHE, "dataset": store.DATASET_PMI_6100, "source": SRC, "fetched_at": NOW_UTC.isoformat(),
        "as_of": as_of, "n_rows": r.n_rows, "body_sha256": hashlib.sha256(body).hexdigest(), "body_bytes": len(body),
        "body_file": store.BODY_FILENAME,
    }
    meta.update(over)
    return meta


# ═════════════════════════════════════════════════════════════════════
class TestSourceDescription:
    @pytest.mark.parametrize("ok", ["manual-download", "http:registered-6100", "https://example.invalid/registered/6100", "a", "x" * store.SOURCE_MAX_LEN])
    def test_accepted(self, ok):
        assert store.validate_source_description(ok) == ok

    @pytest.mark.parametrize("bad", ["", " ", "x" * (store.SOURCE_MAX_LEN + 1), "has space", "tab\there", "new\nline", "nul\x00", "中文",
                                     "https://user:pw@example.invalid/x", "user@host", "https://example.invalid/x?u=abc", "a=b", "a&b", "a#b",
                                     "-leading-dash", ".dot", None, 5, b"bytes"])
    def test_rejected(self, bad):
        with pytest.raises(ValueError):
            store.validate_source_description(bad)

    def test_manual_ingest_with_bad_source_is_invalid_source_and_writes_nothing(self, tmp_path):
        r = _manual(tmp_path, source="https://user:pw@example.invalid/x")
        assert (r.status, r.wrote_cache, r.exit_code) == (producer.STATUS_INVALID_SOURCE, False, 1)
        assert _pair(tmp_path) == (None, None)
        assert _outcomes(tmp_path) == ["manual_invalid_source"]
        assert "pw" not in repr(r)

    def test_transport_returning_bad_source_is_invalid_source(self, tmp_path):
        t = CountingTransport(source="bad source")
        r = _transport(tmp_path, t)
        assert (r.status, t.calls, r.attempted) == (producer.STATUS_INVALID_SOURCE, 1, True)
        assert _pair(tmp_path) == (None, None)


# ═════════════════════════════════════════════════════════════════════
class TestStoreFiles:
    def test_default_dir_is_the_sibling_directory(self):
        assert store.DEFAULT_CACHE_DIR is not None
        assert (store.CACHE_FILENAME, store.BODY_FILENAME, store.LEDGER_FILENAME) == ("tw_pmi_6100.json", "tw_pmi_6100.body.txt",
                                                                                     "tw_pmi_6100.attempts.json")
        assert store.DATASET_PMI_6100 == "data.gov.tw:dataset:6100"

    def test_real_default_dir_constant_is_data_cache_official_pmi(self):
        import importlib
        fresh = importlib.import_module("src.data.macro.official_pmi_store")
        src = Path(fresh.__file__).read_text(encoding="utf-8")
        assert '"data_cache" / "official_pmi"' in src and "official_cache_store" in src

    @pytest.mark.parametrize("data", [b"Date,PMI,NMI\r\n203001,51.0,-\r\n", b"\xef\xbb\xbfabc", b"\x00\x01\xff", b"", b"no newline"])
    def test_body_is_written_byte_for_byte(self, tmp_path, data):
        store.write_body_atomic(data, cache_dir=tmp_path)
        assert (tmp_path / store.BODY_FILENAME).read_bytes() == data
        assert store.read_body(cache_dir=tmp_path).data == data

    def test_atomic_write_leaves_no_tmp_and_keeps_old_on_failure(self, tmp_path, monkeypatch):
        store.write_body_atomic(b"old", cache_dir=tmp_path)

        def boom(*a, **k):
            raise OSError("replace failed")
        monkeypatch.setattr(store.os, "replace", boom)
        with pytest.raises(OSError):
            store.write_body_atomic(b"new", cache_dir=tmp_path)
        monkeypatch.undo()
        assert (tmp_path / store.BODY_FILENAME).read_bytes() == b"old"
        assert [p.name for p in tmp_path.iterdir()] == [store.BODY_FILENAME]

    def test_non_bytes_is_refused(self, tmp_path):
        with pytest.raises(ValueError):
            store.write_body_atomic("text", cache_dir=tmp_path)  # type: ignore[arg-type]

    def test_restore_body(self, tmp_path):
        store.write_body_atomic(b"v1", cache_dir=tmp_path)
        store.write_body_atomic(b"v2", cache_dir=tmp_path)
        store.restore_body(b"v1", cache_dir=tmp_path)
        assert store.read_body(cache_dir=tmp_path).data == b"v1"
        store.restore_body(None, cache_dir=tmp_path)
        assert store.read_body(cache_dir=tmp_path).state == "missing"
        store.restore_body(None, cache_dir=tmp_path)                 # 已不存在也不 raise

    def test_read_body_states(self, tmp_path):
        assert store.read_body(cache_dir=tmp_path).state == "missing"
        (tmp_path / store.BODY_FILENAME).mkdir()                       # 是目錄＝讀不到
        assert store.read_body(cache_dir=tmp_path).state == "corrupt"

    @staticmethod
    def _gitignored(rel: str) -> bool:
        """純 Python 的 `.gitignore` 近似比對（只實作本檔需要的子集：註解／否定行跳過；含 `/` 的樣式比對整個相對路徑、否則比對檔名；`**` 當萬用）。
        不呼叫外部 git（`test_zz_test_portability` 禁止）；僅用來證明「選定的檔名不被忽略、`.csv` 會被忽略」，不是 git 語意的完整複製。"""
        import fnmatch
        ignored = False
        for raw in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            negate = line.startswith("!")
            pattern = line[1:] if negate else line
            pattern = pattern.rstrip("/")
            target = rel if "/" in pattern else rel.rsplit("/", 1)[-1]
            if fnmatch.fnmatchcase(target, pattern.lstrip("/").replace("**", "*")):
                ignored = not negate
        return ignored

    def test_chosen_filenames_are_not_gitignored(self):
        for name in (store.CACHE_FILENAME, store.BODY_FILENAME, store.LEDGER_FILENAME):
            assert not self._gitignored(f"data_cache/official_pmi/{name}"), name

    def test_a_csv_named_body_would_have_been_ignored(self):
        """說明為何原文檔不取 `.csv`：repo `.gitignore` 的 `*.csv` 會忽略它。"""
        assert self._gitignored("data_cache/official_pmi/tw_pmi_6100.body.csv")


class TestDayClaim:
    def test_claim_is_exclusive_and_releasable(self, tmp_path):
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is False
        assert store.claim_day("2030-03-06", cache_dir=tmp_path) is True        # 另一日各自獨立
        store.release_day("2030-03-05", cache_dir=tmp_path)
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True

    def test_claim_does_not_collide_with_the_fmtqik_claim_in_the_same_cache_dir(self, tmp_path):
        """同一 cache_dir、同一台北日、**同一個 claim 目錄**：兩個資料集各能認領一次。"""
        shared_dir = tmp_path / "claims"
        shared_dir.mkdir()
        store.CLAIM_DIR = shared_dir
        twse_store.CLAIM_DIR = shared_dir
        assert twse_store.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True
        assert twse_store.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is False
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is False
        names = sorted(p.name for p in shared_dir.iterdir())
        assert len(names) == 2 and names[0].startswith(".official_pmi6100_claim_") and names[1].startswith(".official_twse_fmtqik_claim_")

    def test_claim_files_live_outside_the_data_directory(self, tmp_path):
        store.claim_day("2030-03-05", cache_dir=tmp_path)
        assert list(tmp_path.iterdir()) == []

    def test_bad_day_is_refused(self, tmp_path):
        with pytest.raises(ValueError):
            store.claim_day("not-a-day", cache_dir=tmp_path)

    def test_unwritable_claim_dir_raises_oserror(self, tmp_path):
        blocker = tmp_path / "file"
        blocker.write_text("x", encoding="utf-8")
        store.CLAIM_DIR = blocker / "sub"                                  # 父層是檔案＝建不起來
        with pytest.raises(OSError):
            store.claim_day("2030-03-05", cache_dir=tmp_path)


# ═════════════════════════════════════════════════════════════════════
class TestManualIngestHappyPath:
    def test_first_ingest_writes_both_files_and_the_reader_says_ok(self, tmp_path):
        r = _manual(tmp_path)
        assert (r.status, r.mode, r.wrote_cache, r.ledger_recorded, r.attempted, r.exit_code) == (producer.STATUS_UPDATED, "manual", True, True, False, 0)
        assert (r.as_of, r.n_rows, r.latest_pmi, r.outcome) == ("2030-02-01", 2, 52.4, "manual_ok")
        meta_bytes, body_bytes = _pair(tmp_path)
        assert body_bytes == DEFAULT_BODY                                   # 原文逐位元保真
        meta = _meta(tmp_path)
        assert meta == _good_meta()
        assert meta["body_sha256"] == hashlib.sha256(DEFAULT_BODY).hexdigest()
        f = _fact(tmp_path)
        assert f.ok and f.result.latest_pmi == 52.4 and f.result.as_of == date(2030, 2, 1)
        assert (f.source, f.dataset, f.fetched_at) == (SRC, store.DATASET_PMI_6100, NOW_UTC.isoformat())

    def test_verbatim_with_bom_and_crlf(self, tmp_path):
        body = csv_body(bom=True, eol="\r\n")
        assert _manual(tmp_path, body).status == producer.STATUS_UPDATED
        assert _pair(tmp_path)[1] == body
        assert _fact(tmp_path).ok

    def test_files_are_only_the_three_expected_ones(self, tmp_path):
        _manual(tmp_path)
        assert sorted(p.name for p in tmp_path.iterdir()) == sorted([store.CACHE_FILENAME, store.BODY_FILENAME, store.LEDGER_FILENAME])

    def test_a_newer_body_replaces_the_old_one(self, tmp_path):
        _manual(tmp_path)
        r = _manual(tmp_path, NEWER_BODY, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.as_of, r.n_rows) == (producer.STATUS_UPDATED, "2030-03-01", 3)
        assert _pair(tmp_path)[1] == NEWER_BODY
        assert _fact(tmp_path, TODAY_NEXT).result.n_rows == 3


class TestIdempotence:
    def test_same_bytes_again_changes_no_file(self, tmp_path):
        _manual(tmp_path)
        before = _pair(tmp_path)
        mtimes = {n: (tmp_path / n).stat().st_mtime_ns for n in (store.CACHE_FILENAME, store.BODY_FILENAME)}
        r = _manual(tmp_path, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.wrote_cache, r.exit_code, r.outcome) == (producer.STATUS_UNCHANGED, False, 0, "manual_unchanged")
        assert _pair(tmp_path) == before
        assert {n: (tmp_path / n).stat().st_mtime_ns for n in mtimes} == mtimes
        assert _outcomes(tmp_path) == ["manual_ok", "manual_unchanged"]      # 每次嘗試仍記帳

    def test_same_bytes_with_another_source_keeps_the_original_meta(self, tmp_path):
        _manual(tmp_path)
        before = _pair(tmp_path)
        assert _manual(tmp_path, source="another-source").status == producer.STATUS_UNCHANGED
        assert _pair(tmp_path) == before and _meta(tmp_path)["source"] == SRC

    def test_an_unreadable_existing_cache_is_repaired_by_the_same_bytes(self, tmp_path):
        _manual(tmp_path)
        (tmp_path / store.CACHE_FILENAME).write_text("not json", encoding="utf-8")
        assert _fact(tmp_path).state == reader.FACT_INVALID
        assert _manual(tmp_path).status == producer.STATUS_UPDATED
        assert _fact(tmp_path).ok

    def test_an_older_body_never_replaces_a_newer_verified_cache(self, tmp_path):
        _manual(tmp_path)
        before = _pair(tmp_path)
        r = _manual(tmp_path, OLDER_BODY)
        assert (r.status, r.wrote_cache, r.exit_code) == (producer.STATUS_AS_OF_REGRESSED, False, 1)
        assert _pair(tmp_path) == before


class TestFailureKeepsOldCache:
    @pytest.mark.parametrize("bad", [b"", b"garbage", b"Date,PMI,NMI\n", csv_body((("203001", "-", "-"),)), csv_body((("203001", "1000", "-"),)),
                                     csv_body((("203013", "51.0", "-"),)), csv_body((("203001", "51.0", "-"), ("203001", "51.0", "-"))),
                                     b"\xff\xfe\x00"])
    def test_invalid_bytes_do_not_touch_the_cache(self, tmp_path, bad):
        _manual(tmp_path)
        before = _pair(tmp_path)
        r = _manual(tmp_path, bad, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.wrote_cache, r.exit_code, r.outcome) == (producer.STATUS_INVALID_DATA, False, 1, "manual_invalid")
        assert r.reason is not None
        assert _pair(tmp_path) == before
        assert _fact(tmp_path, TODAY_NEXT).ok and _fact(tmp_path, TODAY_NEXT).result.n_rows == 2
        assert _outcomes(tmp_path) == ["manual_ok", "manual_invalid"]

    def test_invalid_first_ingest_creates_no_cache_file_only_the_ledger(self, tmp_path):
        r = _manual(tmp_path, b"garbage")
        assert r.status == producer.STATUS_INVALID_DATA
        assert _pair(tmp_path) == (None, None)
        assert _fact(tmp_path).state == reader.FACT_MISSING
        assert sorted(p.name for p in tmp_path.iterdir()) == [store.LEDGER_FILENAME]

    def test_a_data_month_after_the_taipei_day_is_refused(self, tmp_path):
        future = csv_body((("203001", "51.0", "-"), ("203004", "52.0", "-")))
        r = _manual(tmp_path, future)
        assert (r.status, r.reason) == (producer.STATUS_INVALID_DATA, producer.REASON_AS_OF_AFTER_FETCH)
        assert _pair(tmp_path) == (None, None)

    def test_the_first_of_the_current_month_is_accepted(self, tmp_path):
        assert _manual(tmp_path, csv_body((("203001", "51.0", "-"), ("203003", "52.0", "-")))).status == producer.STATUS_UPDATED


class TestDataMonthVersusFetchDayBoundary:
    """資料月月初 vs 抓取日（台北日曆日）的邊界：晚 1 天＝拒絕；同一天＝收；早 1 天＝收。UTC 日與台北日在 16:00 UTC 換日，邊界用它切。"""

    BODY_MARCH = csv_body((("203002", "51.0", "-"), ("203003", "52.0", "-")))          # 最新資料月＝2030-03（月初 2030-03-01）
    #: 台北 2030-02-28 23:59:59（資料月月初比抓取日晚剛好 1 天）／台北 2030-03-01 00:00:00（同一天）／台北 2030-03-02 00:00:00（抓取日晚 1 天）
    NOW_ONE_DAY_BEFORE = datetime(2030, 2, 28, 15, 59, 59, tzinfo=timezone.utc)
    NOW_SAME_DAY = datetime(2030, 2, 28, 16, 0, 0, tzinfo=timezone.utc)
    NOW_ONE_DAY_AFTER = datetime(2030, 3, 1, 16, 0, 0, tzinfo=timezone.utc)

    def test_data_month_start_one_day_after_the_taipei_fetch_day_is_refused(self, tmp_path):
        r = _manual(tmp_path, self.BODY_MARCH, now=self.NOW_ONE_DAY_BEFORE)
        assert r.taipei_day == "2030-02-28"
        assert (r.status, r.reason, r.wrote_cache) == (producer.STATUS_INVALID_DATA, producer.REASON_AS_OF_AFTER_FETCH, False)
        assert _pair(tmp_path) == (None, None)
        assert _outcomes(tmp_path) == ["manual_invalid"]

    def test_data_month_start_equal_to_the_taipei_fetch_day_is_accepted(self, tmp_path):
        r = _manual(tmp_path, self.BODY_MARCH, now=self.NOW_SAME_DAY)
        assert r.taipei_day == "2030-03-01"
        assert (r.status, r.as_of, r.wrote_cache) == (producer.STATUS_UPDATED, "2030-03-01", True)
        assert _fact(tmp_path, date(2030, 3, 1)).ok

    def test_fetch_day_one_day_after_the_data_month_start_is_accepted(self, tmp_path):
        r = _manual(tmp_path, self.BODY_MARCH, now=self.NOW_ONE_DAY_AFTER)
        assert r.taipei_day == "2030-03-02"
        assert (r.status, r.as_of) == (producer.STATUS_UPDATED, "2030-03-01")

    def test_the_utc_day_does_not_decide_it_the_taipei_day_does(self, tmp_path):
        """NOW_SAME_DAY 的 UTC 日是 2030-02-28（資料月月初 03-01 在 UTC 日看起來是未來），但台北日是 03-01 → 必須收。"""
        assert self.NOW_SAME_DAY.date() == date(2030, 2, 28)
        assert _manual(tmp_path, self.BODY_MARCH, now=self.NOW_SAME_DAY).status == producer.STATUS_UPDATED

    @pytest.mark.parametrize("fetched_at,ok", [("2030-02-28T15:59:59+00:00", False), ("2030-02-28T16:00:00+00:00", True),
                                               ("2030-03-01T16:00:00+00:00", True)])
    def test_reader_applies_the_same_boundary_on_the_meta_fetched_at(self, tmp_path, fetched_at, ok):
        (tmp_path / store.BODY_FILENAME).write_bytes(self.BODY_MARCH)
        _write_meta(tmp_path, _good_meta(self.BODY_MARCH, fetched_at=fetched_at))
        f = _fact(tmp_path, date(2030, 3, 10))
        if ok:
            assert f.ok
        else:
            assert (f.state, f.reason) == (reader.FACT_INVALID, reader.REASON_AS_OF_AFTER_FETCH)


class TestSameDataMonthRevision:
    """同一資料月、不同內容（官方修訂值）：as_of 相同不算倒退，必須能更新（與「較早月份被拒」是兩回事）。"""

    REVISED = csv_body((("203001", "51.2", "-"), ("203002", "52.9", "48.1")))           # 與 DEFAULT_BODY 同為最新 2030-02，但 2030-02 的 PMI 52.4 → 52.9

    def test_same_as_of_different_sha_updates_the_cache(self, tmp_path):
        _manual(tmp_path)
        assert parse_pmi_csv(self.REVISED).as_of == parse_pmi_csv(DEFAULT_BODY).as_of
        assert hashlib.sha256(self.REVISED).hexdigest() != hashlib.sha256(DEFAULT_BODY).hexdigest()
        r = _manual(tmp_path, self.REVISED, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.wrote_cache, r.exit_code, r.outcome) == (producer.STATUS_UPDATED, True, 0, "manual_ok")
        assert _pair(tmp_path)[1] == self.REVISED
        assert _meta(tmp_path)["body_sha256"] == hashlib.sha256(self.REVISED).hexdigest()
        assert _meta(tmp_path)["as_of"] == "2030-02-01"
        f = _fact(tmp_path, TODAY_NEXT)
        assert f.ok and f.result.latest_pmi == 52.9 and f.result.n_rows == 2
        assert _outcomes(tmp_path) == ["manual_ok", "manual_ok"]

    def test_a_revision_of_an_earlier_month_only_is_also_a_plain_update(self, tmp_path):
        """修訂較早月份的值、最新月份不變：同樣不算倒退。"""
        _manual(tmp_path)
        revised = csv_body((("203001", "50.1", "-"), ("203002", "52.4", "48.1")))
        r = _manual(tmp_path, revised, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.wrote_cache) == (producer.STATUS_UPDATED, True)
        assert _fact(tmp_path, TODAY_NEXT).result.rows[0].pmi == 50.1

    def test_the_revision_then_the_original_is_again_a_plain_update_not_a_regression(self, tmp_path):
        _manual(tmp_path)
        _manual(tmp_path, self.REVISED, now=NOW_NEXT_DAY_UTC)
        r = _manual(tmp_path, DEFAULT_BODY, now=NOW_NEXT_DAY_UTC)
        assert r.status == producer.STATUS_UPDATED and _pair(tmp_path)[1] == DEFAULT_BODY


class TestTwoFileInconsistency:
    """新原文＋舊中繼、舊原文＋新中繼、中繼寫失敗（含還原失敗）→ reader 判 invalid，**不回 ok**。"""

    def test_new_body_with_old_meta(self, tmp_path):
        _manual(tmp_path)
        (tmp_path / store.BODY_FILENAME).write_bytes(NEWER_BODY)
        f = _fact(tmp_path)
        assert (f.state, f.reason) == (reader.FACT_INVALID, reader.REASON_SHA256_MISMATCH) and f.result is None

    def test_old_body_with_new_meta(self, tmp_path):
        _manual(tmp_path)
        old_body = _pair(tmp_path)[1]
        _manual(tmp_path, NEWER_BODY, now=NOW_NEXT_DAY_UTC)
        (tmp_path / store.BODY_FILENAME).write_bytes(old_body)
        f = _fact(tmp_path, TODAY_NEXT)
        assert (f.state, f.reason) == (reader.FACT_INVALID, reader.REASON_SHA256_MISMATCH)

    def test_meta_write_failure_restores_the_old_body(self, tmp_path, monkeypatch):
        _manual(tmp_path)
        before = _pair(tmp_path)

        def boom(*a, **k):
            raise OSError("meta write failed")
        monkeypatch.setattr(producer, "write_meta", boom)
        r = _manual(tmp_path, NEWER_BODY, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.reason, r.exit_code, r.wrote_cache) == (producer.STATUS_CACHE_WRITE_FAILED, producer.REASON_BODY_RESTORED, 2, False)
        assert _pair(tmp_path) == before
        assert _fact(tmp_path, TODAY_NEXT).ok and _fact(tmp_path, TODAY_NEXT).result.n_rows == 2
        assert _outcomes(tmp_path)[-1] == "manual_cache_write_failed"

    def test_meta_write_failure_on_a_first_ingest_removes_the_body(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "write_meta", lambda *a, **k: (_ for _ in ()).throw(OSError("meta write failed")))
        r = _manual(tmp_path)
        assert (r.status, r.reason) == (producer.STATUS_CACHE_WRITE_FAILED, producer.REASON_BODY_RESTORED)
        assert _pair(tmp_path) == (None, None)
        assert _fact(tmp_path).state == reader.FACT_MISSING

    def test_meta_write_failure_and_restore_failure_is_not_ok(self, tmp_path, monkeypatch):
        _manual(tmp_path)
        monkeypatch.setattr(producer, "write_meta", lambda *a, **k: (_ for _ in ()).throw(OSError("meta write failed")))
        monkeypatch.setattr(producer, "restore_body", lambda *a, **k: (_ for _ in ()).throw(OSError("restore failed")))
        r = _manual(tmp_path, NEWER_BODY, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.reason, r.exit_code) == (producer.STATUS_CACHE_WRITE_FAILED, producer.REASON_BODY_RESTORE_FAILED, 2)
        f = _fact(tmp_path, TODAY_NEXT)
        assert (f.state, f.reason) == (reader.FACT_INVALID, reader.REASON_SHA256_MISMATCH)      # 新原文＋舊中繼：不回 ok

    def test_body_write_failure_leaves_the_old_pair_untouched(self, tmp_path, monkeypatch):
        _manual(tmp_path)
        before = _pair(tmp_path)
        monkeypatch.setattr(producer, "write_body_atomic", lambda *a, **k: (_ for _ in ()).throw(OSError("body write failed")))
        r = _manual(tmp_path, NEWER_BODY, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.reason) == (producer.STATUS_CACHE_WRITE_FAILED, None)
        assert _pair(tmp_path) == before and _fact(tmp_path, TODAY_NEXT).ok


# ═════════════════════════════════════════════════════════════════════
class TestLedgerBehaviour:
    def test_corrupt_ledger_fails_closed_for_manual_and_transport(self, tmp_path):
        (tmp_path / store.LEDGER_FILENAME).write_text("{not json", encoding="utf-8")
        r = _manual(tmp_path)
        assert (r.status, r.exit_code, r.wrote_cache) == (producer.STATUS_LEDGER_UNREADABLE, 2, False)
        t = CountingTransport()
        r2 = _transport(tmp_path, t)
        assert (r2.status, t.calls) == (producer.STATUS_LEDGER_UNREADABLE, 0)
        assert _pair(tmp_path) == (None, None)

    def test_missing_ledger_is_a_first_run_not_an_error(self, tmp_path):
        assert _manual(tmp_path).status == producer.STATUS_UPDATED

    def test_clock_regression_is_refused(self, tmp_path):
        store.append_attempt(LedgerEntry(taipei_day="2030-03-09", attempted_at="x", outcome="manual_ok"), cache_dir=tmp_path)
        r = _manual(tmp_path)
        assert (r.status, r.exit_code) == (producer.STATUS_CLOCK_REGRESSED, 2)
        t = CountingTransport()
        assert _transport(tmp_path, t).status == producer.STATUS_CLOCK_REGRESSED and t.calls == 0

    def test_final_ledger_write_failure_is_not_success(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "append_attempt", lambda *a, **k: (_ for _ in ()).throw(OSError("ledger write failed")))
        r = _manual(tmp_path)
        assert (r.status, r.exit_code, r.ledger_recorded) == (producer.STATUS_LEDGER_RECORD_FAILED, 2, False)
        assert _pair(tmp_path)[1] == DEFAULT_BODY                    # 快取已寫入（如實：不假裝沒寫）

    def test_final_ledger_write_failure_on_unchanged_is_not_success(self, tmp_path, monkeypatch):
        _manual(tmp_path)
        monkeypatch.setattr(producer, "append_attempt", lambda *a, **k: (_ for _ in ()).throw(OSError("ledger write failed")))
        r = _manual(tmp_path, now=NOW_NEXT_DAY_UTC)
        assert (r.status, r.exit_code) == (producer.STATUS_LEDGER_RECORD_FAILED, 2)

    def test_manual_daily_cap_protects_todays_transport_records(self, tmp_path):
        for _ in range(producer.MANUAL_DAILY_ENTRY_CAP):
            assert _manual(tmp_path, b"garbage").status == producer.STATUS_INVALID_DATA
        capped = _manual(tmp_path, b"garbage")
        assert (capped.status, capped.exit_code) == (producer.STATUS_DAILY_ATTEMPT_CAP, 2)
        t = CountingTransport()
        assert _transport(tmp_path, t).status == producer.STATUS_UPDATED and t.calls == 1
        entries = store.read_attempts(cache_dir=tmp_path).entries
        assert len(entries) <= twse_store.LEDGER_MAX_ENTRIES
        assert [e.outcome for e in entries if e.outcome.startswith("fetch_")] == ["fetch_in_flight", "fetch_ok"]
        assert _transport(tmp_path, t).status == producer.STATUS_ALREADY_ATTEMPTED and t.calls == 1

    def test_ledger_entries_are_valid_outcomes(self, tmp_path):
        _manual(tmp_path)
        _transport(tmp_path, CountingTransport(NEWER_BODY))
        assert store.read_attempts(cache_dir=tmp_path).state == "ok"


# ═════════════════════════════════════════════════════════════════════
class TestTransportDailyLimit:
    def test_two_ingests_on_the_same_taipei_day_call_the_transport_once(self, tmp_path):
        t = CountingTransport()
        first = _transport(tmp_path, t)
        second = _transport(tmp_path, t)
        assert t.calls == 1
        assert (first.status, first.attempted, first.mode, first.exit_code) == (producer.STATUS_UPDATED, True, "transport", 0)
        assert (second.status, second.attempted, second.prior_outcome, second.exit_code) == (producer.STATUS_ALREADY_ATTEMPTED, False, "fetch_ok", 0)
        assert _outcomes(tmp_path) == ["fetch_in_flight", "fetch_ok"]

    def test_the_next_taipei_day_may_call_again(self, tmp_path):
        t = CountingTransport()
        _transport(tmp_path, t)
        r = _transport(tmp_path, t, now=NOW_NEXT_DAY_UTC)
        assert t.calls == 2 and r.status == producer.STATUS_UNCHANGED

    def test_taipei_day_boundary_uses_utc_plus_8(self, tmp_path):
        t = CountingTransport()
        _transport(tmp_path, t, now=datetime(2030, 3, 5, 15, 59, tzinfo=timezone.utc))       # 台北 23:59
        _transport(tmp_path, t, now=datetime(2030, 3, 5, 16, 1, tzinfo=timezone.utc))         # 台北次日 00:01
        assert t.calls == 2

    def test_a_failed_attempt_also_uses_up_the_day(self, tmp_path):
        t = RaisingTransport()
        r = _transport(tmp_path, t)
        assert (r.status, r.attempted, r.outcome, r.exit_code) == (producer.STATUS_FETCH_FAILED, True, "fetch_failed", 1)
        assert "reset" not in repr(r)
        again = CountingTransport()
        assert _transport(tmp_path, again).status == producer.STATUS_ALREADY_ATTEMPTED and again.calls == 0
        assert _pair(tmp_path) == (None, None)
        assert _outcomes(tmp_path) == ["fetch_in_flight", "fetch_failed"]

    @pytest.mark.parametrize("response", [None, b"bytes only", (b"x",), (b"x", "fake-transport", "extra"), ("text", "fake-transport"), (b"x", 5), [b"x", "a"]])
    def test_malformed_transport_responses_are_fetch_failures(self, tmp_path, response):
        calls = []

        def transport():
            calls.append(1)
            return response
        r = producer.ingest(transport=transport, now=NOW_UTC, cache_dir=tmp_path)
        assert (r.status, len(calls)) == (producer.STATUS_FETCH_FAILED, 1)
        assert _pair(tmp_path) == (None, None)

    def test_transport_data_that_fails_validation_is_invalid_data_and_keeps_old_cache(self, tmp_path):
        _manual(tmp_path)
        before = _pair(tmp_path)
        t = CountingTransport(b"garbage")
        r = _transport(tmp_path, t)
        assert (r.status, t.calls, r.attempted, r.outcome) == (producer.STATUS_INVALID_DATA, 1, True, "fetch_invalid")
        assert _pair(tmp_path) == before

    def test_manual_attempts_neither_use_up_nor_are_blocked_by_the_transport_day(self, tmp_path):
        _manual(tmp_path, OLDER_BODY)
        t = CountingTransport()
        assert _transport(tmp_path, t).status == producer.STATUS_UPDATED and t.calls == 1      # 人工記錄不佔用 transport 日額
        assert _manual(tmp_path, b"garbage").status == producer.STATUS_INVALID_DATA             # transport 之後人工仍可
        assert _manual(tmp_path, NEWER_BODY).status == producer.STATUS_UPDATED

    def test_write_ahead_in_flight_is_on_the_ledger_when_the_transport_runs(self, tmp_path):
        seen: list[list[str]] = []

        def transport():
            seen.append(_outcomes(tmp_path))
            return DEFAULT_BODY, "fake-transport"
        producer.ingest(transport=transport, now=NOW_UTC, cache_dir=tmp_path)
        assert seen == [["fetch_in_flight"]]

    def test_a_crash_inside_the_transport_leaves_the_day_used(self, tmp_path):
        def crash():
            raise KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt):
            producer.ingest(transport=crash, now=NOW_UTC, cache_dir=tmp_path)
        t = CountingTransport()
        assert _transport(tmp_path, t).status == producer.STATUS_ALREADY_ATTEMPTED and t.calls == 0

    def test_ledger_write_ahead_failure_means_no_transport_call_and_claim_released(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "append_attempt", lambda *a, **k: (_ for _ in ()).throw(OSError("ledger write failed")))
        t = CountingTransport()
        r = _transport(tmp_path, t)
        assert (r.status, r.exit_code, r.attempted, t.calls) == (producer.STATUS_LEDGER_WRITE_FAILED, 2, False, 0)
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True            # 尚未呼叫 → 認領已釋放

    def test_final_ledger_failure_after_transport_success_is_not_success_and_does_not_retry(self, tmp_path, monkeypatch):
        real = producer.append_attempt
        count = {"n": 0}

        def flaky(entry, **kw):
            count["n"] += 1
            if count["n"] >= 2:                                                       # 第 1 次（in_flight）成功，之後都失敗
                raise OSError("ledger write failed")
            return real(entry, **kw)
        monkeypatch.setattr(producer, "append_attempt", flaky)
        t = CountingTransport()
        r = _transport(tmp_path, t)
        assert (r.status, r.exit_code, r.ledger_recorded, r.attempted) == (producer.STATUS_LEDGER_RECORD_FAILED, 2, False, True)
        monkeypatch.setattr(producer, "append_attempt", real)
        assert _transport(tmp_path, t).status == producer.STATUS_ALREADY_ATTEMPTED and t.calls == 1     # in_flight 已在帳上

    def test_mode_arguments_are_validated(self, tmp_path):
        t = CountingTransport()
        with pytest.raises(ValueError):
            producer.ingest(DEFAULT_BODY, SRC, transport=t, now=NOW_UTC, cache_dir=tmp_path)
        with pytest.raises(ValueError):
            producer.ingest(now=NOW_UTC, cache_dir=tmp_path)
        with pytest.raises(ValueError):
            producer.ingest(DEFAULT_BODY, now=NOW_UTC, cache_dir=tmp_path)
        with pytest.raises(ValueError):
            producer.ingest(source_description=SRC, now=NOW_UTC, cache_dir=tmp_path)
        with pytest.raises(ValueError):
            producer.ingest(transport="nope", now=NOW_UTC, cache_dir=tmp_path)       # type: ignore[arg-type]
        with pytest.raises(ValueError):
            producer.ingest("text", SRC, now=NOW_UTC, cache_dir=tmp_path)            # type: ignore[arg-type]
        with pytest.raises(ValueError):
            producer.ingest(DEFAULT_BODY, SRC, now=datetime(2030, 3, 5, 10, 0), cache_dir=tmp_path)
        assert t.calls == 0 and not list(tmp_path.iterdir())


class TestClaim:
    def test_an_existing_claim_blocks_the_transport(self, tmp_path):
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True
        t = CountingTransport()
        r = _transport(tmp_path, t)
        assert (r.status, r.exit_code, r.attempted, t.calls) == (producer.STATUS_CLAIMED_BY_OTHER, 2, False, 0)
        assert _outcomes(tmp_path) == []

    def test_claim_os_error_fails_closed(self, tmp_path, monkeypatch):
        monkeypatch.setattr(producer, "claim_day", lambda *a, **k: (_ for _ in ()).throw(OSError("tmp not writable")))
        t = CountingTransport()
        r = _transport(tmp_path, t)
        assert (r.status, r.exit_code, t.calls) == (producer.STATUS_CLAIM_FAILED, 2, 0)

    def test_claim_does_not_block_manual_ingest(self, tmp_path):
        store.claim_day("2030-03-05", cache_dir=tmp_path)
        assert _manual(tmp_path).status == producer.STATUS_UPDATED

    def test_the_ledger_is_re_read_after_the_claim(self, tmp_path, monkeypatch):
        """第一次讀帳之後、認領之前，別的行程已寫帳：認領後重讀會擋住，transport 不被呼叫，且釋放認領。"""
        real = producer.read_attempts
        calls = {"n": 0}

        def racing(**kw):
            got = real(**kw)
            calls["n"] += 1
            if calls["n"] == 1:                                                       # 第一次讀完，別人搶先寫了一筆當日 fetch
                store.append_attempt(LedgerEntry(taipei_day="2030-03-05", attempted_at="x", outcome="fetch_ok"), cache_dir=tmp_path)
            return got
        monkeypatch.setattr(producer, "read_attempts", racing)
        t = CountingTransport()
        r = _transport(tmp_path, t)
        assert (r.status, r.exit_code, t.calls) == (producer.STATUS_LEDGER_CHANGED_AFTER_CLAIM, 2, 0)
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True               # 尚未呼叫 → 已釋放

    def test_ledger_corruption_after_the_claim_fails_closed(self, tmp_path, monkeypatch):
        real = producer.read_attempts
        calls = {"n": 0}

        def corrupting(**kw):
            got = real(**kw)
            calls["n"] += 1
            if calls["n"] == 1:
                (tmp_path / store.LEDGER_FILENAME).write_text("{broken", encoding="utf-8")
            return got
        monkeypatch.setattr(producer, "read_attempts", corrupting)
        t = CountingTransport()
        assert _transport(tmp_path, t).status == producer.STATUS_LEDGER_UNREADABLE and t.calls == 0


class _SlowTransport(CountingTransport):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._lock = threading.Lock()

    def __call__(self):
        with self._lock:
            self.calls += 1
        time.sleep(0.2)
        return self.body, self.source


def _race_two_threads(mod, tmp_path):
    """兩個 thread、同一 cache_dir、同一台北日同時呼叫 `mod.ingest(transport=…)`。

    把 `mod.read_attempts` 包一層：兩個 thread 都讀完帳本（都看到空帳本）才一起往下走，讓「帳本檢查與 write-ahead 之間沒有鎖」的競態**確定發生**。
    → (結果清單, transport 呼叫次數)。"""
    real_read = mod.read_attempts
    gate = threading.Barrier(2, timeout=10)
    seen = threading.local()

    def synced_read(**kw):
        got = real_read(**kw)
        if not getattr(seen, "synced", False):                       # 只同步每個 thread 的第一次讀帳（認領後的重讀不同步，否則贏家會卡在柵欄）
            seen.synced = True
            gate.wait()
        return got
    transport = _SlowTransport()
    results: list = []
    errors: list = []

    def go():
        try:
            results.append(mod.ingest(transport=transport, now=NOW_UTC, cache_dir=tmp_path))
        except BaseException as e:
            errors.append(e)
    mod.read_attempts = synced_read
    try:
        threads = [threading.Thread(target=go) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
    finally:
        mod.read_attempts = real_read
    assert not errors, errors
    return results, transport.calls


class TestAtomicClaimRace:
    def test_two_overlapping_threads_on_one_cache_dir_call_the_transport_once(self, tmp_path):
        results, calls = _race_two_threads(producer, tmp_path)
        assert calls == 1
        assert sorted(r.status for r in results) == [producer.STATUS_CLAIMED_BY_OTHER, producer.STATUS_UPDATED]
        loser = next(r for r in results if r.status == producer.STATUS_CLAIMED_BY_OTHER)
        assert (loser.attempted, loser.wrote_cache, loser.exit_code) == (False, False, 2)
        assert _outcomes(tmp_path) == ["fetch_in_flight", "fetch_ok"]


# ═════════════════════════════════════════════════════════════════════
class TestReader:
    def test_missing(self, tmp_path):
        f = _fact(tmp_path)
        assert (f.state, f.reason, f.result) == (reader.FACT_MISSING, reader.REASON_CACHE_MISSING, None) and not f.ok

    def test_body_without_meta_is_still_missing(self, tmp_path):
        (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
        assert _fact(tmp_path).state == reader.FACT_MISSING

    def test_ok_after_a_hand_built_good_pair(self, tmp_path):
        (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
        _write_meta(tmp_path, _good_meta())
        assert _fact(tmp_path).ok

    def test_reader_recomputes_sha_and_reparses(self, tmp_path):
        """同長度的另一份合法 CSV（只改一個 PMI 位數）：as_of／n_rows／長度都相符，只有 sha256 重算抓得到。"""
        tampered = DEFAULT_BODY.replace(b"52.4", b"52.5")
        assert len(tampered) == len(DEFAULT_BODY) and parse_pmi_csv(tampered).ok
        (tmp_path / store.BODY_FILENAME).write_bytes(tampered)
        _write_meta(tmp_path, _good_meta())
        f = _fact(tmp_path)
        assert (f.state, f.reason) == (reader.FACT_INVALID, reader.REASON_SHA256_MISMATCH)

    def test_reparse_failure_is_invalid_even_when_sha_is_consistent(self, tmp_path):
        bad = csv_body((("203001", "1000", "-"),))
        (tmp_path / store.BODY_FILENAME).write_bytes(bad)
        _write_meta(tmp_path, _good_meta(bad, as_of="2030-01-01", n_rows=1))
        f = _fact(tmp_path)
        assert (f.state, f.reason) == (reader.FACT_INVALID, "parse_pmi_out_of_range")

    @pytest.mark.parametrize("over,reason", [
        ({"as_of": "2030-01-01"}, reader.REASON_AS_OF_MISMATCH),
        ({"n_rows": 7}, reader.REASON_N_ROWS_MISMATCH),
        ({"body_bytes": 7}, reader.REASON_BODY_BYTES_MISMATCH),
        ({"body_sha256": "0" * 64}, reader.REASON_SHA256_MISMATCH),
        ({"body_sha256": "xyz"}, reader.REASON_SHA256_MISMATCH),
        ({"body_file": "evil.txt"}, reader.REASON_BODY_FILE_MISMATCH),
        ({"schema": "official-tw-pmi-6100-cache/2"}, reader.REASON_SCHEMA_MISMATCH),
        ({"dataset": "data.gov.tw:dataset:11672"}, reader.REASON_DATASET_MISMATCH),
        ({"source": "bad source"}, reader.REASON_SOURCE_INVALID),
        ({"source": "https://u:p@example.invalid/x"}, reader.REASON_SOURCE_INVALID),
        ({"fetched_at": "2030-03-05T10:00:00"}, reader.REASON_BAD_FETCHED_AT),
        ({"fetched_at": "garbage"}, reader.REASON_BAD_FETCHED_AT),
        ({"fetched_at": "2030-03-09T10:00:00+00:00"}, reader.REASON_FETCHED_IN_FUTURE),
        ({"n_rows": True}, reader.REASON_BAD_FIELD_TYPE),
        ({"n_rows": "2"}, reader.REASON_BAD_FIELD_TYPE),
        ({"body_bytes": 12.5}, reader.REASON_BAD_FIELD_TYPE),
        ({"source": 5}, reader.REASON_BAD_FIELD_TYPE),
    ])
    def test_tampered_meta_fields(self, tmp_path, over, reason):
        (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
        _write_meta(tmp_path, _good_meta(**over))
        f = _fact(tmp_path)
        assert (f.state, f.reason) == (reader.FACT_INVALID, reason)

    def test_extra_or_missing_keys(self, tmp_path):
        (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
        _write_meta(tmp_path, {**_good_meta(), "extra": 1})
        assert _fact(tmp_path).reason == reader.REASON_BAD_SCHEMA
        meta = _good_meta()
        del meta["n_rows"]
        _write_meta(tmp_path, meta)
        assert _fact(tmp_path).reason == reader.REASON_BAD_SCHEMA

    @pytest.mark.parametrize("raw", ["not json", "[1,2]", "", '{"a": NaN}', '{"a": 1, "a": 2}'])
    def test_unreadable_meta(self, tmp_path, raw):
        (tmp_path / store.CACHE_FILENAME).write_text(raw, encoding="utf-8")
        assert (_fact(tmp_path).state, _fact(tmp_path).reason) == (reader.FACT_INVALID, reader.REASON_CACHE_UNREADABLE)

    def test_the_body_file_named_in_the_meta_is_never_opened(self, tmp_path):
        """檔內 `body_file` 指向另一個（內容一致的）檔：仍判 `body_file_mismatch`；且不會因為那個檔存在就當成 ok。"""
        (tmp_path / "evil.txt").write_bytes(DEFAULT_BODY)
        _write_meta(tmp_path, _good_meta(body_file="evil.txt"))
        assert _fact(tmp_path).reason == reader.REASON_BODY_FILE_MISMATCH
        _write_meta(tmp_path, _good_meta(body_file="../evil.txt"))
        assert _fact(tmp_path).reason == reader.REASON_BODY_FILE_MISMATCH

    def test_body_missing_and_unreadable(self, tmp_path):
        _write_meta(tmp_path, _good_meta())
        assert _fact(tmp_path).reason == reader.REASON_BODY_MISSING
        (tmp_path / store.BODY_FILENAME).mkdir()
        assert _fact(tmp_path).reason == reader.REASON_BODY_UNREADABLE

    def test_data_month_after_the_fetch_day_is_invalid(self, tmp_path):
        future = csv_body((("203001", "51.0", "-"), ("203004", "52.0", "-")))
        (tmp_path / store.BODY_FILENAME).write_bytes(future)
        _write_meta(tmp_path, _good_meta(future, fetched_at=NOW_UTC.isoformat()))
        f = _fact(tmp_path, TODAY_NEXT)
        assert (f.state, f.reason) == (reader.FACT_INVALID, reader.REASON_AS_OF_AFTER_FETCH)

    def test_fetch_day_is_judged_in_taipei_time(self, tmp_path):
        """fetched_at＝UTC 2030-02-28 17:00＝台北 2030-03-01 01:00；資料月 2030-03-01 ≤ 台北日 → ok。UTC 日（02-28）會誤判成 as_of 在未來。"""
        body = csv_body((("203002", "51.0", "-"), ("203003", "52.0", "-")))
        (tmp_path / store.BODY_FILENAME).write_bytes(body)
        _write_meta(tmp_path, _good_meta(body, fetched_at="2030-02-28T17:00:00+00:00"))
        assert _fact(tmp_path, date(2030, 3, 1)).ok

    def test_there_is_no_staleness_judgement(self, tmp_path):
        """⚠️ 登記為 UI 接線前必補：本批 reader 不做 is_stale；多年後仍回 ok。"""
        _manual(tmp_path)
        assert _fact(tmp_path, date(2035, 1, 1)).ok
        assert not hasattr(reader.OfficialPmiFact, "is_stale")

    def test_inconsistent_fact_construction_is_refused(self):
        with pytest.raises(ValueError):
            reader.OfficialPmiFact(state="ok")
        with pytest.raises(ValueError):
            reader.OfficialPmiFact(state="invalid")
        with pytest.raises(ValueError):
            reader.OfficialPmiFact(state="bogus", reason="x")

    def test_today_must_be_a_date(self, tmp_path):
        with pytest.raises(ValueError):
            get_official_pmi_fact(cache_dir=tmp_path, today=datetime(2030, 3, 5))      # type: ignore[arg-type]
        with pytest.raises(ValueError):
            get_official_pmi_fact(cache_dir=tmp_path, today="2030-03-05")              # type: ignore[arg-type]

    def test_no_value_is_ever_zero_filled(self, tmp_path):
        for state_dir in (tmp_path,):
            f = get_official_pmi_fact(cache_dir=state_dir, today=TODAY)
            assert f.result is None and f.source is None and f.fetched_at is None


class TestReaderFetchedAtFutureBoundary:
    """`fetched_at` 的台北日 vs 注入的「今天」（`today`）：晚 1 天＝`fetched_at_in_future`；同一天＝可 ok；邊界時刻用台北日界（UTC 16:00）切。

    與 `TestDataMonthVersusFetchDayBoundary` 不同：那組測的是「資料月月初 vs 抓取日」（`as_of_after_fetch_day`），這組測的是「抓取日本身是否在今天之後」。
    `TestReader.test_tampered_meta_fields` 的 `fetched_at_in_future` 只用「晚 4 天」，抓不到 `>` 被改成 `>=`（同日誤拒）或晚 1 天漏放。
    """

    @pytest.mark.parametrize("fetched_at,ok", [
        ("2030-03-04T15:59:59+00:00", True),     # 台北 03-04 23:59:59（早 1 天）
        ("2030-03-04T16:00:00+00:00", True),     # 台北 03-05 00:00:00（今天的第一秒）
        ("2030-03-05T10:00:00+00:00", True),     # 台北 03-05 18:00（今天中段）
        ("2030-03-05T15:59:59+00:00", True),     # 台北 03-05 23:59:59（今天的最後一秒）
        ("2030-03-05T16:00:00+00:00", False),    # 台北 03-06 00:00:00（晚 1 天的第一秒）
        ("2030-03-06T15:59:59+00:00", False),    # 台北 03-06 23:59:59（晚 1 天的最後一秒）
        ("2030-03-06T16:00:00+00:00", False),    # 台北 03-07 00:00:00（晚 2 天）
        ("2030-03-05T23:59:59+08:00", True),     # 台北時區字面：今天最後一秒
        ("2030-03-06T00:00:00+08:00", False),    # 台北時區字面：晚 1 天第一秒
        ("2030-03-05T10:59:59-05:00", True),     # UTC 15:59:59＝台北 03-05 23:59:59
        ("2030-03-05T11:00:00-05:00", False),    # UTC 16:00:00＝台北 03-06；字面日期與 UTC 日都還是 03-05，只有台北日看得出晚 1 天
    ])
    def test_boundary_around_the_taipei_day_change(self, tmp_path, fetched_at, ok):
        (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
        _write_meta(tmp_path, _good_meta(fetched_at=fetched_at))
        f = _fact(tmp_path, TODAY)
        if ok:
            assert f.ok and f.fetched_at == fetched_at
        else:
            assert (f.state, f.reason, f.result) == (reader.FACT_INVALID, reader.REASON_FETCHED_IN_FUTURE, None)

    def test_the_same_meta_becomes_ok_when_today_advances_by_one_day(self, tmp_path):
        """同一份中繼檔：今天＝03-05 時被拒、今天＝03-06 時可 ok（拒絕只因為時間未到，不是內容壞）。"""
        (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
        _write_meta(tmp_path, _good_meta(fetched_at="2030-03-05T16:00:00+00:00"))
        assert _fact(tmp_path, TODAY).reason == reader.REASON_FETCHED_IN_FUTURE
        assert _fact(tmp_path, TODAY_NEXT).ok


class TestExitCodes:
    def test_every_status_constant_has_an_exit_code(self):
        statuses = {v for k, v in vars(producer).items() if k.startswith("STATUS_")}
        assert statuses == set(producer.EXIT_CODE_BY_STATUS)
        assert producer.IngestResult(status="never-heard-of-it", mode="manual").exit_code == producer.EXIT_FAIL_CLOSED

    def test_only_success_or_deliberate_noop_exit_zero(self):
        zero = {s for s, c in producer.EXIT_CODE_BY_STATUS.items() if c == 0}
        assert zero == {producer.STATUS_UPDATED, producer.STATUS_UNCHANGED, producer.STATUS_ALREADY_ATTEMPTED}

    def test_result_is_immutable(self):
        r = producer.IngestResult(status=producer.STATUS_UPDATED, mode="manual")
        with pytest.raises(Exception):
            r.status = "x"  # type: ignore[misc]


# ═════════════════════════════════════════════════════════════════════
class TestGuardCompatibility:
    """四個新檔的「不得有取得網路／執行外部程序／動態載入後門」靜態守衛（全部走 AST，不做字串比對）。

    ⚠️ **設計上限（這些繞過在靜態分析下無法判定，守衛不宣稱涵蓋；以下是據實清單，不是免責）**：
    1. **字串拼接／格式化組出名稱再取用**：`getattr(os, "sys" + "tem")`、`getattr(os, name)`（`name` 為變數）、`globals()[prefix + "import__"]`——
       名稱要到執行期才知道，AST 只看得到 `BinOp`／`Name`，無法求值（求值＝執行程式碼）。
    2. **屬性轉發 barrel**：經由別的模組（含 `__getattr__` 的 PEP 562 barrel）把 `system`／`eval` 等轉手再取用；單檔 AST 看不到別檔的內容。
    3. **`from pkg import *`**：本守衛把四檔內的星號 import 直接判違規（`TestGuardCompatibility.test_no_star_imports`），但其他檔的星號 import 取到什麼，AST 無從得知。
    4. **workflow／shell／`python -m`**：`.github/workflows/*.yml`、`.sh`、`Makefile`、文件內的指令列不是 Python 原始碼，AST 守衛不掃；
       這類取得路徑要靠「code review＋workflow 守衛」，不是本檔。
    5. **以資料驅動的動態呼叫**：`operator.attrgetter("system")(os)`、`functools.partial(getattr, os)("system")`、`eval` 過的字串——
       前者是「字串常數經別的 API 轉成屬性取用」，枚舉所有 API 不可行（本檔只擋最常見的 `getattr`／下標寫法）。
    6. **被排除目錄與非 `.py`**：本檔只讀 `NEW_FILES` 四個明確路徑，所以對「這四個檔」沒有目錄排除問題；但四檔之外的 production 檔（含 `.pyi`／`.pth`／`sitecustomize`）
       是否引入取得路徑，歸 `tests/test_official_pmi_not_imported_by_production.py` 管，且該守衛同樣有自己的上限（見該檔 docstring）。
    7. **執行期才安裝的套件**：以 `pip`／`importlib.metadata` 之外的方式在執行期新增 import 路徑，AST 看不到。
    """
    #: 全站文字守衛（`test_twse_openapi_no_production_caller`）會掃的字樣；新檔（含註解與 docstring）一個都不得出現。
    FORBIDDEN = ("twse_openapi_client", "twse_market_day", "fetch_endpoint", "OpenApiFetch", "result_from_fetch", "pair_facts_and_ohlc",
                 "TwseMarketDayResult", "parse_mi_5mins_hist", "MI_5MINS_HIST",
                 # 兩個核准 caller 的專屬字樣（`test_twse_openapi_no_production_caller` 另掃：任何第三個檔提到＝紅）
                 "official_twse_cache_producer", "run_fmtqik_cache_update", "official_market_day_service", "run_official_market_day")
    #: 外部程序／動態載入／原生呼叫／並行執行：可繞過一般網路 import 名單（例如以 curl 取得、以 importlib 載入網路模組、以 ctypes 開 socket、
    #: 以 asyncio 子行程或 multiprocessing 另起行程、以 runpy 執行任意模組／路徑）。
    EXEC_MODULES = frozenset({"subprocess", "importlib", "ctypes", "asyncio", "multiprocessing", "runpy"})
    NETWORK_MODULES = {"requests", "urllib", "urllib3", "http", "httpx", "aiohttp", "socket", "ssl", "ftplib", "smtplib", "websocket", "websockets",
                       "streamlit", "pandas", "numpy", "yfinance", "bs4"} | EXEC_MODULES
    #: `os` 家族中會執行外部程序／換掉行程映像的名稱。`exec*`／`spawn*` 家族用 fullmatch 判（避免 `cursor.execute` 之類的同字首誤判）。
    DYNAMIC_OS_NAMES = frozenset({"system", "popen", "fork", "forkpty", "startfile", "posix_spawn", "posix_spawnp"})
    DYNAMIC_OS_FAMILY = re.compile(r"(?:exec|spawn)(?:l|le|lp|lpe|v|ve|vp|vpe)?")
    #: 可動態執行任意程式碼／載入任意模組的內建名稱。
    DYNAMIC_BUILTINS = frozenset({"__import__", "eval", "exec"})

    @classmethod
    def _is_dynamic_name(cls, name: str) -> bool:
        return name in cls.DYNAMIC_OS_NAMES or name in cls.DYNAMIC_BUILTINS or cls.DYNAMIC_OS_FAMILY.fullmatch(name) is not None

    @staticmethod
    def _import_roots(source: str) -> set[str]:
        """一份原始碼 import 的頂層模組名集合（含 late import）。"""
        names: set[str] = set()
        for n in ast.walk(ast.parse(source)):
            if isinstance(n, ast.Import):
                names |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                names.add((n.module or "").split(".")[0])
        return names

    @staticmethod
    def _star_import_hits(source: str) -> list[str]:
        """`from X import *`：取到什麼無法從 AST 得知，一律判違規（fail closed）。"""
        return [f"from {n.module or ''} import *" for n in ast.walk(ast.parse(source))
                if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names)]

    @classmethod
    def _dynamic_exec_hits(cls, source: str) -> list[str]:
        """可執行外部程序／動態載入／執行任意程式碼的寫法；空＝乾淨。涵蓋（皆為 AST 可判定者）：

        - `os.<system|popen|fork|forkpty|startfile|posix_spawn*|exec*|spawn*>`（含 `import os as o`；**不論是否呼叫**，所以 `f = os.system` 也算）；
        - `from os import <上述名稱>`；
        - 內建 `__import__`／`eval`／`exec` 的任何 `Name` 引用（含別名賦值 `e = eval`）；
        - `getattr(<任何物件>, "<上述名稱字串常數>")`；
        - 以字串常數下標取上述名稱：`vars(os)["system"]`、`os.__dict__["popen"]`、`__builtins__["eval"]`。
        """
        tree = ast.parse(source)
        os_aliases = {"os"}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                os_aliases |= {a.asname or a.name for a in n.names if a.name == "os"}
        hits: list[str] = []
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module == "os":
                hits += [f"from os import {a.name}" for a in n.names if cls._is_dynamic_name(a.name)]
            elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in os_aliases and cls._is_dynamic_name(n.attr):
                hits.append(f"os.{n.attr}")
            elif isinstance(n, ast.Name) and n.id in cls.DYNAMIC_BUILTINS:
                hits.append(f"builtin {n.id}")
            elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "getattr" and len(n.args) >= 2
                  and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, str) and cls._is_dynamic_name(n.args[1].value)):
                hits.append(f"getattr(..., {n.args[1].value!r})")
            elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str) and cls._is_dynamic_name(n.slice.value):
                hits.append(f"[{n.slice.value!r}]")
        return hits

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_no_forbidden_tokens(self, rel):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert [t for t in self.FORBIDDEN if t in text] == []

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_no_network_or_ui_imports(self, rel):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        names: set[str] = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                names.add((n.module or "").split(".")[0])
        assert not (names & self.NETWORK_MODULES), names & self.NETWORK_MODULES

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_no_subprocess_importlib_ctypes_os_system_or_dunder_import(self, rel):
        """外部程序／動態載入／原生呼叫／並行執行＝取得網路的後門；四個產品檔一律不得使用（`EXEC_MODULES` import 名單＋`os.system` 等外部程序名稱＋`__import__`／`eval`／`exec`＋字串取名寫法）。"""
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert self._import_roots(text) & self.EXEC_MODULES == set()
        assert self._dynamic_exec_hits(text) == []

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_no_star_imports(self, rel):
        assert self._star_import_hits((ROOT / rel).read_text(encoding="utf-8")) == []

    @pytest.mark.parametrize("source,expected", [
        ("import subprocess\nsubprocess.run(['curl', 'x'])", {"subprocess"}),
        ("from subprocess import run", {"subprocess"}),
        ("import importlib\nimportlib.import_module('socket')", {"importlib"}),
        ("from importlib import import_module", {"importlib"}),
        ("import importlib.util", {"importlib"}),
        ("import ctypes", {"ctypes"}),
        ("def f():\n    from ctypes import CDLL\n", {"ctypes"}),
        ("import requests, os", {"requests", "os"}),
        ("import asyncio\nasyncio.run(asyncio.create_subprocess_exec('curl'))", {"asyncio"}),
        ("import multiprocessing", {"multiprocessing"}),
        ("from multiprocessing import Process", {"multiprocessing"}),
        ("import runpy\nrunpy.run_module('x')", {"runpy"}),
        ("from runpy import run_path", {"runpy"}),
        ("def f():\n    import asyncio.subprocess\n", {"asyncio"}),
    ])
    def test_negative_control_the_import_denylist_flags_the_new_modules(self, source, expected):
        roots = self._import_roots(source)
        assert expected <= roots
        assert roots & self.NETWORK_MODULES, roots
        assert roots & self.EXEC_MODULES or roots & {"requests"}, roots

    @pytest.mark.parametrize("source", [
        "import os\nos.system('curl x')",
        "import os\nos.popen('curl x')",
        "import os as o\no.system('curl x')",
        "from os import system\nsystem('curl x')",
        "from os import popen as p\np('curl x')",
        "m = __import__('socket')",
        "def f():\n    return __import__('urllib.request')",
        # eval／exec（呼叫、別名、當參數傳遞）
        "eval('1 + 1')",
        "exec('import socket')",
        "e = eval\ne('1')",
        "def f(g=exec):\n    return g",
        "r = list(map(eval, ['1']))",
        "i = __import__\ni('socket')",
        # 以字串取名：getattr／下標
        "import os\ngetattr(os, 'system')('curl x')",
        "import os\nf = getattr(os, \"popen\")",
        "import builtins\ngetattr(builtins, 'eval')('1')",
        "m = getattr(__builtins__, '__import__')('socket')",
        "import os\nvars(os)['system']('curl x')",
        "import os\nos.__dict__['popen']('curl x')",
        "__builtins__['eval']('1')",
        # 其他外部程序／換行程家族
        "import os\nos.execv('/bin/sh', ['sh'])",
        "import os\nos.execvp('curl', ['curl'])",
        "import os\nos.spawnl(0, '/bin/sh', 'sh')",
        "import os\nos.posix_spawn('/bin/sh', ['sh'], {})",
        "import os\nos.fork()",
        "import os\nf = os.system",
        "from os import execv",
        "from os import spawnvp as s",
        "from os import *",
    ])
    def test_negative_control_the_dynamic_exec_check_flags_these(self, source):
        hits = self._dynamic_exec_hits(source) + self._star_import_hits(source)
        assert hits != []

    @pytest.mark.parametrize("source", [
        "import os\nos.makedirs('x', exist_ok=True)\nos.replace('a', 'b')\nos.fsync(1)",
        "import hashlib\nhashlib.sha256(b'x').hexdigest()",
        "x = 'os.system and __import__ only as prose'",
        "def system():\n    return 1\nsystem()",
        # 同字首但不是外部程序家族／不是 os 物件
        "def f(cursor):\n    return cursor.execute('select 1')",
        "def f(obj):\n    return getattr(obj, 'execute', None)",
        "def f(obj):\n    return getattr(obj, 'name')",
        "class A:\n    def system(self):\n        return 1\n\nA().system()",
        "import os\nos.path.join('a', 'b')\nos.environ.get('X')",
        "d = {'system': 1, 'eval': 2}\nd.get('system')",
        "def evaluate(x):\n    return x\nevaluate(1)",
        "import json\njson.loads('{}')",
        "from os import path, makedirs",
    ])
    def test_the_dynamic_exec_check_does_not_flag_innocent_code(self, source):
        assert self._dynamic_exec_hits(source) == []
        assert self._star_import_hits(source) == []

    @pytest.mark.parametrize("source", ["from os import *", "from pandas import *", "def f():\n    from . import *\n"])
    def test_negative_control_star_imports_are_flagged(self, source):
        assert self._star_import_hits(source) != []

    @pytest.mark.parametrize("source", ["from os import path", "import os", "from . import x as y"])
    def test_star_import_check_does_not_flag_named_imports(self, source):
        assert self._star_import_hits(source) == []

    def test_known_static_limits_are_really_not_caught_and_are_declared_in_the_docstring(self):
        """設計上限不是假裝守得住：這幾種寫法**確實**抓不到（AST 無法求值），所以必須在類別 docstring 明列；若哪天抓得到了，請把它從清單移到守衛內。"""
        uncaught = [
            "import os\ngetattr(os, 'sys' + 'tem')('x')",              # 字串拼接
            "import os\nname = 'system'\ngetattr(os, name)('x')",      # 變數名
            "import os\nglobals()['__imp' + 'ort__']('socket')",       # 拼接後取 globals
        ]
        for src in uncaught:
            assert self._dynamic_exec_hits(src) == [], src
        doc = TestGuardCompatibility.__doc__ or ""
        assert "字串拼接" in doc and "屬性轉發" in doc and "workflow" in doc and "星號" in doc

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_no_twse_client_or_parser_imports(self, rel):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        mods = [(n.module or "") for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        assert not [m for m in mods if m.startswith("src.data.stock.twse_") or m.startswith("src.services.official_twse_")
                    or m.startswith("src.services.official_market_day")], mods

    def test_layering(self):
        for rel in NEW_FILES[:2]:                                                # L1：不得 import L2／L3／UI
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            mods = [(n.module or "") for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
            assert not [m for m in mods if m.startswith(("src.services", "src.compute", "src.ui", "app"))], (rel, mods)
        for rel in NEW_FILES[2:]:                                                # L3：只 import L1／L0（＋同為 L3 的 reader）
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            mods = [(n.module or "") for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
            assert not [m for m in mods if m.startswith(("src.ui", "app"))], (rel, mods)

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_nv_block_is_present(self, rel):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "STK-6100-ACQ-NV" in text and "NV" in text

    @pytest.mark.parametrize("rel", NEW_FILES)
    def test_every_function_has_a_docstring_and_return_annotation(self, rel):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        public = [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        assert public
        for fn in public:
            assert ast.get_docstring(fn), (rel, fn.name)
            assert fn.returns is not None, (rel, fn.name)

    def test_new_files_do_not_touch_the_twse_default_directory(self):
        assert str(store.DEFAULT_CACHE_DIR) != str(twse_store.DEFAULT_CACHE_DIR)


# ═════════════════════════════════════════════════════════════════════
class TestMutation:
    """拿掉防線，對應測試必須轉紅（真檔不動；突變版在乾淨命名空間執行）。每個測試都先證明「突變後行為變壞」再證明「真檔行為正確」。"""

    def test_dropping_the_sha_comparison_in_the_reader(self, tmp_path):
        mod = load_mutant(READER_REL, "hashlib.sha256(body).hexdigest() != claimed_sha", "False")
        try:
            tampered = DEFAULT_BODY.replace(b"52.4", b"52.5")
            (tmp_path / store.BODY_FILENAME).write_bytes(tampered)
            _write_meta(tmp_path, _good_meta())
            assert mod.get_official_pmi_fact(cache_dir=tmp_path, today=TODAY).ok              # 突變後竄改的原文被當成 ok
            assert _fact(tmp_path).reason == reader.REASON_SHA256_MISMATCH                    # 真檔擋住
        finally:
            drop_mutant()

    def test_dropping_the_body_file_constant_check_in_the_reader(self, tmp_path):
        mod = load_mutant(READER_REL, 'if data["body_file"] != BODY_FILENAME:', "if False:")
        try:
            (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
            _write_meta(tmp_path, _good_meta(body_file="evil.txt"))
            assert mod.get_official_pmi_fact(cache_dir=tmp_path, today=TODAY).ok
            assert _fact(tmp_path).reason == reader.REASON_BODY_FILE_MISMATCH
        finally:
            drop_mutant()

    def test_dropping_the_as_of_after_fetch_check_in_the_reader(self, tmp_path):
        mod = load_mutant(READER_REL, "if result.as_of > fetched_day:", "if False:")
        try:
            future = csv_body((("203001", "51.0", "-"), ("203004", "52.0", "-")))
            (tmp_path / store.BODY_FILENAME).write_bytes(future)
            _write_meta(tmp_path, _good_meta(future))
            assert mod.get_official_pmi_fact(cache_dir=tmp_path, today=TODAY_NEXT).ok
            assert _fact(tmp_path, TODAY_NEXT).reason == reader.REASON_AS_OF_AFTER_FETCH
        finally:
            drop_mutant()

    def test_dropping_the_idempotence_check_in_the_producer(self, tmp_path):
        mod = load_mutant(PRODUCER_REL, "if existing.body_sha256 == new_sha:", "if False:")
        try:
            _manual(tmp_path, mod=mod)
            assert _manual(tmp_path, mod=mod).status == producer.STATUS_UPDATED               # 突變後相同位元組被重寫
            assert _manual(tmp_path, mod=producer).status == producer.STATUS_UNCHANGED
        finally:
            drop_mutant()

    def test_dropping_the_daily_limit_in_the_producer(self, tmp_path):
        """claim 檔在暫存目錄、可能被清掉（重開機）；此時只剩帳本擋同日再取。拿掉帳本的當日判斷＝同日打了兩次。"""
        def run(mod, cache_dir):
            t = CountingTransport()
            _transport(cache_dir, t, mod=mod)
            for claim in store.CLAIM_DIR.iterdir():                                            # 模擬暫存目錄被清空
                claim.unlink()
            _transport(cache_dir, t, mod=mod)
            return t.calls
        mod = load_mutant(PRODUCER_REL, "        if fetches:\n", "        if False:\n")
        try:
            assert run(mod, tmp_path / "mutant") == 2                                          # 突變後同日打了兩次
        finally:
            drop_mutant()
        assert run(producer, tmp_path / "real") == 1

    def test_dropping_the_claim_in_the_producer(self, tmp_path):
        mod = load_mutant(PRODUCER_REL, "        if not claimed:\n", "        if False:\n")
        try:
            store.claim_day("2030-03-05", cache_dir=tmp_path / "mutant")
            t = CountingTransport()
            assert _transport(tmp_path / "mutant", t, mod=mod).status == producer.STATUS_UPDATED and t.calls == 1     # 突變後無視別人的認領
        finally:
            drop_mutant()
        store.claim_day("2030-03-05", cache_dir=tmp_path / "real")
        t2 = CountingTransport()
        assert _transport(tmp_path / "real", t2).status == producer.STATUS_CLAIMED_BY_OTHER and t2.calls == 0

    def test_dropping_the_claim_in_the_store_lets_two_claims_succeed(self, tmp_path):
        mod = load_mutant(STORE_REL, "os.O_CREAT | os.O_EXCL | os.O_WRONLY", "os.O_CREAT | os.O_WRONLY")
        try:
            assert mod.claim_day("2030-03-05", cache_dir=tmp_path) is True
            assert mod.claim_day("2030-03-05", cache_dir=tmp_path) is True                     # 突變後不互斥
        finally:
            drop_mutant()
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is True
        assert store.claim_day("2030-03-05", cache_dir=tmp_path) is False

    def test_dropping_the_ledger_reread_after_the_claim(self, tmp_path):
        mod = load_mutant(PRODUCER_REL, "        changed = _ledger_gate(cache_dir, day_iso, mode)\n", "        changed = None\n")
        try:
            real = mod.read_attempts
            n = {"c": 0}

            def racing(**kw):
                got = real(**kw)
                n["c"] += 1
                if n["c"] == 1:
                    store.append_attempt(LedgerEntry(taipei_day="2030-03-05", attempted_at="x", outcome="fetch_ok"), cache_dir=tmp_path)
                return got
            mod.read_attempts = racing
            t = CountingTransport()
            assert _transport(tmp_path, t, mod=mod).status != producer.STATUS_LEDGER_CHANGED_AFTER_CLAIM and t.calls == 1
        finally:
            drop_mutant()

    def test_dropping_the_restore_in_the_producer(self, tmp_path, monkeypatch):
        mod = load_mutant(PRODUCER_REL, "            restore_body(previous_bytes, cache_dir=cache_dir)", "            pass")
        try:
            _manual(tmp_path)
            monkeypatch.setattr(mod, "write_meta", lambda *a, **k: (_ for _ in ()).throw(OSError("meta write failed")))
            mod.ingest(NEWER_BODY, SRC, now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path)
            assert _fact(tmp_path, TODAY_NEXT).state == reader.FACT_INVALID                    # 突變後：新原文＋舊中繼
        finally:
            drop_mutant()

    def test_dropping_the_write_order_body_first(self, tmp_path):
        """反向驗證寫入順序：若改成「先中繼後原文」且原文寫失敗，舊中繼會被新中繼取代而原文仍是舊的。"""
        mod = load_mutant(PRODUCER_REL, "        write_body_atomic(body, cache_dir=cache_dir)\n    except (OSError, ValueError):\n        return \"\"",
                          "        pass\n    except (OSError, ValueError):\n        return \"\"")
        try:
            _manual(tmp_path)
            before_body = _pair(tmp_path)[1]
            r = mod.ingest(NEWER_BODY, SRC, now=NOW_NEXT_DAY_UTC, cache_dir=tmp_path)
            assert r.status == producer.STATUS_UPDATED                                        # 突變後：中繼寫了、原文沒換
            assert _pair(tmp_path)[1] == before_body
            assert _fact(tmp_path, TODAY_NEXT).state == reader.FACT_INVALID
        finally:
            drop_mutant()

    def test_dropping_the_as_of_regression_guard(self, tmp_path):
        mod = load_mutant(PRODUCER_REL, "if result.as_of < existing.result.as_of:", "if False:")
        try:
            _manual(tmp_path, mod=mod)
            assert _manual(tmp_path, OLDER_BODY, mod=mod).status == producer.STATUS_UPDATED   # 突變後舊資料蓋過新資料
        finally:
            drop_mutant()
        other = tmp_path / "real"
        _manual(other)
        assert _manual(other, OLDER_BODY).status == producer.STATUS_AS_OF_REGRESSED

    def test_dropping_the_invalid_data_gate_would_write_garbage(self, tmp_path):
        mod = load_mutant(PRODUCER_REL, "    if result.error_code is not None:\n        return STATUS_INVALID_DATA", "    if False:\n        return STATUS_INVALID_DATA")
        try:
            with pytest.raises(Exception):
                mod.ingest(b"garbage", SRC, now=NOW_UTC, cache_dir=tmp_path)                  # 突變後：解析失敗的結果被當成可用而炸掉／寫入
        finally:
            drop_mutant()
        assert _manual(tmp_path / "real", b"garbage").status == producer.STATUS_INVALID_DATA

    def test_turning_the_regression_guard_into_less_or_equal_blocks_a_same_month_revision(self, tmp_path):
        """突變：`<` → `<=`；同資料月的修訂值會被誤判成「倒退」而被拒絕。"""
        revised = TestSameDataMonthRevision.REVISED
        mod = load_mutant(PRODUCER_REL, "if result.as_of < existing.result.as_of:", "if result.as_of <= existing.result.as_of:")
        try:
            _manual(tmp_path, mod=mod)
            assert _manual(tmp_path, revised, now=NOW_NEXT_DAY_UTC, mod=mod).status == producer.STATUS_AS_OF_REGRESSED   # 突變後修訂值被擋
        finally:
            drop_mutant()
        other = tmp_path / "real"
        _manual(other)
        assert _manual(other, revised, now=NOW_NEXT_DAY_UTC).status == producer.STATUS_UPDATED                       # 真檔可更新

    def test_turning_the_future_month_guard_into_greater_or_equal_refuses_a_same_day_data_month(self, tmp_path):
        """突變：`>` → `>=`；資料月月初剛好等於抓取日（台北）會被誤拒。"""
        body, now = TestDataMonthVersusFetchDayBoundary.BODY_MARCH, TestDataMonthVersusFetchDayBoundary.NOW_SAME_DAY
        mod = load_mutant(PRODUCER_REL, "if result.as_of > taipei_date:", "if result.as_of >= taipei_date:")
        try:
            assert _manual(tmp_path, body, now=now, mod=mod).status == producer.STATUS_INVALID_DATA                  # 突變後同日被擋
        finally:
            drop_mutant()
        assert _manual(tmp_path / "real", body, now=now).status == producer.STATUS_UPDATED

    def test_turning_the_fetched_at_future_guard_into_greater_or_equal_refuses_a_same_day_fetch(self, tmp_path):
        mod = load_mutant(READER_REL, "if fetched_day > today:", "if fetched_day >= today:")
        try:
            (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
            _write_meta(tmp_path, _good_meta(fetched_at="2030-03-05T15:59:59+00:00"))          # 台北今天最後一秒
            m = mod.get_official_pmi_fact(cache_dir=tmp_path, today=TODAY)
            assert (m.state, m.reason) == (reader.FACT_INVALID, reader.REASON_FETCHED_IN_FUTURE)      # 突變後同日被誤拒
            assert _fact(tmp_path).ok                                                                # 真檔收
        finally:
            drop_mutant()

    def test_dropping_the_fetched_at_future_guard_lets_a_one_day_late_fetch_through(self, tmp_path):
        mod = load_mutant(READER_REL, "if fetched_day > today:", "if False:")
        try:
            (tmp_path / store.BODY_FILENAME).write_bytes(DEFAULT_BODY)
            _write_meta(tmp_path, _good_meta(fetched_at="2030-03-05T16:00:00+00:00"))          # 台北晚 1 天的第一秒
            assert mod.get_official_pmi_fact(cache_dir=tmp_path, today=TODAY).ok               # 突變後晚 1 天被放行
            assert _fact(tmp_path).reason == reader.REASON_FETCHED_IN_FUTURE                   # 真檔擋住
        finally:
            drop_mutant()

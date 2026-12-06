"""tests/test_official_twse_cache_store.py — L1 `official_cache_store`（只讀寫檔）的行為、原子性與範圍守衛。

零真實網路（autouse socket 全攔）；測試資料全為假造。突變測試：拿掉原子寫入／裁剪／損壞偵測／檔名檢查，測試必須轉紅。
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

import src.data.stock.official_cache_store as store
from src.data.stock.official_cache_store import (
    CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK, LEDGER_MAX_ENTRIES, READ_CORRUPT, READ_MISSING, READ_OK, SCHEMA_ATTEMPT_LEDGER,
    BODY_FILENAME_FMTQIK, LedgerEntry, append_ledger, claim_taipei_day, read_bytes_file, read_cache, read_ledger, release_taipei_day_claim,
    restore_bytes_atomic, write_bytes_atomic, write_cache_atomic,
)
from tests._official_twse_testkit import block_network, drop_mutant, isolate_default_cache_dir, load_mutant  # noqa: F401  (autouse fixtures)

STORE_REL = "src/data/stock/official_cache_store.py"
ROOT = Path(__file__).resolve().parent.parent


def _entry(day: str = "2030-03-05", outcome: str = "ok", at: str = "2030-03-05T10:00:00+00:00") -> LedgerEntry:
    return LedgerEntry(taipei_day=day, attempted_at=at, outcome=outcome)


def _tmp_files(d: Path) -> list[str]:
    return sorted(p.name for p in d.iterdir() if p.name.endswith(".tmp"))


# ═════════════════════ 快取檔 ═════════════════════
class TestCacheRoundTrip:
    def test_write_then_read_returns_the_same_object(self, tmp_path):
        payload = {"a": 1, "b": "x\n\"y\"\\z", "c": [1, 2, {"d": None}], "u": "中文 "}
        path = write_cache_atomic(payload, cache_dir=tmp_path)
        assert path == tmp_path / CACHE_FILENAME_FMTQIK
        got = read_cache(cache_dir=tmp_path)
        assert (got.state, got.data, got.reason) == (READ_OK, payload, None)
        assert _tmp_files(tmp_path) == []

    def test_missing_file_is_missing_not_corrupt(self, tmp_path):
        got = read_cache(cache_dir=tmp_path)
        assert (got.state, got.data, got.reason) == (READ_MISSING, None, None)

    def test_missing_directory_is_missing(self, tmp_path):
        assert read_cache(cache_dir=tmp_path / "nope").state == READ_MISSING

    def test_the_directory_is_created_on_write(self, tmp_path):
        write_cache_atomic({"k": 1}, cache_dir=tmp_path / "a" / "b")
        assert read_cache(cache_dir=tmp_path / "a" / "b").data == {"k": 1}

    @pytest.mark.parametrize("raw,reason", [
        (b"\xff\xfe\x00bad", store.REASON_NOT_UTF8),
        (b"{not json", store.REASON_NOT_JSON),
        (b"", store.REASON_NOT_JSON),
        (b'{"a": NaN}', store.REASON_NOT_JSON),
        (b'{"a": Infinity}', store.REASON_NOT_JSON),
        (b'{"a": 1, "a": 2}', store.REASON_NOT_JSON),
        (b"[1, 2]", store.REASON_NOT_OBJECT),
        (b'"text"', store.REASON_NOT_OBJECT),
        (b"null", store.REASON_NOT_OBJECT),
    ])
    def test_garbage_is_corrupt_with_a_fixed_reason(self, tmp_path, raw, reason):
        (tmp_path / CACHE_FILENAME_FMTQIK).write_bytes(raw)
        got = read_cache(cache_dir=tmp_path)
        assert (got.state, got.data, got.reason) == (READ_CORRUPT, None, reason)

    def test_a_directory_in_place_of_the_file_is_corrupt_not_missing(self, tmp_path):
        (tmp_path / CACHE_FILENAME_FMTQIK).mkdir()
        assert read_cache(cache_dir=tmp_path).state == READ_CORRUPT

    def test_the_cache_dir_being_a_file_is_corrupt_not_missing(self, tmp_path):
        f = tmp_path / "afile"
        f.write_text("x", encoding="utf-8")
        assert read_cache(cache_dir=f).state == READ_CORRUPT

    @pytest.mark.parametrize("bad", [{"x": float("nan")}, {"x": float("inf")}, {"x": {1, 2}}, {"x": b"bytes"}])
    def test_unserializable_payload_raises_and_leaves_nothing(self, tmp_path, bad):
        with pytest.raises((ValueError, TypeError)):
            write_cache_atomic(bad, cache_dir=tmp_path)
        assert list(tmp_path.iterdir()) == []

    def test_payload_must_be_a_dict(self, tmp_path):
        with pytest.raises(ValueError):
            write_cache_atomic([1], cache_dir=tmp_path)           # type: ignore[arg-type]
        assert list(tmp_path.iterdir()) == []

    @pytest.mark.parametrize("name", ["../x.json", "a/b.json", ".hidden.json", "x.txt", "", "x.json/", "x\n.json", "..", "x.json\x00"])
    def test_filename_must_be_a_plain_json_name(self, tmp_path, name):
        with pytest.raises(ValueError):
            write_cache_atomic({"a": 1}, name, cache_dir=tmp_path)
        with pytest.raises(ValueError):
            read_cache(name, cache_dir=tmp_path)
        assert list(tmp_path.iterdir()) == []

    def test_default_dir_is_the_repo_data_cache_official_when_not_patched(self):
        real = Path(store.__file__).resolve().parents[3] / "data_cache" / "official"
        # 測試夾具已把 DEFAULT_CACHE_DIR 換成拋棄式目錄；這裡驗「原始定義」的位置
        src = Path(store.__file__).read_text(encoding="utf-8")
        assert 'Path(__file__).resolve().parents[3] / "data_cache" / "official"' in src
        assert real == ROOT / "data_cache" / "official"

    def test_default_dir_is_used_when_cache_dir_is_none(self):
        write_cache_atomic({"k": 2})
        assert read_cache().data == {"k": 2}
        assert (store.DEFAULT_CACHE_DIR / CACHE_FILENAME_FMTQIK).is_file()


class TestAtomicWrite:
    def test_replace_failure_keeps_the_old_file_and_leaves_no_tmp(self, tmp_path, monkeypatch):
        write_cache_atomic({"v": "old"}, cache_dir=tmp_path)
        before = (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes()

        def boom(*a, **k):
            raise OSError("disk full (fake)")
        monkeypatch.setattr(os, "replace", boom)
        with pytest.raises(OSError):
            write_cache_atomic({"v": "new"}, cache_dir=tmp_path)
        assert (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes() == before
        assert _tmp_files(tmp_path) == []

    def test_replace_failure_on_first_write_leaves_no_half_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        with pytest.raises(OSError):
            write_cache_atomic({"v": 1}, cache_dir=tmp_path)
        assert list(tmp_path.iterdir()) == []

    def test_fsync_failure_leaves_no_tmp_and_does_not_replace(self, tmp_path, monkeypatch):
        write_cache_atomic({"v": "old"}, cache_dir=tmp_path)
        monkeypatch.setattr(os, "fsync", lambda fd: (_ for _ in ()).throw(OSError("fake fsync")))
        with pytest.raises(OSError):
            write_cache_atomic({"v": "new"}, cache_dir=tmp_path)
        assert read_cache(cache_dir=tmp_path).data == {"v": "old"}
        assert _tmp_files(tmp_path) == []

    def test_baseexception_mid_write_also_cleans_up(self, tmp_path, monkeypatch):
        monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            write_cache_atomic({"v": 1}, cache_dir=tmp_path)
        assert list(tmp_path.iterdir()) == []

    def test_the_tmp_lives_in_the_same_directory_as_the_target(self, tmp_path, monkeypatch):
        seen: list[tuple[str, str]] = []
        real_replace = os.replace

        def spy(src, dst):
            seen.append((src, dst))
            return real_replace(src, dst)
        monkeypatch.setattr(os, "replace", spy)
        write_cache_atomic({"v": 1}, cache_dir=tmp_path)
        assert len(seen) == 1 and Path(seen[0][0]).parent == Path(seen[0][1]).parent == tmp_path

    def test_the_file_is_fsynced_before_the_replace(self, tmp_path, monkeypatch):
        order: list[str] = []
        real_fsync, real_replace = os.fsync, os.replace
        monkeypatch.setattr(os, "fsync", lambda fd: (order.append("fsync"), real_fsync(fd))[1])
        monkeypatch.setattr(os, "replace", lambda s, d: (order.append("replace"), real_replace(s, d))[1])
        write_cache_atomic({"v": 1}, cache_dir=tmp_path)
        assert order.index("fsync") < order.index("replace")

    def test_a_reader_never_sees_a_half_written_file_at_replace_time(self, tmp_path, monkeypatch):
        """replace 發生的瞬間，tmp 檔已是完整合法 JSON（驗證「先寫完整再換名」）。"""
        write_cache_atomic({"v": "old"}, cache_dir=tmp_path)
        real_replace = os.replace
        snapshots: list[dict] = []

        def spy(src, dst):
            snapshots.append(json.loads(Path(src).read_text(encoding="utf-8")))
            assert read_cache(cache_dir=tmp_path).data == {"v": "old"}     # 目標檔此刻仍是舊版
            return real_replace(src, dst)
        monkeypatch.setattr(os, "replace", spy)
        write_cache_atomic({"v": "new"}, cache_dir=tmp_path)
        assert snapshots == [{"v": "new"}]


# ═════════════════════ 嘗試帳本 ═════════════════════
class TestLedger:
    def test_missing_ledger_is_missing_and_empty(self, tmp_path):
        got = read_ledger(cache_dir=tmp_path)
        assert (got.state, got.entries, got.reason) == (READ_MISSING, (), None)

    def test_append_creates_and_orders_oldest_first(self, tmp_path):
        append_ledger(_entry("2030-03-04", "ok"), cache_dir=tmp_path)
        kept = append_ledger(_entry("2030-03-05", "rejected"), cache_dir=tmp_path)
        assert [e.taipei_day for e in kept] == ["2030-03-04", "2030-03-05"]
        got = read_ledger(cache_dir=tmp_path)
        assert got.state == READ_OK and got.entries == kept
        assert json.loads((tmp_path / LEDGER_FILENAME_FMTQIK).read_text(encoding="utf-8"))["schema"] == SCHEMA_ATTEMPT_LEDGER

    def test_only_the_newest_max_entries_are_kept(self, tmp_path):
        for i in range(LEDGER_MAX_ENTRIES + 7):
            append_ledger(_entry(f"2030-04-{(i % 28) + 1:02d}", "ok", at=f"t{i}"), cache_dir=tmp_path)
        got = read_ledger(cache_dir=tmp_path)
        assert len(got.entries) == LEDGER_MAX_ENTRIES == 30
        assert [e.attempted_at for e in got.entries] == [f"t{i}" for i in range(7, LEDGER_MAX_ENTRIES + 7)]

    def test_append_refuses_to_overwrite_a_corrupt_ledger(self, tmp_path):
        f = tmp_path / LEDGER_FILENAME_FMTQIK
        f.write_bytes(b"{garbage")
        with pytest.raises(ValueError):
            append_ledger(_entry(), cache_dir=tmp_path)
        assert f.read_bytes() == b"{garbage"
        assert _tmp_files(tmp_path) == []

    @pytest.mark.parametrize("obj", [
        {"schema": "wrong", "entries": []},
        {"schema": SCHEMA_ATTEMPT_LEDGER},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [], "extra": 1},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": {}},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": ["x"]},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [{"taipei_day": "2030-03-05", "attempted_at": "t", "outcome": "ok", "x": 1}]},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [{"taipei_day": "2030-03-05", "attempted_at": "t"}]},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [{"taipei_day": "20300305", "attempted_at": "t", "outcome": "ok"}]},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [{"taipei_day": "2030-03-05", "attempted_at": "t", "outcome": "OK!"}]},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [{"taipei_day": 20300305, "attempted_at": "t", "outcome": "ok"}]},
        {"schema": SCHEMA_ATTEMPT_LEDGER, "entries": [{"taipei_day": "2030-03-05", "attempted_at": "", "outcome": "ok"}]},
        {"schema": SCHEMA_ATTEMPT_LEDGER,
         "entries": [{"taipei_day": "2030-03-05", "attempted_at": "t", "outcome": "ok"}] * (LEDGER_MAX_ENTRIES + 1)},
    ])
    def test_structurally_wrong_ledgers_are_corrupt(self, tmp_path, obj):
        (tmp_path / LEDGER_FILENAME_FMTQIK).write_text(json.dumps(obj), encoding="utf-8")
        got = read_ledger(cache_dir=tmp_path)
        assert got.state == READ_CORRUPT and got.entries == () and got.reason in (store.REASON_BAD_SCHEMA, store.REASON_BAD_ENTRY)

    def test_ledger_entry_validation(self):
        for kw in ({"taipei_day": "2030-3-5"}, {"taipei_day": 5}, {"attempted_at": ""}, {"attempted_at": "é"}, {"outcome": ""},
                   {"outcome": "Has Space"}, {"outcome": "x" * 40}, {"outcome": "1abc"}):
            base = {"taipei_day": "2030-03-05", "attempted_at": "t", "outcome": "ok"}
            base.update(kw)
            with pytest.raises(ValueError):
                LedgerEntry(**base)

    def test_append_requires_a_ledger_entry(self, tmp_path):
        with pytest.raises(ValueError):
            append_ledger({"taipei_day": "2030-03-05"}, cache_dir=tmp_path)       # type: ignore[arg-type]

    def test_failed_ledger_write_keeps_the_old_ledger(self, tmp_path, monkeypatch):
        append_ledger(_entry("2030-03-04"), cache_dir=tmp_path)
        before = (tmp_path / LEDGER_FILENAME_FMTQIK).read_bytes()
        monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        with pytest.raises(OSError):
            append_ledger(_entry("2030-03-05"), cache_dir=tmp_path)
        assert (tmp_path / LEDGER_FILENAME_FMTQIK).read_bytes() == before
        assert _tmp_files(tmp_path) == []


# ═════════════════════ 原文檔（原樣位元組）═════════════════════
RAW = b'[\r\n  {"Date": "1190304", "TAIEX": "40000.50"},\r\n  {"Date":"1190305","TAIEX":40010.70}\r\n]\r\n\xe4\xb8\xad'   # CRLF、縮排、數字尾端 0、UTF-8 多位元組


class TestBodyBytesFile:
    def test_bytes_round_trip_is_byte_identical_no_reserialisation(self, tmp_path):
        path = write_bytes_atomic(RAW, cache_dir=tmp_path)
        assert path == tmp_path / BODY_FILENAME_FMTQIK and path.read_bytes() == RAW
        got = read_bytes_file(cache_dir=tmp_path)
        assert (got.state, got.data, got.reason) == (READ_OK, RAW, None)

    def test_non_json_bytes_are_stored_as_is(self, tmp_path):
        write_bytes_atomic(b"\xff\xfe not json", cache_dir=tmp_path)                 # 本檔不驗內容
        assert read_bytes_file(cache_dir=tmp_path).data == b"\xff\xfe not json"

    def test_missing_is_missing_and_a_directory_is_corrupt(self, tmp_path):
        assert read_bytes_file(cache_dir=tmp_path).state == READ_MISSING
        (tmp_path / BODY_FILENAME_FMTQIK).mkdir()
        got = read_bytes_file(cache_dir=tmp_path)
        assert (got.state, got.data) == (READ_CORRUPT, None)

    def test_a_failed_replace_leaves_the_old_bytes_and_no_tmp(self, tmp_path, monkeypatch):
        write_bytes_atomic(b"old", cache_dir=tmp_path)
        monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("fake")))
        with pytest.raises(OSError):
            write_bytes_atomic(b"new", cache_dir=tmp_path)
        assert (tmp_path / BODY_FILENAME_FMTQIK).read_bytes() == b"old" and _tmp_files(tmp_path) == []

    @pytest.mark.parametrize("bad", ["text", None, 1, ["x"]])
    def test_only_bytes_are_accepted(self, tmp_path, bad):
        with pytest.raises(ValueError):
            write_bytes_atomic(bad, cache_dir=tmp_path)                                 # type: ignore[arg-type]

    @pytest.mark.parametrize("name", ["../x.json", "a/b.json", "x.txt", "", ".hidden.json"])
    def test_file_names_are_validated(self, tmp_path, name):
        with pytest.raises(ValueError):
            write_bytes_atomic(b"x", name, cache_dir=tmp_path)
        with pytest.raises(ValueError):
            read_bytes_file(name, cache_dir=tmp_path)

    def test_restore_writes_the_previous_bytes_back_or_removes_the_file(self, tmp_path):
        write_bytes_atomic(b"old", cache_dir=tmp_path)
        write_bytes_atomic(b"new", cache_dir=tmp_path)
        restore_bytes_atomic(b"old", cache_dir=tmp_path)
        assert (tmp_path / BODY_FILENAME_FMTQIK).read_bytes() == b"old"
        restore_bytes_atomic(None, cache_dir=tmp_path)
        assert not (tmp_path / BODY_FILENAME_FMTQIK).exists()
        restore_bytes_atomic(None, cache_dir=tmp_path)                                   # 已不存在也不 raise

    def test_the_meta_filename_and_the_body_filename_are_different_files(self):
        assert BODY_FILENAME_FMTQIK != CACHE_FILENAME_FMTQIK and BODY_FILENAME_FMTQIK.endswith(".json")


# ═════════════════════ 同台北日 claim（原子認領）═════════════════════
class TestDayClaim:
    def test_first_claim_wins_and_every_later_claim_of_the_same_day_loses(self, tmp_path):
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is False
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is False

    def test_a_different_day_or_a_different_cache_dir_is_a_separate_claim(self, tmp_path):
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path / "a") is True
        assert claim_taipei_day("2030-03-06", cache_dir=tmp_path / "a") is True       # 非當日的舊 claim 不影響新的一天
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path / "b") is True

    def test_the_claim_file_is_never_inside_the_cache_dir_so_the_publisher_cannot_see_it(self, tmp_path):
        cache = tmp_path / "official"
        assert claim_taipei_day("2030-03-05", cache_dir=cache) is True
        assert not cache.exists() or list(cache.iterdir()) == []
        assert any(p.name.startswith(".official_twse_fmtqik_claim_") for p in store.CLAIM_DIR.iterdir())

    def test_the_claim_is_keyed_on_the_resolved_absolute_cache_dir(self, tmp_path):
        (tmp_path / "real").mkdir()
        (tmp_path / "link").symlink_to(tmp_path / "real")
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path / "real") is True
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path / "link") is False
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path / "x" / ".." / "real") is False

    def test_release_lets_the_same_day_be_claimed_again_and_is_idempotent(self, tmp_path):
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True
        release_taipei_day_claim("2030-03-05", cache_dir=tmp_path)
        release_taipei_day_claim("2030-03-05", cache_dir=tmp_path)                      # 已不存在也不 raise
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True

    @pytest.mark.parametrize("bad", ["", "2030-3-5", "20300305", None, 20300305, "2030-03-05/../x"])
    def test_a_bad_day_is_rejected_not_turned_into_a_path(self, tmp_path, bad):
        with pytest.raises(ValueError):
            claim_taipei_day(bad, cache_dir=tmp_path)                                    # type: ignore[arg-type]

    def test_an_os_error_other_than_exists_is_raised_not_read_as_a_win(self, tmp_path, monkeypatch):
        monkeypatch.setattr(store, "CLAIM_DIR", tmp_path / "blocker" / "sub")
        (tmp_path / "blocker").write_text("a file, not a directory", encoding="utf-8")
        with pytest.raises(OSError):
            claim_taipei_day("2030-03-05", cache_dir=tmp_path)

    def test_default_claim_dir_is_the_system_temp_dir(self, monkeypatch):
        monkeypatch.setattr(store, "CLAIM_DIR", None)
        import tempfile
        assert store._claim_path("2030-03-05", None).parent == Path(tempfile.gettempdir())

    def test_threads_racing_for_the_same_day_exactly_one_wins(self, tmp_path):
        import threading
        n = 16
        barrier = threading.Barrier(n)
        wins: list[bool] = []

        def go():
            barrier.wait()
            wins.append(claim_taipei_day("2030-03-05", cache_dir=tmp_path))
        threads = [threading.Thread(target=go) for _ in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert sorted(wins) == [False] * (n - 1) + [True]


# ═════════════════════ 範圍守衛（本檔只讀寫檔）═════════════════════
def _imports(rel: str) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(ast.parse((ROOT / rel).read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
    return out


class TestStoreScope:
    def test_only_stdlib_imports_no_network_no_streamlit_no_client_no_parser(self):
        assert _imports(STORE_REL) == {"__future__", "hashlib", "json", "os", "re", "tempfile", "dataclasses", "pathlib", "typing"}

    def test_no_forbidden_token_of_the_production_caller_guard_appears_in_the_text(self):
        from tests.test_twse_openapi_no_production_caller import EXTRA_TOKENS, MODULE_NAMES
        text = (ROOT / STORE_REL).read_text(encoding="utf-8")
        assert [t for t in MODULE_NAMES + EXTRA_TOKENS if t in text] == []

    def test_no_call_to_network_clock_or_print(self):
        tree = ast.parse((ROOT / STORE_REL).read_text(encoding="utf-8"))
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        attrs = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert "print" not in names
        assert not attrs & {"now", "utcnow", "today", "post", "request", "urlopen", "connect"}

    def test_no_decorators_for_caching_or_monitoring(self):
        tree = ast.parse((ROOT / STORE_REL).read_text(encoding="utf-8"))
        deco = {ast.unparse(d) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) for d in n.decorator_list}
        assert not [d for d in deco if any(w in d for w in ("monitored", "cache_data", "lru_cache", "cache_resource"))], deco

    def test_not_exported_through_the_stock_barrel(self):
        init = (ROOT / "src/data/stock/__init__.py").read_text(encoding="utf-8")
        assert "official_cache_store" not in init

    def test_no_production_date_or_value_literals(self):
        import re
        text = (ROOT / STORE_REL).read_text(encoding="utf-8")
        assert re.search(r"\b20[0-9]{2}-[01][0-9]-[0-3][0-9]\b", text) is None
        assert re.search(r"\b1[0-9]{2}[01][0-9][0-3][0-9]\b", text) is None


# ═════════════════════ 突變：拿掉防線，測試必須轉紅 ═════════════════════
def _atomic_scenario(mod, tmp_path) -> bool:
    """True＝防線有效：替換失敗時舊檔不變且不留 tmp。"""
    mod.write_cache_atomic({"v": "old"}, cache_dir=tmp_path)
    before = (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes()
    real = os.replace
    os.replace = lambda *a, **k: (_ for _ in ()).throw(OSError("fake"))
    try:
        try:
            mod.write_cache_atomic({"v": "new"}, cache_dir=tmp_path)
        except OSError:
            pass
    finally:
        os.replace = real
    return (tmp_path / CACHE_FILENAME_FMTQIK).read_bytes() == before and _tmp_files(tmp_path) == []


def _trim_scenario(mod, tmp_path) -> bool:
    for i in range(LEDGER_MAX_ENTRIES + 3):
        mod.append_ledger(mod.LedgerEntry("2030-04-01", f"t{i}", "ok"), cache_dir=tmp_path)
    got = mod.read_ledger(cache_dir=tmp_path).entries
    return len(got) == LEDGER_MAX_ENTRIES and got[-1].attempted_at == f"t{LEDGER_MAX_ENTRIES + 2}" and got[0].attempted_at == "t3"


def _corrupt_scenario(mod, tmp_path) -> bool:
    (tmp_path / LEDGER_FILENAME_FMTQIK).write_bytes(b"{garbage")
    if mod.read_ledger(cache_dir=tmp_path).state != READ_CORRUPT:
        return False
    try:
        mod.append_ledger(mod.LedgerEntry("2030-04-01", "t", "ok"), cache_dir=tmp_path)
    except ValueError:
        return (tmp_path / LEDGER_FILENAME_FMTQIK).read_bytes() == b"{garbage"
    return False


def _name_scenario(mod, tmp_path) -> bool:
    try:
        mod.write_cache_atomic({"a": 1}, "../x.json", cache_dir=tmp_path / "sub")
    except ValueError:
        return True
    return False


def _bytes_atomic_scenario(mod, tmp_path) -> bool:
    """原樣位元組寫入且替換失敗時舊檔不變、不留 tmp。"""
    mod.write_bytes_atomic(RAW, cache_dir=tmp_path)
    if mod.read_bytes_file(cache_dir=tmp_path).data != RAW:
        return False
    real = os.replace
    os.replace = lambda *a, **k: (_ for _ in ()).throw(OSError("fake"))
    try:
        try:
            mod.write_bytes_atomic(b"new", cache_dir=tmp_path)
        except OSError:
            pass
    finally:
        os.replace = real
    return (tmp_path / BODY_FILENAME_FMTQIK).read_bytes() == RAW and _tmp_files(tmp_path) == []


def _bytes_verbatim_scenario(mod, tmp_path) -> bool:
    mod.write_bytes_atomic(RAW, cache_dir=tmp_path)
    return (tmp_path / BODY_FILENAME_FMTQIK).read_bytes() == RAW


def _claim_scenario(mod, tmp_path) -> bool:
    mod.CLAIM_DIR = tmp_path / "claims"                         # 突變模組是獨立命名空間，要自己指向拋棄式目錄
    return mod.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True and mod.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is False


def _missing_scenario(mod, tmp_path) -> bool:
    return mod.read_cache(cache_dir=tmp_path).state == READ_MISSING


def _unreadable_scenario(mod, tmp_path) -> bool:
    (tmp_path / CACHE_FILENAME_FMTQIK).mkdir()
    return mod.read_cache(cache_dir=tmp_path).state == READ_CORRUPT


class TestStoreMutations:
    @pytest.mark.parametrize("scenario", [_atomic_scenario, _trim_scenario, _corrupt_scenario, _name_scenario, _missing_scenario,
                                          _unreadable_scenario, _claim_scenario, _bytes_atomic_scenario, _bytes_verbatim_scenario])
    def test_the_real_module_passes_every_scenario(self, tmp_path, scenario):
        assert scenario(store, tmp_path) is True

    @pytest.mark.parametrize("label,scenario,old,new", [
        ("non_atomic_direct_write", _atomic_scenario, "        os.replace(tmp_name, target)\n",
         "        target.write_bytes(data)\n"),
        ("replace_swallowed_silently", _atomic_scenario, "        os.replace(tmp_name, target)\n",
         "        try:\n            os.replace(tmp_name, target)\n        except OSError:\n            return target\n"),
        ("tmp_not_cleaned_on_failure", _atomic_scenario, "        _discard(tmp_name)\n        raise\n", "        raise\n"),
        ("no_trim", _trim_scenario, "kept = (current.entries + (entry,))[-LEDGER_MAX_ENTRIES:]", "kept = (current.entries + (entry,))"),
        ("trim_keeps_oldest", _trim_scenario, "[-LEDGER_MAX_ENTRIES:]", "[:LEDGER_MAX_ENTRIES]"),
        ("corrupt_ledger_treated_as_empty", _corrupt_scenario, "if current.state == READ_CORRUPT:\n        raise ValueError",
         "if False:\n        raise ValueError"),
        ("corrupt_read_reported_as_missing", _corrupt_scenario, "        return READ_CORRUPT, None, REASON_NOT_JSON\n",
         "        return READ_MISSING, None, None\n"),
        ("bytes_not_written_verbatim", _bytes_verbatim_scenario, "    return _write_bytes_atomic_to(_dir(cache_dir), _checked_name(filename), bytes(data))\n",
         "    return _write_bytes_atomic_to(_dir(cache_dir), _checked_name(filename), bytes(data).replace(b\"\\r\\n\", b\"\\n\"))\n"),
        ("bytes_write_not_atomic", _bytes_atomic_scenario, "        os.replace(tmp_name, target)\n", "        target.write_bytes(data)\n"),
        ("claim_not_exclusive", _claim_scenario, "os.O_CREAT | os.O_EXCL | os.O_WRONLY", "os.O_CREAT | os.O_WRONLY"),
        ("claim_exists_read_as_win", _claim_scenario, "    except FileExistsError:\n        return False\n", "    except FileExistsError:\n        return True\n"),
        ("filename_not_validated", _name_scenario, "    if not isinstance(filename, str) or _FILENAME_RE.fullmatch(filename) is None:\n        raise ValueError",
         "    if False:\n        raise ValueError"),
        ("missing_reported_as_corrupt", _missing_scenario, "    except FileNotFoundError:\n        return READ_MISSING, None, None",
         "    except FileNotFoundError:\n        return READ_CORRUPT, None, REASON_UNREADABLE"),
        ("unreadable_reported_as_missing", _unreadable_scenario, "    except OSError:\n        return READ_CORRUPT, None, REASON_UNREADABLE",
         "    except OSError:\n        return READ_MISSING, None, None"),
    ])
    def test_removing_a_defence_turns_the_scenario_red(self, tmp_path, label, scenario, old, new):
        mod = load_mutant(STORE_REL, old, new, name=f"store_mutant_{label}")
        try:
            try:
                ok = scenario(mod, tmp_path)
            except Exception:                  # 防線被拿掉後連場景本身都炸＝同樣是「紅」
                ok = False
            assert ok is False, label
        finally:
            drop_mutant(f"store_mutant_{label}")


def test_the_cache_schema_version_is_pinned_to_the_split_layout():
    """中繼檔 schema 版本號釘死（/2＝原文另存、中繼檔不含 body_text）；改版必須同步改讀取層與發布登記，不得無聲漂移。"""
    assert store.SCHEMA_FMTQIK_CACHE == "official-twse-fmtqik-cache/2"



# ═════════════════════ STK-TWSE-OPENAPI-AUTO PR1（G10）：claim 端點範圍、日檔 write-once、顯名檔讀取 ═════════════════════
from src.data.stock.official_cache_store import (  # noqa: E402
    CLAIM_ENDPOINT_DEFAULT, NOTICE_FILENAME, read_notice_text, write_bytes_once,
)


class TestClaimEndpointScope:
    def test_the_default_scope_keeps_the_old_claim_filename_verbatim(self, tmp_path):
        """預設值＝舊行為：不傳 endpoint 的呼叫端，claim 檔名與先前逐字相同（既有簽章／前綴斷言不動）。"""
        assert CLAIM_ENDPOINT_DEFAULT == "fmtqik"
        p = store._claim_path("2030-03-05", tmp_path)
        key = p.name.split("_claim_")[1].rsplit("_", 1)[0]
        assert p.name == f".official_twse_fmtqik_claim_{key}_2030-03-05"
        assert store._claim_path("2030-03-05", tmp_path, "fmtqik") == p

    def test_another_scope_gets_its_own_claim_file_and_does_not_block_the_default_scope(self, tmp_path):
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is True
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is False       # 同範圍第二次仍被擋
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True                              # 預設範圍不受影響
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is False
        names = sorted(p.name for p in store.CLAIM_DIR.iterdir())
        assert len(names) == 2 and names[0].startswith(".official_twse_fmtqik_claim_") and names[1].startswith(".official_twse_mi5mins_claim_")

    def test_release_is_scoped_too(self, tmp_path):
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is True
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True
        release_taipei_day_claim("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins")
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is True          # 已釋放
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is False                              # 預設範圍沒被連帶釋放
        release_taipei_day_claim("2030-03-05", cache_dir=tmp_path)                                      # 不帶參數＝只釋放預設範圍
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True
        assert claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is False

    @pytest.mark.parametrize("bad", ["", "A", "mi5-mins", "mi5mins/../x", "x" * 33, None, 5, "mi_5mins", "mi5 mins"])
    def test_a_bad_scope_is_rejected_before_touching_the_filesystem(self, tmp_path, bad):
        with pytest.raises(ValueError):
            claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint=bad)                           # type: ignore[arg-type]
        assert not store.CLAIM_DIR.exists() or list(store.CLAIM_DIR.iterdir()) == []


class TestWriteBytesOnce:
    def test_creates_the_file_verbatim_and_leaves_no_tmp(self, tmp_path):
        data = b'[\r\n {"a": 1.50}\r\n]\r\n'
        assert write_bytes_once(data, "twse_x.snapshot.2030-03-05.body.json", cache_dir=tmp_path) is True
        assert (tmp_path / "twse_x.snapshot.2030-03-05.body.json").read_bytes() == data
        assert sorted(p.name for p in tmp_path.iterdir()) == ["twse_x.snapshot.2030-03-05.body.json"]

    def test_an_existing_file_is_never_overwritten_even_with_different_or_identical_bytes(self, tmp_path):
        name = "twse_x.snapshot.2030-03-05.body.json"
        assert write_bytes_once(b"first", name, cache_dir=tmp_path) is True
        assert write_bytes_once(b"second", name, cache_dir=tmp_path) is False
        assert write_bytes_once(b"first", name, cache_dir=tmp_path) is False
        assert (tmp_path / name).read_bytes() == b"first"
        assert _tmp_files(tmp_path) == [] and sorted(p.name for p in tmp_path.iterdir()) == [name]

    def test_a_different_day_is_a_different_file(self, tmp_path):
        assert write_bytes_once(b"a", "twse_x.snapshot.2030-03-05.body.json", cache_dir=tmp_path) is True
        assert write_bytes_once(b"b", "twse_x.snapshot.2030-03-06.body.json", cache_dir=tmp_path) is True

    def test_a_pre_existing_file_not_written_by_us_is_also_left_alone(self, tmp_path):
        (tmp_path / "twse_x.snapshot.2030-03-05.body.json").write_bytes(b"manual")
        assert write_bytes_once(b"ours", "twse_x.snapshot.2030-03-05.body.json", cache_dir=tmp_path) is False
        assert (tmp_path / "twse_x.snapshot.2030-03-05.body.json").read_bytes() == b"manual"

    def test_os_errors_raise_and_leave_no_tmp_and_no_target(self, tmp_path, monkeypatch):
        def boom(*a, **k):
            raise PermissionError("fake")
        monkeypatch.setattr(os, "link", boom)
        with pytest.raises(OSError):
            write_bytes_once(b"x", "twse_x.snapshot.2030-03-05.body.json", cache_dir=tmp_path)
        assert sorted(p.name for p in tmp_path.iterdir()) == []

    @pytest.mark.parametrize("bad_name", ["../x.json", "a/b.json", "x.txt", "", ".hidden.json"])
    def test_a_bad_filename_is_rejected(self, tmp_path, bad_name):
        with pytest.raises(ValueError):
            write_bytes_once(b"x", bad_name, cache_dir=tmp_path)

    def test_non_bytes_is_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            write_bytes_once("text", "twse_x.snapshot.2030-03-05.body.json", cache_dir=tmp_path)       # type: ignore[arg-type]


class TestReadNoticeText:
    def test_returns_the_text_or_none_never_raises(self, tmp_path):
        assert read_notice_text(cache_dir=tmp_path) is None                                            # 缺檔
        (tmp_path / NOTICE_FILENAME).write_text("# 顯名\n", encoding="utf-8")
        assert read_notice_text(cache_dir=tmp_path) == "# 顯名\n"
        (tmp_path / NOTICE_FILENAME).write_bytes(b"\xff\xfe\x00bad")
        assert read_notice_text(cache_dir=tmp_path) is None                                            # 非 UTF-8
        (tmp_path / NOTICE_FILENAME).unlink()
        (tmp_path / NOTICE_FILENAME).mkdir()
        assert read_notice_text(cache_dir=tmp_path) is None                                            # 讀不到（是目錄）

    def test_the_default_location_is_the_cache_dir_notice(self):
        assert NOTICE_FILENAME == "NOTICE.md"


def _claim_scope_scenario(mod, tmp_path) -> bool:
    mod.CLAIM_DIR = tmp_path / "claims"
    return (mod.claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is True
            and mod.claim_taipei_day("2030-03-05", cache_dir=tmp_path) is True
            and mod.claim_taipei_day("2030-03-05", cache_dir=tmp_path, endpoint="mi5mins") is False)


def _claim_default_name_scenario(mod, tmp_path) -> bool:
    mod.CLAIM_DIR = tmp_path / "claims"
    return mod._claim_path("2030-03-05", tmp_path).name.startswith(".official_twse_fmtqik_claim_")


def _write_once_scenario(mod, tmp_path) -> bool:
    name = "twse_x.snapshot.2030-03-05.body.json"
    return (mod.write_bytes_once(b"first", name, cache_dir=tmp_path) is True
            and mod.write_bytes_once(b"second", name, cache_dir=tmp_path) is False
            and (tmp_path / name).read_bytes() == b"first" and _tmp_files(tmp_path) == [])


class TestStoreG10Mutations:
    @pytest.mark.parametrize("scenario", [_claim_scope_scenario, _claim_default_name_scenario, _write_once_scenario])
    def test_the_real_module_passes_every_scenario(self, tmp_path, scenario):
        assert scenario(store, tmp_path) is True

    @pytest.mark.parametrize("label,scenario,old,new", [
        ("claim_scope_ignored", _claim_scope_scenario, '    return root / f".official_twse_{endpoint}_claim_{key}_{taipei_day}"',
         '    return root / f".official_twse_fmtqik_claim_{key}_{taipei_day}"'),
        ("default_claim_name_changed", _claim_default_name_scenario, "CLAIM_ENDPOINT_DEFAULT = \"fmtqik\"", "CLAIM_ENDPOINT_DEFAULT = \"all\""),
        ("write_once_overwrites", _write_once_scenario, "            os.link(tmp_name, str(target))\n", "            os.replace(tmp_name, str(target))\n"),
        ("write_once_not_atomic_direct_write", _write_once_scenario, "            os.link(tmp_name, str(target))\n", "            target.write_bytes(bytes(data))\n"),
        ("write_once_exists_reported_as_created", _write_once_scenario, "        except FileExistsError:\n            return False\n",
         "        except FileExistsError:\n            return True\n"),
    ])
    def test_removing_a_defence_turns_the_scenario_red(self, tmp_path, label, scenario, old, new):
        mod = load_mutant(STORE_REL, old, new, name=f"store_g10_mutant_{label}")
        try:
            try:
                ok = scenario(mod, tmp_path)
            except Exception:
                ok = False
            assert ok is False, label
        finally:
            drop_mutant(f"store_g10_mutant_{label}")

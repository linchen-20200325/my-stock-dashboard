"""11755 CSV 記憶體單次取數（Draft 骨架）：單次 GET、先占額、失敗皆消耗不重試、帳本不可用 fail-closed、零寫檔。不連網。"""
from __future__ import annotations

import ast
import builtins
import os
import pathlib
import tempfile
from datetime import date, datetime, timedelta, timezone

import pytest

from shared import mi5mins_source_switch as SW
from shared.trading_days import CalendarSets
from src.services import official_twse_mi5mins_csv_inmemory as M

ROOT = pathlib.Path(__file__).resolve().parents[1]
REL = "src/services/official_twse_mi5mins_csv_inmemory.py"
TZ = timezone(timedelta(hours=8))
THU = datetime(2026, 12, 10, 17, 30, tzinfo=TZ)          # 2026-12-10 週四，收盤後
GOOD = ("日期,開盤指數,最高指數,最低指數,收盤指數\n1151208,22000.00,22100.50,21900.10,22050.25\n"
        "1151209,22050.25,22200.00,22000.00,\"22,150.00\"\n1151210,22150.00,22300.00,22100.00,22250.00\n").encode("utf-8")


def _cal(closed=(), trading=(), unclassified=(), years=(2026,)):
    return lambda: CalendarSets(frozenset(closed), frozenset(trading), frozenset(unclassified), frozenset(years))


_NOSCOPE = object()


class FakeLedger:
    def __init__(self, claim=M.CLAIMED, claim_exc=None, record_exc=None, scope=M.LEDGER_SCOPE_SYSTEM_WIDE):
        self.claim_result, self.claim_exc, self.record_exc = claim, claim_exc, record_exc
        if scope is not _NOSCOPE:
            self.scope = scope
        self.claims, self.records = [], []

    def claim(self, day):
        self.claims.append(day)
        if self.claim_exc:
            raise self.claim_exc
        return self.claim_result

    def record(self, day, outcome):
        self.records.append((day, outcome))
        if self.record_exc:
            raise self.record_exc


class FakeFetch:
    def __init__(self, status=200, body=GOOD, exc=None):
        self.status, self.body, self.exc, self.urls = status, body, exc, []

    def __call__(self, url):
        self.urls.append(url)
        if self.exc:
            raise self.exc
        return self.status, self.body


@pytest.fixture
def default_flag():
    """標記：此測試要看模組旗標的出貨預設（False），不被 autouse 打開。"""


@pytest.fixture(autouse=True)
def _flag_on(request, monkeypatch):
    if "default_flag" not in request.fixturenames:
        monkeypatch.setattr(SW, "MI5MINS_CSV_ENABLED", True)


def _run(*, ledger=None, calendar=None, fetch=None, now=THU):
    return M.run_mi5mins_csv_once(now=now, ledger=ledger if ledger is not None else FakeLedger(),
                                  calendar=calendar if calendar is not None else _cal(), fetch_csv=fetch)


# ── 開關／互斥 ──
def test_flag_default_off_and_disabled_touches_nothing(default_flag):
    assert SW.MI5MINS_CSV_ENABLED is False
    led, f = FakeLedger(), FakeFetch()
    r = M.run_mi5mins_csv_once(now=THU, ledger=led, calendar=_cal(), fetch_csv=f)
    assert r.status == M.S_DISABLED and not r.attempted and led.claims == [] and f.urls == []


@pytest.mark.parametrize("val", [False, None, 1, "true", 0])
def test_only_literal_true_enables(val, monkeypatch, default_flag):
    monkeypatch.setattr(SW, "MI5MINS_CSV_ENABLED", val)
    led, f = FakeLedger(), FakeFetch()
    r = M.run_mi5mins_csv_once(now=THU, ledger=led, calendar=_cal(), fetch_csv=f)
    assert r.status == M.S_DISABLED and f.urls == []


def test_url_is_exact_registered_value():
    assert M.MI5MINS_CSV_URL == "https://www.twse.com.tw/indicesReport/MI_5MINS_HIST?response=open_data"


# ── 不 GET 的所有閘 ──
def test_naive_now_raises():
    with pytest.raises(ValueError):
        _run(now=datetime(2026, 12, 10, 18, 0), fetch=FakeFetch())


def test_before_publish_hour_no_claim_no_get():
    led, f = FakeLedger(), FakeFetch()
    r = _run(ledger=led, fetch=f, now=datetime(2026, 12, 10, 16, 59, tzinfo=TZ))
    assert r.status == M.S_NOT_YET_PUBLISHED and led.claims == [] and f.urls == []


@pytest.mark.parametrize("label,cal,status", [
    ("none", None, M.S_CALENDAR_UNAVAILABLE),
    ("raises", lambda: (_ for _ in ()).throw(RuntimeError("boom")), M.S_CALENDAR_UNAVAILABLE),
    ("closed_listed", _cal(closed=[date(2026, 12, 10)]), M.S_NOT_TRADING_DAY),
    ("year_not_covered", _cal(years=(2025,)), M.S_CALENDAR_UNDETERMINED),
    ("unclassified", _cal(unclassified=[date(2026, 12, 10)]), M.S_CALENDAR_UNDETERMINED),
])
def test_calendar_gate_blocks_before_claim(label, cal, status):
    led, f = FakeLedger(), FakeFetch()
    r = M.run_mi5mins_csv_once(now=THU, ledger=led, calendar=cal, fetch_csv=f)
    assert r.status == status and led.claims == [] and f.urls == [] and not r.attempted


def test_weekend_is_closed():
    sat = datetime(2026, 12, 12, 18, 0, tzinfo=TZ)
    led, f = FakeLedger(), FakeFetch()
    assert _run(ledger=led, fetch=f, now=sat).status == M.S_NOT_TRADING_DAY and f.urls == []


@pytest.mark.parametrize("kw", [dict(ledger=None), dict(fetch=None)])
def test_missing_injection_is_fail_closed(kw):
    led = None if "ledger" in kw else FakeLedger()
    f = None if "fetch" in kw else FakeFetch()
    r = M.run_mi5mins_csv_once(now=THU, ledger=led, calendar=_cal(), fetch_csv=f)
    assert r.status == M.S_LEDGER_UNAVAILABLE and not r.attempted


@pytest.mark.parametrize("led", [FakeLedger(claim=M.UNAVAILABLE), FakeLedger(claim="weird"), FakeLedger(claim=None),
                                 FakeLedger(claim_exc=OSError("db down"))])
def test_ledger_unavailable_or_garbage_never_gets(led):
    f = FakeFetch()
    r = _run(ledger=led, fetch=f)
    assert r.status == M.S_LEDGER_UNAVAILABLE and f.urls == [] and not r.attempted and led.records == []


def test_already_claimed_never_gets():
    f = FakeFetch()
    r = _run(ledger=FakeLedger(claim=M.ALREADY), fetch=f)
    assert r.status == M.S_ALREADY_CLAIMED and f.urls == []


# ── 單次 GET、消耗、不重試 ──
def test_success_one_get_rows_in_memory_ledger_gets_only_code():
    led, f = FakeLedger(), FakeFetch()
    r = _run(ledger=led, fetch=f)
    assert r.status == M.S_OK and r.attempted and f.urls == [M.MI5MINS_CSV_URL]
    assert r.as_of == date(2026, 12, 10) and len(r.rows) == 3 and r.rows[1].close_points == 22150.0
    assert led.claims == ["2026-12-10"] and led.records == [("2026-12-10", "ok")]
    assert all(o in M.LEDGER_OUTCOMES for _, o in led.records)


@pytest.mark.parametrize("label,fetch,status", [
    ("exception", FakeFetch(exc=TimeoutError("t")), M.S_FETCH_FAILED),
    ("http500", FakeFetch(status=500), M.S_HTTP_REJECTED),
    ("http403", FakeFetch(status=403), M.S_HTTP_REJECTED),
    ("http301", FakeFetch(status=301), M.S_HTTP_REJECTED),
    ("empty", FakeFetch(body=b""), M.S_NO_DATA),
    ("header_only", FakeFetch(body="日期,開盤指數,最高指數,最低指數,收盤指數\n".encode()), M.S_NO_DATA),
    ("garbage", FakeFetch(body=b"<html>"), M.S_HEADER_MISMATCH),
])
def test_every_failure_consumes_once_and_never_retries(label, fetch, status):
    led = FakeLedger()
    r = _run(ledger=led, fetch=fetch)
    assert r.status == status and r.attempted and len(fetch.urls) == 1 and r.rows == ()
    assert led.records == [("2026-12-10", status)]
    # 同日第二次呼叫：帳本已占 → 不再 GET
    led2 = FakeLedger(claim=M.ALREADY)
    _run(ledger=led2, fetch=fetch)
    assert len(fetch.urls) == 1


def test_record_failure_is_ignored_and_no_second_get():
    led, f = FakeLedger(record_exc=OSError("x")), FakeFetch()
    r = _run(ledger=led, fetch=f)
    assert r.status == M.S_OK and len(f.urls) == 1


# ── 解析：全有或全無 ──
H = "日期,開盤指數,最高指數,最低指數,收盤指數\n"
TODAY = date(2026, 12, 10)


@pytest.mark.parametrize("label,body", [
    ("wrong_header", "date,open,high,low,close\n1151210,1,2,1,1\n"),
    ("non_utf8", b"\xff\xfe\x00bad"),
    ("short_row", H + "1151210,1,2,1\n"),
    ("bad_date_len", H + "115121,1,2,1,1\n"),
    ("bad_date_value", H + "1151332,1,2,1,1\n"),
    ("non_digit_date", H + "11512１０,1,2,1,1\n"),
    ("future_date", H + "1151211,1,2,1,1\n"),
    ("weekend", H + "1151212,1,2,1,1\n"),
    ("not_increasing", H + "1151209,1,2,1,1\n1151209,1,2,1,1\n"),
    ("decreasing", H + "1151210,1,2,1,1\n1151209,1,2,1,1\n"),
    ("zero", H + "1151210,0,2,1,1\n"),
    ("negative", H + "1151210,-1,2,1,1\n"),
    ("nan", H + "1151210,nan,2,1,1\n"),
    ("inf", H + "1151210,1,inf,1,1\n"),
    ("text_num", H + "1151210,abc,2,1,1\n"),
    ("high_lt_low", H + "1151210,1,1,2,1\n"),
    ("open_outside", H + "1151210,3,2,1,1\n"),
    ("close_outside", H + "1151210,1,2,1,3\n"),
    ("one_bad_row_poisons_all", H + "1151209,1,2,1,1\n1151210,x,2,1,1\n"),
])
def test_parser_rejects_whole_file(label, body):
    raw = body if isinstance(body, bytes) else body.encode("utf-8")
    want = {"wrong_header": M.S_HEADER_MISMATCH, "non_utf8": M.S_ENCODING_INVALID, "high_lt_low": M.S_OHLC_INCONSISTENT,
            "open_outside": M.S_OHLC_INCONSISTENT, "close_outside": M.S_OHLC_INCONSISTENT}.get(label, M.S_ROW_INVALID)
    assert M.parse_csv_in_memory(raw, today=TODAY) == (want, ())


def test_parser_non_bytes_and_bom():
    assert M.parse_csv_in_memory("x", today=TODAY)[0] == M.S_ENCODING_INVALID
    assert M.parse_csv_in_memory(None, today=TODAY)[0] == M.S_ENCODING_INVALID
    assert M.parse_csv_in_memory(b"\xef\xbb\xbf" + GOOD, today=TODAY)[0] == M.S_OK


# ── 零寫檔（執行期）＋ 靜態守衛 ──
def test_run_performs_no_file_or_temp_io(monkeypatch):
    def _boom(*a, **k):
        raise AssertionError("file I/O attempted")
    monkeypatch.setattr(builtins, "open", _boom)
    monkeypatch.setattr(pathlib.Path, "write_text", _boom)
    monkeypatch.setattr(pathlib.Path, "write_bytes", _boom)
    monkeypatch.setattr(pathlib.Path, "open", _boom)
    monkeypatch.setattr(os, "open", _boom)
    monkeypatch.setattr(tempfile, "mkstemp", _boom)
    monkeypatch.setattr(tempfile, "NamedTemporaryFile", _boom)
    assert _run(ledger=FakeLedger(), fetch=FakeFetch()).status == M.S_OK
    assert _run(ledger=FakeLedger(), fetch=FakeFetch(status=500)).status == M.S_HTTP_REJECTED


def _tree():
    return ast.parse((ROOT / REL).read_text(encoding="utf-8"))


def test_imports_are_a_tiny_allowlist():
    mods = set()
    for n in ast.walk(_tree()):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add(n.module or "")
    assert mods <= {"__future__", "csv", "io", "math", "dataclasses", "datetime", "typing",
                    "re", "shared", "shared.trading_days"}, mods


def test_no_io_logging_or_network_calls_in_source():
    banned_names = {"open", "print", "exec", "eval", "__import__", "input"}
    banned_attrs = {"write", "write_text", "write_bytes", "open", "mkdir", "unlink", "replace", "rename", "dump", "dumps",
                    "get", "post", "request", "urlopen", "connect", "sleep", "system", "popen"}
    for n in ast.walk(_tree()):
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name):
                assert n.func.id not in banned_names, n.func.id
            elif isinstance(n.func, ast.Attribute):
                assert n.func.attr not in banned_attrs, n.func.attr


def test_exactly_one_fetch_call_site_and_no_loop_around_it():
    tree = _tree()
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "run_mi5mins_csv_once")
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "fetch_csv"]
    assert len(calls) == 1
    assert not [n for n in ast.walk(fn) if isinstance(n, (ast.For, ast.While, ast.AsyncFor, ast.Lambda, ast.ListComp))]
    assert not [n for n in ast.walk(fn) if isinstance(n, ast.keyword) and n.arg in {"retries", "retry", "max_retries"}]


def test_module_not_exported_via_barrel_nor_wired_into_cli_or_workflows():
    for rel in ("src/services/__init__.py", "scripts/update_official_twse_cache.py"):
        assert "official_twse_mi5mins_csv_inmemory" not in (ROOT / rel).read_text(encoding="utf-8")
    for wf in (ROOT / ".github/workflows").glob("*.yml"):
        assert "official_twse_mi5mins_csv_inmemory" not in wf.read_text(encoding="utf-8"), wf.name


# ── 雙側互斥：11755 的 production caller 淨數恆＝1（旗標關＝僅舊 OpenAPI、旗標開＝僅 CSV）──
from src.services import official_twse_mi5mins_cache_producer as OLD

MONDAY_AFTER_CLOSE = datetime(2026, 12, 7, 18, 0, tzinfo=TZ)


def _old_active(tmp_path) -> bool:
    """舊路徑是否「有效」（沒被互斥拒絕）；以 dry_run 避免任何 GET／寫檔。"""
    r = OLD.run_mi5mins_cache_update(now=MONDAY_AFTER_CLOSE, cache_dir=tmp_path, dry_run=True,
                                     fetch=lambda *_: (_ for _ in ()).throw(AssertionError("GET")), notice_text="")
    return r.status != OLD.STATUS_SUPERSEDED_BY_CSV


def _csv_active() -> bool:
    f, led = FakeFetch(), FakeLedger()
    r = M.run_mi5mins_csv_once(now=MONDAY_AFTER_CLOSE, ledger=led, calendar=_cal(), fetch_csv=f)
    return r.status != M.S_DISABLED


@pytest.mark.parametrize("flag,old_on,csv_on", [(False, True, False), (True, False, True)])
def test_exactly_one_11755_caller_is_active(flag, old_on, csv_on, monkeypatch, tmp_path):
    monkeypatch.setattr(SW, "MI5MINS_CSV_ENABLED", flag)
    assert (_old_active(tmp_path), _csv_active()) == (old_on, csv_on)
    assert int(_old_active(tmp_path)) + int(_csv_active()) == 1


def test_old_path_refuses_before_any_ledger_or_get_when_csv_on(monkeypatch, tmp_path):
    monkeypatch.setattr(SW, "MI5MINS_CSV_ENABLED", True)
    calls = []
    r = OLD.run_mi5mins_cache_update(now=MONDAY_AFTER_CLOSE, cache_dir=tmp_path, fetch=lambda *a: calls.append(a),
                                     notice_text="x")
    assert r.status == OLD.STATUS_SUPERSEDED_BY_CSV and r.exit_code == 2 and not r.attempted
    assert calls == [] and list(tmp_path.iterdir()) == []


def test_old_status_and_exit_tables_unchanged_by_the_interlock():
    assert OLD.STATUS_SUPERSEDED_BY_CSV not in OLD.EXIT_CODE_BY_STATUS     # 未登錄＝預設 fail-closed（2）


# ═══ 本輪退修 R1–R11（AI2／G1／O1／P1）═══
# R1：帳本範圍宣告
@pytest.mark.parametrize("scope", [_NOSCOPE, None, "local", "per_runner", "", "twse_11755_system_wide_cross_project ", 123, b"x",
                                   ["twse_11755_system_wide_cross_project"]])
def test_r1_ledger_without_exact_system_wide_scope_never_claims_or_gets(scope):
    led, f = FakeLedger(scope=scope), FakeFetch()
    r = _run(ledger=led, fetch=f)
    assert r.status == M.S_LEDGER_UNAVAILABLE and led.claims == [] and f.urls == [] and not r.attempted and led.records == []


def test_r1_scope_constant_value_is_pinned():
    assert M.LEDGER_SCOPE_SYSTEM_WIDE == "twse_11755_system_wide_cross_project"


# R2：禁止單機鎖／檔案認領後端
def test_r2_banned_backends_not_imported_or_named():
    tree = _tree()
    imported = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imported |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            imported.add(n.module or "")
            imported |= {a.name for a in n.names}
    banned = {"src.data.stock.official_cache_store", "official_cache_store", "claim_taipei_day", "fcntl", "msvcrt", "sqlite3",
              "tempfile", "filelock", "os"}
    assert not imported & banned, imported & banned
    used = {ast.unparse(n) for n in ast.walk(tree) if isinstance(n, (ast.Name, ast.Attribute))}
    assert not used & {"os", "os.open", "fcntl", "msvcrt", "sqlite3", "tempfile", "filelock", "claim_taipei_day", "O_EXCL", "os.O_EXCL"}
    assert "claim_taipei_day" in (ast.get_docstring(tree) or "")      # 明文列為「不得作本帳本後端」


# R6：嚴格 ASCII 數字
@pytest.mark.parametrize("raw", ["1_000.5", "1e3", "1E3", " 100.5", "100.5 ", "+100.5", "-100.5", "１００.５", "100．5", "1,23,456", "1,2345",
                                 ",100", "100,", "1,000,", ".5", "5.", "1.2.3", "0x10", "inf", "nan", "٣٠٠", "1 000"])
def test_r6_num_rejects_non_strict_ascii(raw):
    assert M._num(raw) is None


@pytest.mark.parametrize("raw,val", [("100", 100.0), ("100.50", 100.5), ("1,000", 1000.0), ("22,150.25", 22150.25), ("1,234,567.8", 1234567.8)])
def test_r6_num_accepts_strict_forms(raw, val):
    assert M._num(raw) == val


# R7／R11：休市表驅動的日期列驗證
CAL26 = CalendarSets(frozenset({date(2026, 12, 9)}), frozenset({date(2026, 12, 12)}), frozenset(), frozenset({2026}))


def _csv(*rows):
    return (H + "\n".join(rows) + "\n").encode("utf-8")


def test_r7_row_on_closed_day_is_row_invalid_when_year_covered():
    body = _csv("1151208,1,2,1,1", "1151209,1,2,1,1", "1151210,1,2,1,1")      # 12/09 在 closed
    assert M.parse_csv_in_memory(body, today=TODAY, calendar=CAL26) == (M.S_ROW_INVALID, ())
    assert M.parse_csv_in_memory(body, today=TODAY)[0] == M.S_OK          # 未注入表＝不判（不猜）


def test_r7_year_not_covered_is_not_judged_as_closed():
    cal = CalendarSets(frozenset({date(2026, 12, 9)}), frozenset(), frozenset(), frozenset({2025}))
    assert M.parse_csv_in_memory(_csv("1151209,1,2,1,1"), today=TODAY, calendar=cal)[0] == M.S_OK


def test_r11_weekend_row_valid_only_when_in_trading_set():
    sat = _csv("1151212,1,2,1,1")                                        # 2026-12-12 週六（補班交易日）
    today = date(2026, 12, 13)
    assert M.parse_csv_in_memory(sat, today=today, calendar=CAL26)[0] == M.S_OK
    other_sat = _csv("1151205,1,2,1,1")                                  # 12/05 週六、不在 trading
    assert M.parse_csv_in_memory(other_sat, today=today, calendar=CAL26)[0] == M.S_ROW_INVALID
    assert M.parse_csv_in_memory(sat, today=today)[0] == M.S_ROW_INVALID  # 未注入／未涵蓋年：週末仍拒
    cal25 = CalendarSets(frozenset(), frozenset({date(2026, 12, 12)}), frozenset(), frozenset({2025}))
    assert M.parse_csv_in_memory(sat, today=today, calendar=cal25)[0] == M.S_ROW_INVALID


# R8：as_of 落後
def test_r8_as_of_behind_is_recorded_and_rows_returned_in_memory_only():
    stale = _csv("1151207,1,2,1,1", "1151208,1,2,1,1")                    # 最新列 12/08 < 當日 12/10
    led, f = FakeLedger(), FakeFetch(body=stale)
    r = _run(ledger=led, fetch=f)
    assert r.status == M.S_AS_OF_BEHIND and r.attempted and r.as_of == date(2026, 12, 8) and len(r.rows) == 2
    assert led.records == [("2026-12-10", "as_of_behind")] and "as_of_behind" in M.LEDGER_OUTCOMES and len(f.urls) == 1


def test_r8_as_of_equal_today_is_ok():
    assert _run(fetch=FakeFetch()).status == M.S_OK


# R9：固定細分碼
def test_r9_invalid_codes_are_fixed_and_in_ledger_set():
    assert M.INVALID_CODES == {"encoding_invalid", "header_mismatch", "row_invalid", "ohlc_inconsistent"}
    assert M.INVALID_CODES <= M.LEDGER_OUTCOMES
    for code in M.INVALID_CODES:
        assert code.isascii() and code.replace("_", "").isalpha()


@pytest.mark.parametrize("body,code", [(b"\xff\xfe", M.S_ENCODING_INVALID), (b"a,b\n1,2\n", M.S_HEADER_MISMATCH),
                                        (_csv("bad,1,2,1,1"), M.S_ROW_INVALID), (_csv("1151210,1,1,2,1"), M.S_OHLC_INCONSISTENT)])
def test_r9_runner_records_the_specific_code_not_remote_text(body, code):
    led = FakeLedger()
    r = _run(ledger=led, fetch=FakeFetch(body=body))
    assert r.status == code and led.records == [("2026-12-10", code)]


# R10：沒有旗標覆寫參數；模組旗標關＝任何傳參組合都不 GET
def test_r10_public_signature_has_no_flag_override_param():
    import inspect
    names = set(inspect.signature(M.run_mi5mins_csv_once).parameters)
    assert names == {"now", "ledger", "calendar", "fetch_csv"}
    assert not any(k in n.lower() for n in names for k in ("enable", "flag", "force", "override", "switch", "dry"))
    fn = next(n for n in ast.walk(_tree()) if isinstance(n, ast.FunctionDef) and n.name == "run_mi5mins_csv_once")
    assert not fn.args.kwonlyargs[4:] and not fn.args.kwarg and not fn.args.vararg


def test_r10_flag_off_any_argument_combination_gets_zero(monkeypatch):
    monkeypatch.setattr(SW, "MI5MINS_CSV_ENABLED", False)
    for led in (None, FakeLedger(), FakeLedger(scope="x")):
        for cal in (None, _cal()):
            f = FakeFetch()
            r = M.run_mi5mins_csv_once(now=THU, ledger=led, calendar=cal, fetch_csv=f)
            assert r.status == M.S_DISABLED and f.urls == [] and not r.attempted
    with pytest.raises(TypeError):
        M.run_mi5mins_csv_once(now=THU, ledger=FakeLedger(), calendar=_cal(), fetch_csv=FakeFetch(), enabled=True)  # type: ignore[call-arg]


# R3：文件原位同步
def test_r3_docstring_states_scope_limits_and_no_stale_sentence():
    doc = ast.get_docstring(_tree()) or ""
    assert "另案請示" not in doc and "需修改其形狀鎖" not in doc
    for must in ("自我宣告不是證明", "不得宣稱已滿足全系統額度", "非公開跨機狀態", "twse_holiday_fetcher", "O_EXCL"):
        assert must in doc, must

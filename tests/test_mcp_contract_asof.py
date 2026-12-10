"""tests/test_mcp_contract_asof.py — MCP-CONTRACT-ASOF（mcp_server 對外輸出契約，加性）。

守的是 mcp_server/server.py 的「契約揭露」，不重測選股／評級邏輯，且**不改評分／篩選數值**：
  M1 fetched_at＋data_as_of／period／snapshot_period／sources（既有 as_of 名與語意不變）
  M2 stock_health.periods_behind／expected_period（對 latest_published_quarter；不擋評級）
  M3 screen_stocks.bear_filter_applied=False＋note（只揭露，不改篩選行為）
  M4 非法 factor／top_n fail-loud；top_n 夾 [1,300] 並揭露
  M5 forward_test_reconcile.status（ok／collecting／degraded）
  M6 error 字串去敏／截斷（URL query、token、金鑰樣式、路徑不外露）— 含負控
全程 monkeypatch 隔絕網路與快照。fastmcp 缺席（CI fast lane 只裝 requirements.txt）→ 以最小 FastMCP 替身載入
（tests/_mcp_server_loader），整檔在 CI 真的執行，不 skip。
"""
from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pytest

from tests._mcp_server_loader import fake_fastmcp_module, fastmcp_installed, load_server

server = load_server()

_TZ8 = __import__("datetime").timezone(__import__("datetime").timedelta(hours=8))
_ALL = ["pe_low", "eps_high", "shortage", "rs_leader", "trend"]
_DF = pd.DataFrame({"代碼": [f"{2300 + i}" for i in range(40)],
                    "名稱": ["x"] * 40,
                    "綜合分": [float(100 - i) for i in range(40)]})


@pytest.fixture
def screen_env(monkeypatch):
    import src.services.fundamental_screener_service as fss
    seen = {}

    def _fake(factors, **k):
        seen["factors"], seen["kw"] = factors, k
        return _DF.copy(), "原 note"
    monkeypatch.setattr(server, "_build_pe_name_maps", lambda: ({}, {}))
    monkeypatch.setattr(server, "_snapshot_period", lambda: {
        "roc_year": 115, "season": 2, "label": "115Q2",
        "quarter_end": "2026-06-30", "updated_at": "2026-09-18T10:36:56+00:00"})
    monkeypatch.setattr(fss, "get_ranked_picks", _fake)
    return seen


# ── M1 ──────────────────────────────────────────────────────────
def test_screen_provenance_fields_additive(screen_env):
    out = server._screen_stocks_impl(None, 5)
    assert out["ok"] is True
    assert out["as_of"] == out["fetched_at"]                 # as_of 名稱／語意不變（抓取時間）
    assert out["data_as_of"] == "2026-06-30" and out["period"] == "115Q2"
    assert out["snapshot_period"]["roc_year"] == 115 and out["snapshot_period"]["season"] == 2
    assert "fundamentals_snapshot" in out["sources"]


def test_screen_snapshot_unreadable_gives_null_not_fabricated(monkeypatch, screen_env):
    monkeypatch.setattr(server, "_snapshot_period", lambda: None)
    out = server._screen_stocks_impl(None, 5)
    assert out["data_as_of"] is None and out["period"] is None and out["snapshot_period"] is None


def test_snapshot_period_reader_none_on_failure(monkeypatch):
    import src.data.stock.fundamentals_snapshot_loader as L
    monkeypatch.setattr(L, "load_fundamentals_snapshot",
                        lambda: (_ for _ in ()).throw(FileNotFoundError("/a/b/c")))
    assert server._snapshot_period() is None


def test_snapshot_period_reader_ok(monkeypatch):
    import src.data.stock.fundamentals_snapshot_loader as L
    monkeypatch.setattr(L, "load_fundamentals_snapshot", lambda: (None, None, {
        "roc_year": 114, "season": 4, "updated_at": "2026-02-01T00:00:00+00:00"}))
    sp = server._snapshot_period()
    assert sp["label"] == "114Q4" and sp["quarter_end"] == "2025-12-31"


@pytest.mark.parametrize("ry,se,exp", [(115, 1, "2026-03-31"), (115, 2, "2026-06-30"),
                                       (115, 3, "2026-09-30"), (115, 4, "2026-12-31"),
                                       (115, 0, None), (115, 5, None), (115, True, None),
                                       ("x", 1, None), (None, 1, None)])
def test_quarter_end_iso(ry, se, exp):
    assert server._quarter_end_iso(ry, se) == exp


# ── M3 ──────────────────────────────────────────────────────────
def test_bear_filter_disclosed_and_behavior_unchanged(screen_env):
    out = server._screen_stocks_impl(None, 5)
    assert out["bear_filter_applied"] is False
    assert "空頭濾網" in out["bear_filter_note"] and "空頭濾網" in out["note"]
    assert "原 note" in out["note"]                          # 既有 note 保留
    assert "regime" not in screen_env["kw"]                  # 行為不變：仍不傳 regime


def test_golden_picks_identical_to_service_head(screen_env):
    """黃金對照：picks 與 service 回傳 head(N) 逐列相同（不改評分／排序／數值）。"""
    for n in (1, 5, 30, 40):
        out = server._screen_stocks_impl(["eps_high"], n)
        exp = server._df_to_records(_DF.head(n))
        assert out["picks"] == exp and out["count"] == len(exp)


# ── M4 ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("bad", [["bogus"], ["pe_low", "bogus"], [1], "pe_low", 5, {"a": 1}])
def test_invalid_factors_fail_loud(screen_env, bad):
    out = server._screen_stocks_impl(bad, 5)
    assert out["ok"] is False and out["valid_factors"] == _ALL and out["picks"] == []
    assert "factors" not in screen_env                       # 不呼叫選股


@pytest.mark.parametrize("empty", [None, [], ()])
def test_empty_factors_default_all(screen_env, empty):
    out = server._screen_stocks_impl(empty, 5)
    assert out["ok"] is True and out["factors"] == _ALL and screen_env["factors"] == _ALL


def test_factors_dedupe_and_order(screen_env):
    out = server._screen_stocks_impl(["trend", "pe_low", "trend"], 5)
    assert out["factors"] == ["pe_low", "trend"]


@pytest.mark.parametrize("req,applied,clamped", [(30, 30, False), (1, 1, False), (300, 300, False),
                                                 (0, 1, True), (-5, 1, True), (301, 300, True),
                                                 (10**9, 300, True), (7.9, 7, False)])
def test_top_n_clamped_and_disclosed(screen_env, req, applied, clamped):
    out = server._screen_stocks_impl(None, req)
    assert out["ok"] is True
    assert out["top_n_applied"] == applied and out["top_n_clamped"] is clamped
    assert out["count"] == min(applied, len(_DF))
    assert screen_env["kw"]["top_n"] == max(applied, 300)    # 傳給排名器的值與舊行為同（≥300）


@pytest.mark.parametrize("bad", [None, "abc", float("nan"), float("inf"), True, [], {}])
def test_top_n_non_finite_fail_loud(screen_env, bad):
    out = server._screen_stocks_impl(None, bad)
    assert out["ok"] is False and "top_n" in out["error"] and "factors" not in screen_env


# ── M5 ──────────────────────────────────────────────────────────
def _ft(monkeypatch, df, overall):
    import src.services.forward_test_service as fts
    monkeypatch.setattr(fts, "reconcile_all", lambda: (df, overall))


def test_forward_status_ok(monkeypatch):
    _ft(monkeypatch, pd.DataFrame({"cohort": ["2026-06-01"], "r": [np.float64(1.0)]}),
        {"n_cohorts": 1, "sheet_status": "ok"})
    out = server._forward_test_reconcile_impl()
    assert out["status"] == "ok" and out["fetched_at"] == out["as_of"]
    assert out["data_as_of"] is None                         # 不編造基準日


def test_forward_status_collecting(monkeypatch):
    _ft(monkeypatch, pd.DataFrame(), {"n_cohorts": 0, "note": "尚無", "sheet_status": ""})
    assert server._forward_test_reconcile_impl()["status"] == "collecting"


def test_forward_status_degraded_beats_collecting(monkeypatch):
    _ft(monkeypatch, pd.DataFrame(), {"n_cohorts": 0, "sheet_status": "error:HTTPError"})
    assert server._forward_test_reconcile_impl()["status"] == "degraded"


# ── M2 ──────────────────────────────────────────────────────────
def _health_env(monkeypatch, fin):
    import src.data.core.financial_statements_fetcher as ffs
    import src.services.financial_health_engine as fhe
    monkeypatch.setattr(ffs, "fetch_financial_statements",
                        lambda sid, token="", *, failed=None: fin)
    monkeypatch.setattr(fhe, "analyze_financial_health",
                        lambda k, sid, fd, **kw: {"business_model_dna": "D"})
    monkeypatch.setattr(fhe, "no_ai_overall_verdict",
                        lambda fd, fh: {"grade": "C", "score_pct": 50, "headline": "h", "comment": "c",
                                        "pass_items": [], "fail_items": ["x"]})


def test_stock_health_period_and_behind(monkeypatch):
    import datetime as dt

    import shared.macro_compute as mc
    _health_env(monkeypatch, {"_period_latest": "2026-06-30", "source": "FinMind:FinancialStatements",
                              "fetched_at": "2026-12-10T00:00:00+00:00"})
    monkeypatch.setattr(mc, "tw_now", lambda: dt.datetime(2026, 12, 10, 9, 0, tzinfo=_TZ8))
    out = server._stock_health_impl("2330")
    assert out["ok"] is True and out["period"] == "2026-06-30" == out["data_as_of"]
    assert out["expected_period"] == "115Q3" and out["periods_behind"] == 1
    assert out["sources"] == ["FinMind:FinancialStatements"]
    assert out["grade"] == "C" and out["score_pct"] == 50      # 不改評級


def test_stock_health_current_quarter_zero_behind(monkeypatch):
    import datetime as dt

    import shared.macro_compute as mc
    _health_env(monkeypatch, {"_period_latest": "2026-09-30"})
    monkeypatch.setattr(mc, "tw_now", lambda: dt.datetime(2026, 12, 10, 9, 0, tzinfo=_TZ8))
    assert server._stock_health_impl("2330")["periods_behind"] == 0


def test_stock_health_uses_taipei_date_not_host(monkeypatch):
    """台北 8/28 00:30（UTC 仍 8/27）→ Q2 法定截止 8/14＋緩衝 14 日已到；若誤用 UTC 日期會判 0 期落後。"""
    import datetime as dt

    import shared.macro_compute as mc
    _health_env(monkeypatch, {"_period_latest": "2026-03-31"})
    monkeypatch.setattr(mc, "tw_now", lambda: dt.datetime(2026, 8, 28, 0, 30, tzinfo=_TZ8))
    out = server._stock_health_impl("2330")
    assert out["expected_period"] == "115Q2" and out["periods_behind"] == 1


@pytest.mark.parametrize("period", [None, "", "not-a-date"])
def test_stock_health_unknown_period_null_not_blocked(monkeypatch, period):
    fin = {"source": "s"}
    if period is not None:
        fin["_period_latest"] = period
    _health_env(monkeypatch, fin)
    out = server._stock_health_impl("2330")
    assert out["ok"] is True and out["periods_behind"] is None and out["grade"] == "C"


# ── M6 去敏（含負控）────────────────────────────────────────────
_SECRETS = [
    "eyJhbGciOiJIUzI1NiJ9.abcdefghijkl.sigsigsigsig",
    "SECRETVALUE99abcdefghijklmnop",
    "abcdef0123456789abcdef0123456789",
    "sk-live_ABCDEFGHIJKLMNOPQRSTUVWX12",
    "hunter2pass",
]


def _no_leak(text: str):
    for s in _SECRETS:
        assert s not in text, f"洩漏：{s}"


def test_sanitize_url_query_token_stripped():
    t = ("HTTPError 401 for url: https://api.finmindtrade.com/api/v4/data?dataset=X"
         f"&token={_SECRETS[0]}&data_id=2330")
    r = server._sanitize_error(t)
    _no_leak(r)
    assert "api.finmindtrade.com" in r and "dataset=X" not in r and "data_id" not in r


@pytest.mark.parametrize("raw", [
    f"Authorization: Bearer {_SECRETS[3]}",
    f"api_key='{_SECRETS[1]}' failed",
    "password=hunter2pass&x=1",
    f"X-Api-Key: {_SECRETS[2]}",
    f"cookie=session{_SECRETS[1]}",
    f"jwt {_SECRETS[0]} expired",
    f"bare {_SECRETS[2]} hex",
])
def test_sanitize_secret_shapes(raw):
    _no_leak(server._sanitize_error(raw))


@pytest.mark.parametrize("path", ["/home/user/my-stock-dashboard/src/x.py", "C:\\Users\\bob\\x.py",
                                  "~/.config/a/b", "../../etc/passwd"])
def test_sanitize_paths(path):
    r = server._sanitize_error(f"FileNotFoundError: {path} missing")
    assert "<path>" in r and "bob" not in r and "my-stock-dashboard" not in r and "passwd" not in r


def test_sanitize_truncates_and_collapses_whitespace():
    r = server._sanitize_error("a\n\n  b " + "x" * 1000)
    assert "\n" not in r and len(r) <= server._ERR_MAX_LEN + 1


def test_sanitize_keeps_plain_chinese_message():
    assert server._sanitize_error("2330 財報失敗 quota 用罄") == "2330 財報失敗 quota 用罄"


def test_sanitize_unprintable():
    class B:
        def __str__(self):
            raise RuntimeError
    assert server._sanitize_error(B()) == "<unprintable error>"


def test_safe_exc_keeps_type_name():
    r = server._safe_exc(ValueError(f"bad token={_SECRETS[4]}"))
    assert r.startswith("ValueError: ") and _SECRETS[4] not in r


def test_stock_health_exception_sanitized(monkeypatch):
    import src.data.core.financial_statements_fetcher as ffs

    def _boom(*a, **k):
        raise RuntimeError(f"GET https://api.x.com/d?token={_SECRETS[0]} /srv/app/a/b.py")
    monkeypatch.setattr(ffs, "fetch_financial_statements", _boom)
    out = server._stock_health_impl("2330")
    assert out["ok"] is False
    _no_leak(out["error"])
    assert "/srv/app" not in out["error"]


def test_stock_health_failed_datasets_sanitized(monkeypatch):
    import src.data.core.financial_statements_fetcher as ffs

    def _f(sid, token="", *, failed=None):
        failed["FinancialStatements"] = f"HTTPError https://api.x.com/d?token={_SECRETS[0]}"
        return {"x": 1}
    monkeypatch.setattr(ffs, "fetch_financial_statements", _f)
    out = server._stock_health_impl("2330")
    assert out["ok"] is False
    _no_leak(out["error"])
    _no_leak(repr(out["failed_datasets"]))


def test_stock_health_fin_error_field_sanitized(monkeypatch):
    _health_env(monkeypatch, {"error": f"quota token={_SECRETS[4]} /a/b/c.py"})
    out = server._stock_health_impl("2330")
    assert out["ok"] is False and _SECRETS[4] not in out["error"] and "/a/b" not in out["error"]


def test_screen_exception_sanitized(monkeypatch):
    import src.services.fundamental_screener_service as fss
    monkeypatch.setattr(server, "_build_pe_name_maps", lambda: ({}, {}))
    monkeypatch.setattr(server, "_snapshot_period", lambda: None)

    def _boom(*a, **k):
        raise RuntimeError(f"https://h.com/x?api_key={_SECRETS[1]} C:\\data\\x.parquet")
    monkeypatch.setattr(fss, "get_ranked_picks", _boom)
    out = server._screen_stocks_impl(None, 5)
    assert out["ok"] is False
    _no_leak(out["error"])
    assert "C:\\data" not in out["error"]


def test_forward_exception_sanitized(monkeypatch):
    import src.services.forward_test_service as fts

    def _boom():
        raise RuntimeError(f"gspread https://sheets.googleapis.com/v4/x?key={_SECRETS[2]}")
    monkeypatch.setattr(fts, "reconcile_all", _boom)
    out = server._forward_test_reconcile_impl()
    assert out["ok"] is False
    _no_leak(out["error"])


def test_no_raw_exception_str_in_error_fields_ast():
    """守衛：server.py 任何 `"error": ...` 不得直接放 str(e)／f"{e}"（必經 _safe_exc／_sanitize_error）。"""
    import ast
    src = inspect.getsource(server)
    tree = ast.parse(src)
    bad = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "error":
                    txt = ast.unparse(v)
                    if "_safe_exc" in txt or "_sanitize_error" in txt or isinstance(v, ast.Constant):
                        continue
                    bad.append(txt)
    assert not bad, bad


# ── M6 退修(G1 7580231296)：新增漏洞類別的負控（範例字串皆為構造的假值）──────────
_FAKE_TOKEN = "abcDEF123456"
_FAKE_KEY = "SECRET123456"


@pytest.mark.parametrize("raw", [
    "{'token':'" + _FAKE_TOKEN + "'}",
    '{"token": "' + _FAKE_TOKEN + '"}',
    "{'api_key': '" + _FAKE_KEY + "', 'x': 1}",
    '"password":"' + _FAKE_KEY + '"',
])
def test_sanitize_quoted_key_value(raw):
    r = server._sanitize_error(raw)
    assert _FAKE_TOKEN not in r and _FAKE_KEY not in r


_CONN = ("HTTPSConnectionPool(host='nas-relay.example.synology.me', port=8765): Max retries exceeded "
         "with url: /proxy?url={inner} (Caused by NewConnectionError('x'))")


@pytest.mark.parametrize("inner", [
    "https%3A%2F%2Fapi.example.com%2Fd%3Ftoken%3D" + _FAKE_TOKEN,          # 單層百分比編碼
    "https%253A%252F%252Fapi.example.com%252Fd%253Ftoken%253D" + _FAKE_TOKEN,  # 雙層編碼
    "https%3A%2F%2Fapi.example.com%2Fd%3Fapi_key%3D" + _FAKE_KEY,
])
def test_sanitize_requests_connection_error_shape(inner):
    r = server._sanitize_error(_CONN.format(inner=inner))
    assert "nas-relay" not in r and "synology" not in r and "8765" not in r   # 中繼站主機／埠不外露
    assert _FAKE_TOKEN not in r and _FAKE_KEY not in r and "%3D" not in r
    assert "Max retries exceeded" in r                                         # 錯誤類型脈絡保留


def test_sanitize_relative_url_with_query():
    r = server._sanitize_error("GET /api/v1/data?dataset=X&q=1 failed; also /x?y=1")
    assert "dataset=X" not in r and "y=1" not in r


def test_sanitize_cookie_whole_line():
    r = server._sanitize_error("Cookie: CONSENT=YES+cb; SOCS=CAI; sid=abc123\nnext line ok")
    assert "sid=abc123" not in r and "SOCS" not in r and "CONSENT" not in r and "next line ok" in r
    r2 = server._sanitize_error("headers {'Set-Cookie': 'a=b; sid=abc123; Path=/'} end")
    assert "sid=abc123" not in r2 and "end" in r2


@pytest.mark.parametrize("raw,leak", [
    ("connect 192.168.1.20:8765 refused", "192.168.1.20"),
    ("proxy 10.0.0.5 down", "10.0.0.5"),
    ("172.16.3.4 and 172.31.255.1", "172.16.3.4"),
    ("public 8.8.8.8:443 reset", "8.8.8.8"),
    ("mail bob@corp.example.com bounced", "bob@corp"),
])
def test_sanitize_ip_port_email(raw, leak):
    assert leak not in server._sanitize_error(raw)


def test_sanitize_does_not_overmask_plain_text():
    for t in ("2330 財報失敗 quota 用罄", "50% done", "ConnectionError: timed out",
              "version 1.2.3 build 172.15.0 ok", "ratio 3.14"):
        assert server._sanitize_error(t) == t


def test_sanitize_idempotent_on_connection_error():
    r = server._sanitize_error(_CONN.format(inner="https%3A%2F%2Fa.com%2Fd%3Ftoken%3D" + _FAKE_TOKEN))
    assert server._sanitize_error(r) == r


# ── 突變（M6 退修新增規則；各移除一條 → 對應負控必須被偵測）──────────────────
def test_mutation_pct_decode_removed_leaks():
    m = _mut("    for _ in range(2):\n        if not _RE_PCT.search(_t):\n            break\n        _t = _unquote(_t)\n", "")
    raw = "x url=https%3A%2F%2Fa.com%2Fd%3Fapi_key%3D" + _FAKE_KEY
    assert _FAKE_KEY in m._sanitize_error(raw)            # 突變體洩漏 → 上方負控有鑑別力
    assert _FAKE_KEY not in server._sanitize_error(raw)


def test_mutation_hostport_removed_leaks():
    m = _mut("    _t = _RE_HOSTPORT.sub(lambda m: f\"{m.group(1)}=<redacted>\", _t)\n", "")
    raw = "Pool(host='nas-relay.example.synology.me', port=8765)"
    assert "synology" in m._sanitize_error(raw)
    assert "synology" not in server._sanitize_error(raw)


def test_mutation_cookie_removed_leaks_second_pair():
    m = _mut("    _t = _RE_COOKIE.sub(lambda m: f\"{m.group(1)}=***\", _t)\n", "")
    raw = "Cookie: CONSENT=YES+cb; SOCS=CAI; sid=abc123"
    assert "sid=abc123" in m._sanitize_error(raw)
    assert "sid=abc123" not in server._sanitize_error(raw)


def test_mutation_quoted_key_regression_leaks():
    m = _mut('r"[\\"\']?\\s*[=:]\\s*[\\"\']?[^\\s\\"\',;&)}]+")', 'r"\\s*[=:]\\s*[\\"\']?[^\\s\\"\',;&)}]+")')
    raw = "{'token':'" + _FAKE_TOKEN + "'}"
    assert _FAKE_TOKEN in m._sanitize_error(raw)
    assert _FAKE_TOKEN not in server._sanitize_error(raw)


def test_mutation_relative_url_removed_leaks():
    m = _mut("    _t = _RE_REL_URL.sub(\"<path>\", _t)      # 須在 _RE_UNIX_PATH 之前:否則多段路徑先被吃掉、query 殘留\n", "")
    assert "dataset=X" in m._sanitize_error("GET /proxy?dataset=X failed")
    assert "dataset=X" not in server._sanitize_error("GET /proxy?dataset=X failed")


def test_mutation_ip_email_removed_leaks():
    m = _mut("    _t = _RE_IPV4_PORT.sub(\"<ip>\", _t)\n", "")
    assert "8.8.8.8:443" in m._sanitize_error("x 8.8.8.8:443 y")
    m2 = _mut("    _t = _RE_EMAIL.sub(\"<email>\", _t)\n", "")
    assert "bob@corp.example.com" in m2._sanitize_error("a bob@corp.example.com b")


# ── 突變：關鍵防線被拿掉就必須有測試紅 ───────────────────────────
def _exec_mutant(text: str):
    import sys
    import types
    mod = types.ModuleType("_mcp_mut")
    mod.__file__ = server.__file__
    sys.modules["_mcp_mut"] = mod
    _inject = not fastmcp_installed()          # CI:突變體原始碼 `from fastmcp import FastMCP` 需替身
    if _inject:
        sys.modules["fastmcp"] = fake_fastmcp_module()
    try:
        exec(compile(text, "_mcp_mut", "exec"), mod.__dict__)  # noqa: S102
    finally:
        sys.modules.pop("_mcp_mut", None)
        if _inject:
            sys.modules.pop("fastmcp", None)
    return mod


def _mut(old: str, new: str):
    src = inspect.getsource(server)
    assert src.count(old) == 1, (old, src.count(old))
    return _exec_mutant(src.replace(old, new))


def _patch_mutant(m, monkeypatch):
    import src.services.fundamental_screener_service as fss
    m._build_pe_name_maps = lambda: ({}, {})
    m._snapshot_period = lambda: None
    monkeypatch.setattr(fss, "get_ranked_picks", lambda f, **k: (_DF.copy(), ""))
    return m


def test_mutation_url_strip_removed_leaks_query():
    m = _mut("    _t = _RE_URL.sub(_url_to_host, _t)\n", "")
    r = m._sanitize_error("https://a.com/x?foo=1&zzz=plainvalue")
    assert "foo=1" in r                                   # 突變體洩漏 → 正式版測試(query 不得外露)有鑑別力
    assert "foo=1" not in server._sanitize_error("https://a.com/x?foo=1&zzz=plainvalue")


def test_mutation_kv_secret_removed_leaks_token():
    m = _mut("    _t = _RE_KV_SECRET.sub(lambda m: f\"{m.group(1)}=***\", _t)\n", "")
    assert "hunter2pass" in m._sanitize_error("password=hunter2pass")
    assert "hunter2pass" not in server._sanitize_error("password=hunter2pass")


def test_mutation_clamp_removed_detected(monkeypatch):
    m = _patch_mutant(_mut("_top = min(max(_req, _TOP_N_MIN), _TOP_N_MAX)", "_top = _req"), monkeypatch)
    assert m._screen_stocks_impl(None, 10**9)["top_n_applied"] == 10**9      # 突變體不夾
    assert server._screen_stocks_impl.__globals__["_TOP_N_MAX"] == 300


def test_mutation_bad_factor_fail_loud_removed_detected(monkeypatch):
    m = _patch_mutant(_mut("        if _bad:\n", "        if False:\n"), monkeypatch)
    assert m._screen_stocks_impl(["bogus"], 5)["ok"] is True                 # 突變體靜默吞非法 factor
    assert server._screen_stocks_impl(["bogus"], 5)["ok"] is False


def test_mutation_error_sanitize_bypassed_detected(monkeypatch):
    import src.data.core.financial_statements_fetcher as ffs
    m = _mut('f"{type(e).__name__}: {_sanitize_error(e)}"', 'f"{type(e).__name__}: {e}"')

    def _boom(*a, **k):
        raise RuntimeError("https://h.com/x?token=abcdefgh12345678")
    monkeypatch.setattr(ffs, "fetch_financial_statements", _boom)
    assert "token=abcdefgh12345678" in m._stock_health_impl("2330")["error"]
    assert "token=abcdefgh12345678" not in server._stock_health_impl("2330")["error"]


def test_mutation_status_degraded_removed_detected(monkeypatch):
    _ft(monkeypatch, pd.DataFrame(), {"n_cohorts": 0, "sheet_status": "error:X"})
    m = _mut('_status = "degraded" if _degraded else', '_status = "x" if False else')
    assert m._forward_test_reconcile_impl()["status"] == "collecting"
    assert server._forward_test_reconcile_impl()["status"] == "degraded"

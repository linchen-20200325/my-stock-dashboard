"""tests/test_etf_readhtml_pandas3.py — pandas 3 read_html 字串字面 HTML 失效修補＋SITCA 後綴完全比對＋元大端點斷路器。

背景（live 實 bug，G1 12-09 日誌）：requirements 允許 pandas<4，實裝 3.0.5；pandas 3.0 起 `read_html(str)`
一律把字串當路徑／URL → SITCA IN2211 抓取成功卻以 OSError「File name too long」解析失敗 → 費用率恆 None。
修補：4 處 `read_html(X.text)` → `read_html(io.StringIO(X.text))`。

守的是：
  A. 全 repo AST 守衛：`read_html` 首參必須是 `StringIO(...)`（再犯即紅）。
  B. SITCA 解析在 pandas 3 實際可用；帶字母後綴（00982A）只認完全相同代號，絕不取到 00982 的費用率。
  C. 元大官網備援 attempts=1＋行程內斷路器（連續 2 檔 3 URL 全敗→後續略過；成功重置；TTL 半開）。
  D. EndpointBreaker 單元（閾值／permanent／TTL／重置／thread-safe／入參驗證）。
  E. 突變：還原 StringIO／還原剝字母比對／拿掉斷路器 → 各自被偵測。
全程離線 fixture，不外連。
"""
from __future__ import annotations

import ast
import pathlib
import sys
import threading
import types

import pandas as pd
import pytest

import src.data.etf.etf_fetch as ef
from shared.endpoint_breaker import BREAKER, EndpointBreaker

ROOT = pathlib.Path(__file__).resolve().parent.parent


# ─────────────────────────── A. AST 守衛 ───────────────────────────
def _read_html_violations(src: str, filename: str = "<mem>") -> list[str]:
    bad = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call):
            f = n.func
            _name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
            if _name != "read_html":
                continue
            _a0 = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "io"), None)
            _ok = (isinstance(_a0, ast.Call)
                   and ((isinstance(_a0.func, ast.Attribute) and _a0.func.attr == "StringIO")
                        or (isinstance(_a0.func, ast.Name) and _a0.func.id == "StringIO")))
            if not _ok:
                bad.append(f"{filename}:{n.lineno}")
    return bad


def _scan_files():
    for base in ("src", "shared", "scripts", "mcp_server", "tools"):
        yield from (ROOT / base).rglob("*.py")
    yield from ROOT.glob("app*.py")


def test_no_read_html_with_raw_string_in_repo():
    bad = []
    for p in _scan_files():
        try:
            bad += _read_html_violations(p.read_text(encoding="utf-8"), str(p.relative_to(ROOT)))
        except SyntaxError:
            continue
    assert not bad, f"read_html 首參必須是 io.StringIO(...)（pandas 3 會把字串當路徑）：{bad}"


def test_ast_guard_detects_violations_negative_control():
    assert _read_html_violations("import pandas as pd\npd.read_html(r.text)\n")
    assert _read_html_violations("pd.read_html(html, flavor='lxml')\n")
    assert _read_html_violations("pd.read_html(io=resp.text)\n")
    assert not _read_html_violations("import io\npd.read_html(io.StringIO(r.text))\n")
    assert not _read_html_violations("pd.read_html(StringIO(h), flavor='lxml')\n")


@pytest.mark.skipif(int(pd.__version__.split(".")[0]) < 3, reason="僅 pandas>=3 才有字串字面 HTML 失效")
def test_root_cause_literal_html_string_breaks_on_pandas3():
    html = "<html><table><tr><th>代號</th><th>費用率</th></tr><tr><td>0050</td><td>0.32</td></tr></table>" + "<!--" + "x" * 400 + "-->"
    with pytest.raises((FileNotFoundError, OSError)):
        pd.read_html(html)
    import io
    assert pd.read_html(io.StringIO(html))[0].shape == (1, 2)


# ─────────────────────────── B. SITCA 解析 ───────────────────────────
def _sitca_html(rows):
    body = "".join(f"<tr><td>{c}</td><td>{n}</td><td>{r}</td></tr>" for c, n, r in rows)
    return ("<html><body><table><tr><th>ETF代號</th><th>名稱</th><th>總費用率(%)</th></tr>" + body
            + "</table><!--" + "pad" * 300 + "--></body></html>")


class _Resp:
    def __init__(self, text, status=200):
        self.text, self.status_code, self.encoding = text, status, "utf-8"


@pytest.fixture
def sitca(monkeypatch):
    import src.data.proxy.proxy_helper as px   # 不可 patch 套件本身（PEP562 轉發會被 monkeypatch 還原成真屬性＝汙染）

    state = {"html": None, "calls": 0}

    def _fu(url, **k):
        state["calls"] += 1
        return None if state["html"] is None else _Resp(state["html"])
    monkeypatch.setattr(px, "fetch_url", _fu)
    monkeypatch.setattr(ef, "_prov_log", lambda *a, **k: None)
    return state


_ROWS = [("0050", "元大台灣50", "0.32%"), ("00878", "國泰高股息", "0.25%"),
         ("00982", "某被動ETF", "0.99%"), ("00982A", "某主動ETF", "0.85%")]


@pytest.mark.parametrize("ticker,exp", [("0050", 0.0032), ("0050.TW", 0.0032), ("00878", 0.0025),
                                        ("00982", 0.0099), ("00982A", 0.0085), ("00982a", 0.0085)])
def test_sitca_parses_on_pandas3(sitca, ticker, exp):
    sitca["html"] = _sitca_html(_ROWS)
    assert ef.fetch_sitca_expense_ratio(ticker) == pytest.approx(exp)


def test_sitca_suffixed_ticker_never_matches_numeric_sibling(sitca):
    """負控：表內只有 00982（被動），查 00982A（主動）→ 必須 None，不可吃到 00982 的 0.99%。"""
    sitca["html"] = _sitca_html([("00982", "某被動ETF", "0.99%")])
    assert ef.fetch_sitca_expense_ratio("00982A") is None


def test_sitca_numeric_ticker_never_matches_suffixed_sibling(sitca):
    """負控：表內只有 00982A，查 00982 → None（不可取到主動式 00982A 的 0.85%）。"""
    sitca["html"] = _sitca_html([("00982A", "某主動ETF", "0.85%")])
    assert ef.fetch_sitca_expense_ratio("00982") is None


def test_sitca_leading_zero_tolerance_kept(sitca):
    """pandas 可能把 "0050" 讀成整數 50；既有的前導零容忍必須保留。"""
    sitca["html"] = _sitca_html([("50", "x", "0.32%")])
    assert ef.fetch_sitca_expense_ratio("0050") == pytest.approx(0.0032)


@pytest.mark.parametrize("ticker", ["", "ABC", "0050-X", "00982AB1", None])
def test_sitca_bad_ticker_shape_none_no_request(sitca, ticker):
    sitca["html"] = _sitca_html(_ROWS)
    assert ef.fetch_sitca_expense_ratio(ticker) is None and sitca["calls"] == 0


def test_sitca_http_failure_and_missing_row_none(sitca):
    sitca["html"] = None
    assert ef.fetch_sitca_expense_ratio("0050") is None
    sitca["html"] = _sitca_html([("1234", "x", "0.1%")])
    assert ef.fetch_sitca_expense_ratio("0050") is None


# ─────────────────────────── C. 元大斷路器 ───────────────────────────
@pytest.fixture
def yuanta(monkeypatch):
    import src.data.proxy.proxy_helper as px   # 不可 patch 套件本身（PEP562 轉發會被 monkeypatch 還原成真屬性＝汙染）
    BREAKER.reset()
    st = {"calls": [], "ok": False}

    def _fu(url, **k):
        st["calls"].append((url, k.get("attempts")))
        if st["ok"]:
            return _Resp("<html>" + "經理人 王小明 總費用率 0.85% 淨值 12.34 2026-12-01 " + "x" * 600 + "</html>")
        return None
    monkeypatch.setattr(px, "fetch_url", _fu)
    yield st
    BREAKER.reset()


def test_yuanta_attempts_one_and_breaker_opens_after_two_failed_etfs(yuanta):
    for code in ("00980A", "00981A"):
        assert ef._fetch_yuanta_active_etf_meta(code) is None
    assert len(yuanta["calls"]) == 6 and all(a == 1 for _, a in yuanta["calls"])   # 每檔 3 URL×1 次
    assert ef._fetch_yuanta_active_etf_meta("00982A") is None
    assert len(yuanta["calls"]) == 6                                              # 第 3 檔：零請求
    assert BREAKER.is_open("yuantaetfs.com")


def test_yuanta_single_failure_does_not_open(yuanta):
    assert ef._fetch_yuanta_active_etf_meta("00980A") is None
    assert not BREAKER.is_open("yuantaetfs.com")
    n = len(yuanta["calls"])
    ef._fetch_yuanta_active_etf_meta("00981A")
    assert len(yuanta["calls"]) > n                       # 第 2 檔仍會嘗試（門檻 2）


def test_yuanta_success_resets_counter(yuanta):
    ef._fetch_yuanta_active_etf_meta("00980A")            # 1 敗
    yuanta["ok"] = True
    out = ef._fetch_yuanta_active_etf_meta("00981A")
    assert out and out["expense"] == pytest.approx(0.0085)
    yuanta["ok"] = False
    ef._fetch_yuanta_active_etf_meta("00982A")            # 重置後的第 1 敗 → 不應斷開
    assert not BREAKER.is_open("yuantaetfs.com")


def test_yuanta_non_active_etf_untouched(yuanta):
    assert ef._fetch_yuanta_active_etf_meta("0050") is None and yuanta["calls"] == []


# ─────────────────────────── D. EndpointBreaker ───────────────────────────
class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_breaker_threshold_ttl_half_open():
    c = _Clock()
    b = EndpointBreaker(threshold=2, ttl_sec=100, clock=c)
    assert not b.is_open("k") and b.record_failure("k", "r1") is False
    assert b.record_failure("k", "404") is True and b.is_open("k") and b.reason("k") == "404"
    assert b.record_failure("k") is False                   # 已斷開不重複宣告
    c.t = 99.9
    assert b.is_open("k")
    c.t = 100.0
    assert not b.is_open("k")                               # 半開：放行一次探測
    assert b.record_failure("k", "again") is True           # 探測再敗 → 立即重新斷開（計數保留 threshold-1）
    assert b.is_open("k")


def test_breaker_permanent_opens_on_first_failure():
    b = EndpointBreaker(threshold=5)
    assert b.record_failure("k", "HTTP 400 等級不足", permanent=True) is True and b.is_open("k")


def test_breaker_success_resets_and_keys_independent():
    b = EndpointBreaker(threshold=2)
    b.record_failure("a")
    b.record_success("a")
    assert b.record_failure("a") is False                   # 計數已清
    b.record_failure("b"); b.record_failure("b")
    assert b.is_open("b") and not b.is_open("a")
    b.record_success("b")
    assert not b.is_open("b") and b.reason("b") is None


def test_breaker_reset_all():
    b = EndpointBreaker(threshold=1)
    b.record_failure("x")
    b.reset()
    assert not b.is_open("x")


@pytest.mark.parametrize("kw", [{"threshold": 0}, {"threshold": -1}, {"threshold": True}, {"threshold": 1.5},
                                {"ttl_sec": 0}, {"ttl_sec": -3}, {"ttl_sec": float("nan")}, {"ttl_sec": True}])
def test_breaker_rejects_bad_args(kw):
    with pytest.raises(ValueError):
        EndpointBreaker(**kw)


def test_breaker_thread_safety_single_open_announcement():
    b = EndpointBreaker(threshold=3)
    opened = []

    def w():
        for _ in range(50):
            if b.record_failure("k"):
                opened.append(1)
    ts = [threading.Thread(target=w) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(opened) == 1 and b.is_open("k")


def test_breaker_module_is_stdlib_only_l0():
    src = (ROOT / "shared/endpoint_breaker.py").read_text(encoding="utf-8")
    mods = {a.name.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    mods |= {(n.module or "").split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert mods <= {"__future__", "threading", "time", "typing"}, mods


# ─────────────────────────── E. 突變 ───────────────────────────
def _mutant(old: str, new: str, count: int = 1):
    src = pathlib.Path(ef.__file__).read_text(encoding="utf-8")
    assert src.count(old) == count, (old, src.count(old))
    mod = types.ModuleType("_ef_mut")
    mod.__file__, mod.__package__ = ef.__file__, "src.data.etf"
    sys.modules["_ef_mut"] = mod
    try:
        exec(compile(src.replace(old, new), "_ef_mut", "exec"), mod.__dict__)   # noqa: S102
    finally:
        sys.modules.pop("_ef_mut", None)
    return mod


def _patch(m, monkeypatch, html):
    import src.data.proxy.proxy_helper as px   # 不可 patch 套件本身（PEP562 轉發會被 monkeypatch 還原成真屬性＝汙染）
    monkeypatch.setattr(px, "fetch_url", lambda url, **k: _Resp(html))
    monkeypatch.setattr(m, "_prov_log", lambda *a, **k: None)
    return m


def test_mutation_stringio_reverted_returns_none(monkeypatch):
    m = _patch(_mutant("_pd_sit.read_html(_io_sit.StringIO(r.text))", "_pd_sit.read_html(r.text)"),
               monkeypatch, _sitca_html(_ROWS))
    if int(pd.__version__.split(".")[0]) >= 3:
        assert m.fetch_sitca_expense_ratio("0050") is None            # 突變體重現 live bug


def test_mutation_suffix_strip_reverted_takes_wrong_etf(monkeypatch):
    m = _mutant("""                _is_num = _cells.str.fullmatch(r'\\d+')
                _norm = _cells.str.lstrip('0').replace('', '0')
                row = tbl[_is_num & (_norm == _tn)]""",
                """                _norm = _cells.str.replace(r'\\D', '', regex=True).str.lstrip('0').replace('', '0')
                row = tbl[_norm == _tn]""")
    _patch(m, monkeypatch, _sitca_html([("00982A", "主動", "0.85%")]))
    assert m.fetch_sitca_expense_ratio("00982") == pytest.approx(0.0085)   # 突變體取到別檔 → 錯值


def test_mutation_breaker_removed_keeps_hitting(monkeypatch, yuanta):
    m = _mutant("    if _BRK_Y.is_open(_BRK_KEY_Y):\n        return None\n", "")
    for code in ("00980A", "00981A", "00982A"):
        m._fetch_yuanta_active_etf_meta(code)
    assert len(yuanta["calls"]) == 9                                      # 突變體：每檔都打滿 3 URL
    yuanta["calls"].clear()
    BREAKER.reset()
    for code in ("00980A", "00981A", "00982A"):
        ef._fetch_yuanta_active_etf_meta(code)
    assert len(yuanta["calls"]) == 6


def test_mutation_attempts_reverted_detected(monkeypatch, yuanta):
    m = _mutant("_fu_y(_url, timeout=12, attempts=1)", "_fu_y(_url, timeout=12, attempts=2)")
    m._fetch_yuanta_active_etf_meta("00980A")
    assert all(a == 2 for _, a in yuanta["calls"])

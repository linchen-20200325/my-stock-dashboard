"""tests/test_w_macromicro_failclosed.py — W-DATA-MACROMICRO-FAILCLOSED（客戶 HOLD：MacroMicro 無權利證據）守衛。

MacroMicro 必須從取數路徑**完全移除**並 fail-closed：全層失敗時對該站的出站請求為 0、不得以它頂替、不得補 0、
不得在來源欄／診斷頁／AI 摘要留下它的蹤跡。本檔四組守衛：

 A. 動態錄音：fetch_ndc_block 全層失敗、fetch_ism_pmi 全層失敗時，requests／curl_cffi／urllib／socket DNS／
    helper 層（fetch_url、nas_relay_fetch）**任一層**對該站的出站＝0（含正向對照：錄音機每一層真的錄得到）。
 B. 失敗語意：無 `ndc_signal`、`source` 不是 MacroMicro、AI 摘要無 NDC 行、舊 UI 卡顯示「待取得」而非 0。
 C. 靜態掃描：src／shared／scripts／app.py／app_ui2.py／.github 不含該站網域字面值（本檔自身不在掃描範圍，
    且負控字串以片段拼接，不落成完整字面量 —— CLAUDE.md §-2.A 第 8 款）。
 D. 來源字樣：R7／資料診斷／教學／登錄表不再把它列為來源。

⛔ 不得以舊值頂替、不得放寬任何既有測試；本檔不呼叫 git。
"""
from __future__ import annotations

import re
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd
import pytest
import requests

REPO = Path(__file__).resolve().parents[1]
# 負控字串：片段拼接，檔內不出現完整字面量（避免自我命中；掃描亦只掃 src／shared／scripts 等，不含本檔）
_HOST = "macro" + "micro" + "." + "me"
_NEEDLE = "macro" + "micro"


class _Rec:
    def __init__(self) -> None:
        self.hits: list[str] = []
        self.other: list[str] = []

    def note(self, layer: str, url, extra=None) -> None:
        _blob = f"{url} {extra!r}".lower()
        _line = f"[{layer}] {url}"
        (self.hits if _NEEDLE in _blob else self.other).append(_line)

    def report(self) -> str:
        return f"MacroMicro 出站請求（應為 0）：共 {len(self.hits)} 筆\n  " + "\n  ".join(self.hits)


def _fake_403(url: str) -> requests.Response:
    r = requests.models.Response()
    r.status_code = 403
    r._content = b""
    r.encoding = "utf-8"
    r.url = str(url)
    return r


class _FakeSecrets(dict):
    def get(self, key, default=None):  # noqa: D401
        return default


class _FakeTicker:
    def __init__(self, *a, **k):
        self.info = {}

    def history(self, *a, **k):
        return pd.DataFrame()


@pytest.fixture
def rec(monkeypatch):
    r = _Rec()

    def _req(self, method, url, *args, **kwargs):
        r.note("requests", url, kwargs.get("params", args[0] if args else None))
        return _fake_403(url)
    monkeypatch.setattr(requests.Session, "request", _req)

    try:
        import curl_cffi.requests as _cr

        def _cffi_req(self, method, url, *a, **k):
            r.note("curl_cffi.Session", url, k.get("params"))
            raise RuntimeError("offline test: curl_cffi blocked")

        def _cffi_mod(*a, **k):
            r.note("curl_cffi.module", k.get("url", a[1] if len(a) > 1 else (a[0] if a else None)), k.get("params"))
            raise RuntimeError("offline test: curl_cffi blocked")
        monkeypatch.setattr(_cr.Session, "request", _cffi_req)
        monkeypatch.setattr(_cr, "get", lambda url, **k: _cffi_mod(url=url, **k))
        monkeypatch.setattr(_cr, "request", lambda method, url, **k: _cffi_mod(url=url, **k))
    except ImportError:
        pass

    def _urlopen(self, fullurl, *a, **k):
        r.note("urllib", fullurl if isinstance(fullurl, str) else getattr(fullurl, "full_url", fullurl))
        raise urllib.error.URLError("offline test: urllib blocked")
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", _urlopen)

    def _gai(host, *a, **k):
        r.note("socket.getaddrinfo", host)
        raise socket.gaierror("offline test: DNS blocked")
    monkeypatch.setattr(socket, "getaddrinfo", _gai)

    from src.data.proxy import proxy_helper as _ph
    _orig_fu, _orig_relay = _ph.fetch_url, _ph.nas_relay_fetch

    def _spy_fu(url, *a, **k):
        r.note("helper.fetch_url", url, k.get("params"))
        return _orig_fu(url, *a, **k)

    def _spy_relay(url, *a, **k):
        r.note("helper.nas_relay_fetch", url)
        return _orig_relay(url, *a, **k)
    # ⚠️ patch 持有者 proxy_helper，不 patch barrel（見 test_ndc_official_zip_fallback 註：PEP 562 污染）
    monkeypatch.setattr(_ph, "fetch_url", _spy_fu)
    monkeypatch.setattr(_ph, "nas_relay_fetch", _spy_relay)
    from src.data.macro import macro_core as _mc
    monkeypatch.setattr(_mc, "fetch_url", _spy_fu)
    with _ph._URL_CACHE_LOCK:
        _ph._URL_CACHE.clear()

    monkeypatch.setenv("PROXY_URL", "http://offline-proxy.invalid:3128")
    monkeypatch.setenv("NAS_BASE_URL", "http://offline-nas.invalid")
    monkeypatch.setenv("NAS_API_KEY", "dummy")
    _ph.reset_proxy_cache()
    import streamlit as _st
    monkeypatch.setattr(_st, "secrets", _FakeSecrets(), raising=False)
    import yfinance as _yf
    monkeypatch.setattr(_yf, "Ticker", _FakeTicker)
    monkeypatch.setattr(_yf, "download", lambda *a, **k: pd.DataFrame())
    monkeypatch.setattr(time, "sleep", lambda *a, **k: None)
    _st.cache_data.clear()
    yield r
    _st.cache_data.clear()
    _ph.reset_proxy_cache()
    with _ph._URL_CACHE_LOCK:
        _ph._URL_CACHE.clear()


def _all_ndc_layers_fail(monkeypatch):
    """FinMind-TBI 與官方 ZIP 兩層直接回空（StockFeel 走 fetch_url 錄音機 → 403 → None）。"""
    import src.data.macro.tw_macro as tw
    monkeypatch.setattr(tw, "fetch_business_indicator_series", lambda **_k: None)
    monkeypatch.setattr(tw, "_dgtw_ndc_signal_from_zip", lambda label="ndc_signal": None)
    import src.data.macro.macro_snapshot as ms
    ms.fetch_ndc_block.clear()
    return ms


# ═══ 0. 正向對照：錄音機每一層真的錄得到（否則「0 次」沒意義）═══
class TestRecorderSelfCheck:
    def test_requests_recorded(self, rec):
        requests.get("https://" + _HOST + "/x")
        assert any("[requests]" in h for h in rec.hits)

    def test_helper_fetch_url_recorded(self, rec):
        from src.data.proxy import proxy_helper as _ph
        _ph.fetch_url("https://" + _HOST + "/probe", attempts=1)
        assert any("[helper.fetch_url]" in h for h in rec.hits)

    def test_urllib_and_socket_recorded(self, rec):
        with pytest.raises(urllib.error.URLError):
            urllib.request.urlopen("https://" + _HOST + "/u")
        with pytest.raises(socket.gaierror):
            socket.getaddrinfo(_HOST, 443)
        _layers = {h.split("]")[0] for h in rec.hits}
        assert "[urllib" in _layers or any("urllib" in h for h in rec.hits)
        assert any("socket.getaddrinfo" in h for h in rec.hits)


# ═══ A/B. fetch_ndc_block 全層失敗：0 請求、fail-closed ═══
class TestNdcBlockFailClosed:
    def test_zero_requests_and_no_signal(self, rec, monkeypatch):
        ms = _all_ndc_layers_fail(monkeypatch)
        out = ms.fetch_ndc_block()
        assert rec.hits == [], rec.report()
        assert "ndc_signal" not in out, f"全層失敗不得有 ndc_signal：{out}"
        assert "_err_ndc" in out
        assert _NEEDLE not in str(out).lower(), "錯誤訊息／回傳不得再提該站"
        # 不得以 0 頂替
        assert not any(isinstance(v, dict) and v.get("score") == 0 for v in out.values())

    def test_source_never_macromicro_even_if_upstream_pages_look_valid(self, rec, monkeypatch):
        """對照：即使「該站頁面內容」恰好含合法分數字樣，也不得被採用（路徑已不存在）。"""
        ms = _all_ndc_layers_fail(monkeypatch)
        _page = requests.models.Response()
        _page.status_code = 200
        _page._content = "景氣對策信號 綜合判斷 27 分".encode("utf-8")
        _page.encoding = "utf-8"
        from src.data.proxy import proxy_helper as _ph

        def _fu(url, *a, **k):
            rec.note("helper.fetch_url", url)
            return _page if _NEEDLE in str(url).lower() else None
        monkeypatch.setattr(_ph, "fetch_url", _fu)
        out = ms.fetch_ndc_block()
        assert rec.hits == [], rec.report()
        assert (out.get("ndc_signal") or {}).get("source") != "MacroMicro"
        assert "ndc_signal" not in out

    def test_ai_summary_has_no_ndc_line_and_no_zero(self, rec, monkeypatch):
        ms = _all_ndc_layers_fail(monkeypatch)
        out = ms.fetch_ndc_block()
        from src.services.app_ai_service import build_llm_context
        _mi = dict(out)
        _mi["vix"] = {"current": 18.0}     # 讓摘要不是「載入中」佔位
        txt = build_llm_context(_mi)
        assert "NDC" not in txt, txt
        assert "/45" not in txt and "0 分" not in txt

    def test_legacy_ui_card_pending_shows_not_obtained_not_zero(self):
        from src.ui.render.macro_ui_components import unified_indicator_card_pending
        html = unified_indicator_card_pending(
            title="NDC 景氣燈號", nickname="台灣景氣紅綠燈", principle="p",
            source_note="9分藍燈→45分紅燈（FinMind／data.gov.tw／StockFeel）")
        assert "待取得" in html
        assert re.search(r"(?<!\d)0\s*分", html) is None
        assert _NEEDLE not in html.lower()
        # 呼叫端守衛：只有 score 為有限值才出正式卡（缺值走 pending，不是 0）
        src = (REPO / "src/ui/tabs/macro/section_mid.py").read_text(encoding="utf-8")
        assert "if _m8_ndc and _sc8_v is not None:" in src
        assert "unified_indicator_card_pending(" in src


# ═══ A. fetch_ism_pmi 全層失敗：0 請求 ═══
class TestIsmPmiFailClosed:
    def test_zero_requests_on_total_failure(self, rec, monkeypatch):
        from src.data.macro import macro_core as mc
        out = mc.fetch_ism_pmi("", max_age_days=90)
        assert rec.hits == [], rec.report()
        assert out.get("value") is None
        assert _NEEDLE not in str(out).lower()


# ═══ C. 靜態掃描：取數路徑不得再有該站網域 ═══
def _scan_paths(paths, me=None):
    """回傳含該站網域字面值的檔案（小寫比對）；`me` 為本檔自身，排除。"""
    found = []
    for p in paths:
        if me is not None and p.resolve() == me:
            continue
        try:
            if _HOST in p.read_text(encoding="utf-8", errors="ignore").lower():
                found.append(p)
        except OSError:
            pass
    return found


def _runtime_paths():
    paths = [REPO / f for f in ("app.py", "app_ui2.py") if (REPO / f).exists()]
    for root in ("src", "shared", "scripts", ".github"):
        base = REPO / root
        if base.exists():
            paths += [p for p in base.rglob("*") if p.is_file()
                      and p.suffix in (".py", ".yml", ".yaml", ".md", ".json", ".txt", ".toml")]
    return paths


class TestStaticNoHost:
    def test_no_host_literal_in_runtime_tree(self):
        assert _scan_paths(_runtime_paths(), Path(__file__).resolve()) == []

    def test_scanner_would_catch_it(self, tmp_path):
        """負控：掃描函式對含該網域的檔案真的會報、對乾淨檔案不報、且會排除自身（證明「0」不是掃描壞掉）。"""
        dirty = tmp_path / "dirty.py"
        dirty.write_text("U = 'https://www." + _HOST.upper() + "/c'\n", encoding="utf-8")   # 大小寫變體也要抓
        clean = tmp_path / "clean.py"
        clean.write_text("U = 'https://example.com'\n", encoding="utf-8")
        assert _scan_paths([dirty, clean]) == [dirty]
        assert _scan_paths([dirty, clean], me=dirty.resolve()) == []


# ═══ D. 來源字樣 ═══
class TestSourceWording:
    def test_no_macromicro_in_registry_and_wording(self):
        from src.data.core.data_registry import DATA_REGISTRY as _DR  # noqa: F401
        for _e in _DR:
            _blob = " ".join(str(v) for v in _e.values()).lower()
            if _NEEDLE in _blob:
                # 容許「退役說明」不出現在登錄列本身
                pytest.fail(f"登錄列仍含 MacroMicro：{_e}")

    def test_wording_files_do_not_list_it_as_source(self):
        for rel in ("src/ui/pages/health_inspector.py", "src/ui/tabs/macro/section_mid.py"):
            assert _NEEDLE not in (REPO / rel).read_text(encoding="utf-8").lower(), rel


# ═══ E. 字樣守衛延伸：tab_edu＋#1518 改過的全部 src／shared／scripts 檔（G1 NIT：MACROMICRO-WORDING-GUARD-TABEDU）═══
# 只看「字串常數」（可執行／會顯示的值）；註解與 docstring 的退役說明容許（它們說明移除原因，不是來源字樣）。
import ast  # noqa: E402

_WORDING_FILES = (
    "src/ui/tabs/tab_edu.py",
    "src/ui/pages/health_inspector.py",
    "src/ui/tabs/macro/section_mid.py",
    "src/data/core/data_registry.py",
    "src/data/macro/macro_core.py",
    "src/data/macro/macro_snapshot.py",
    "src/compute/macro/macro_helpers.py",
    "shared/lamp_direction_thresholds.py",
    "scripts/probe_tw_sources.py",
)


def _string_literals_with_needle(source: str) -> list[str]:
    """回傳非 docstring 的字串常數中含該站字樣者（小寫比對）。"""
    tree = ast.parse(source)
    doc_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", None)
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                doc_ids.add(id(body[0].value))
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in doc_ids and _NEEDLE in n.value.lower()]


class TestWordingGuardTabEdu:
    def test_tab_edu_fallback_constant_has_no_source_name(self):
        from src.ui.tabs import tab_edu
        assert _NEEDLE not in tab_edu._US_MACRO_FALLBACK_TEXT.lower()
        assert tab_edu._US_MACRO_FALLBACK_TEXT.strip(), "備援鏈字樣不得被清空"

    def test_no_string_literal_names_it_in_changed_files(self):
        bad = {rel: _string_literals_with_needle((REPO / rel).read_text(encoding="utf-8"))
               for rel in _WORDING_FILES}
        bad = {k: v for k, v in bad.items() if v}
        assert bad == {}, f"字串常數仍把 MacroMicro 當來源字樣：{bad}"

    # ── 突變負控：改回含該站字樣必紅；註解／docstring 不誤報 ──
    def test_mutation_literal_is_caught(self):
        dirty = "_US_MACRO_FALLBACK_TEXT = 'FRED → DBnomics → ISM 官網 → " + "Macro" + "Micro'\n"
        assert _string_literals_with_needle(dirty)
        assert _string_literals_with_needle(dirty.replace("Macro" + "Micro", "").lower()) == []

    def test_mutation_real_constant_swapped_back_turns_red(self, monkeypatch):
        from src.ui.tabs import tab_edu
        monkeypatch.setattr(tab_edu, "_US_MACRO_FALLBACK_TEXT",
                            tab_edu._US_MACRO_FALLBACK_TEXT + " → " + "Macro" + "Micro")
        with pytest.raises(AssertionError):
            assert _NEEDLE not in tab_edu._US_MACRO_FALLBACK_TEXT.lower()

    def test_comments_and_docstrings_are_not_false_positives(self):
        ok = '"""退役說明：' + "Macro" + 'Micro 已移除"""\nX = 1  # ' + "Macro" + 'Micro 已移除\n'
        assert _string_literals_with_needle(ok) == []

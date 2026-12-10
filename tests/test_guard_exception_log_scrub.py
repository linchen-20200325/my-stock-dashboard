"""tests/test_guard_exception_log_scrub.py — A-6：取數層「印出例外」一律先洗金鑰／URL query（單調加嚴；不改取數行為）。

背景：requests 的 ProxyError／ConnectionError／HTTPError 訊息常含完整 URL（如 `…/fred/series/observations?api_key=…`、
FinMind `token=…`、Gemini `key=…`）。cron 腳本的 stdout 進**公開** Actions 日誌；若日後 workflow 注入 key，
`print(f"…{e}")` 即外洩（G1 靜態發現 proxy_helper.py:261／269）。

做法（不新增平行實作）：沿用 L0 既有 `shared.secret_scrub.scrub_secrets`（URL query 金鑰、Bearer、JWT、AIza…、Telegram bot token…）。
本檔三層鎖：
1. **行為**：真的 requests 例外（含 key 的 URL）→ `scrub_secrets` 後無 key 原值；`proxy_helper.fetch_url`／`macro_core.fetch_fred`
   在例外時印出的行不含 key 原值（斷言 stdout，不是只測 helper）。
2. **守衛（AST）**：`SCOPE_FILES`（含金鑰的取數層／cron 腳本；閉集合）內每個 `except … as e:` handler 的 print／log，
   不得直接引用 `e`（除 `type(e)`、`e.status_code` 等安全屬性）而不經 `scrub_*`；`traceback.print_exc`／`exc_info=True` 亦不可。
3. **涵蓋面**：啟發式找出「請求含 api_key／token」的檔案，必須全在 `SCOPE_FILES`（新增含金鑰請求的檔案＝守衛紅，須納入）。
鎖現況 ≠ 授權／核准；殘餘（未含金鑰請求的檔案、src/ui 舊 UI）不在本守衛範圍，PR 描述列為 NV。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
import requests

from shared.secret_scrub import scrub_secrets

ROOT = Path(__file__).resolve().parents[1]

#: 守衛範圍＝以下根目錄下**全部**非測試 .py（普遍範圍，不再逐檔列名單；新增檔案自動納入）。
#: 為何是這幾個根：它們是會連網／印進 cron 日誌／記錄他處例外文字的層（shared/fetch_monitor 會把 fetcher 例外存成 last_error 再顯示）。
SCOPE_ROOTS: tuple[str, ...] = ("src/data", "src/services", "scripts", "mcp_server", "shared")
#: 範圍內的精確排除（閉集合）：secret_scrub 本身（helper 實作）；src/services/ui2（UI2 feed／VM 層，零連網，由下方測試鎖）。
EXCLUDED_PREFIXES: tuple[str, ...] = ("shared/secret_scrub.py", "src/services/ui2/")
#: 不在守衛範圍的層與理由：src/compute（純計算）、src/ui2＋src/services/ui2（UI2；零連網守衛）——由 `test_excluded_layers_import_no_network_client` 鎖「無 HTTP client import」。
NETWORK_FREE_ROOTS: tuple[str, ...] = ("src/compute", "src/ui2", "src/services/ui2")

#: 手動除錯用腳本（非 cron、非 live；憑證只走 header）。閉集合；`test_dev_scripts_are_not_live` 鎖「無 workflow／src 引用」。
DEV_SCRIPTS_NOT_LIVE: tuple[str, ...] = ("scripts/debug_financials.py", "scripts/final_check.py")

_PRINTERS = {"print", "warning", "warn", "error", "exception", "info", "debug", "critical", "log", "write"}   # warn＝warnings.warn；write＝sys.stderr／stdout.write
_SAFE_ATTRS = {"status_code", "errno", "code", "__name__", "__class__", "reason", "empty"}   # empty＝布林旗標（如 _bf.payload.empty，用於選文案分支；包 scrub 反而改變分支）
_SCRUBBERS = {"scrub_secrets", "scrub_prose_secrets", "scrub_query_secrets"}
_TB_FUNCS = {"print_exc", "print_exception", "format_exc", "format_exception"}


def _unscrubbed_sites(source: str) -> list[int]:
    """handler 內 print／log 直接引用例外變數（未經 scrub_*）的行號；另含 traceback.print_exc／exc_info=True。純函式。"""
    tree = ast.parse(source)
    parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    hits: set[int] = set()
    for h in ast.walk(tree):
        if not isinstance(h, ast.ExceptHandler):
            continue
        for call in ast.walk(h):
            if not isinstance(call, ast.Call):
                continue
            fn = getattr(call.func, "id", None) or getattr(call.func, "attr", None)
            if fn in _TB_FUNCS and getattr(call.func, "attr", None) == fn and fn in {"print_exc", "print_exception"}:
                hits.add(call.lineno)
            if fn not in _PRINTERS:
                continue
            if any(k.arg == "exc_info" and isinstance(k.value, ast.Constant) and k.value.value is True for k in call.keywords):
                hits.add(call.lineno)
            for a in list(call.args) + [k.value for k in call.keywords]:      # print(traceback.format_exc()) 等：未經 scrub 的整段 traceback 文字
                for n in ast.walk(a):
                    if isinstance(n, ast.Call) and getattr(n.func, "attr", None) in {"format_exc", "format_exception"}:
                        anc, wrapped = parents.get(n), False
                        while anc is not None and anc is not call:
                            if isinstance(anc, ast.Call) and getattr(anc.func, "id", None) in _SCRUBBERS:
                                wrapped = True
                            anc = parents.get(anc)
                        if not wrapped:
                            hits.add(call.lineno)
            if h.name is None:
                continue
            for a in list(call.args) + [k.value for k in call.keywords]:
                for n in ast.walk(a):
                    if not (isinstance(n, ast.Name) and n.id == h.name and isinstance(n.ctx, ast.Load)):
                        continue
                    top = n
                    while isinstance(parents.get(top), (ast.Attribute, ast.Subscript)) and getattr(parents[top], "value", None) is top:
                        top = parents[top]
                    par = parents.get(top)
                    if isinstance(par, ast.Call) and getattr(par.func, "id", None) == "type":
                        continue
                    chain, t = [], top
                    while isinstance(t, ast.Attribute):
                        chain.append(t.attr)
                        t = t.value
                    if chain and chain[0] in _SAFE_ATTRS:      # 最外層屬性為安全屬性（如 e.response.status_code）
                        continue
                    q = par
                    if isinstance(q, ast.Call) and getattr(q.func, "id", None) in {"str", "repr"} and len(q.args) == 1:
                        q = parents.get(q)
                    if isinstance(q, ast.Call) and getattr(q.func, "id", None) in _SCRUBBERS:
                        continue
                    hits.add(call.lineno)
    return sorted(hits)


def _secret_bearing_files() -> set[str]:
    """啟發式：非註解程式行含 api_key／token／Authorization 等請求金鑰樣式，且檔案有 HTTP 呼叫。"""
    secret = re.compile(r"""(api_key['"]?\s*[:=]|['"]api_key['"]|\btoken\s*=|['"]token['"]\s*[:,]|Authorization|\{token\}|key=\{|[?&]key=|fred_api_key|finmind_token)""", re.I)
    http = re.compile(r"\brequests\b|proxy_get|urlopen|httpx|_http_get|session\.(get|post)|\.get\(url|fetch_with_proxy|proxy_helper")
    out: set[str] = set()
    for r in ("src/data", "src/services", "scripts", "mcp_server"):
        for p in sorted((ROOT / r).rglob("*.py")):
            if p.relative_to(ROOT).as_posix() in DEV_SCRIPTS_NOT_LIVE:
                continue
            code = "\n".join(ln for ln in p.read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("#"))
            if secret.search(code) and http.search(code):
                out.add(p.relative_to(ROOT).as_posix())
    return out


# ── 1. 行為 ─────────────────────────────────────────────────────────────────
_KEY = "abcdef0123456789abcdef0123456789"
_TOKEN = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.payloadpayload.sigsigsigsig"
_GKEY = "AIzaSyDUMMYDUMMYDUMMYDUMMYDUMMYDUMMY123"
_URLS = (
    f"https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&api_key={_KEY}&file_type=json",
    f"https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockPrice&token={_TOKEN}",
    f"https://generativelanguage.googleapis.com/v1beta/models/x:generateContent?key={_GKEY}",
)
_SECRETS = (_KEY, _TOKEN, _GKEY)


@pytest.mark.parametrize("url", _URLS)
@pytest.mark.parametrize("exc_cls", [requests.exceptions.ProxyError, requests.exceptions.ConnectionError,
                                     requests.exceptions.Timeout, requests.exceptions.HTTPError, ValueError])
def test_scrub_removes_key_from_every_requests_exception(url, exc_cls):
    e = exc_cls(f"HTTPSConnectionPool(host='h', port=443): Max retries exceeded with url: {url} (Caused by X)")
    for raw in (str(e), repr(e)):
        out = scrub_secrets(raw)
        assert not any(s in out for s in _SECRETS), out


def test_scrub_negative_control_raw_message_does_contain_the_key():
    e = requests.exceptions.ProxyError(f"x {_URLS[0]}")
    assert _KEY in str(e)            # 沒洗＝外洩（守衛鑑別力的基準）


def test_proxy_helper_fetch_url_does_not_print_key(monkeypatch, capsys):
    from src.data.proxy import proxy_helper as ph

    class _Sess:
        def get(self, url, **kw):
            raise requests.exceptions.ProxyError(f"Cannot connect to proxy: {_URLS[0]}")

    monkeypatch.setattr(ph, "get_proxy_config", lambda: {})
    monkeypatch.setattr(ph, "_get_thread_session", lambda lean=False: _Sess())
    ph.fetch_url("https://api.stlouisfed.org/fred/series/observations", params={"api_key": _KEY, "n": "a6-proxy"}, attempts=1)
    cap = capsys.readouterr()
    assert "[proxy]" in cap.out + cap.err                      # 確有走到該 print（不是空測）
    assert _KEY not in cap.out + cap.err


def test_proxy_helper_generic_error_branch_does_not_print_key(monkeypatch, capsys):
    from src.data.proxy import proxy_helper as ph

    class _Sess:
        def get(self, url, **kw):
            raise RuntimeError(f"boom {_URLS[1]}")

    monkeypatch.setattr(ph, "get_proxy_config", lambda: {})
    monkeypatch.setattr(ph, "_get_thread_session", lambda lean=False: _Sess())
    ph.fetch_url("https://api.finmindtrade.com/api/v4/data", params={"token": _TOKEN, "n": "a6-generic"}, attempts=1)
    cap = capsys.readouterr()
    assert "[proxy] Error" in cap.out + cap.err
    assert _TOKEN not in cap.out + cap.err


# ── 2. 守衛（AST） ──────────────────────────────────────────────────────────
def _scope_files() -> list[str]:
    out = []
    for r in SCOPE_ROOTS:
        for p in sorted((ROOT / r).rglob("*.py")):
            rel = p.relative_to(ROOT).as_posix()
            if any(rel.startswith(x) for x in EXCLUDED_PREFIXES):      # 不再以檔名含 test／probe_ 排除（G1 預審：會漏掉 ACTIVE 注入 token 的 scripts）；測試在 tests/，不在 SCOPE_ROOTS
                continue
            if rel in DEV_SCRIPTS_NOT_LIVE:
                continue
            out.append(rel)
    return out


def test_scope_has_no_unscrubbed_exception_log():
    bad = {}
    for rel in _scope_files():
        hits = _unscrubbed_sites((ROOT / rel).read_text(encoding="utf-8"))
        if hits:
            bad[rel] = hits
    assert not bad, f"未經 scrub_* 的例外輸出（行號）：{bad}"


def test_scope_is_nonempty_and_covers_the_named_a6_sites():
    files = set(_scope_files())
    assert len(files) > 100
    assert {"src/data/proxy/proxy_helper.py", "src/data/macro/macro_core.py", "scripts/update_macro_history.py",
            "mcp_server/server.py", "shared/fetch_monitor.py",
            # G1 預審：舊守衛以檔名含 test／probe_ 排除而漏掉的 ACTIVE 腳本（注入 FINMIND_TOKEN／跑在公開 Actions）
            "scripts/update_forward_test_freeze.py", "scripts/update_macro_forward_test.py", "scripts/probe_tw_sources.py",
            "src/data/portfolio/forward_test_store.py", "src/data/macro/macro_fwd_test_store.py"} <= files


def test_scanner_flags_and_clears_expected_shapes():
    bad = [
        "try:\n    pass\nexcept Exception as e:\n    print(f'x {e}')\n",
        "try:\n    pass\nexcept Exception as e:\n    print(f'x {e!r}')\n",
        "try:\n    pass\nexcept Exception as e:\n    print('x', str(e))\n",
        "try:\n    pass\nexcept Exception as e:\n    logger.warning('x %s', e)\n",
        "try:\n    pass\nexcept Exception as e:\n    print(e.response.text)\n",
        "try:\n    pass\nexcept Exception as e:\n    print(e.args)\n",
        "import warnings\ntry:\n    pass\nexcept Exception as e:\n    warnings.warn(f'x {e}')\n",                 # G1 預審：warnings.warn
        "import sys\ntry:\n    pass\nexcept Exception as e:\n    sys.stderr.write(f'x {e}\\n')\n",               # sys.stderr.write
        "import traceback\ntry:\n    pass\nexcept Exception as e:\n    print(traceback.format_exc())\n",      # print(format_exc())
        "import traceback\ntry:\n    pass\nexcept Exception:\n    traceback.print_exc()\n",
        "try:\n    pass\nexcept Exception:\n    logger.error('x', exc_info=True)\n",
    ]
    ok = [
        "try:\n    pass\nexcept Exception as e:\n    print(f'x {scrub_secrets(str(e))}')\n",
        "try:\n    pass\nexcept Exception as e:\n    print(f'x {scrub_secrets(repr(e))}')\n",
        "try:\n    pass\nexcept Exception as e:\n    print(f'x {type(e).__name__}')\n",
        "try:\n    pass\nexcept Exception as e:\n    print(e.response.status_code)\n",
        "try:\n    pass\nexcept Exception as e:\n    print(scrub_secrets(traceback.format_exc()))\n",
    ]
    for s in bad:
        assert _unscrubbed_sites(s), s
    for s in ok:
        assert _unscrubbed_sites(s) == [], s


def test_mutation_unscrubbing_a_real_site_turns_guard_red():
    """突變：把 proxy_helper 的 scrub 拿掉 → 守衛必須紅（證明守衛作用在真檔，不是空轉）。"""
    src = (ROOT / "src/data/proxy/proxy_helper.py").read_text(encoding="utf-8")
    assert "scrub_secrets(str(_e))" in src
    mutated = src.replace("scrub_secrets(str(_e))", "_e", 1)
    assert _unscrubbed_sites(mutated), "拿掉 scrub 後守衛仍綠＝守衛無效"


# ── 3. 涵蓋面 ───────────────────────────────────────────────────────────────
def test_excluded_layers_import_no_network_client():
    """守衛不涵蓋的層必須維持「無 HTTP client import」，否則排除理由失效（須改納入範圍）。"""
    net = re.compile(r"^\s*(import|from)\s+(requests|urllib|httpx|aiohttp|http\.client|yfinance|FinMind)\b", re.M)
    offenders = []
    for r in NETWORK_FREE_ROOTS:
        for p in sorted((ROOT / r).rglob("*.py")):
            if net.search(p.read_text(encoding="utf-8")):
                offenders.append(p.relative_to(ROOT).as_posix())
    assert not offenders, offenders


def test_scope_roots_and_exclusions_exist():
    for rel in SCOPE_ROOTS + NETWORK_FREE_ROOTS + DEV_SCRIPTS_NOT_LIVE + EXCLUDED_PREFIXES:
        assert (ROOT / rel).exists(), rel


def test_dev_scripts_are_not_live():
    """DEV_SCRIPTS_NOT_LIVE 只在手動除錯；若被 workflow／src／scripts 引用＝須改納入 SCOPE_FILES。"""
    names = [Path(r).stem for r in DEV_SCRIPTS_NOT_LIVE]
    hay: list[Path] = list((ROOT / ".github" / "workflows").glob("*.y*ml"))
    for r in ("src", "scripts", "mcp_server"):
        hay += [p for p in (ROOT / r).rglob("*.py") if p.relative_to(ROOT).as_posix() not in DEV_SCRIPTS_NOT_LIVE]
    for p in hay:
        t = p.read_text(encoding="utf-8", errors="ignore")
        for n in names:
            pat = rf"\b{n}(\.py)?\b" if p.suffix != ".py" else rf"^\s*(from|import)\s+(scripts\.)?{n}\b"
            assert not re.search(pat, t, re.M), f"{p.relative_to(ROOT)} 引用了 {n}"


# ── 4. G1 預審補強：export_stock_db 日誌出口、HTTP header 名型金鑰 ─────────────────────────
def test_export_stock_db_log_sink_scrubs_upstream_error_text(capsys):
    """export_db 在公開 Actions 上印的 `_log(f"⚠️ 略過 macro_tw_signal：{d.get('error')}")`：上游 error 夾帶 token= 時不得外露。"""
    import importlib
    esd = importlib.import_module("scripts.export_stock_db")
    esd._log(f"⚠️ 略過 macro_tw_signal：HTTPError for url: https://api.finmindtrade.com/api/v4/data?dataset=X&token={_TOKEN}")
    err = capsys.readouterr().err
    assert _TOKEN not in err and "略過 macro_tw_signal" in err


def test_export_stock_db_signal_path_does_not_print_token(monkeypatch, capsys):
    import importlib
    esd = importlib.import_module("scripts.export_stock_db")
    import src.data.macro.tw_macro as TM
    monkeypatch.setattr(TM, "fetch_ndc_signal_history", lambda token=None: {"error": f"boom ?api_key={_KEY}&token={_TOKEN}"})
    assert esd.write_macro_tw_signal(None, "tok") == -1
    err = capsys.readouterr().err
    assert _KEY not in err and _TOKEN not in err and "略過 macro_tw_signal" in err


# 執行期拼接（不把「欄位名＋分隔＋值」寫成單一字面值）：批 S4 的語料會收錄 tests 內的字串字面值，
# 若字面值本身就含 header 名型金鑰，S4 的「新規則關閉 ⇒ 與 bf0ada3 逐字相同」基準會被這條新規則改動（G1 c7589947559 MUST-1）。
_HDR_NAMES = ("X-API-KEY", "x-api-key", "X-Auth-Token", "Ocp-Apim-Subscription-Key", "X-Goog-Api-Key", "x_api_key")
_HDR_TEMPLATES = ("{'%s': '%s'}", "headers={'%s':'%s','Accept':'a'}", "%s: %s", "%s = '%s'")


@pytest.mark.parametrize("name", _HDR_NAMES)
@pytest.mark.parametrize("tpl", _HDR_TEMPLATES)
def test_scrub_masks_http_header_name_style_keys(tpl, name):
    """G1 預審 SHOULD-2：`X-API-KEY` 等 header 名型金鑰（前綴 `X-` 使舊規則的『欄位名緊接引號』對不上）。"""
    secret = "abcd1234secretvalueXYZ"
    assert secret not in scrub_secrets(tpl % (name, secret))


@pytest.mark.parametrize("benign", ["Content-Type: application/json", "x-request-id: 12345", "X-RateLimit-Remaining: 5",
                                    "Accept: text/html", "{'x-forwarded-for': '1.2.3.4'}"])
def test_scrub_header_rule_does_not_over_mask_benign_headers(benign):
    assert scrub_secrets(benign) == benign

"""R7 §6／§9「新標的未點擊零 AI 呼叫」守衛（ID R7-LOOKUP-ZERO-AI；只新增測試，不動 src）。

客戶 R7 定稿（#1199 c7479212103）：V1.0 新查詢標的無有效快取 → 先顯示確定性數據／圖表；OneBrain 只由**使用者手動點擊**觸發；
瀏覽／翻頁／跨頁／搜尋**不得自動呼叫** AI（避免快速瀏覽多檔標的誤耗 Token）。Stage F／caller 仍 HOLD。

FACT（本檔撰寫時以 AST 與執行期實測確認）：
- 🎯 標的頁（及全 UI2）目前**沒有任何 OneBrain／LLM caller**：頁底 OneBrain 槽是靜態 `⬜ 此功能尚未開放`，沒有按鈕。
- 自 `app_ui2.py` 的 import 閉包內，唯一含「LLM 呼叫點」的模組是 `src.services.ai_fetcher.post_gemini`（以及 `macro_state_locker._default_gemini_call`
  → `MacroStateLocker.execute_and_lock`）；UI2 路徑只用到 `macro_state_locker.get_macro_state`（讀檔，不呼叫 LLM）。
- 現有 UI2 沒有「翻頁」元件；「翻頁」＝五頁導覽（＋Real 才有的日 K 期間 20／60 radio；FAKE 夾具不畫，NV）。

守衛內容：
1. 靜態：UI2 閉包內「呼叫 LLM 呼叫點」的 call site 集合固定為空（新增任何自動 caller → 紅）。
2. 動態：以 AppTest 跑完 搜尋（輸入）／查詢／連續查多檔／模式切換／跨頁／日 K 期間／暗色切換，並**逐一點擊現有的非 OneBrain 按鈕**；
   探針（post_gemini、_default_gemini_call、requests／socket 對 AI 主機、AI SDK 模組載入）呼叫數必須＝0。
3. 負控：以 5 種管道注入「自動 caller」→ 探針必須轉紅（證明探針有牙，不是空轉）。
範圍外（NV）：OneBrain 手動點擊後「確實會呼叫」的行為（Stage F HOLD、尚無 caller）；Real 取數的網路面（本檔 Real 軸以 `_feed` 固定輸入、零網路；網路面另有各自守衛，不宣稱）。
"""
from __future__ import annotations

import ast
import socket
import sys
from pathlib import Path

import pytest
import requests

import src.services.ai_fetcher as AIF
import src.services.macro_state_locker as MSL
import src.services.stock_local_lookup_service as svc
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET
from streamlit.testing.v1 import AppTest
from tests.test_ui2_m2_lookup_integration import app, put, world  # noqa: F401  (world 是 fixture)
from tests.test_ui2_real_feed import _feed as _real_feed          # 固定 Real 輸入（真 feed；只換兩個 canonical service，零網路）

ROOT = Path(__file__).resolve().parent.parent

#: AI 供應商主機（子字串比對；涵蓋 REST／SDK 皆會解析的網域）
AI_HOSTS = ("generativelanguage.googleapis.com", "api.anthropic.com", "api.openai.com", "openai.azure.com", "aiplatform.googleapis.com")
#: 載入即視為「可能有 caller」的 SDK 模組（本專案目前未使用任何一個）
AI_SDK_MODULES = ("anthropic", "openai", "google.generativeai", "google.genai")

#: LLM 呼叫點名稱（呼叫它＝呼叫 LLM）
LLM_CALL_NAMES = {"post_gemini", "_default_gemini_call", "execute_and_lock", "MacroStateLocker"}
#: 定義這些呼叫點的檔（定義處本身不算 caller）
LLM_DEFINERS = {"src/services/ai_fetcher.py", "src/services/macro_state_locker.py"}


# ══════════════════════════════════════════════════════════════════
# 1. 靜態：UI2 閉包內的 LLM caller 集合
# ══════════════════════════════════════════════════════════════════
def _modfile(m: str) -> Path | None:
    p = ROOT / (m.replace(".", "/") + ".py")
    if p.exists():
        return p
    p = ROOT / m.replace(".", "/") / "__init__.py"
    return p if p.exists() else None


def ui2_closure(entry: str = "app_ui2") -> dict[str, Path]:
    """自入口的 import 閉包（含函式內的延遲 import；只含本 repo 模組）。"""
    seen: dict[str, Path] = {}
    todo = [entry]
    while todo:
        m = todo.pop()
        f = _modfile(m)
        if f is None or m in seen:
            continue
        seen[m] = f
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                todo += [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                todo.append(n.module)
                todo += [n.module + "." + a.name for a in n.names]
    return seen


def llm_call_sites(source: str) -> list[str]:
    """原始碼中對 LLM 呼叫點的**呼叫**（Name／Attribute 呼叫；非定義、非 import、非字串）。"""
    out = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if name in LLM_CALL_NAMES:
                out.append(f"{name}@{n.lineno}")
    return out


def closure_callers() -> dict[str, list[str]]:
    res = {}
    for m, f in ui2_closure().items():
        rel = f.relative_to(ROOT).as_posix()
        if rel in LLM_DEFINERS:
            continue
        hits = llm_call_sites(f.read_text(encoding="utf-8"))
        if hits:
            res[rel] = hits
    return res


def test_static_ui2_import_closure_has_no_llm_call_site_outside_the_definers():
    """UI2 閉包（含延遲 import）內，除定義檔外沒有任何對 LLM 呼叫點的 call site。新增自動 caller → 紅。"""
    clo = ui2_closure()
    assert len(clo) > 50 and "src.ui2.views.target" in clo and "src.services.ui2.real_feed" in clo, "閉包掃描空轉"
    assert closure_callers() == {}, closure_callers()


def test_static_the_only_llm_capable_modules_in_closure_are_the_two_definers():
    """閉包內「定義 LLM 呼叫點」的模組集合固定（若多一個＝新的 LLM 面，須先經 Gate）。"""
    defs = set()
    for m, f in ui2_closure().items():
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in LLM_CALL_NAMES - {"MacroStateLocker"}:
                defs.add(f.relative_to(ROOT).as_posix())
            if isinstance(n, ast.ClassDef) and n.name == "MacroStateLocker":
                defs.add(f.relative_to(ROOT).as_posix())
    assert defs == LLM_DEFINERS, defs


#: 定義檔內「會發出／轉發 LLM 請求」的 call site（檔, 外層函式, 被呼叫者）——**固定集合**。新增任何一個（例如在 get_macro_state 首行
#: 呼叫 `_default_gemini_call`）→ 紅，須先經 Gate 並同步更新此表。含 HTTP 層（requests.post）與注入式 `self._llm`。
PINNED_DEFINER_SITES = {
    ("src/services/ai_fetcher.py", "post_gemini", "requests.post"),
    ("src/services/macro_state_locker.py", "_default_gemini_call", "post_gemini"),
    ("src/services/macro_state_locker.py", "MacroStateLocker.execute_and_lock", "self._llm"),
}
_HTTP_CALLEES = {"requests.post", "requests.get", "requests.request", "requests.put"}


def definer_sites(source: str, rel: str) -> set[tuple[str, str, str]]:
    out: set[tuple[str, str, str]] = set()

    def walk(node, stack):
        for c in ast.iter_child_nodes(node):
            st = stack + [c.name] if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else stack
            if isinstance(c, ast.Call):
                full = ast.unparse(c.func)
                name = c.func.id if isinstance(c.func, ast.Name) else c.func.attr if isinstance(c.func, ast.Attribute) else None
                if name in LLM_CALL_NAMES or name == "_llm" or full in _HTTP_CALLEES:
                    out.add((rel, ".".join(stack), full))
            walk(c, st)

    walk(ast.parse(source), [])
    return out


def _all_definer_sites() -> set[tuple[str, str, str]]:
    res: set[tuple[str, str, str]] = set()
    for rel in sorted(LLM_DEFINERS):
        res |= definer_sites((ROOT / rel).read_text(encoding="utf-8"), rel)
    return res


def test_static_llm_call_sites_inside_the_definer_files_are_pinned():
    """D-QA-1425 SHOULD①：定義檔內也固定 call site 集合——在 `get_macro_state` 等讀檔函式裡偷加 LLM 呼叫會紅。"""
    assert _all_definer_sites() == PINNED_DEFINER_SITES, _all_definer_sites() ^ PINNED_DEFINER_SITES


@pytest.mark.parametrize("rel,anchor,injected", [
    ("src/services/macro_state_locker.py", "def get_macro_state(", "_default_gemini_call('p')"),     # D1 實證注入：首行加 _default_gemini_call
    ("src/services/macro_state_locker.py", "def get_macro_state(", "post_gemini('k','p')"),
    ("src/services/macro_state_locker.py", "def get_macro_state(", "MacroStateLocker().execute_and_lock({})"),
    ("src/services/ai_fetcher.py", "def _build_payload(", "requests.post('https://x', json={})"),
], ids=["get_macro_state+_default_gemini_call", "get_macro_state+post_gemini", "get_macro_state+execute_and_lock", "ai_fetcher+requests.post"])
def test_negative_control_an_llm_call_injected_into_a_definer_file_changes_the_pinned_set(rel, anchor, injected):
    """真原始碼注入：在函式本體第一行插入 LLM 呼叫（保持語法正確），固定集合必須改變。"""
    text = (ROOT / rel).read_text(encoding="utf-8")
    tree = ast.parse(text)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and anchor.startswith(f"def {n.name}("))
    lines = text.splitlines()
    first = fn.body[0]
    if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) and isinstance(first.value.value, str):
        first = fn.body[1]                                          # 跳過 docstring
    indent = " " * first.col_offset
    lines.insert(first.lineno - 1, f"{indent}{injected}")
    mutated = "\n".join(lines)
    ast.parse(mutated)                                              # 注入後語法正確
    new = definer_sites(mutated, rel) - definer_sites(text, rel)
    assert new, "注入沒被固定集合偵測到"
    assert (_all_definer_sites() | new) != PINNED_DEFINER_SITES          # 注入後的總集合不再等於固定集合


@pytest.mark.parametrize("src,expect", [
    ("from x import post_gemini\ndef f():\n    return post_gemini('k','p')\n", 1),
    ("import m\nm.MacroStateLocker(llm_client=None).execute_and_lock({})\n", 2),
    ("x = _default_gemini_call('p')\n", 1),
    ("# post_gemini(...)\ns = 'post_gemini(x)'\ndef post_gemini():\n    pass\n", 0),       # 註解／字串／定義不算
])
def test_static_detector_has_teeth_and_ignores_comments_strings_and_definitions(src, expect):
    assert len(llm_call_sites(src)) == expect


# ══════════════════════════════════════════════════════════════════
# 2. 動態：AppTest 流程＋探針
# ══════════════════════════════════════════════════════════════════
class Probe:
    """記錄任何『可能是 AI 呼叫』的事件；事件發生後仍回傳安全值，避免測試被網路／例外掩蓋。"""

    def __init__(self) -> None:
        self.events: list[str] = []
        self.sdk_before = {m for m in sys.modules if m.split(".")[0] in {x.split(".")[0] for x in AI_SDK_MODULES}}

    def hit(self, what: str) -> None:
        self.events.append(what)

    def sdk_loaded(self) -> set[str]:
        now = {m for m in sys.modules if m.split(".")[0] in {x.split(".")[0] for x in AI_SDK_MODULES}}
        return now - self.sdk_before

    @property
    def total(self) -> int:
        return len(self.events) + len(self.sdk_loaded())


@pytest.fixture
def probe(monkeypatch):
    p = Probe()

    def fake_post_gemini(*a, **k):
        p.hit("post_gemini")
        return None, "probe"

    def fake_default(*a, **k):
        p.hit("_default_gemini_call")
        return ""

    monkeypatch.setattr(AIF, "post_gemini", fake_post_gemini)
    monkeypatch.setattr(MSL, "_default_gemini_call", fake_default)

    real_req = requests.sessions.Session.request

    def spy_request(self, method, url, *a, **k):
        if any(h in str(url) for h in AI_HOSTS):
            p.hit(f"requests→{url}")
            raise requests.exceptions.ConnectionError("probe: AI host blocked")
        return real_req(self, method, url, *a, **k)

    monkeypatch.setattr(requests.sessions.Session, "request", spy_request)

    real_gai = socket.getaddrinfo

    def spy_gai(host, *a, **k):
        if any(h in str(host) for h in AI_HOSTS):
            p.hit(f"getaddrinfo→{host}")
            raise socket.gaierror("probe: AI host blocked")
        return real_gai(host, *a, **k)

    monkeypatch.setattr(socket, "getaddrinfo", spy_gai)
    return p


def _click_all_non_onebrain_buttons(at) -> int:
    n = 0
    for i in range(len(at.button)):
        b = at.button[i]
        if "onebrain" in str(getattr(b, "key", "") or "").lower() or "onebrain" in str(b.label).lower():
            continue                                              # OneBrain 按鈕若日後出現＝使用者手動觸發點，不在本守衛的「自動」範圍
        b.click().run(timeout=60)
        assert not at.exception, at.exception
        n += 1
    return n


def _real_entry(world, *, mode=MODE_LOOKUP) -> AppTest:           # noqa: F811
    """產品入口 `app_ui2.py`（Real）：先以 `_feed` 固定 Real 輸入（零網路），再用與 FAKE 軸相同的 world（本機 CSV opt-in＋loopback 標頭）。"""
    _real_feed(world.monkeypatch)
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_target_mode"] = mode
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


def run_browsing_flows(world, entry: str = "fake") -> dict:       # noqa: F811
    """搜尋／查詢／連續查多檔／模式切換／跨頁／日 K 期間／暗色切換／逐一點擊現有按鈕——全程不點任何 OneBrain 觸發點。"""
    stats = {"pages": 0, "queries": 0, "clicks": 0, "radio": 0}
    for sym in ("0050", "2330", "0056"):
        put(world, f"{sym}.csv")
    at = app(world, mode=MODE_LOOKUP) if entry == "fake" else _real_entry(world)
    for sym in ("0050", "2330", "0056", "0050"):                  # 連續查多檔（快速瀏覽）
        at.text_input(key="ui2_lookup_text").set_value(sym)       # 搜尋輸入
        at.selectbox(key="ui2_local_file").set_value(f"{sym}.csv")
        at.button[0].click().run(timeout=60)
        assert not at.exception, at.exception
        stats["queries"] += 1
    at.session_state["ui2_target_mode"] = MODE_CURATED            # 模式切換
    at.run(timeout=60)
    at.session_state["ui2_target_mode"] = MODE_LOOKUP
    at.run(timeout=60)
    for page in (P4_MARKET, P4_TARGET, P4_HOLD, P4_ME, P4_DATA, P4_TARGET):   # 跨頁（含回到標的頁）
        at.session_state["ui2_page"] = page
        at.run(timeout=60)
        assert not at.exception, (page, at.exception)
        stats["pages"] += 1
        if page == P4_MARKET:
            for d in (60, 20):                                    # 日 K 期間（等同翻頁）
                for r in at.radio:
                    if r.key == "ui2_kbar_days":
                        r.set_value(d).run(timeout=60)
                        stats["radio"] += 1
    at.toggle(key="ui2_dark").set_value(True).run(timeout=60)
    at.toggle(key="ui2_dark").set_value(False).run(timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.run(timeout=60)
    stats["clicks"] += _click_all_non_onebrain_buttons(at)
    return stats


@pytest.mark.parametrize("entry", ["fake", "real"])
def test_browsing_search_query_and_cross_page_make_zero_ai_calls(world, probe, entry):
    """FAKE 夾具軸（場景可控）＋Real 產品入口 `app_ui2.py`（D-QA-1425 SHOULD②）。Real 另含日 K 期間 radio（20／60）。"""
    stats = run_browsing_flows(world, entry)
    assert stats["queries"] == 4 and stats["pages"] == 6 and stats["clicks"] >= 1, stats      # 流程真的跑到（防空轉）
    if entry == "real":
        assert stats["radio"] >= 2, stats                      # Real 才有日 K 期間 radio；FAKE 夾具不畫（不強制）
    assert probe.events == [], probe.events
    assert probe.sdk_loaded() == set(), probe.sdk_loaded()


# ── 負控：5 種管道注入「自動 caller」→ 探針必須轉紅 ───────────────────────────────
def _inject_via_post_gemini():
    AIF.post_gemini("k", "p")


def _inject_via_default_gemini_call():
    MSL._default_gemini_call("p")


def _inject_via_requests():
    try:
        requests.Session().request("POST", "https://generativelanguage.googleapis.com/v1/models/x:generateContent")
    except requests.exceptions.RequestException:
        pass


def _inject_via_dns():
    try:
        socket.getaddrinfo("api.anthropic.com", 443)
    except OSError:
        pass


def _inject_via_sdk_import():
    import types
    sys.modules.setdefault("anthropic", types.ModuleType("anthropic"))


@pytest.mark.parametrize("inject", [_inject_via_post_gemini, _inject_via_default_gemini_call, _inject_via_requests, _inject_via_dns,
                                    _inject_via_sdk_import], ids=lambda f: f.__name__.replace("_inject_via_", ""))
@pytest.mark.parametrize("entry", ["fake", "real"])
def test_negative_control_an_automatic_caller_in_the_lookup_flow_turns_the_probe_red(world, probe, monkeypatch, inject, entry):
    """把『自動 caller』掛進查詢流程（每次查詢都呼叫）→ 同一套流程的探針必須非零。"""
    real = svc.run_local_lookup_with_research_evidence

    def with_auto_ai(request, **kw):
        inject()
        return real(request, **kw)

    monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", with_auto_ai)
    monkeypatch.delitem(sys.modules, "anthropic", raising=False)
    try:
        run_browsing_flows(world, entry)
        assert probe.total > 0, f"注入 {inject.__name__} 沒被探針抓到"
    finally:
        sys.modules.pop("anthropic", None)


def test_negative_control_static_closure_detector_flags_an_auto_caller_added_to_a_view(tmp_path):
    """靜態偵測器對『view 內新增自動 caller』的真實原始碼形態必須回報（與閉包掃描用同一個 `llm_call_sites`）。"""
    src = (ROOT / "src/ui2/views/target.py").read_text(encoding="utf-8")
    assert llm_call_sites(src) == []
    bad = src + "\n\ndef _auto():\n    from src.services.ai_fetcher import post_gemini\n    return post_gemini('k', 'p')\n"
    assert llm_call_sites(bad) != []

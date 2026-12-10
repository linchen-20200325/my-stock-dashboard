"""G-A：AI 外送點（`post_gemini`／`gemini_call`／`ai_fetcher`）production 引用者＝具名封閉清單（AST 實掃）。

意義：持股摘要／週報 prompt 會送到第三方 LLM。哪些檔案可以接 AI 外送點是一件**隱私事實**，
新增任何引用者必須先經隱私裁示（#1199 c7572586166 Q1），不得靠「順手加一支」進來。
本測試把「現況」釘成清單；清單是事實不是豁免——⛔ 不得為了讓測試綠而擴充清單，擴充前先取得裁示。

範圍：src／scripts／mcp_server 全樹 ＋ 根目錄 app.py／app_ui2.py（app.py 以注入方式把 gemini_call 交給 UI）。
判定（AST，不看註解／docstring 字面）：from-import 或 import 名為 ai_fetcher／post_gemini／gemini_call；
呼叫（Name／Attribute 結尾為上述名稱）；任何 Name／Attribute 參照。字串常數等於上述名稱（getattr／importlib
動態繞過）＝另一條守衛，現況必須為 0。
⚠️ 不在範圍：呼叫圖（誰 import 了 weekly_review_service 等「引用者」模組）、直接打 Gemini HTTP 端點的檔案、
定義檔本身（ai_fetcher.py／app_ai_service.py）。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

_REPO = pathlib.Path(__file__).resolve().parents[1]
_ROOTS = ("src", "scripts", "mcp_server")
_ROOT_FILES = ("app.py", "app_ui2.py")
_NAMES = frozenset({"post_gemini", "gemini_call", "ai_fetcher"})
_DEFINERS = frozenset({"src/services/ai_fetcher.py", "src/services/app_ai_service.py"})

# ── 現況事實（2026-12-10 AST 實掃）。新增者須先經隱私裁示（#1199 c7572586166 Q1）；⛔ 不加豁免。──
# 非 UI（production 外送路徑）。GPT Q1（#1199 c7574516879）：持股推播 push_holdings_daily／週報 weekly_review_service 已**移出**（不再外送私資料；
# 清單只縮不增，且 tests/test_guard_gemini_private_egress_q1.py 另以 AST＋行為守衛禁止它們再引用外送點）：
_NON_UI = frozenset({
    "scripts/push_daily_signals.py",            # 每日訊號推播（post_gemini）
    "src/services/financial_health_engine.py",  # 財報體檢 AI（post_gemini）
    "src/services/macro_state_locker.py",       # 總經鎖定 AI（post_gemini）
})
# 舊 UI v1（DEC-019：不動，僅列為現況）：
_OLD_UI = frozenset({
    "app.py",
    "src/ui/tabs/macro/section_news_ai.py",
    "src/ui/tabs/stock_sections/section_when_buy_sell.py",
    "src/ui/tabs/tab_macro.py",
    "src/ui/tabs/tab_stock.py",
    "src/ui/tabs/tab_stock_grp.py",
    "src/ui/views/page_hold.py",
})
CLOSED_LIST = _NON_UI | _OLD_UI


def _hits_in_source(src: str) -> set[str]:
    """回此原始碼命中的訊號集合（空＝未引用）。語法錯誤 → 直接拋（Fail Loud，不當作沒命中）。"""
    hit: set[str] = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.ImportFrom):
            if n.module and n.module.split(".")[-1] == "ai_fetcher":
                hit.add("import:ai_fetcher")
            hit.update("import:" + a.name for a in n.names if a.name in _NAMES)
        elif isinstance(n, ast.Import):
            if any(a.name.split(".")[-1] == "ai_fetcher" for a in n.names):
                hit.add("import:ai_fetcher")
        elif isinstance(n, ast.Call):
            f = n.func
            nm = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if nm in _NAMES:
                hit.add("call:" + nm)
        elif isinstance(n, ast.Name) and n.id in _NAMES:
            hit.add("ref:" + n.id)
        elif isinstance(n, ast.Attribute) and n.attr in _NAMES:
            hit.add("ref:" + n.attr)
    return hit


def _dynamic_name_strings(src: str) -> list[str]:
    return [n.value for n in ast.walk(ast.parse(src))
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip() in _NAMES]


def _py_files() -> list[pathlib.Path]:
    out: list[pathlib.Path] = []
    for r in _ROOTS:
        out += sorted((_REPO / r).rglob("*.py"))
    out += [_REPO / f for f in _ROOT_FILES if (_REPO / f).exists()]
    return out


def _scan() -> dict[str, set[str]]:
    res: dict[str, set[str]] = {}
    for p in _py_files():
        rel = p.relative_to(_REPO).as_posix()
        if rel in _DEFINERS:
            continue
        h = _hits_in_source(p.read_text(encoding="utf-8"))
        if h:
            res[rel] = h
    return res


def test_referencers_equal_closed_list():
    got = set(_scan())
    assert got == set(CLOSED_LIST), (
        f"AI 外送點引用者與封閉清單不符。新增（須先經隱私裁示 #1199 c7572586166 Q1）：{sorted(got - CLOSED_LIST)}；"
        f"清單殘留（檔已不再引用或已刪除，須更新清單事實）：{sorted(CLOSED_LIST - got)}")


def test_scan_is_not_vacuous():
    assert len(_py_files()) > 200
    assert _NON_UI <= set(_scan()) and _OLD_UI <= set(_scan())
    # 非 UI 路徑必須有真正的 call（不是只有 import）。
    scan = _scan()
    for f in _NON_UI:
        assert any(s.startswith("call:") for s in scan[f]), f


def test_no_dynamic_name_strings():
    """字串常數等於外送點名稱（getattr／importlib 繞過 AST 引用）＝現況 0。"""
    bad = {}
    for p in _py_files():
        rel = p.relative_to(_REPO).as_posix()
        s = _dynamic_name_strings(p.read_text(encoding="utf-8"))
        if s and rel not in _DEFINERS:
            bad[rel] = s
    assert not bad, bad


def test_lists_disjoint_and_normalized():
    assert not (_NON_UI & _OLD_UI)
    assert all(p.endswith(".py") and "\\" not in p for p in CLOSED_LIST)


# ── 負控：注入一個新引用者，掃描器必須抓到（證明有鑑別力）──
@pytest.mark.parametrize("snippet", [
    "from src.services.ai_fetcher import post_gemini\npost_gemini('k', 'p')\n",
    "from src.services import ai_fetcher\nai_fetcher.post_gemini('k', 'p')\n",
    "import src.services.ai_fetcher as af\n",
    "from src.services.app_ai_service import gemini_call\n",
    "def f(fn):\n    return fn\nf(gemini_call)\n",
    "x = svc.gemini_call('p')\n",
])
def test_negative_control_detects_new_referencer(snippet):
    assert _hits_in_source(snippet)


def test_negative_control_injected_file_turns_red():
    """把新檔當作多出的引用者合併進實掃結果 → 與封閉清單的等式必須不成立。"""
    scan = _scan()
    scan["src/services/new_leaky_notifier.py"] = _hits_in_source("from src.services.ai_fetcher import post_gemini\n")
    assert set(scan) != set(CLOSED_LIST)


def test_negative_control_removed_entry_turns_red():
    assert set(_scan()) != set(CLOSED_LIST - {"scripts/push_daily_signals.py"})


def test_negative_control_dynamic_string_detected():
    assert _dynamic_name_strings("getattr(mod, 'post_gemini')(k, p)\n") == ["post_gemini"]


def test_comments_and_docstrings_do_not_count():
    assert not _hits_in_source('"""提到 post_gemini 與 gemini_call 的文件字串"""\n# gemini_call in comment\nx = 1\n')

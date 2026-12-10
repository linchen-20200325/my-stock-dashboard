"""G-C：Gemini 直連端點（`generativelanguage.googleapis.com`）字串常數所在檔案＝具名封閉清單（AST 實掃）。

為什麼：#1618 G-A 只鎖 `post_gemini`／`gemini_call`／`ai_fetcher` 三個外送點的引用者；任何檔案也可以不經它們、
直接把 prompt／內容 POST 到 Gemini 端點（G1 非作者實證：6 檔）。本守衛鎖「端點字串出現在哪些檔」。
清單＝現況事實，新增檔案須先經隱私裁示（#1199 c7572586166 Q1）；移除或搬動檔案須同步更新清單；⛔ 無豁免、無白名單。

範圍（⚠️ 只鎖端點集合，不防自由文字內私資；Q1 隱私語意待 GPT）：
· 掃 src／scripts／mcp_server 全樹＋根目錄 app*.py 的 AST 字串常數（含 f-string 的常數片段；註解、docstring 不計）。
· 主針為完整主機名；另以較寬的 `generativelanguage` 子字串作為「拆字串繞過」的第二針，現況兩針結果必須相同。
· 另鎖：不得直接 import Google 的 Gemini SDK（google.generativeai／google.genai）。
· 不涵蓋：非 .py 檔（workflow／設定）、動態組字串（"generative"+"language" 拼接）、以環境變數取得的端點。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

_REPO = pathlib.Path(__file__).resolve().parents[1]
_ROOTS = ("src", "scripts", "mcp_server")
_HOST = "generativelanguage.googleapis.com"
_NEEDLE_WIDE = "generativelanguage"

# ── 現況事實（2026-12-10 AST 實掃）。新增須先經隱私裁示（#1199 c7572586166 Q1）；⛔ 不加豁免 ──
CLOSED_LIST = frozenset({
    "src/services/ai_fetcher.py",          # 單 key HTTP transport（post_gemini）
    "src/services/app_ai_service.py",      # 多 key 金鑰池 gemini_call
    "src/services/ai_qa_service.py",       # AI 問答（直打 :generateContent，未經 post_gemini／gemini_call）
    "src/ui/pages/sidebar_health.py",      # 側欄健康度探測
    "src/ui/pages/api_diagnostic.py",      # API 診斷頁
    "src/data/core/data_registry.py",      # 登記簿（診斷／ping URL）
})


def _docstring_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            b = n.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) \
                    and isinstance(b[0].value.value, str):
                ids.add(id(b[0].value))
    return ids


def _has_needle(src: str, needle: str) -> bool:
    """AST 字串常數（不含 docstring）含 needle → True。語法錯誤直接拋（Fail Loud）。"""
    tree = ast.parse(src)
    doc = _docstring_ids(tree)
    return any(isinstance(n, ast.Constant) and isinstance(n.value, str) and needle in n.value
               and id(n) not in doc for n in ast.walk(tree))


def _sdk_import(src: str) -> bool:
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            if any(a.name.startswith(("google.generativeai", "google.genai", "vertexai")) for a in n.names):
                return True
        elif isinstance(n, ast.ImportFrom):
            m = n.module or ""
            if m.startswith(("google.generativeai", "google.genai", "vertexai")):
                return True
            if m == "google" and any(a.name in ("generativeai", "genai") for a in n.names):
                return True
    return False


def _py_files() -> list[pathlib.Path]:
    out: list[pathlib.Path] = []
    for r in _ROOTS:
        out += sorted((_REPO / r).rglob("*.py"))
    out += sorted(_REPO.glob("app*.py"))
    return out


def _scan(needle: str) -> set[str]:
    return {p.relative_to(_REPO).as_posix() for p in _py_files()
            if _has_needle(p.read_text(encoding="utf-8"), needle)}


def test_endpoint_files_equal_closed_list():
    got = _scan(_HOST)
    assert got == set(CLOSED_LIST), (
        f"Gemini 端點字串所在檔案與封閉清單不符。新增（須先經隱私裁示 #1199 c7572586166 Q1）：{sorted(got - CLOSED_LIST)}；"
        f"清單殘留（檔已不含端點或已刪除，須同步更新清單）：{sorted(CLOSED_LIST - got)}")


def test_wide_needle_gives_same_set():
    """第二針：較寬子字串（防拆字串繞過）與主針結果相同。"""
    assert _scan(_NEEDLE_WIDE) == _scan(_HOST)


def test_no_gemini_sdk_import():
    bad = sorted(p.relative_to(_REPO).as_posix() for p in _py_files()
                 if _sdk_import(p.read_text(encoding="utf-8")))
    assert bad == [], bad


def test_scan_is_not_vacuous():
    assert len(_py_files()) > 200
    assert all((_REPO / f).exists() for f in CLOSED_LIST)


# ── 負控 ──
@pytest.mark.parametrize("snippet", [
    'URL = "https://generativelanguage.googleapis.com/v1beta/models"\n',
    'u = f"https://generativelanguage.googleapis.com/v1/{m}:generateContent"\n',
    'requests.post("generativelanguage.googleapis.com", json=x)\n',
])
def test_negative_control_detects_endpoint(snippet):
    assert _has_needle(snippet, _HOST) and _has_needle(snippet, _NEEDLE_WIDE)


def test_negative_control_split_string_caught_by_wide_needle():
    s = 'h = "https://generativelanguage" + ".googleapis.com/v1"\n'
    assert not _has_needle(s, _HOST) and _has_needle(s, _NEEDLE_WIDE)


def test_negative_control_injected_referencer_turns_red():
    got = _scan(_HOST) | {"src/services/new_leaky_sender.py"}
    assert got != set(CLOSED_LIST)


def test_negative_control_removed_entry_turns_red():
    assert _scan(_HOST) != set(CLOSED_LIST - {"src/services/ai_qa_service.py"})


@pytest.mark.parametrize("snippet", [
    "import google.generativeai as genai\n", "from google import genai\n",
    "from google.generativeai import GenerativeModel\n", "import vertexai\n",
])
def test_negative_control_sdk_import_detected(snippet):
    assert _sdk_import(snippet)


def test_comments_and_docstrings_do_not_count():
    s = '"""說明 generativelanguage.googleapis.com"""\n# generativelanguage.googleapis.com\nx = 1\n'
    assert not _has_needle(s, _HOST)

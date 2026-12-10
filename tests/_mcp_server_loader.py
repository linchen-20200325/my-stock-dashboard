"""測試輔助：載入 mcp_server.server，**不依賴 fastmcp 安裝**（CI fast lane 只裝 requirements.txt）。

fastmcp 已安裝 → 回真模組（含 FastMCP 註冊，供「工具確實註冊」測試用）；
未安裝 → 以最小 FastMCP 替身（`.tool` 原樣回傳函式）載入，載入後立即還原 sys.modules／套件屬性，
不把替身殘留給後續測試。被測的 `_xxx_impl` 與裝飾器無關，替身不影響被測邏輯。
"""
from __future__ import annotations

import importlib
import sys
import types


def fastmcp_installed() -> bool:
    try:
        import fastmcp  # noqa: F401
        return True
    except Exception:  # noqa: BLE001 — 未安裝／匯入失敗皆視為不可用
        return False


def fake_fastmcp_module():
    """最小 FastMCP 替身模組（`.tool` 原樣回傳函式）。"""
    class _FakeMCP:
        def __init__(self, *a, **k):
            pass

        def tool(self, fn=None, **k):
            return fn if fn is not None else (lambda f: f)

        def run(self, *a, **k):
            raise AssertionError("測試不應啟動 MCP server")

    fake = types.ModuleType("fastmcp")
    fake.FastMCP = _FakeMCP
    return fake


def load_server():
    if fastmcp_installed():
        return importlib.import_module("mcp_server.server")

    fake = fake_fastmcp_module()
    import mcp_server as _pkg
    _old_mod = sys.modules.get("mcp_server.server")
    _old_attr = getattr(_pkg, "server", None)
    _old_fm = sys.modules.get("fastmcp")
    sys.modules["fastmcp"] = fake
    sys.modules.pop("mcp_server.server", None)
    try:
        mod = importlib.import_module("mcp_server.server")
    finally:
        sys.modules.pop("mcp_server.server", None)
        if _old_mod is not None:
            sys.modules["mcp_server.server"] = _old_mod
        if _old_fm is not None:
            sys.modules["fastmcp"] = _old_fm
        else:
            sys.modules.pop("fastmcp", None)
        if _old_attr is not None:
            _pkg.server = _old_attr
        elif hasattr(_pkg, "server"):
            delattr(_pkg, "server")
    return mod

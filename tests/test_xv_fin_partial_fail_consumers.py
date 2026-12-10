"""財報部分失敗旗標（fetch_financial_statements(failed=)）的 consumer 接線（40·§1 Fail Loud, Never Fake）。

fetcher 早已把「沒拿到 FinMind 成功回應的 dataset」寫進呼叫端傳入的 `failed` dict，但 repo 內無 consumer：
- MCP `stock_health`：缺一張表的 dict（無 error）會被餵進引擎 → 缺料當 N/A、誤產評級。
本檔釘：部分失敗 → ok:False＋失敗 dataset 清單、不呼叫引擎、不補值；全成功／舊簽名替身 → 行為與修前逐字相同（負控）。
（`compute_one_stock_trend` 無現行 caller／`ai_qa_service` 僅舊 UI 可達，依 AI2 縮範圍本次不改，記為具名缺口。）
"""
from __future__ import annotations

import pytest

import src.data.core.financial_statements_fetcher as ffs
import src.services.financial_health_engine as fhe

_FIN = {"revenue": 100}


@pytest.fixture
def server(monkeypatch):
    """以最小 FastMCP 替身載入 mcp_server.server（`.tool` 原樣回傳函式）→ 不依賴 fastmcp 安裝，CI fast lane 也實跑。
    `_stock_health_impl` 與裝飾器無關，替身不影響被測邏輯；測後還原 sys.modules。"""
    import importlib
    import sys
    import types

    class _FakeMCP:
        def __init__(self, *a, **k):
            pass

        def tool(self, fn=None, **k):
            return fn if fn is not None else (lambda f: f)

        def run(self, *a, **k):
            raise AssertionError("測試不應啟動 MCP server")
    fake = types.ModuleType("fastmcp")
    fake.FastMCP = _FakeMCP
    import mcp_server as _pkg
    _old_mod = sys.modules.get("mcp_server.server")
    _old_attr = getattr(_pkg, "server", None)
    monkeypatch.setitem(sys.modules, "fastmcp", fake)
    sys.modules.pop("mcp_server.server", None)
    mod = importlib.import_module("mcp_server.server")
    yield mod
    # 還原：不把偽造載入的 server 留給後續測試（sys.modules 與套件屬性都要還）
    sys.modules.pop("mcp_server.server", None)
    if _old_mod is not None:
        sys.modules["mcp_server.server"] = _old_mod
    if _old_attr is not None:
        _pkg.server = _old_attr
    elif hasattr(_pkg, "server"):
        delattr(_pkg, "server")


def _engine(monkeypatch, calls: list):
    def _analyze(k, sid, fd, **kw):
        calls.append("analyze")
        return {"business_model_dna": "X"}
    monkeypatch.setattr(fhe, "analyze_financial_health", _analyze)
    monkeypatch.setattr(fhe, "no_ai_overall_verdict",
                        lambda fd, fh: {"grade": "A+", "score_pct": 90, "headline": "h", "comment": "c",
                                        "pass_items": [], "fail_items": []})


# ── MCP stock_health ───────────────────────────────────────────
def test_stock_health_部分dataset失敗_回ok_false_不呼叫引擎(monkeypatch, server):
    calls: list = []
    _engine(monkeypatch, calls)

    def _fetch(sid, token="", *, failed=None):
        failed.update({"TaiwanStockCashFlowsStatement": "status=402"})
        return dict(_FIN)                       # 少一張表、無 error（修前會被當成功）
    monkeypatch.setattr(ffs, "fetch_financial_statements", _fetch)
    out = server._stock_health_impl("2330")
    assert out["ok"] is False and "grade" not in out
    assert out["failed_datasets"] == {"TaiwanStockCashFlowsStatement": "status=402"}
    assert "TaiwanStockCashFlowsStatement" in out["error"] and "status=402" in out["error"]
    assert calls == []                          # 不呼叫引擎、不產評級


def test_stock_health_全成功_輸出與修前逐字相同(monkeypatch, server):
    """負控：failed 未被寫入（全 200）→ 輸出鍵值與修前完全一致（無 failed_datasets 鍵、評級照產）。"""
    calls: list = []
    _engine(monkeypatch, calls)
    monkeypatch.setattr(ffs, "fetch_financial_statements", lambda sid, token="", *, failed=None: dict(_FIN))
    out = server._stock_health_impl("2330")
    out.pop("as_of")
    # MCP-CONTRACT-ASOF（加性）：新增揭露欄白名單；其餘鍵值（含評級）必須與修前逐字相同，且不得多出白名單外的鍵
    _additive = {"fetched_at", "data_as_of", "period", "periods_behind", "expected_period",
                 "sources", "source_fetched_at"}
    assert set(out) - _additive == {"ok", "stock_id", "grade", "score_pct", "headline", "comment",
                                    "pass_items", "fail_items", "business_model_dna"}
    assert {k: v for k, v in out.items() if k not in _additive} == {
        "ok": True, "stock_id": "2330", "grade": "A+", "score_pct": 90, "headline": "h", "comment": "c",
        "pass_items": [], "fail_items": [], "business_model_dna": "X"}
    assert calls == ["analyze"]

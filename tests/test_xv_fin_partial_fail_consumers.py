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


def _server():
    pytest.importorskip("fastmcp")      # CI fast lane 未裝 fastmcp → skip
    from mcp_server import server
    return server


def _engine(monkeypatch, calls: list):
    def _analyze(k, sid, fd, **kw):
        calls.append("analyze")
        return {"business_model_dna": "X"}
    monkeypatch.setattr(fhe, "analyze_financial_health", _analyze)
    monkeypatch.setattr(fhe, "no_ai_overall_verdict",
                        lambda fd, fh: {"grade": "A+", "score_pct": 90, "headline": "h", "comment": "c",
                                        "pass_items": [], "fail_items": []})


# ── MCP stock_health ───────────────────────────────────────────
def test_stock_health_部分dataset失敗_回ok_false_不呼叫引擎(monkeypatch):
    calls: list = []
    _engine(monkeypatch, calls)

    def _fetch(sid, token="", *, failed=None):
        failed.update({"TaiwanStockCashFlowsStatement": "status=402"})
        return dict(_FIN)                       # 少一張表、無 error（修前會被當成功）
    monkeypatch.setattr(ffs, "fetch_financial_statements", _fetch)
    out = _server()._stock_health_impl("2330")
    assert out["ok"] is False and "grade" not in out
    assert out["failed_datasets"] == {"TaiwanStockCashFlowsStatement": "status=402"}
    assert "TaiwanStockCashFlowsStatement" in out["error"] and "status=402" in out["error"]
    assert calls == []                          # 不呼叫引擎、不產評級


def test_stock_health_全成功_與修前逐字相同(monkeypatch):
    calls: list = []
    _engine(monkeypatch, calls)
    monkeypatch.setattr(ffs, "fetch_financial_statements", lambda sid, token="", *, failed=None: dict(_FIN))
    new = _server()._stock_health_impl("2330")
    monkeypatch.setattr(ffs, "fetch_financial_statements", lambda sid, token="": dict(_FIN))   # 舊簽名替身
    old = _server()._stock_health_impl("2330")
    for d in (new, old):
        d.pop("as_of")
    assert new == old and new["ok"] is True and new["grade"] == "A+" and "failed_datasets" not in new
    assert calls == ["analyze", "analyze"]

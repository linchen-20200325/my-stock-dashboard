"""財報部分失敗旗標（fetch_financial_statements(failed=)）的 consumer 接線（40·§1 Fail Loud, Never Fake）。

fetcher 早已把「沒拿到 FinMind 成功回應的 dataset」寫進呼叫端傳入的 `failed` dict，但 repo 內無 consumer：
- MCP `stock_health`：缺一張表的 dict（無 error）會被餵進引擎 → 缺料當 N/A、誤產評級。
- `compute_one_stock_trend`：同條件仍 analyze＋save_snapshot → 把缺表體檢寫成快照（污染後續季 diff）。
本檔釘：部分失敗 → ok:False／不寫快照（含失敗 dataset 清單、不補值）；全成功／舊簽名替身 → 行為與修前逐字相同（負控）。
"""
from __future__ import annotations

import pandas as pd
import pytest

import src.data.core.financial_statements_fetcher as ffs
import src.services.financial_health_engine as fhe
from src.compute.health.fin_trend_score import compute_one_stock_trend

_FIN = {"revenue": 100}


def _server():
    pytest.importorskip("fastmcp")      # CI fast lane 未裝 fastmcp → 僅 server 兩案 skip，trend 三案照跑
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


# ── compute_one_stock_trend ────────────────────────────────────
def _run(monkeypatch, fetch, snaps: dict | None = None):
    import src.data.stock.monthly_revenue_fetcher as mrf
    monkeypatch.setattr(mrf, "fetch_monthly_revenue",
                        lambda sid, months=15: pd.DataFrame({"date": pd.date_range("2025-01-01", periods=15, freq="MS"),
                                                             "revenue": [100.0] * 15}))
    saved: list = []
    snaps = dict(snaps or {})

    def _save(sid, ym, fh):
        saved.append((sid, ym))
        snaps[ym] = fh
    row = compute_one_stock_trend(
        "2330", "202611", "tok", 0.65,
        fetch_financial_statements=fetch,
        analyze_financial_health=lambda *a, **k: {"net_income": 1},
        list_snapshots=lambda sid: sorted(snaps, reverse=True),
        load_snapshot=lambda sid, ym: snaps.get(ym),
        save_snapshot=_save,
    )
    return row, saved


def test_trend_部分dataset失敗_不寫快照_回明確失敗標記(monkeypatch):
    def _fetch(sid, token="", *, failed=None):
        failed.update({"TaiwanStockBalanceSheet": "status=429"})
        return dict(_FIN)
    row, saved = _run(monkeypatch, _fetch)
    assert saved == []                                     # 不寫快照（含上季 bootstrap）
    assert row["fin_fetch_failed"] == ["TaiwanStockBalanceSheet"]
    assert "TaiwanStockBalanceSheet" in row["note"] and "未寫入快照" in row["note"]


def test_trend_全成功_行為與舊簽名替身逐鍵相同且無失敗鍵(monkeypatch):
    new_row, new_saved = _run(monkeypatch, lambda sid, token="", *, failed=None: dict(_FIN))
    old_row, old_saved = _run(monkeypatch, lambda sid, token="": dict(_FIN))
    assert new_row == old_row and new_saved == old_saved == [("2330", "202611")]
    assert "fin_fetch_failed" not in new_row


def test_trend_既有快照不被部分失敗動到(monkeypatch):
    def _fetch(sid, token="", *, failed=None):
        failed.update({"d": "e"})
        return dict(_FIN)
    row, saved = _run(monkeypatch, _fetch, snaps={"202610": {"net_income": 1}})
    assert saved == [] and row["snap_ym"] == "202610" and row["snap_stale"] is True

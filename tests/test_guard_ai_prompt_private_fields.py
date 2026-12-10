"""G-B：送往第三方 LLM 的 prompt 不得夾帶私欄（張數／均價／市值／Sheet ID／組合名）。

範圍（⚠️ 只防「私欄外流」，不防「字串欄注入」）：
  · 防：持股列／digest 上的私欄（lots、avg_price、市值、sheet_id、portfolio_name…）被 prompt 組字函式原樣帶出。
  · 不防：被允許輸出的字串欄（代號、建議動作、類型、燈號…）本身含私密字樣——那是上游資料內容，
    不是欄位外流；負控明示「sentinel 放進會被輸出的欄位 → 本守衛必須轉紅」以證明有鑑別力。
被測：`dividend_station_service.build_summary_prompt`（經真實 `build_station_rows`→`build_station_digest` 管線與
手組 digest 兩條）、`weekly_review_prompt.build_holding_fact_lines`／`build_weekly_review_prompt`。
⛔ 不改 src、不改文案；若 sentinel 已出現在輸出＝現況有私欄外流，須停手回報，不得改測試遷就。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from shared import dividend_station_thresholds as T
from src.compute.notify.weekly_review_prompt import build_holding_fact_lines, build_weekly_review_prompt
from src.services import dividend_station_service as svc

LOTS = 7777123                      # 張數 sentinel
AVG = "4321.98765"                  # 均價 sentinel
MKT = 987654321                     # 市值 sentinel
SHEET = "SHEETID-SENTINEL-Zq9x"
PORT = "PORTFOLIO-SENTINEL-我的私人組合"
SENTINELS = (str(LOTS), AVG, str(MKT), "987,654,321", SHEET, PORT, "SENTINEL")


def _leaks(text: str) -> list[str]:
    return [s for s in SENTINELS if s in text]


def _wk(n=60, lo=80, hi=120):
    idx = pd.date_range("2022-01-07", periods=n, freq="W-FRI")
    return pd.Series(np.linspace(lo, hi, n), index=idx)


def _metrics(ticker, asset_kind="etf"):
    return {"current_price": 130.0 if ticker == "2330" else 120.0, "weekly_close": _wk(), "premium_pct": 0.3, "sharpe": 1.1, "total_return_1y_pct": 15,
            "annual_yield_pct": 6, "inception_years": 8, "ann_return_3y_pct": 10, "cum_return_3y_pct": None,
            "peer_ranks": {m: 0.2 for m in T.PEER_WINDOWS_MONTHS}}


def _private_holdings():
    return [
        {"ticker": "0056", "name": "高股息", "asset_class": T.ASSET_CORE, "held": True,
         "lots": LOTS, "avg_price": float(AVG), "市值": MKT, "sheet_id": SHEET, "portfolio_name": PORT},
        {"ticker": "2330", "name": "台積電", "asset_class": T.ASSET_SATELLITE, "held": True,
         "lots": LOTS, "avg_price": float(AVG), "market_value": MKT, "sheet_id": SHEET, "portfolio_name": PORT},
    ]


# ── 真實管線：rows → digest → prompt ─────────────────────────────────
def test_pipeline_prompt_has_no_private_fields():
    rows = svc.build_station_rows(_private_holdings(), vix=18.0, metrics_fn=_metrics)
    digest = svc.build_station_digest(rows, 18.0)
    # 前提：真管線確實吃進私欄、且配置／停利路徑有被走到（否則斷言是空轉）。
    assert any(r.get("張數") == float(LOTS) and r.get("均價") == float(AVG) for r in rows)
    assert all(isinstance(r.get("市值"), float) and r["市值"] > 0 for r in rows)
    assert digest["allocation"] is not None and digest["allocation"]["total_value"] > 0
    prompt = svc.build_summary_prompt(digest)
    assert "實際配置" in prompt and "有效判斷檔數：2" in prompt
    assert _leaks(prompt) == []
    # 市值／總市值（由 lots×價 推得的私密數字）也不得以任何整數字面出現。
    for r in rows:
        assert str(int(r["市值"])) not in prompt
    assert str(int(digest["allocation"]["total_value"])) not in prompt
    assert _leaks(svc.build_summary_prompt(digest, switch={"switch_out": [], "switch_in": []})) == []


# ── 手組 digest：私欄塞在 digest 頂層／列內，prompt 不得帶出 ──────────────
def _synthetic_digest(**extra):
    d = {"total": 2, "vix": 22.5,
         "reds": [], "held_reds": [{"代號": "0056", "建議動作": "續抱"}],
         "adds": [{"代號": "2330", "235": "🟡", "加碼金": "10%"}], "watch_adds": [], "errors": [],
         "allocation": {"core_pct": 60.0, "sat_pct": 40.0, "core_target": 80.0, "sat_target": 20.0,
                        "core_dev": -20.0, "partial": False, "total_value": MKT, "held_n": 2, "valued_n": 2},
         "take_profit": []}
    d.update(extra)
    return d


def test_synthetic_digest_private_keys_not_leaked():
    d = _synthetic_digest(lots=LOTS, avg_price=AVG, 市值=MKT, sheet_id=SHEET, portfolio_name=PORT,
                          holdings=[{"代號": "0056", "lots": LOTS, "avg_price": AVG, "市值": MKT}])
    d["held_reds"][0]["lots"] = LOTS
    d["adds"][0]["avg_price"] = AVG
    d["adds"][0]["市值"] = MKT
    d["take_profit"] = [{"代號": "2330", "損益%": 20.0, "均價": AVG, "張數": LOTS, "市值": MKT}]
    assert _leaks(svc.build_summary_prompt(d)) == []


# ── 週報：build_holding_fact_lines／build_weekly_review_prompt ───────────
def _weekly_rows(**extra):
    base = {"代號": "0056", "類型": "ETF", "燈號": "🟢", "相對基準%": -1.5, "連敗季數": 2}
    base.update(extra)
    return [base]


def test_weekly_fact_lines_private_fields_not_leaked():
    rows = _weekly_rows(張數=LOTS, 均價=AVG, 市值=MKT, lots=LOTS, avg_price=AVG, market_value=MKT,
                        sheet_id=SHEET, portfolio_name=PORT, 組合名=PORT)
    lines = build_holding_fact_lines(rows)
    assert lines and "0056" in lines[0]
    assert _leaks("\n".join(lines)) == []
    assert _leaks(build_weekly_review_prompt(["加權指數 收 20000"], rows, as_of="2026-12-10")) == []


# ── 負控：把 sentinel 放進「會被輸出」的欄位 → 偵測必須轉紅（證明守衛有鑑別力）──
def test_negative_control_prompt_output_field():
    d = _synthetic_digest()
    d["held_reds"] = [{"代號": SHEET, "建議動作": f"持有{LOTS}張"}]
    assert _leaks(svc.build_summary_prompt(d)) != []


def test_negative_control_pipeline_ticker_field():
    h = _private_holdings()
    h[0]["ticker"] = SHEET
    rows = svc.build_station_rows(h, vix=18.0, metrics_fn=_metrics)
    digest = svc.build_station_digest(rows, 18.0)
    digest["held_reds"] = [{"代號": SHEET, "建議動作": "x"}]
    assert _leaks(svc.build_summary_prompt(digest)) != []


def test_negative_control_weekly_output_fields():
    assert _leaks("\n".join(build_holding_fact_lines(_weekly_rows(代號=SHEET)))) != []
    assert _leaks("\n".join(build_holding_fact_lines(_weekly_rows(類型=PORT)))) != []
    assert _leaks(build_weekly_review_prompt([f"組合 {PORT}"], _weekly_rows(), as_of="2026-12-10")) != []


def test_leak_detector_basic():
    assert _leaks("沒有私欄") == [] and _leaks(f"x{MKT}y") == [str(MKT)]

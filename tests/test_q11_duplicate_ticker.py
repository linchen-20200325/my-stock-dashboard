"""Q11 重複代號（GPT #1199 c7574516879；AI2 核定 Q-a／Q-b／Q-c＝A）。

修前三條鏈：
  1. UI：`2330` 與 `2330.TW` 兩列都進 `build_station_rows`，`compute_portfolio_totals` 逐列累加 → 同一檔雙算。
  2. LINE：`_build_entries`／`read_holdings` 以 `normalize_ticker` 靜默丟後列（只 log）→ 資料遺失且與 UI 口徑不一致。
  3. `.TW` 未正規化：UI 端看不出同一檔。
修後：身分衝突（持有列、`normalize_ticker` 後相同）→ 只偵測、不去重不加總；衝突列標 `KEY_INVALID_INPUTS=(張數, 均價)`
（重用 Z49 機制與既有客戶句，不新增文案）；受影響總額／配比／停利降級；非衝突列原值保留；張數／均價原值保留。
"""
from __future__ import annotations

import ast
import functools
import pathlib
import sys
import types

import numpy as np
import pandas as pd
import pytest

import scripts.push_holdings_daily as P
import src.services.dividend_station_service as S
from shared import dividend_station_thresholds as T
from shared import station_specs as SS

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SVC = "src/services/dividend_station_service.py"
_DUP_ANCHOR = "            _is_dup = bool(held and _dup_keys and T.normalize_ticker(tk) in _dup_keys)\n"
_DUP_OFF = "            _is_dup = False\n"
_CONFLICT = (SS.ITEM_LOTS, SS.ITEM_AVG_PRICE)

_WK = pd.Series(np.linspace(20, 30, 120), index=pd.date_range("2023-01-06", periods=120, freq="W-FRI"))


def _metrics(tk, kind):
    if kind == "etf":
        return dict(weekly_close=_WK, premium_pct=0.3, sharpe=0.8, total_return_1y_pct=10.0,
                    annual_yield_pct=5.0, inception_years=5.0, ann_return_3y_pct=8.0,
                    cum_return_3y_pct=25.0, peer_ranks={3: .2, 6: .2, 12: .2}, current_price=30.0)
    return {"mj_grade": None, "mj_score_pct": None, "mj_headline": "", "mj_fail_items": [],
            "kd_state": None, "current_price": 120.0, "name": "", "trend_verdict": None}


def _h(tk, kind, lots=1.0, avg=100.0, held=True):
    return {"ticker": tk, "name": tk, "asset_kind": kind, "lots": lots, "avg_price": avg, "held": held}




@functools.lru_cache(maxsize=None)
def _pre():
    """現行原始碼只拔 Q11 偵測（`_is_dup=False`）＝修前行為（雙算）。"""
    path = _ROOT / _SVC
    code = path.read_text(encoding="utf-8")
    assert code.count(_DUP_ANCHOR) == 1
    m = types.ModuleType("_q11_pre_svc")
    m.__file__ = str(path)
    sys.modules["_q11_pre_svc"] = m
    exec(compile(code.replace(_DUP_ANCHOR, _DUP_OFF), str(path), "exec"), m.__dict__)
    return m


# ── 偵測純函式 ───────────────────────────────────────────
@pytest.mark.parametrize("tickers,expect", [
    (["2330", "2330.TW"], {"2330"}),
    (["2330", "2330.tw", " 2330.TWO "], {"2330"}),
    (["2330", "2330"], {"2330"}),
    (["2330", "2317"], set()),
    (["", None, "  "], set()),                       # 空白不計、不爆
    ([], set()),
    (None, set()),
    (["0050", "00878", "0050.TW", "00878"], {"0050", "00878"}),
])
def test_ticker_conflict_keys(tickers, expect):
    assert T.ticker_conflict_keys(tickers) == frozenset(expect)


def test_conflict_keys_uses_the_single_normalizer(monkeypatch):
    """SSOT：偵測只走 `normalize_ticker`（換掉它，偵測跟著變；沒有第二套正規化）。"""
    monkeypatch.setattr(T, "normalize_ticker", lambda t: str(t)[:1])
    assert T.ticker_conflict_keys(["AB", "AC"]) == frozenset({"A"})


def test_conflict_detection_scales_linear():
    ks = [f"{1000 + i}" for i in range(20000)] + ["1000.TW"]
    assert T.ticker_conflict_keys(ks) == frozenset({"1000"})


# ── L3：build_station_rows ──────────────────────────────
def _dup_holdings():
    return [_h("2330", "stock", lots=1.0, avg=100.0), _h("2330.TW", "stock", lots=2.0, avg=90.0),
            _h("0050", "etf", lots=3.0, avg=25.0)]


def test_conflict_rows_flagged_values_retained_others_untouched():
    rows = S.build_station_rows(_dup_holdings(), vix=15.0, metrics_fn=_metrics)
    d = {r["代號"]: r for r in rows}
    for k, lots, avg in (("2330", 1.0, 100.0), ("2330.TW", 2.0, 90.0)):
        r = d[k]
        assert r[SS.KEY_INVALID_INPUTS] == _CONFLICT
        assert r["張數"] == lots and r["均價"] == avg           # 原值保留，不回推、不合併
        assert r["市值"] is None and r["損益%"] is None         # 歸屬不明的衍生值不算
    ok = d["0050"]
    assert SS.KEY_INVALID_INPUTS not in ok and ok["市值"] == 90.0   # 合法獨立資料原值


def test_totals_degrade_to_none_while_pre_fix_double_counts():
    rows = S.build_station_rows(_dup_holdings(), vix=15.0, metrics_fn=_metrics)
    assert S.compute_portfolio_totals(rows) is None
    pre = _pre()
    pre_rows = pre.build_station_rows(_dup_holdings(), vix=15.0, metrics_fn=_metrics)
    pre_tot = pre.compute_portfolio_totals(pre_rows)
    assert pre_tot is not None and pre_tot["held_n"] == 3        # 修前：同一檔當兩檔加總（雙算）


def test_allocation_and_take_profit_degrade_and_digest_uses_existing_sentences():
    rows = S.build_station_rows(_dup_holdings(), vix=15.0, metrics_fn=_metrics)
    assert S.compute_allocation_split(rows) is None
    assert S.flag_take_profit(rows) == []
    dg = S.build_station_digest(rows, vix=15.0)
    inv = {x["代號"]: x["項目"] for x in dg["invalid"]}
    for k in ("2330", "2330.TW"):
        assert (SS.ITEM_LOTS, SS.invalid_data_text(SS.ITEM_LOTS)) in inv[k]
        assert (SS.ITEM_AVG_PRICE, SS.invalid_data_text(SS.ITEM_AVG_PRICE)) in inv[k]
    assert "0050" not in inv


def test_no_conflict_is_byte_identical_to_pre_fix():
    hs = [_h("2330", "stock"), _h("0050", "etf", lots=3.0, avg=25.0), _h("2317", "stock", held=False)]
    a = S.build_station_rows(hs, vix=15.0, metrics_fn=_metrics)
    b = _pre().build_station_rows(hs, vix=15.0, metrics_fn=_metrics)
    assert repr(a) == repr(b)
    assert S.compute_portfolio_totals(a) == _pre().compute_portfolio_totals(b)


def test_watchlist_row_with_same_code_is_not_a_conflict():
    hs = [_h("2330", "stock"), _h("2330.TW", "stock", held=False)]
    rows = S.build_station_rows(hs, vix=15.0, metrics_fn=_metrics)
    assert all(SS.KEY_INVALID_INPUTS not in r for r in rows)
    assert S.compute_portfolio_totals(rows) is not None


def test_conflict_unions_with_z49_invalid_price():
    hs = [_h("2330", "stock"), _h("2330.TW", "stock")]

    def mf(tk, kind):
        m = _metrics(tk, kind)
        m["current_price"] = float("nan")
        return m
    rows = S.build_station_rows(hs, vix=15.0, metrics_fn=mf)
    assert all(r[SS.KEY_INVALID_INPUTS] == (SS.ITEM_LOTS, SS.ITEM_AVG_PRICE, SS.ITEM_PRICE) for r in rows)


def test_conflict_log_has_no_amounts(capsys):
    S.build_station_rows([_h("2330", "stock", lots=7.0, avg=654.0), _h("2330.TW", "stock", lots=8.0, avg=543.0)],
                         vix=15.0, metrics_fn=_metrics)
    out = capsys.readouterr().out
    assert "同檔重複列" in out and "654" not in out and "543" not in out


def test_mutation_detection_off_turns_the_guards_red():
    rows = _pre().build_station_rows(_dup_holdings(), vix=15.0, metrics_fn=_metrics)
    assert all(SS.KEY_INVALID_INPUTS not in r for r in rows if r["代號"] != "0050")


# ── LINE：不再靜默丟列 ───────────────────────────────────
def test_build_entries_keeps_duplicate_holdings_and_l3_degrades():
    hold = [{"ticker": "2330", "lots": 1, "avg_price": 600}, {"ticker": "2330.TW", "lots": 2, "avg_price": 590},
            {"ticker": "0050", "lots": 3, "avg_price": 25}]
    ent = P._build_entries(hold, ["2317"])
    assert [e["ticker"] for e in ent if e["held"]] == ["2330", "2330.TW", "0050"]
    rows = S.build_station_rows(ent, vix=15.0, metrics_fn=_metrics)
    assert S.compute_portfolio_totals(rows) is None
    assert S.build_station_digest(rows, vix=15.0)["allocation"] is None


def test_build_entries_log_has_no_amounts(capsys):
    P._build_entries([{"ticker": "2330", "lots": 1, "avg_price": 612}, {"ticker": "2330.TW", "lots": 2, "avg_price": 588}], [])
    out = capsys.readouterr().out
    assert "同檔重複列" in out and "612" not in out and "588" not in out


def _fn(rel: str, name: str) -> ast.FunctionDef:
    tree = ast.parse((_ROOT / rel).read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def test_tripwire_holdings_paths_never_drop_rows():
    """AST：`read_holdings` 不得有 continue／「保留首見」dict；`_build_entries` 持股迴圈在 seen 命中處不得 continue。"""
    rh = _fn("src/data/portfolio/gsheet_sa_reader.py", "read_holdings")
    assert not any(isinstance(n, ast.Continue) for n in ast.walk(rh))
    assert "_first" not in {n.id for n in ast.walk(rh) if isinstance(n, ast.Name)}
    be = _fn("scripts/push_holdings_daily.py", "_build_entries")
    first_loop = next(n for n in be.body if isinstance(n, ast.For))
    for node in ast.walk(first_loop):
        if isinstance(node, ast.If) and "seen" in ast.unparse(node.test):
            assert not any(isinstance(c, ast.Continue) for c in ast.walk(node))

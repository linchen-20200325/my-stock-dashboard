"""Q25（客戶 Gate：GPT #1199 c7582809812；AI2 核可 A–F）：夏普無風險利率非即時 → 健檢 B 暫不評等。

釘住：
- 判定來源是 `fetch_metrics` 的**來源旗標**（FEDFUNDS 注入成功與否／例外退 rf=0），不是「值 == 5.33」；
- `health_b(rf_is_default=True)` 對任何有限 Sharpe（正／0／負）都 ⚪ + `MISS_RF_NOT_LIVE`、`invalid=False`；
  None／NaN 仍走既有（更具體的）病因；預設 False 行為不變；
- B 不評等時不產生 🔴 汰弱／汰弱動作，但 A／C／D 的真紅燈不被吞；
- digest `rf_not_live`（持有列、只有非空才有）→ LINE／⑦ prompt 不印「無紅燈,續抱」並揭露原因；無此鍵時逐字不變。
離線、不碰網路。
"""
from __future__ import annotations

import math
import sys
import types

import numpy as np
import pandas as pd
import pytest

from shared import dividend_station_thresholds as T
from shared import station_specs as SS
from src.compute.etf import dividend_station as ds
from src.compute.notify.holdings_digest_message import format_holdings_message as F
from src.services import dividend_station_service as svc


def _wk(n=60, lo=80, hi=120):
    idx = pd.date_range("2022-01-07", periods=n, freq="W-FRI")
    return pd.Series(np.linspace(lo, hi, n), index=idx)


def _metrics(sharpe=1.1, ret=15, yld=6, rf_default=None):
    def _fn(ticker, asset_kind="etf"):
        m = {"weekly_close": _wk(), "premium_pct": 0.3, "sharpe": sharpe,
             "total_return_1y_pct": ret, "annual_yield_pct": yld, "inception_years": 8,
             "ann_return_3y_pct": 10, "cum_return_3y_pct": None,
             "peer_ranks": {mm: 0.2 for mm in T.PEER_WINDOWS_MONTHS},
             "current_price": 100.0}          # 有現價：避免「缺現價」資料不足干擾本檔要隔離的 rf 因素
        if rf_default is not None:
            m["sharpe_rf_is_default"] = rf_default
        return m
    return _fn


def _rows(**kw):
    return svc.build_station_rows(
        [{"ticker": "0056", "name": "高股息", "asset_class": T.ASSET_CORE}],
        vix=18, metrics_fn=_metrics(**kw))


# ── L2 health_b ─────────────────────────────────────────────────────────────
@pytest.mark.parametrize("sharpe", [1.1, 0.0, -0.5, 1e-9, -1e-9])
def test_health_b_default_rf_is_unrated_for_every_finite_sharpe(sharpe):
    f = ds.health_b(sharpe, rf_is_default=True)
    assert f.level == "⚪"
    assert f.msg == SS.RF_NOT_LIVE_B_TEXT
    assert f.miss_reason == SS.MISS_RF_NOT_LIVE
    assert f.invalid is False          # 不是資料壞掉；invalid 會經 invalid_keys 吞掉 A／C／D 真紅燈


def test_health_b_live_rf_unchanged():
    assert ds.health_b(-0.5).level == "🔴"
    assert ds.health_b(-0.5, rf_is_default=False).level == "🔴"
    assert ds.health_b(0.0).level == "🟢"
    assert ds.health_b(1.1).level == "🟢"


def test_health_b_more_specific_causes_win_over_rf():
    assert ds.health_b(None, rf_is_default=True).miss_reason == SS.MISS_NOT_ENOUGH      # 無夏普
    for bad in (float("nan"), float("inf"), float("-inf")):
        f = ds.health_b(bad, rf_is_default=True)
        assert f.invalid is True and f.level == "⚪"                                  # Z58 客戶句


def test_rf_not_live_is_distinct_reason():
    assert SS.MISS_RF_NOT_LIVE not in (SS.MISS_NOT_ENOUGH, SS.MISS_NO_INPUT,
                                       SS.MISS_NO_VARIATION, SS.MISS_FETCH_FAILED,
                                       SS.MISS_CONTRACT_DRIFT, SS.MISS_NOT_APPLICABLE)
    assert SS.MISS_RF_NOT_LIVE in SS.MISS_TEXT and SS.MISS_RF_NOT_LIVE in SS.MISS_PRIORITY


# ── L3 組表：before / after ─────────────────────────────────────────────────
def test_negative_sharpe_with_live_rf_still_red_cut():
    r = _rows(sharpe=-0.5, rf_default=False)[0]
    assert r["健檢"] == "🔴" and r["_action"] == ds.ACTION_CUT
    assert SS.KEY_HEALTH_B not in (r.get("_health_miss") or {})


def test_negative_sharpe_with_default_rf_is_not_red_and_not_cut():
    r = _rows(sharpe=-0.5, rf_default=True)[0]
    assert r["健檢"] != "🔴" and r["_action"] != ds.ACTION_CUT
    assert r["_detail"]["健檢B"] == SS.RF_NOT_LIVE_B_TEXT
    assert r["_health_miss"][SS.KEY_HEALTH_B] == SS.MISS_RF_NOT_LIVE


def test_positive_sharpe_with_default_rf_is_not_green_claim():
    r = _rows(sharpe=1.1, rf_default=True)[0]
    assert "≥ 0" not in r["_detail"]["健檢B"]          # 不拿非即時 rf 的 Sharpe 當「體質好」依據


def test_real_red_a_survives_unrated_b():
    # A：年報酬 < 配息率 → 真紅燈；B 因 rf 非即時不評等，但 A 的汰弱不得被吞
    r = _rows(sharpe=-0.5, ret=1, yld=8, rf_default=True)[0]
    assert r["健檢"] == "🔴" and r["_action"] == ds.ACTION_CUT
    assert "吃到本金" in r["建議動作"] or "賺息賠本" in r["建議動作"]


def test_default_flag_absent_keeps_legacy_behavior():
    r = _rows(sharpe=-0.5)[0]            # metrics_fn 沒給旗標（舊呼叫端）→ 與修前逐字相同
    assert r["健檢"] == "🔴" and r["_action"] == ds.ACTION_CUT


# ── digest ──────────────────────────────────────────────────────────────────
def test_digest_rf_not_live_key_only_when_nonempty_and_held_only():
    live = svc.build_station_digest(_rows(sharpe=-0.5, rf_default=False), vix=18)
    assert "rf_not_live" not in live and [d["代號"] for d in live["held_reds"]] == ["0056"]
    dflt = svc.build_station_digest(_rows(sharpe=-0.5, rf_default=True), vix=18)
    assert dflt["rf_not_live"] == ["0056"] and dflt["held_reds"] == [] and dflt["reds"] == []
    watch = svc.build_station_rows(
        [{"ticker": "0056", "name": "高股息", "asset_class": T.ASSET_CORE, "held": False}],
        vix=18, metrics_fn=_metrics(sharpe=-0.5, rf_default=True))
    assert "rf_not_live" not in svc.build_station_digest(watch, vix=18)   # 觀察清單不做續抱結論


# ── LINE 正文 ───────────────────────────────────────────────────────────────
def _msg(**kw):
    d = svc.build_station_digest(_rows(**kw), vix=18)
    return F(d, None, as_of="2026-12-10 17:15") if "as_of" in F.__code__.co_varnames else F(d, None)


def test_message_default_rf_discloses_and_never_says_all_clear():
    m = _msg(sharpe=-0.5, rf_default=True)
    assert SS.RF_NOT_LIVE_NOTE_TEXT in m and "0056" in m
    assert "無紅燈,續抱" not in m and "今日無需動作：續抱" not in m
    assert "　・0056" not in m           # 不把 B 未評等的持股列進「建議換出」


def test_message_live_rf_unchanged_red_cut_listed():
    m = _msg(sharpe=-0.5, rf_default=False)
    assert SS.RF_NOT_LIVE_NOTE_TEXT not in m and "0056" in m and "建議換出" in m


# ── ⑦ prompt ───────────────────────────────────────────────────────────────
def test_prompt_default_rf_no_blanket_hold_and_discloses():
    d = svc.build_station_digest(_rows(sharpe=-0.5, rf_default=True), vix=18)
    p = svc.build_summary_prompt(d)
    assert SS.RF_NOT_LIVE_NOTE_TEXT in p and "續抱、定期定額即可" not in p
    live = svc.build_summary_prompt(svc.build_station_digest(_rows(sharpe=1.1, rf_default=False), vix=18))
    assert SS.RF_NOT_LIVE_NOTE_TEXT not in live and "續抱、定期定額即可" in live


# ── fetch_metrics：以來源旗標判，不以值判 ───────────────────────────────────
def _install_fakes(monkeypatch, ensure):
    idx = pd.bdate_range("2020-01-02", periods=900)
    px = pd.DataFrame({"Close": pd.Series(np.linspace(50, 100, len(idx)), index=idx)})
    fake = types.ModuleType("src.data.etf.etf_fetch")
    fake.fetch_etf_price = lambda t, period="5y": px
    fake.fetch_etf_dividends = lambda t: pd.Series(
        [1.0, 1.2], index=pd.to_datetime(["2024-07-01", "2025-01-02"]))
    fake.fetch_etf_info = lambda t, *a, **k: {}
    monkeypatch.setitem(sys.modules, "src.data.etf.etf_fetch", fake)
    monkeypatch.setattr("src.compute.etf.etf_calc.calc_premium_discount",
                        lambda info, df, tk="": {"premium_pct": 0.5}, raising=False)
    monkeypatch.setattr("src.compute.etf.etf_quality.compute_etf_quality",
                        lambda t: {"stars": None}, raising=False)
    monkeypatch.setattr("src.services.etf_scoring_service.ensure_etf_rf_injected", ensure, raising=False)
    # Q27（O1 S1）：`fetch_metrics` 現會另取 FEDFUNDS 觀測日 → 一律 mock，且測試期間任何外連都直接拒絕（零網路）。
    monkeypatch.setattr("src.data.macro.macro_snapshot.fetch_fed_funds_block",
                        lambda fred_api_key="": {"fed_funds": {"current": 4.33, "date": "2026-12-01"}})

    def _no_net(*a, **k):
        raise AssertionError("測試期間不得外連")
    for _mod, _fn in (("requests", "get"), ("requests", "post"), ("requests.sessions", "Session.request")):
        try:
            import importlib
            _m = importlib.import_module(_mod)
            _obj, _, _attr = _fn.rpartition(".")
            monkeypatch.setattr(getattr(_m, _obj) if _obj else _m, _attr, _no_net)
        except Exception:  # noqa: BLE001 — 該函式庫不存在就略過（仍有上面的 mock）
            pass
    monkeypatch.setattr(svc, "_fetch_peer_ranks", lambda t: {3: 0.1, 6: 0.2, 12: 0.3})


def test_fetch_metrics_flag_injection_failed_is_default(monkeypatch):
    _install_fakes(monkeypatch, lambda: None)
    assert svc.fetch_metrics("0056")["sharpe_rf_is_default"] is True


def test_fetch_metrics_flag_injection_ok_is_live(monkeypatch):
    _install_fakes(monkeypatch, lambda: 4.33)
    assert svc.fetch_metrics("0056")["sharpe_rf_is_default"] is False


def test_fetch_metrics_flag_not_inferred_from_value_533(monkeypatch):
    """即時值剛好等於 5.33 ≠ 預設值：旗標看來源，不看值（突變：以值判 default 必紅）。"""
    _install_fakes(monkeypatch, lambda: 5.33)
    assert svc.fetch_metrics("0056")["sharpe_rf_is_default"] is False


def test_fetch_metrics_flag_exception_falls_back_to_rf0_and_default(monkeypatch):
    def _boom():
        raise RuntimeError("fred down")
    _install_fakes(monkeypatch, _boom)
    m = svc.fetch_metrics("0056")
    assert m["sharpe_rf_is_default"] is True and m["sharpe"] is not None


# ── 突變：守衛真的會紅 ──────────────────────────────────────────────────────
def test_mutation_health_b_ignoring_flag_is_caught(monkeypatch):
    def _legacy(sharpe, *, rf_is_default=False, rf_unproven=None):
        if sharpe is not None and not math.isnan(sharpe) and sharpe < T.SHARPE_NEG_THRESHOLD:
            return ds.Flag("🔴", "x")
        return ds.Flag("🟢", "y")
    monkeypatch.setattr(ds, "health_b", _legacy)
    r = _rows(sharpe=-0.5, rf_default=True)[0]
    assert r["健檢"] == "🔴"            # 突變下 default rf 又亮紅 → 上面的 not_red 測試會因此轉紅
    with pytest.raises(AssertionError):
        assert r["健檢"] != "🔴"


def test_mutation_invalid_true_would_swallow_real_red():
    f = ds.health_b(-0.5, rf_is_default=True)
    assert f.invalid is False, "invalid=True 會經 invalid_keys 排除整列，吞掉 A／C／D 真紅燈"


# ── P1 對拍：B⚪ 不得被誤判成整列「資料不足／判不出」 ────────────────────────
def test_unrated_b_does_not_mark_whole_row_insufficient_or_unjudged():
    from shared import holdings_data_short as HDS
    r = _rows(sharpe=-0.5, rf_default=True)[0]
    assert not r.get(SS.KEY_INSUFFICIENT)                    # 只有「燈全判不出」才標 ⬜
    assert r["建議動作"] != SS.INSUFFICIENT_ACTION_TEXT
    assert HDS.row_data_short(r) is False                    # L0 單一判定不因 B⚪ 計為資料不足
    assert r["健檢"] != "⚪" or r.get("_miss_reason")       # 若整列 ⚪ 則帶原因，不是裸 ⚪


# ── O1 M1：觀察清單 B⚪ 不得被推「建議換入」 ─────────────────────────────────
def _watch_rows(**kw):
    return svc.build_station_rows(
        [{"ticker": "00878", "name": "永續高息", "asset_class": T.ASSET_CORE, "held": False}],
        vix=18, metrics_fn=_metrics(**kw))


@pytest.mark.parametrize("sharpe", [1.1, -0.5])
def test_watchlist_unrated_b_not_recommended_for_switch_in(sharpe):
    rows = _watch_rows(sharpe=sharpe, rf_default=True)
    adv = svc.build_switch_advice(rows, {"loaded": True, "regime": "bull"}, [])
    assert adv["switch_in"] == [] and adv["switch_in_src"] == "screener"
    assert adv["switch_in_rf_not_live"] == ["00878"]


def test_watchlist_rated_b_still_recommended_and_no_extra_key():
    rows = _watch_rows(sharpe=1.1, rf_default=False)
    adv = svc.build_switch_advice(rows, {"loaded": True, "regime": "bull"}, [])
    assert [d["代號"] for d in adv["switch_in"]] == ["00878"] and adv["switch_in_src"] == "watchlist"
    assert "switch_in_rf_not_live" not in adv            # 即時 rf：逐鍵不變


def test_switch_in_exclusion_does_not_borrow_other_unrated_causes():
    """排除條件只看 MISS_RF_NOT_LIVE：其他 B⚪（週數不足 None）照舊（本批不改）。"""
    rows = _watch_rows(sharpe=None, rf_default=True)
    adv = svc.build_switch_advice(rows, {"loaded": True}, [])
    assert "switch_in_rf_not_live" not in adv


def test_message_discloses_excluded_watch_candidates_even_when_switch_in_empty():
    rows = _watch_rows(sharpe=1.1, rf_default=True)
    adv = svc.build_switch_advice(rows, {"loaded": True, "regime": "bull"}, [])
    d = svc.build_station_digest(rows, vix=18)
    m = F(d, adv, as_of="2026-12-10 17:15")
    assert "ℹ️ 觀察清單 00878：夏普健檢（B）暫不評等（無風險利率非即時或未證適用），未列入建議換入" in m
    assert "🟢 建議換入" not in m                          # 不得出現綠燈換入段


def test_mutation_removing_switch_in_exclusion_is_caught(monkeypatch):
    """負控：拿掉排除條件（_b_unrated 恆 False）→ 00878 又被推換入，上面的測試必紅。"""
    src = open(svc.__file__, encoding="utf-8").read()
    anchor = '''    _watch_greens = [d for d in _watch_greens if d["代號"] not in _b_unrated_codes]'''
    assert anchor in src
    mutated = src.replace(anchor, '    pass')
    ns: dict = {"__name__": "svc_mut", "__file__": svc.__file__}
    exec(compile(mutated, svc.__file__, "exec"), ns)
    rows = _watch_rows(sharpe=1.1, rf_default=True)
    adv = ns["build_switch_advice"](rows, {"loaded": True, "regime": "bull"}, [])
    assert [d["代號"] for d in adv["switch_in"]] == ["00878"]     # 突變下漏洞重現


def test_fetch_metrics_makes_no_network_call(monkeypatch):
    """O1 S1：fetch_metrics 在 mock 後零外連（任何 requests 呼叫會 AssertionError）。"""
    _install_fakes(monkeypatch, lambda: 4.33)
    import requests
    with pytest.raises(AssertionError):
        requests.get("http://example.invalid")          # 護欄本身有效
    assert svc.fetch_metrics("0056")["sharpe_rf_unproven"] is not None

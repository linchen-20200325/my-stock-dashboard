"""Q27（客戶 Gate：GPT #1199 c7585434902 (ii)）：夏普 rf 未證適用 → 健檢 B 未評；B 未評不得產生加碼／換入／汰弱。

釘住（負控＝D1／O1 會重跑的那組）：
- L0 `rf_unproven_reason` 全矩陣：同幣別有效 rf（合成）→ 適用；不同幣別／幣別未確認／缺 provenance／缺觀測日／
  過期／前視／頻率缺／年化口徑不符（有效 vs 名目、日 vs 週）→ 各自理由碼（fail-closed）；
- `health_b(rf_unproven=…)`：⚪＋`MISS_RF_NOT_APPLICABLE`、invalid=False；適用（None）→ 照舊評等；
- `action_branch`：235 亮＋B 未評 → 不給 ADD／PAUSE_ADD；A🔴＋B⚪ 仍 CUT；停利仍在；拿掉閘門 → 紅（突變）；
- `fetch_metrics`：現況 FEDFUNDS(USD) 評 TWD ETF → currency_mismatch；注入失敗 → no_provenance；
- 出口：row／digest／LINE／觀察清單換入／⑦ prompt。
離線、不碰網路。
"""
from __future__ import annotations

from datetime import date

import pytest

from shared import dividend_station_thresholds as T
from shared import rf_provenance as RFP
from shared import station_specs as SS
from shared.decision_digest import MISS_CODE_TO_REASON, MissingReason
from src.compute.etf import dividend_station as ds
from src.compute.notify.holdings_digest_message import format_holdings_message as F
from src.services import dividend_station_service as svc
from tests import test_rf_not_live_health_b as Q25   # 重用 Q25 的 fixtures（同一份假資料）

REF = date(2026, 12, 10)


def _prov(**kw):
    base = dict(source="synthetic", currency="TWD", as_of=date(2026, 12, 8), frequency="daily",
                annualization=RFP.SHARPE_WEEKLY_RF_ANNUALIZATION)
    base.update(kw)
    return RFP.RfProvenance(**base)


def _why(prov, cur="TWD", ref=REF):
    return RFP.rf_unproven_reason(prov, asset_currency=cur, ref_date=ref)


# ── L0 判定矩陣 ─────────────────────────────────────────────────────────────
def test_same_currency_valid_synthetic_rf_is_applicable():
    assert _why(_prov()) is None
    for f in ("daily", "weekly", "monthly"):
        assert _why(_prov(frequency=f, as_of=date(2026, 12, 9))) is None


def test_different_currency_not_applicable():
    assert _why(_prov(currency="USD")) == RFP.R_CURRENCY_MISMATCH


def test_asset_currency_unknown_not_applicable():
    for c in (None, "", "  "):
        assert _why(_prov(), cur=c) == RFP.R_CURRENCY_UNKNOWN


def test_missing_provenance_or_wrong_type_not_applicable():
    assert _why(None) == RFP.R_NO_PROVENANCE
    assert _why({"currency": "TWD"}) == RFP.R_NO_PROVENANCE      # 不是 RfProvenance → 不信


def test_missing_currency_on_provenance_not_applicable():
    assert _why(_prov(currency=None)) == RFP.R_CURRENCY_MISMATCH


def test_missing_as_of_not_applicable():
    assert _why(_prov(as_of=None)) == RFP.R_AS_OF_MISSING
    assert _why(_prov(as_of="2026-12-01")) == RFP.R_AS_OF_MISSING   # 字串不當日期


def test_stale_per_frequency():
    assert _why(_prov(frequency="daily", as_of=date(2026, 12, 3))) is None          # 7 天邊界
    assert _why(_prov(frequency="daily", as_of=date(2026, 12, 2))) == RFP.R_STALE   # 8 天
    assert _why(_prov(frequency="monthly", as_of=date(2026, 10, 9))) is None        # 62 天
    assert _why(_prov(frequency="monthly", as_of=date(2026, 10, 8))) == RFP.R_STALE


def test_future_dated_rf_is_not_applicable():
    assert _why(_prov(as_of=date(2026, 12, 11))) == RFP.R_STALE        # 前視 → 不用


def test_ref_date_missing_fails_closed():
    assert _why(_prov(), ref=None) == RFP.R_STALE


def test_frequency_unknown_or_missing():
    assert _why(_prov(frequency=None)) == RFP.R_FREQUENCY_UNKNOWN
    assert _why(_prov(frequency="quarterly")) == RFP.R_FREQUENCY_UNKNOWN


@pytest.mark.parametrize("ann", [None, "", "annual_pct_effective", "daily_pct_trading_252",
                                 "daily_pct_calendar_365", "weekly_pct", "annual_pct_nominal_div365"])
def test_annualization_mismatch_not_applicable(ann):
    assert _why(_prov(annualization=ann)) == RFP.R_ANNUALIZATION_MISMATCH


def test_reason_codes_are_closed_set():
    seen = {_why(None), _why(_prov(), cur=None), _why(_prov(currency="USD")), _why(_prov(as_of=None)),
            _why(_prov(frequency=None)), _why(_prov(annualization=None)), _why(_prov(), ref=None)}
    assert seen <= set(RFP.ALL_REASONS)


def test_sharpe_weekly_annualization_label_matches_implementation():
    """標籤宣稱的口徑＝`sharpe_weekly` 實際用的 rf/100/52（口徑改了這裡必紅，避免標籤與公式漂移）。"""
    import numpy as np
    import pandas as pd
    idx = pd.date_range("2022-01-07", periods=80, freq="W-FRI")
    w = pd.Series(100 * np.cumprod(1 + np.where(np.arange(80) % 2, 0.012, -0.004)), index=idx)
    r = w.pct_change().dropna()
    for rf in (0.0, 5.0):
        want = float((r.mean() - rf / 100 / 52) / r.std(ddof=1) * (52 ** 0.5))
        got = ds.sharpe_weekly(w, rf_pct=rf)
        assert got is not None and abs(got - want) < 1e-12        # 名目年化 % ÷ 52（標籤所宣稱的口徑）


# ── health_b ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("sharpe", [1.1, 0.0, -0.5])
def test_health_b_unproven_rf_is_unrated(sharpe):
    f = ds.health_b(sharpe, rf_unproven=RFP.R_CURRENCY_MISMATCH)
    assert f.level == "⚪" and f.miss_reason == SS.MISS_RF_NOT_APPLICABLE
    assert f.msg == SS.RF_NOT_APPLICABLE_B_TEXT and f.invalid is False


def test_health_b_proven_rf_is_rated_as_before():
    assert ds.health_b(-0.5, rf_unproven=None).level == "🔴"
    assert ds.health_b(1.1, rf_unproven=None).level == "🟢"


def test_not_live_takes_precedence_over_not_applicable():
    f = ds.health_b(1.1, rf_is_default=True, rf_unproven=RFP.R_NO_PROVENANCE)
    assert f.miss_reason == SS.MISS_RF_NOT_LIVE


def test_more_specific_causes_still_win():
    assert ds.health_b(None, rf_unproven="x").miss_reason == SS.MISS_NOT_ENOUGH
    assert ds.health_b(float("nan"), rf_unproven="x").invalid is True


def test_new_code_registered_and_mapped_without_enum_change():
    assert SS.MISS_RF_NOT_APPLICABLE in SS.MISS_TEXT and SS.MISS_RF_NOT_APPLICABLE in SS.MISS_PRIORITY
    assert SS.MISS_RF_NOT_APPLICABLE not in (SS.MISS_NOT_APPLICABLE, SS.MISS_RF_NOT_LIVE)
    assert MISS_CODE_TO_REASON[SS.MISS_RF_NOT_APPLICABLE] is MissingReason.NOT_APPLICABLE
    assert SS.RF_UNRATED_MISS == {SS.MISS_RF_NOT_LIVE, SS.MISS_RF_NOT_APPLICABLE}


# ── action_branch 閘門 ──────────────────────────────────────────────────────
def _assess(*, light=T.LIGHT_2, a="🟢", b_flag=None, c="🟢", d="🟢", take_profit=None):
    fl = lambda lv: ds.Flag(lv, "x")                                    # noqa: E731
    b = b_flag or ds.Flag("🟢", "b")
    return ds.HoldingAssessment(
        ticker="0056", name="n", asset_class=T.ASSET_CORE, health_a=fl(a), health_b=b,
        health_c=fl(c), health_d=fl(d),
        light=ds.Light235(light=light, icon="🟡", label="l", deploy_pct=20.0, take_profit=take_profit),
        screen=None, worst_health="🟢")


B_NA = ds.Flag("⚪", SS.RF_NOT_APPLICABLE_B_TEXT, miss_reason=SS.MISS_RF_NOT_APPLICABLE)
B_NL = ds.Flag("⚪", SS.RF_NOT_LIVE_B_TEXT, miss_reason=SS.MISS_RF_NOT_LIVE)


def test_control_rated_b_235_lit_gives_add():
    assert ds.action_branch(_assess()) == ds.ACTION_ADD
    assert ds.action_branch(_assess(c="🟡")) == ds.ACTION_PAUSE_ADD


@pytest.mark.parametrize("bflag", [B_NA, B_NL])
def test_unrated_b_by_rf_blocks_add_and_pause_add(bflag):
    assert ds.action_branch(_assess(b_flag=bflag)) not in (ds.ACTION_ADD, ds.ACTION_PAUSE_ADD)
    assert ds.action_branch(_assess(b_flag=bflag, c="🟡")) not in (ds.ACTION_ADD, ds.ACTION_PAUSE_ADD)
    assert ds.action_branch(_assess(b_flag=bflag)) == ds.ACTION_CRUISE
    assert ds.action_branch(_assess(b_flag=bflag, d="🟡")) == ds.ACTION_PREMIUM
    assert "加碼" not in ds.suggest_action(_assess(b_flag=bflag)) or "不" in ds.suggest_action(_assess(b_flag=bflag))


def test_other_unrated_b_causes_do_not_trigger_the_gate():
    nb = ds.Flag("⚪", "B 無夏普", miss_reason=SS.MISS_NOT_ENOUGH)       # 本批不改的既有行為
    assert ds.action_branch(_assess(b_flag=nb)) == ds.ACTION_ADD


@pytest.mark.parametrize("bflag", [B_NA, B_NL])
def test_a_red_plus_unrated_b_still_cut(bflag):
    assert ds.action_branch(_assess(a="🔴", b_flag=bflag)) == ds.ACTION_CUT


def test_b_alone_can_no_longer_cut_when_unrated():
    assert ds.action_branch(_assess(b_flag=B_NA)) != ds.ACTION_CUT
    assert ds.action_branch(_assess(b_flag=ds.Flag("🔴", "x"))) == ds.ACTION_CUT     # 評得出的 B🔴 照舊


def test_take_profit_unaffected_by_unrated_b():
    assert ds.action_branch(_assess(b_flag=B_NA, take_profit="partial")) == ds.ACTION_TAKE_PROFIT_PARTIAL
    assert ds.action_branch(_assess(b_flag=B_NA, take_profit="force")) == ds.ACTION_TAKE_PROFIT_FORCE


def test_add_withheld_disclosure_predicate():
    assert ds.add_withheld_by_rf(_assess(b_flag=B_NA)) is True
    assert ds.add_withheld_by_rf(_assess()) is False                              # B 已評 → 無擋下
    assert ds.add_withheld_by_rf(_assess(b_flag=B_NA, light=T.LIGHT_CRUISE)) is False  # 235 沒亮 → 沒東西被擋
    assert ds.add_withheld_by_rf(_assess(a="🔴", b_flag=B_NA)) is False           # CUT 優先，不講「加碼被擋」
    assert ds.add_withheld_by_rf(_assess(b_flag=B_NA, take_profit="partial")) is False


def test_mutation_removing_add_gate_is_caught(monkeypatch):
    monkeypatch.setattr(ds, "b_unrated_by_rf", lambda a: False)
    assert ds.action_branch(_assess(b_flag=B_NA)) == ds.ACTION_ADD         # 突變下漏洞重現
    assert ds.action_branch(_assess(b_flag=B_NA)) == ds.ACTION_ADD        # ⇒ 與閘門測試的斷言（!= ADD）相反＝閘門測試會紅


def test_mutation_unrated_b_treated_as_zero_safe_is_caught(monkeypatch):
    """把 B⚪ 偷換成「安全／0」（health_b 忽略 rf_unproven）→ 未評維度又給出評等，測試必紅。"""
    real = ds.health_b
    monkeypatch.setattr(ds, "health_b", lambda s, *, rf_is_default=False, rf_unproven=None: real(s))
    assert ds.health_b(-0.5, rf_unproven="currency_mismatch").level == "🔴"
    assert ds.health_b(-0.5, rf_unproven="currency_mismatch").level != "⚪"   # 與 unrated 測試相反＝會紅


# ── fetch_metrics：現況 FEDFUNDS(USD) 評 TWD ETF ───────────────────────────
def test_fetch_metrics_live_usd_rf_on_twd_etf_is_currency_mismatch(monkeypatch):
    Q25._install_fakes(monkeypatch, lambda: 4.33)
    monkeypatch.setattr("src.data.macro.macro_snapshot.fetch_fed_funds_block",
                        lambda fred_api_key="": {"fed_funds": {"current": 4.33, "date": "2026-12-01"}})
    m = svc.fetch_metrics("0056")
    assert m["sharpe_rf_is_default"] is False
    assert m["sharpe_rf_unproven"] == RFP.R_CURRENCY_MISMATCH


def test_fetch_metrics_injection_failed_is_no_provenance(monkeypatch):
    Q25._install_fakes(monkeypatch, lambda: None)
    assert svc.fetch_metrics("0056")["sharpe_rf_unproven"] == RFP.R_NO_PROVENANCE


def test_fetch_metrics_exception_is_no_provenance(monkeypatch):
    def _boom():
        raise RuntimeError("x")
    Q25._install_fakes(monkeypatch, _boom)
    assert svc.fetch_metrics("0056")["sharpe_rf_unproven"] == RFP.R_NO_PROVENANCE


def test_rf_unproven_reason_helper_cases(monkeypatch):
    blk = lambda d: (lambda fred_api_key="": {"fed_funds": {"current": 4.0, "date": d}})   # noqa: E731
    monkeypatch.setattr("src.data.macro.macro_snapshot.fetch_fed_funds_block", blk(None))
    assert svc._rf_unproven_reason("VOO", 4.0, "2026-12-10") == RFP.R_CURRENCY_UNKNOWN   # 非確認 TWD → 幣別未確認
    assert svc._rf_unproven_reason("0056", 4.0, "2026-12-10") == RFP.R_CURRENCY_MISMATCH
    assert svc._rf_unproven_reason("0056", None, "2026-12-10") == RFP.R_NO_PROVENANCE
    def _raise(**k):
        raise RuntimeError("x")
    monkeypatch.setattr("src.data.macro.macro_snapshot.fetch_fed_funds_block", _raise)
    assert svc._rf_unproven_reason("0056", 4.0, "2026-12-10") == RFP.R_CURRENCY_MISMATCH  # 觀測日缺亦 fail-closed（先判幣別）


# ── 出口：row／digest／LINE／換入／prompt ───────────────────────────────────
def _rows(**kw):
    return Q25._rows(**kw)


def _metrics_unproven(**kw):
    base = Q25._metrics(**kw)

    def _fn(ticker, asset_kind="etf"):
        m = base(ticker, asset_kind)
        m["sharpe_rf_is_default"] = False
        m["sharpe_rf_unproven"] = RFP.R_CURRENCY_MISMATCH
        return m
    return _fn


def _rows_unproven(held=True, tk="0056", **kw):
    return svc.build_station_rows(
        [{"ticker": tk, "name": "高股息", "asset_class": T.ASSET_CORE, "held": held}],
        vix=18, metrics_fn=_metrics_unproven(**kw))


def test_row_unproven_rf_is_unrated_not_cut_and_not_red():
    r = _rows_unproven(sharpe=-0.5)[0]
    assert r["_health_miss"][SS.KEY_HEALTH_B] == SS.MISS_RF_NOT_APPLICABLE
    assert r["健檢"] != "🔴" and r["_action"] != ds.ACTION_CUT
    assert r["_detail"]["健檢B"] == SS.RF_NOT_APPLICABLE_B_TEXT


def test_row_a_red_survives_unproven_rf():
    r = _rows_unproven(sharpe=-0.5, ret=1, yld=8)[0]
    assert r["健檢"] == "🔴" and r["_action"] == ds.ACTION_CUT


def test_digest_lists_unrated_held_rows_and_never_all_clear():
    rows = _rows_unproven(sharpe=1.1)
    d = svc.build_station_digest(rows, vix=18)
    assert d["rf_not_live"] == ["0056"]
    m = F(d, None, as_of="2026-12-10 17:15")
    assert SS.RF_NOT_LIVE_NOTE_TEXT in m and "無紅燈,續抱" not in m and "今日無需動作：續抱" not in m


def test_digest_add_withheld_key_only_when_applicable():
    d = svc.build_station_digest(_rows_unproven(sharpe=1.1), vix=18)
    rows = _rows_unproven(sharpe=1.1)
    assert "_add_withheld_rf" not in rows[0]                  # 235 未亮 → 無此鍵（逐鍵不變）
    rows[0]["_add_withheld_rf"] = True                       # 模擬 235 亮
    d2 = svc.build_station_digest(rows, vix=18)
    assert d2["add_withheld_rf"] == ["0056"]
    assert SS.RF_ADD_WITHHELD_TEXT in F(d2, None, as_of="2026-12-10 17:15")
    live = svc.build_station_digest(_rows(sharpe=1.1, rf_default=False), vix=18)
    assert "add_withheld_rf" not in live and "rf_not_live" not in live      # 即時＋適用：逐鍵不變


def test_watchlist_unproven_rf_not_recommended_for_switch_in():
    rows = _rows_unproven(held=False, tk="00878", sharpe=1.1)
    adv = svc.build_switch_advice(rows, {"loaded": True, "regime": "bull"}, [])
    assert adv["switch_in"] == [] and adv["switch_in_rf_not_live"] == ["00878"]


def test_screener_fallback_unaffected_by_unrated_watchlist():
    rows = _rows_unproven(held=False, tk="00878", sharpe=1.1)
    cand = [{"代碼": "2330", "名稱": "台積電", "綜合分": 80}]
    adv = svc.build_switch_advice(rows, {"loaded": True, "regime": "bull"}, cand)
    assert adv["switch_in_src"] == "screener" and [d["代號"] for d in adv["switch_in"]] == ["2330"]
    assert adv["switch_in_rf_not_live"] == ["00878"]


def test_prompt_discloses_unproven_and_no_blanket_hold():
    d = svc.build_station_digest(_rows_unproven(sharpe=1.1), vix=18)
    p = svc.build_summary_prompt(d)
    assert SS.RF_NOT_LIVE_NOTE_TEXT in p and "續抱、定期定額即可" not in p


def test_mutation_switch_in_gate_only_not_live_would_leak(monkeypatch):
    """負控：換入閘若退回只認 NOT_LIVE（忽略 NOT_APPLICABLE）→ 未證適用的列又被推換入 → 本檔上面的測試必紅。"""
    src = open(svc.__file__, encoding="utf-8").read()
    anchor = "in SS.RF_UNRATED_MISS}\n    _rf_excluded"
    assert anchor in src
    ns: dict = {"__name__": "svc_mut27", "__file__": svc.__file__}
    exec(compile(src.replace(anchor, "== SS.MISS_RF_NOT_LIVE}\n    _rf_excluded"), svc.__file__, "exec"), ns)
    rows = _rows_unproven(held=False, tk="00878", sharpe=1.1)
    adv = ns["build_switch_advice"](rows, {"loaded": True, "regime": "bull"}, [])
    assert [d["代號"] for d in adv["switch_in"]] == ["00878"]


def test_mutation_digest_only_not_live_would_miss_unproven():
    src = open(svc.__file__, encoding="utf-8").read()
    anchor = "(r.get(\"_health_miss\") or {}).get(SS.KEY_HEALTH_B) in SS.RF_UNRATED_MISS]\n    if _rf_nl:"
    assert anchor in src
    ns: dict = {"__name__": "svc_mut27b", "__file__": svc.__file__}
    exec(compile(src.replace(anchor, "(r.get(\"_health_miss\") or {}).get(SS.KEY_HEALTH_B) == SS.MISS_RF_NOT_LIVE]\n    if _rf_nl:"),
                 svc.__file__, "exec"), ns)
    d = ns["build_station_digest"](_rows_unproven(sharpe=1.1), vix=18)
    assert "rf_not_live" not in d            # 突變下揭露消失 → 真碼的 test_digest_lists_unrated… 會紅


# ── 真實管線（assess_holding → row）：235 亮 ────────────────────────────────
def _real(rf_unproven=None, a_ret=18.0, a_yld=5.0):
    from tests import test_station_light_cells as L
    return L._assess(vix=27.0, premium_pct=3.0, sharpe=1.4, total_return_1y_pct=a_ret,
                     annual_yield_pct=a_yld, inception_years=9.0, ann_return_3y_pct=8.5,
                     cum_return_3y_pct=30.0, peer_ranks={3: 0.1, 6: 0.2, 12: 0.3},
                     rf_unproven=rf_unproven)


def test_real_pipeline_unproven_rf_withholds_add_and_marks_row():
    a = _real(RFP.R_CURRENCY_MISMATCH)
    assert a.light.light in (T.LIGHT_1, T.LIGHT_2, T.LIGHT_3)
    row = svc.row_from_assessment(a)
    assert row["_add_withheld_rf"] is True and row["_action"] not in (ds.ACTION_ADD, ds.ACTION_PAUSE_ADD)


def test_real_pipeline_proven_rf_keeps_add_and_no_extra_key():
    row = svc.row_from_assessment(_real(None))
    assert "_add_withheld_rf" not in row and row["_action"] in (ds.ACTION_ADD, ds.ACTION_PAUSE_ADD)


def test_real_pipeline_a_red_with_unproven_rf_is_cut_without_withheld_note():
    row = svc.row_from_assessment(_real(RFP.R_CURRENCY_MISMATCH, a_ret=1.0, a_yld=8.0))
    assert row["_action"] == ds.ACTION_CUT and "_add_withheld_rf" not in row

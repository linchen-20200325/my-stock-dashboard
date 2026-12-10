"""New UI2 NUI2-REAL-FEED A3：Real-data shadow acceptance（read-only；一般道，**不連網**）。

客戶 2026-11-03 (11) A3：loaded／missing／stale／unavailable／partial／source failure／as_of／source provenance／
cross-page same-field consistency；Preview 明確標示「Real-data Preview／非正式 production default」。
⚠️ 本檔是 **shadow** acceptance（不切 production default）——**不等於** Migration Contract C5「real-data acceptance」
通過（C5 依 Cutover 鏈在四頁逐頁驗收〔含 Aggregator〕之後）。

範圍：只接 2 個事實（台股加權指數、市場位階）；其餘欄位 ⬜＋原因。
- §1 台股：真 git 追蹤 parquet（相對斷言，⛔ 寫死數值／is_stale）＋注入 missing／failed／例外／stale／is_stale=None／壞契約。
- §2 位階：unloaded／unevaluated（缺真實廣度）／failed（strict 真讀壞檔）／未知 source raise／loaded／契約矛盾 raise。
- §3 provenance：source／as_of 存在或明示未提供；real ⛔ FAKE、fake 必 FAKE（雙向）。
- §4 跨頁一致：同一 snapshot 下位階三處 value／state／字樣／as_of 相同；Risk Cap 三頁同為無法判定；單一呼叫。
- §5 Real／Fake 區分與契約不變量（Risk Cap、動作欄、禁用字樣、capability 必附原因）。
- §6 no-write proof：(2) AppTest runtime session 寫入紀錄＝只有明列的 `ui2_` 鍵；(3) git status＋data_cache／狀態檔
  hash／mtime 不變；(4) socket connect guard＝0 次連線。〔(1) AST 守衛＋mutation 見 `test_ui2_guards.py` G2F／G9。〕
- §7 AppTest：預設仍 FAKE；Real 模式四頁 banner／無例外／每 rerun 只讀一次。
- §8 viewport 判定器（real 模式新增判定）teeth。
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import math
import pathlib
import re
import socket

import numpy as np
import pytest

from shared import regime_arbiter as RA
from shared.allocation_decision import REGIME_LABEL
from shared.ui2_contract import text as T
from shared.ui2_contract.models import CapabilityState, FieldState, FieldVM, JudgementState, PageVM
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME, P4_MARKET, P4_TARGET, PAGE_IDS, SCENARIO_REAL
from tests.fixtures.ui2_fake_contract import FEED_IDS, SCENARIO_IDS  # noqa: E402
from src.services import allocation_service, market_twii_view_service as TWS
from src.services.market_twii_view_service import TWII_SOURCE_TEXT, TwiiTrendView
from src.services.ui2 import real_canonical as RC, real_feed as RF, vm_common
from tests.fixtures.ui2_preview_feed import get_preview_page_vm
from src.services.ui2.real_canonical import RealFeedSnapshot, RegimeFact, TwiiFact, get_real_page_vm
from tests.fixtures.ui2_fake_harness import LAUNCHER as FAKE_LAUNCHER
from tests.test_ui2_guards import _FORBIDDEN_ACTION_WORDS, _FORBIDDEN_TERMS, _all_fields, _texts
from tests.ui2_viewport import measure_viewport as MV
from tests.fixtures import ui2_fake_contract as FC  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_UI2 = ROOT / "app_ui2.py"


# ── helpers ──────────────────────────────────────────────────────────────
def _twii_view(**kw) -> TwiiTrendView:
    d = dict(ok=True, xs=("2026-01-02",), close=(23456.789,), n_available=10, as_of="2026-01-02",
             is_stale=False, stale_reason="", age_days=1, upstream_error="", error="", failed=False)
    d.update(kw)
    return TwiiTrendView(**d)


def _regime(regime="unknown", source=RA.SOURCE_UNLOADED, is_loaded=False, **extra) -> dict:
    d = {"regime": regime, "light": RA.REGIME_LIGHT.get(regime, "⬜"), "source": source, "trend_regime": None,
         "health": None, "defense": False, "exposure_limit_pct": None, "traffic_light": None,
         "is_loaded": is_loaded, "risk_cap_disclosure": None}
    d.update(extra)
    return d


def _kbar_of(view: TwiiTrendView) -> TwiiTrendView:
    """Issue #1099 PR-2：同一份注入 view 的日 K 版本（`with_ohlc=True` 那次讀取）。收盤皆為有限正值 → 每根開高低＝收盤
    （灰十字，與卡片同源）；否則 → 不合格（`ohlc_ok=False`、OHLC 全空），與 L3 契約一致。"""
    if view.ok and view.close and all(isinstance(c, float) and math.isfinite(c) and c > 0 for c in view.close):
        return dataclasses.replace(view, ohlc_requested=True, ohlc_ok=True, ohlc_error="", open=view.close,
                                   high=view.close, low=view.close, n_ohlc=len(view.close))
    return dataclasses.replace(view, ohlc_requested=True, ohlc_ok=False, ohlc_error="EMPTY", open=(), high=(), low=(),
                               n_ohlc=0)


def _feed(monkeypatch, *, twii=None, twii_exc=None, regime=None, regime_exc=None, calls=None) -> RealFeedSnapshot:
    """經 **真 feed**（`read_real_snapshot`）跑：只把兩個 canonical service 換成注入版本。

    台股 service 被呼叫兩次（Issue #1099 PR-2）：卡片那次（無關鍵字）記在 `twii`／`twii_args`／`twii_call`（語意不變：
    卡片讀取）；日 K 那次（`with_ohlc=True`）另記在 `kbar`／`kbar_call`，回傳同一份注入 view 的日 K 版本。
    ⛔ 其他關鍵字（keyword-only 簽名，傳了就 TypeError）。"""
    calls = calls if calls is not None else {}

    def fake_twii(n, *, with_ohlc=False):
        base = twii if twii is not None else _twii_view()
        if with_ohlc:
            calls["kbar"] = calls.get("kbar", 0) + 1
            calls["kbar_call"] = (n, {"with_ohlc": with_ohlc})
            return _kbar_of(base)
        calls["twii"] = calls.get("twii", 0) + 1
        calls["twii_args"] = n
        calls["twii_call"] = (n, {})
        if twii_exc:
            raise twii_exc
        return base

    def fake_regime(**kw):
        calls["regime"] = calls.get("regime", 0) + 1
        calls["regime_kw"] = kw
        if regime_exc:
            raise regime_exc
        return regime if regime is not None else _regime()

    monkeypatch.setattr(TWS, "get_twii_trend_view", fake_twii)
    monkeypatch.setattr(allocation_service, "get_macro_regime", fake_regime)
    return RF.read_real_snapshot()


def _vms(snap: RealFeedSnapshot) -> dict[str, PageVM]:
    return {p: get_real_page_vm(p, snap) for p in PAGE_IDS}


def _twii_field(snap) -> FieldVM:
    return get_real_page_vm(P4_MARKET, snap).context.cards[0].field


def _regime_triplet(vms: dict[str, PageVM]) -> tuple[FieldVM, FieldVM, FieldVM]:
    m = vms[P4_MARKET].context.first_screen.current_state
    t = next(r for r in vms[P4_TARGET].context.first_screen.context_rows if r.label == "市場位階")
    d = next(f for f in vms[P4_TARGET].context.target.lookup.snapshot if f.label == "市場環境")
    return m, t, d


def _why_regime(vm: PageVM) -> FieldVM:
    why = next(s for s in vm.context.sections if s.section_id == "why")
    return next(f for f in why.fields if f.label == "位階說明")


# ════════════════════════════════════════════════════════════════════
# §1 台股加權指數
# ════════════════════════════════════════════════════════════════════
def test_twii_parquet_is_the_real_local_cache_and_feed_reads_it_without_hardcoding():
    # 「git 追蹤」由 `git ls-files data_cache/twii_ohlcv.parquet` 人工實查（mapping §3）；本測試⛔ 呼叫外部程式
    # （tests/test_zz_test_portability.py），只驗檔在 repo 內且 feed 讀的就是它（與 canonical service 直接結果相同）。
    assert (ROOT / "data_cache" / "twii_ohlcv.parquet").is_file()
    snap = RF.read_real_snapshot()
    direct = TWS.get_twii_trend_view(1)                     # 同一個 canonical service 的直接結果（相對斷言基準）
    assert snap.twii is not None and snap.twii_error == ""
    t = snap.twii
    assert (t.ok, t.close, t.as_of, t.is_stale, t.age_days) == (
        direct.ok, direct.close, direct.as_of, direct.is_stale, direct.age_days)
    f = _twii_field(snap)
    if not t.ok:                                            # 檔壞／缺：只能是 Missing／Unavailable（⛔ OK）
        assert f.state in (FieldState.MISSING, FieldState.UNAVAILABLE) and f.value_text is None
        return
    assert f.value_text == f"{t.close[-1]:,.2f}" and math.isfinite(t.close[-1])
    assert f.freshness.as_of == t.as_of and f.freshness.source == TWII_SOURCE_TEXT
    assert f.state is (FieldState.OK if t.is_stale is False else FieldState.STALE)


@pytest.mark.parametrize("view,exc,state,status,detail_has", [
    (_twii_view(ok=False, close=(), as_of=None, error="加權指數歷史快取讀不到"), None,
     FieldState.MISSING, T.TEXT_MISSING_NOT_FETCHED, "讀不到"),
    (_twii_view(ok=False, close=(), as_of=None, failed=True, error="OSError: disk"), None,
     FieldState.UNAVAILABLE, T.TEXT_UNAVAILABLE, "台股加權指數暫時無法讀取"),
    (None, RuntimeError("boom-twii"), FieldState.UNAVAILABLE, T.TEXT_UNAVAILABLE, "台股加權指數暫時無法讀取"),
    # B-UI2-STALE-COPY-1（DEC-214）：L1 `stale_reason` 不再原樣當 detail（過期天數由 chip 呈現）；有上游句才有 detail。
    (_twii_view(is_stale=True, age_days=3, stale_reason="快取超過 3 天"), None,
     FieldState.STALE, "⚠ 過期 3 天", None),
    (_twii_view(is_stale=True, age_days=None), None, FieldState.STALE, T.TEXT_STALE_UNKNOWN, None),
    (_twii_view(is_stale=None, age_days=None), None, FieldState.STALE, T.TEXT_STALE_UNKNOWN, "新鮮度未判定"),
    (_twii_view(is_stale=False, upstream_error="HTTP 500"), None, FieldState.OK, None, "上游最近一次抓取失敗"),
])
def test_twii_states_are_mapped_without_inventing_values(monkeypatch, view, exc, state, status, detail_has):
    snap = _feed(monkeypatch, twii=view, twii_exc=exc)
    f = _twii_field(snap)
    assert f.state is state and f.status_text == status
    if state in (FieldState.OK, FieldState.STALE):
        assert f.value_text == f"{23456.789:,.2f}"
    else:
        assert f.value_text is None                       # missing ≠ 0；unavailable ≠ safe
    if detail_has:
        assert detail_has in (f.detail or "")
    assert "快取超過 3 天" not in (f.detail or "")                                # DEC-214：L1 stale_reason 原句不上畫面
    assert not re.search(r"\w+(Error|Exception)", f.detail or "")             # 例外型別名不上畫面（型別名在 snapshot／log）


def test_twii_unknown_freshness_is_never_ok(monkeypatch):
    """is_stale=None（新鮮度未知）⛔ 當 OK（AI 總管內部判準，可推翻；service 檔頭明文 ⛔ 不當成新鮮）。"""
    f = _twii_field(_feed(monkeypatch, twii=_twii_view(is_stale=None)))
    assert f.state is FieldState.STALE and f.state is not FieldState.OK


@pytest.mark.parametrize("bad", [
    _twii_view(close=()), _twii_view(close=(float("nan"),)), _twii_view(close=(float("inf"),)),
    _twii_view(is_stale="yes"),
])
def test_twii_broken_contract_is_loud_and_isolated(monkeypatch, capsys, bad):
    """契約違反：讀取期接住 → 該欄紅色 Unavailable「資料格式異常，暫時無法顯示」＋log（P1：去掉「契約」等工程字樣）；位階照常（⛔ 默默落態、⛔ 整頁崩）。"""
    snap = _feed(monkeypatch, twii=bad, regime=_regime("bull", RA.SOURCE_BULL_SCORE, True))
    assert snap.twii is None and snap.twii_error == RC.CONTRACT_ERROR
    f = _twii_field(snap)
    assert f.state is FieldState.UNAVAILABLE and "資料格式異常" in f.detail and f.value_text is None
    assert "RealFeedContractError" in capsys.readouterr().out                 # 全文進 log
    assert _vms(snap)[P4_MARKET].context.first_screen.current_state.value_text == REGIME_LABEL["bull"]


@pytest.mark.parametrize("bad", [
    TwiiFact(True, (), "2026-01-01", False, "", 1, False, "", False, "s"),
    TwiiFact(True, (float("nan"),), "2026-01-01", False, "", 1, False, "", False, "s"),
])
def test_pure_converter_still_raises_on_a_bad_fact(bad):
    """防呆：純轉換直接收到壞 fact 仍 fail loud（feed 已在讀取期擋下）。"""
    snap = RealFeedSnapshot(twii=bad, twii_error="", regime=RegimeFact("unknown", "⬜", RA.SOURCE_UNLOADED, False),
                            regime_error="")
    with pytest.raises(RC.RealFeedContractError):
        get_real_page_vm(P4_MARKET, snap)


@pytest.mark.parametrize("is_stale", [1, 1.0, 0, "yes", np.True_, np.False_])
def test_twii_is_stale_must_be_exactly_true_false_or_none(monkeypatch, is_stale):
    """複驗 P2-1：`1`／`1.0`／`np.True_`／`0` 會被 `== True／False` 當真；只認 `True`／`False`／`None` 本身。"""
    snap = _feed(monkeypatch, twii=_twii_view(is_stale=is_stale))
    assert snap.twii is None and snap.twii_error == RC.CONTRACT_ERROR
    assert _twii_field(snap).state is FieldState.UNAVAILABLE


def test_twii_ok_and_failed_together_is_a_contract_violation(monkeypatch):
    snap = _feed(monkeypatch, twii=_twii_view(ok=True, failed=True, error="OSError: x"))
    assert snap.twii is None and snap.twii_error == RC.CONTRACT_ERROR


def test_twii_takes_the_last_close_when_several_are_returned(monkeypatch):
    f = _twii_field(_feed(monkeypatch, twii=_twii_view(xs=("a", "b", "c"), close=(100.0, 200.5, 300.25))))
    assert f.value_text == "300.25"


def test_twii_reads_exactly_one_trading_day(monkeypatch):
    calls = {}
    _feed(monkeypatch, calls=calls)
    assert calls["twii_args"] == RF.TWII_CARD_DAYS == 1


# ════════════════════════════════════════════════════════════════════
# §2 市場位階
# ════════════════════════════════════════════════════════════════════
def test_regime_call_is_strict_and_matches_legacy_new_ui(monkeypatch):
    calls = {}
    _feed(monkeypatch, calls=calls)
    assert calls["regime_kw"] == {"strict": True, "require_valid_risk_cap": True}


def test_regime_unloaded_is_not_evaluated_with_the_l0_explanation(monkeypatch):
    vms = _vms(_feed(monkeypatch, regime=_regime()))
    for f in _regime_triplet(vms):
        assert f.state is FieldState.NOT_EVALUATED and f.status_text == T.TEXT_NOT_LOADED and f.value_text is None
        assert T.TEXT_ASOF_MISSING in f.detail                     # 位階契約無 as_of → 明示未提供
    w = _why_regime(vms[P4_MARKET])
    from shared import signal_thresholds as ST
    if not ST.BREADTH_PROXY_SCORING_ENABLED:
        assert RA.NOT_LOADED_PENDING_BREADTH_EXPLAIN in w.detail      # 既有 L0 說明逐字（⛔ 另寫一份）
        # L0 句說「可以按更新」；Preview 沒有更新入口 ⇒ 連接句必須說清楚（QA P3：⛔ 兩句互相矛盾、⛔ 改 L0）
        assert RC.PREVIEW_NO_REFRESH_NOTE in w.detail
        assert w.detail.index(RA.NOT_LOADED_PENDING_BREADTH_EXPLAIN) < w.detail.index(RC.PREVIEW_NO_REFRESH_NOTE)
    assert w.state is FieldState.NOT_EVALUATED


def test_regime_breadth_unevaluated_is_unable_to_determine_not_not_evaluated(monkeypatch):
    vms = _vms(_feed(monkeypatch, regime=_regime(source=RA.SOURCE_UNEVALUATED_BREADTH)))
    for f in _regime_triplet(vms):
        assert f.state is JudgementState.UNDETERMINABLE and f.state != FieldState.NOT_EVALUATED
        assert f.status_text == T.TEXT_NOT_EVALUATED_DATA_SHORT and f.value_text is None
    assert RA.UNEVALUATED_BREADTH_EXPLAIN in _why_regime(vms[P4_MARKET]).detail


def test_regime_read_failure_is_unavailable_not_unevaluated(monkeypatch):
    vms = _vms(_feed(monkeypatch, regime_exc=RuntimeError("macro_state.json: JSONDecodeError")))
    for f in _regime_triplet(vms):
        assert f.state is FieldState.UNAVAILABLE and f.status_text == T.TEXT_UNAVAILABLE
        assert f.detail == "市場位階暫時無法讀取"                                    # P1 QA：固定人話句，型別名／訊息都不上畫面
        assert "RuntimeError" not in f.detail and "JSONDecodeError" not in f.detail


def test_strict_really_raises_on_a_corrupt_state_file_end_to_end(tmp_path, monkeypatch):
    """不 mock service：壞的 macro_state.json → strict 拋 → Unavailable（非 strict 會吞成「未評估」＝§1 靜默失敗）。"""
    (tmp_path / "macro_state.json").write_text("{bad json", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    snap = RF.read_real_snapshot()
    assert snap.regime is None and snap.regime_error == "RuntimeError"
    m, t, d = _regime_triplet(_vms(snap))
    assert m.state is t.state is d.state is FieldState.UNAVAILABLE
    # 同一 cwd 下台股快取不存在 → Missing（partial：兩事實各自隔離，⛔ 互相拖垮）
    assert snap.twii is not None and _twii_field(snap).state is FieldState.MISSING


@pytest.mark.parametrize("regime,label", [(r, REGIME_LABEL[r]) for r in ("bull", "neutral", "caution", "bear")])
def test_regime_loaded_uses_the_site_wide_label(monkeypatch, regime, label):
    vms = _vms(_feed(monkeypatch, regime=_regime(regime, RA.SOURCE_BULL_SCORE, True)))
    for f in _regime_triplet(vms):
        assert f.state is FieldState.OK and f.value_text == label
        assert f.freshness.as_of is None and T.TEXT_ASOF_MISSING in f.detail   # ⛔ cl_ts 頂替


@pytest.mark.parametrize("regime", [
    _regime(source="mystery:branch"),                                   # 未知 source
    _regime("bull", "mystery:branch", True),
    _regime("bull", RA.SOURCE_UNLOADED, True),                          # 契約矛盾：loaded 但 unloaded 分支
    _regime("unknown", RA.SOURCE_BULL_SCORE, True),                     # loaded 但 regime 未知
    _regime("bull", RA.SOURCE_BULL_SCORE, False),                       # 未載入卻是已載入分支
])
def test_regime_unknown_or_contradictory_contract_is_loud_and_isolated(monkeypatch, capsys, regime):
    snap = _feed(monkeypatch, regime=regime)
    assert snap.regime is None and snap.regime_error == RC.CONTRACT_ERROR
    assert "RealFeedContractError" in capsys.readouterr().out
    vms = _vms(snap)
    for f in _regime_triplet(vms):
        assert f.state is FieldState.UNAVAILABLE and "資料格式異常" in f.detail          # ⛔ 默默落成未評估
    assert vms[P4_MARKET].context.cards[0].field.state is FieldState.OK            # 台股照常（隔離）


def test_pure_regime_converter_still_raises_on_an_unknown_source():
    snap = RealFeedSnapshot(twii=None, twii_error="OSError",
                            regime=RegimeFact("bull", "🟢", "mystery:branch", True), regime_error="")
    with pytest.raises(RC.RealFeedContractError):
        get_real_page_vm(P4_MARKET, snap)


def test_regime_fact_never_carries_risk_cap_fields():
    """Risk Cap 數值 Gate 前：snapshot ⛔ 收 exposure_limit_pct／risk_cap_disclosure（mutation：加欄位即紅）。"""
    assert {f.name for f in dataclasses.fields(RegimeFact)} == {"regime", "light", "source", "is_loaded", "has_file_error"}


def test_risk_cap_stays_undeterminable_even_if_the_contract_returns_a_cap(monkeypatch):
    snap = _feed(monkeypatch, regime=_regime("bull", RA.SOURCE_BULL_SCORE, True, exposure_limit_pct=50,
                                             risk_cap_disclosure=object()))
    for p in (P4_MARKET, P4_TARGET, P4_HOLD):
        rc = [f for f in _all_fields(get_real_page_vm(p, snap)) if f.label == "Risk Cap"]
        assert len(rc) == 1
        assert rc[0].state is JudgementState.UNDETERMINABLE and rc[0].value_text is None
        assert "50" not in (rc[0].detail or "") and "%" not in (rc[0].detail or "")


# ════════════════════════════════════════════════════════════════════
# §3 provenance（雙向：real ⛔ FAKE；fake 必 FAKE）
# ════════════════════════════════════════════════════════════════════
def _all_strings(obj) -> list[str]:
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif dataclasses.is_dataclass(obj):
        for fld in dataclasses.fields(obj):
            out += _all_strings(getattr(obj, fld.name))
    elif isinstance(obj, (list, tuple)):
        for x in obj:
            out += _all_strings(x)
    return out


def test_real_vms_never_carry_fake_labels_anywhere():
    vms = _vms(RF.read_real_snapshot())
    for p, vm in vms.items():
        assert not getattr(vm, "is_fake", False) and vm.scenario_id == SCENARIO_REAL
        assert vm.banner_text == T.REAL_PREVIEW_BANNER_TEXT != FC.PREVIEW_BANNER_TEXT
        for s in _all_strings(vm):
            assert "FAKE" not in s, f"{p}: real VM 出現 FAKE 字樣 {s!r}"
        for f in _all_fields(vm):
            for v in (f.freshness.source, f.freshness.as_of):
                assert v is None or not v.startswith(FC.FAKE_SOURCE_PREFIX)


def test_fake_vms_still_carry_fake_labels():
    seen = 0
    for p in PAGE_IDS:
        for sc in SCENARIO_IDS:
            vm = get_preview_page_vm(p, sc)
            assert vm.is_fake and vm.banner_text == FC.PREVIEW_BANNER_TEXT
            for f in _all_fields(vm):
                if f.freshness.source is not None:
                    seen += 1
                    assert f.freshness.source.startswith(FC.FAKE_SOURCE_PREFIX)
    assert seen > 0


def test_real_provenance_is_present_or_explicitly_missing(monkeypatch):
    vms = _vms(_feed(monkeypatch))
    tw = vms[P4_MARKET].context.cards[0].field
    assert tw.freshness.source == TWII_SOURCE_TEXT and tw.freshness.as_of == "2026-01-02"
    for f in _regime_triplet(vms):
        assert f.freshness.as_of is None                                   # 契約無資料日 → ⬜ 資料日未提供
        assert f.freshness.source == RC.REGIME_SOURCE_FMT.format(source=RA.SOURCE_UNLOADED)
        assert "規則分支" in f.freshness.source and "非資料來源" in f.freshness.source
        assert f.freshness.source != TWII_SOURCE_TEXT


def test_every_unwired_real_field_states_its_reason():
    """未接線欄位＝capability `⬜ 尚未提供`＋原因（⛔ 空原因）；動作欄＝待 Aggregator。"""
    for p, vm in _vms(RF.read_real_snapshot()).items():
        for f in _all_fields(vm):
            if f.capability is CapabilityState.NOT_PROVIDED:
                assert f.detail, f"{p}/{f.label}: 未接線卻沒有原因"


# ════════════════════════════════════════════════════════════════════
# §4 跨頁一致性（同一 snapshot、同一次呼叫）
# ════════════════════════════════════════════════════════════════════
def _detail_core(f: FieldVM) -> str | None:
    """detail 去掉「說明見…」指引（📊 指本頁 L2、🎯 指 📊 市場頁 L2；QA P3）後的內容——其餘必須逐字相同。"""
    d = f.detail
    for ptr in (RC.REGIME_SEE_WHY_MARKET, RC.REGIME_SEE_WHY):
        d = d.replace(ptr, "<see-why>") if d else d
    return d


def check_cross_page_regime(vms: dict[str, PageVM]) -> list[str]:
    """位階三處（📊 current_state／🎯 market_regime／🎯 dim_market_env）value／state／字樣／freshness 必相同；
    detail 除「說明見…」指引外逐字相同（🎯 指向 📊 市場頁）。"""
    m, t, d = _regime_triplet(vms)
    key = lambda f: (f.state, f.value_text, f.status_text, _detail_core(f), f.freshness, f.capability)
    return [f"{name} 與 📊 不一致：{key(x)} vs {key(m)}" for name, x in (("🎯 market_regime", t), ("🎯 dim_market_env", d))
            if key(x) != key(m)]


_REGIME_VARIANTS = {
    "unloaded": dict(regime=_regime()),
    "unevaluated_breadth": dict(regime=_regime(source=RA.SOURCE_UNEVALUATED_BREADTH)),
    "failed": dict(regime_exc=RuntimeError("bad file")),
    "loaded": dict(regime=_regime("neutral", RA.SOURCE_NEUTRAL_FALLTHROUGH, True)),
}


@pytest.mark.parametrize("variant", list(_REGIME_VARIANTS))
def test_regime_is_identical_across_pages(monkeypatch, variant):
    vms = _vms(_feed(monkeypatch, **_REGIME_VARIANTS[variant]))
    assert check_cross_page_regime(vms) == []
    m_, t_, d_ = _regime_triplet(vms)
    # DEC-128／129：舊版在此強制「說明見『為什麼（L2）』」指引存在（保護已失效的頁內 L2 presentation）——已移除；
    # 跨頁一致性（值／態／字樣／freshness／除指引外 detail 逐字相同）由 check_cross_page_regime 照舊守住。
    w = _why_regime(vms[P4_MARKET])                          # L2 位階說明：同態同字樣（只 detail 較完整）
    m = vms[P4_MARKET].context.first_screen.current_state
    assert (w.state, w.value_text, w.status_text, w.freshness) == (m.state, m.value_text, m.status_text, m.freshness)


def test_cross_page_checker_has_teeth(monkeypatch):
    """mutation：🎯 改吃另一份 snapshot（＝位階分別讀取）→ 檢查器必紅。"""
    a = _feed(monkeypatch, regime=_regime())
    b = _feed(monkeypatch, regime=_regime("bull", RA.SOURCE_BULL_SCORE, True))
    mixed = {P4_MARKET: get_real_page_vm(P4_MARKET, a), P4_TARGET: get_real_page_vm(P4_TARGET, b)}
    assert check_cross_page_regime(mixed)


# ── U1（總管核准文案）：市場位階缺值旁註（只在「未載入／無法判定」兩個缺值分支；有真值與讀取失敗都不得出現） ──
_REGIME_NO_DATA_NOTE_TEXT = "尚無可用的市場位階資料，暫不顯示判讀。"


def check_regime_note_placement(vms: dict[str, PageVM], variant: str) -> list[str]:
    """位階三處（📊 現在狀態／🎯 市場位階／🎯 市場環境）：缺值兩態（unloaded／unevaluated_breadth）必帶旁註且為 detail 最後一句，
    並與既有「資料日未提供」「原因：…」並存（不替換、不蓋過）；有真值（loaded）與讀取失敗（failed→unavailable 紅態）一律不得帶旁註，
    且不得輸出「⬜ 尚未載入」缺值句。"""
    bad: list[str] = []
    note = _REGIME_NO_DATA_NOTE_TEXT
    for name, f in zip(("📊", "🎯市場位階", "🎯市場環境"), _regime_triplet(vms)):
        d = f.detail or ""
        if variant in ("unloaded", "unevaluated_breadth"):
            if note not in d:
                bad.append(f"{name}: 缺值態缺旁註")
            elif not d.endswith(note):
                bad.append(f"{name}: 旁註不是最後一句")
            if T.TEXT_ASOF_MISSING not in d or RC.REGIME_SEE_WHY not in d:
                bad.append(f"{name}: 旁註蓋過了既有資料日／原因揭露")
        else:
            if note in d or note in (f.status_text or "") or note in (f.value_text or ""):
                bad.append(f"{name}: {variant} 不應出現缺值旁註")
            if f.status_text == T.TEXT_NOT_LOADED:
                bad.append(f"{name}: {variant} 不應輸出「⬜ 尚未載入」缺值句")
    return bad


def test_regime_no_data_note_constant_is_exact():
    assert RC.REGIME_NO_DATA_NOTE == _REGIME_NO_DATA_NOTE_TEXT
    assert "\n" not in RC.REGIME_NO_DATA_NOTE and RC.REGIME_NO_DATA_NOTE.endswith("。")


@pytest.mark.parametrize("variant", list(_REGIME_VARIANTS))
def test_regime_no_data_note_only_on_the_two_missing_branches(monkeypatch, variant):
    vms = _vms(_feed(monkeypatch, **_REGIME_VARIANTS[variant]))
    assert check_regime_note_placement(vms, variant) == []
    assert check_cross_page_regime(vms) == []                # 三處同值（既有跨頁一致性守衛）


def test_regime_no_data_note_keeps_asof_and_unloaded_ordering(monkeypatch):
    vms = _vms(_feed(monkeypatch, regime=_regime()))
    for f in _regime_triplet(vms):
        assert f.detail.index(T.TEXT_ASOF_MISSING) < f.detail.index(RC.REGIME_SEE_WHY) < f.detail.index(RC.REGIME_NO_DATA_NOTE)
    w = _why_regime(vms[P4_MARKET])                          # L2 位階說明不動（既有 NO_REFRESH_NOTE 順序斷言另有守衛）
    assert RC.REGIME_NO_DATA_NOTE not in w.detail


def test_regime_no_data_note_checker_has_teeth(monkeypatch):
    """mutation（測試內 monkeypatch，不改 repo 檔）：旁註塞進 loaded／unavailable 分支，或缺值分支漏掉旁註 → 檢查器必紅。"""
    orig = RC.regime_spec

    def with_note(snap, key, label, **kw):                    # 對所有分支一律附旁註（含 loaded、unavailable）
        s = orig(snap, key, label, **kw)
        r = s.get("reason")
        return {**s, "reason": f"{r}。{RC.REGIME_NO_DATA_NOTE}" if r else RC.REGIME_NO_DATA_NOTE}

    def without_note(snap, key, label, **kw):                 # 缺值分支完全不附
        s = orig(snap, key, label, **kw)
        r = (s.get("reason") or "").replace(f"。{RC.REGIME_NO_DATA_NOTE}", "")
        return {**s, "reason": r}

    for variant in ("loaded", "failed"):
        snap = _feed(monkeypatch, **_REGIME_VARIANTS[variant])
        assert check_regime_note_placement(_vms(snap), variant) == []
        monkeypatch.setattr(RC, "regime_spec", with_note)
        assert check_regime_note_placement(_vms(snap), variant), variant
        monkeypatch.setattr(RC, "regime_spec", orig)
    snap = _feed(monkeypatch, **_REGIME_VARIANTS["unloaded"])
    monkeypatch.setattr(RC, "regime_spec", without_note)
    assert check_regime_note_placement(_vms(snap), "unloaded")
    monkeypatch.setattr(RC, "regime_spec", orig)


def test_one_snapshot_means_one_call_per_service(monkeypatch):
    calls = {}
    snap = _feed(monkeypatch, calls=calls)
    _vms(snap)                                               # 四頁 VM 都由同一份 snapshot 建（純函式，不再讀）
    assert calls["regime"] == 1 and calls["twii"] == 1
    # Issue #1099 PR-2：台股 service 恰兩次——卡片 1 日（不帶 with_ohlc＝False）＋日 K 20 日（with_ohlc=True）各一次
    assert calls["twii_call"] == (RF.TWII_CARD_DAYS, {}) == (1, {})
    assert calls["kbar"] == 1 and calls["kbar_call"] == (RF.TWII_KBAR_DAYS, {"with_ohlc": True})
    chart = get_real_page_vm(P4_MARKET, snap).context.kbar     # happy path：日 K 不是紅（同源、合格）
    assert snap.kbar is not None and snap.kbar_error == ""
    assert chart is not None and chart.field.state is FieldState.OK and len(chart.candles) == 1


def test_risk_cap_and_action_fields_are_identical_across_pages_and_feeds():
    snap = RF.read_real_snapshot()
    real_rc = [next(f for f in _all_fields(get_real_page_vm(p, snap)) if f.label == "Risk Cap")
               for p in (P4_MARKET, P4_TARGET, P4_HOLD)]
    fake_rc = next(f for f in _all_fields(get_preview_page_vm(P4_MARKET, "loaded")) if f.label == "Risk Cap")
    assert all(f == fake_rc for f in real_rc)                # 契約固定欄：跨頁、跨 feed 同一字樣
    acts = [get_real_page_vm(p, snap).context.first_screen.action_needed for p in (P4_MARKET, P4_HOLD)]
    assert acts[0] == acts[1] == get_preview_page_vm(P4_MARKET, "loaded").context.first_screen.action_needed
    assert acts[0].status_text == T.TEXT_NOT_PROVIDED_AGGREGATOR
    ex = next(f for f in _all_fields(get_real_page_vm(P4_HOLD, snap)) if f.label == "目前曝險")
    assert ex.state is FieldState.MISSING and ex.value_text is None
    tgt = get_real_page_vm(P4_TARGET, snap).context.target.lookup.snapshot
    fake_tgt = get_preview_page_vm(P4_TARGET, "loaded").context.target.lookup.snapshot
    for lbl in ("趨勢", "產業"):
        assert next(f for f in tgt if f.label == lbl) == next(f for f in fake_tgt if f.label == lbl)


# ════════════════════════════════════════════════════════════════════
# §5 Real／Fake 區分與契約不變量
# ════════════════════════════════════════════════════════════════════
def test_real_scenario_axis_is_separate_from_fake_scenarios():
    assert SCENARIO_REAL not in SCENARIO_IDS and FEED_IDS == ("fake", "real")
    c = RC.real_canonical(P4_MARKET, RF.read_real_snapshot())
    bad_fake = dict(c, is_fake=True)
    with pytest.raises(ValueError):
        vm_common.build_page_vm(bad_fake)
    bad_real = dict(c, scenario="cold")
    with pytest.raises(ValueError):
        vm_common.build_page_vm(bad_real)


@pytest.mark.parametrize("page", PAGE_IDS)
def test_real_vms_create_no_actions_and_no_forbidden_terms(page):
    vm = get_real_page_vm(page, RF.read_real_snapshot())
    blob = "\n".join(_texts(vm)).replace(T.TEXT_NOT_PROVIDED_AGGREGATOR, "")
    for w in _FORBIDDEN_ACTION_WORDS + _FORBIDDEN_TERMS:
        assert w not in blob, f"{page}: 出現禁用字樣 {w!r}"
    assert vm.context.first_screen.primary_cta.enabled is False


def test_real_vm_context_is_independent_of_presentation_slice():
    snap = RF.read_real_snapshot()
    base = get_real_page_vm(P4_MARKET, snap)
    for n in (0, 2, 99):
        assert get_real_page_vm(P4_MARKET, snap, top_n=n).context == base.context


def test_real_me_page_does_not_pretend_to_know_the_account():
    vm = get_real_page_vm(P4_ME, RF.read_real_snapshot())
    assert not hasattr(vm.context, "account") and not hasattr(vm, "is_fake")        # No-Fake S3：產品 VM 連帳戶／FAKE 旗標欄位都沒有
    assert vm.context.first_screen.current_state.capability is CapabilityState.NOT_PROVIDED


def test_snapshot_requires_exactly_value_or_error():
    tw = TwiiFact(True, (1.0,), "2026-01-01", False, "", 1, False, "", False, "s")
    rg = RegimeFact("unknown", "⬜", RA.SOURCE_UNLOADED, False)
    with pytest.raises(ValueError):
        RealFeedSnapshot(twii=None, twii_error="", regime=rg, regime_error="")
    with pytest.raises(ValueError):
        RealFeedSnapshot(twii=tw, twii_error="x", regime=rg, regime_error="")
    with pytest.raises(TypeError):
        RC.real_canonical(P4_MARKET, {"twii": None})
    with pytest.raises(ValueError):                           # 直接建構給壞代碼＝程式錯誤（fail loud）
        RealFeedSnapshot(twii=None, twii_error="OSError: /home/x token=SECRET", regime=rg, regime_error="")
    # 複驗 P3-4：feed 的建構入口 `of()` 降為 "Exception"（⛔ 在 try 外 raise 讓整頁崩、⛔ 原文進 snapshot）
    sn = RealFeedSnapshot.of(None, "OSError: /home/x token=SECRET", rg, "")
    assert sn.twii_error == "Exception" and "SECRET" not in repr(sn)
    assert RealFeedSnapshot.of(None, "x" * 200, rg, "").twii_error == "Exception"
    with pytest.raises(ValueError):
        TwiiFact(False, (), None, None, "", None, False, "OSError: token=SECRET", True, "s")


# ════════════════════════════════════════════════════════════════════
# §6 no-write proof（runtime／檔案系統／網路）
# ════════════════════════════════════════════════════════════════════
#: 殼允許寫入的 session key（純 UI 控制；明列）。其餘任何 key 的寫入＝失敗。
#: No-Fake（R23.177）只收窄、不新增：`ui2_scenario`／`ui2_account` 屬已移除的示意軸（只存在於測試夾具的 launcher），產品殼不得寫入。
#: R6-UI-S1：`ui2_dark`（暗色切換）／`ui2_nav_collapsed`（左欄收合）＝純 UI 狀態的原生 st.toggle（預設 False＝明亮／展開）；只登記預設值，⛔ 投資狀態。
ALLOWED_UI2_WRITES = frozenset({"ui2_page", "ui2_feed", "ui2_target_mode", "ui2_dark", "ui2_nav_collapsed"})
#: #1110 D-T2：session_state **存在的 key** 另允許資料頁「檢查連線」按鈕的 widget 狀態 `ui2_diag_run`＋點擊後的安全枚舉報告
#: `ui2_diag_report`（本測試不點擊故後者不會出現）。**程式寫入紀錄（ALLOWED_UI2_WRITES）不放寬**。
ALLOWED_UI2_STATE_KEYS = ALLOWED_UI2_WRITES | {"ui2_diag_run", "ui2_diag_report", "ui2_data_items_filter"}


class _WriteLog(list):
    """`(方法, key)` 紀錄（既有形狀不變）＋ `.values`：與之一一對應的 `(key, 寫入值)`（R7 更嚴守衛需驗值；刪除類寫入值為 None）。"""

    def __init__(self):
        super().__init__()
        self.values: list[tuple[str, object]] = []

    def clear(self) -> None:          # 兩份紀錄必須同步清空（否則 zip 對位錯開）
        super().clear()
        self.values.clear()


@pytest.fixture
def session_write_log(monkeypatch):
    from streamlit.runtime.state.session_state_proxy import SessionStateProxy
    log = _WriteLog()
    for meth in ("__setitem__", "__delitem__", "__setattr__", "__delattr__"):
        orig = getattr(SessionStateProxy, meth)

        def rec(self, key, *a, _orig=orig, _m=meth):
            log.append((_m, str(key)))
            log.values.append((str(key), a[0] if a else None))
            return _orig(self, key, *a)
        monkeypatch.setattr(SessionStateProxy, meth, rec)
    return log


def unapproved_session_writes(log) -> list:
    """R7-RETURN-FILTER（客戶核准 #1199 c7480537551 ②；取代原本的 `session_write_log == []`，是它的**更嚴等價**）：
    「Real 模式期間的寫入」只能是客戶核准的**四把具名保留鍵**（`ui2_ret_origin`／`ui2_keep_kbar_days`／`ui2_keep_target_mode`／`ui2_keep_lookup_text`），
    且只能是 `__setitem__`、**每個寫入值**必須通過該鍵各自的白名單（頁 id／`KBAR_DAY_OPTIONS`／模式枚舉／代號格式）。
    回傳違規清單；空＝合規。⛔ 前綴放行（`ui2_keep_*` 以外、或同前綴的第五把鍵）一律列為違規。"""
    from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP
    from shared.ui2_contract.return_keep import KEEP_KEYS, validate_keep_value
    from src.ui2.views.market import KBAR_DAY_OPTIONS
    bad: list = []
    for (meth, key), (_k, value) in zip(log, log.values, strict=True):
        if meth != "__setitem__" or key not in KEEP_KEYS:
            bad.append((meth, key))
        elif not validate_keep_value(key, value, kbar_options=KBAR_DAY_OPTIONS, mode_ids=(MODE_CURATED, MODE_LOOKUP)):
            bad.append((meth, key, "illegal value"))
    return bad


def _at(dev: bool = False, fake: bool = False):
    """預設＝產品入口 `app_ui2.py`（**一律 Real**；No-Fake R23.177 起沒有資料來源／場景／帳戶控制）。
    `dev=True`：只是帶 `?ui2_dev=1`（現在對畫面**無效**，留作『query 不得改變產品畫面』的負控）。
    `fake=True`：改用**測試夾具 launcher**（FAKE 夾具驅動真殼；非產品入口）。"""
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(str(FAKE_LAUNCHER if fake else APP_UI2), default_timeout=60)
    if dev:
        a.query_params["ui2_dev"] = "1"
    return a.run(timeout=60)


def test_runtime_real_mode_writes_no_session_state_beyond_listed_ui2_keys(session_write_log):
    at = _at(dev=True)                        # 入口的 Real 正規化（__setitem__ ui2_feed）被紀錄器記到；`?ui2_dev=1` 無效
    # 紀錄器確實掛在 AppTest runtime 上：殼首跑寫入的預設 ui2_ 鍵必須被記到（否則下面的「0 次」不算數）
    assert ("__setitem__", "ui2_feed") in session_write_log and ("__setitem__", "ui2_page") in session_write_log
    assert {k for _, k in session_write_log} <= ALLOWED_UI2_WRITES, session_write_log
    session_write_log.clear()                                 # 從 Real 模式開始計：四頁＋模式切換
    for p in PAGE_IDS:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert not at.exception, f"{p}: {at.exception}"
        if p == P4_TARGET:                                   # 標的頁再切『即時查一檔』（widget 狀態，不經 proxy）
            at.radio(key="ui2_target_mode").set_value("lookup").run(timeout=60)
            assert not at.exception
    assert unapproved_session_writes(session_write_log) == [], f"Real 模式期間出現未核准的 session 寫入：{session_write_log}"
    assert set(at.session_state.filtered_state) <= ALLOWED_UI2_STATE_KEYS | set(__import__("shared.ui2_contract.return_keep", fromlist=["KEEP_KEYS"]).KEEP_KEYS)


def test_runtime_recorder_has_teeth(session_write_log):
    """mutation：feed 若寫 session（例：`get_allocation` 的 `_alloc_*` 快取），紀錄器必抓到。"""
    session_write_log.clear()
    from streamlit.runtime.state.session_state_proxy import SessionStateProxy
    import streamlit as st
    try:
        SessionStateProxy.__setitem__(st.session_state, "_alloc_decision_cache", 1)
    except Exception:          # bare 模式無 ScriptRunContext 可能丟例外；紀錄已先寫入
        pass
    assert ("__setitem__", "_alloc_decision_cache") in session_write_log


def test_bare_read_writes_no_session_state(session_write_log):
    RF.read_real_snapshot()
    _vms(RF.read_real_snapshot())
    assert session_write_log == []


_SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}


def _fs_fingerprint() -> dict:
    """`data_cache/**`＋狀態檔：mtime＋sha256；其餘整個工作樹（含 git 忽略的檔，比 `git status` 更嚴）：mtime＋size。
    純 Python（⛔ 外部程式；tests/test_zz_test_portability.py）。"""
    fp: dict[str, tuple | None] = {}
    for p in sorted((ROOT / "data_cache").rglob("*")):
        if p.is_file():
            fp[p.relative_to(ROOT).as_posix()] = (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
    for name in ("macro_state.json", "risk_cap_state.json", "macro_state.json.tmp"):
        p = ROOT / name
        fp[name] = (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) if p.exists() else None
    tree: dict[str, tuple] = {}
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if any(part in _SKIP_DIRS for part in rel.parts) or not p.is_file():
            continue
        st_ = p.stat()
        tree[rel.as_posix()] = (st_.st_mtime_ns, st_.st_size)
    fp["__worktree__"] = tuple(sorted(tree.items()))
    return fp


def test_filesystem_unchanged_by_real_feed_and_real_mode_pages(monkeypatch):
    monkeypatch.chdir(ROOT)
    before = _fs_fingerprint()
    RF.read_real_snapshot()
    at = _at(dev=True)
    for p in PAGE_IDS:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
    assert not at.exception
    after = _fs_fingerprint()
    wt_b, wt_a = dict(before.pop("__worktree__")), dict(after.pop("__worktree__"))
    assert wt_a == wt_b, {k: (wt_b.get(k), wt_a.get(k)) for k in set(wt_b) | set(wt_a) if wt_b.get(k) != wt_a.get(k)}
    assert after == before, {k: (before.get(k), after.get(k)) for k in set(before) | set(after)
                             if before.get(k) != after.get(k)}


@pytest.fixture
def no_network(monkeypatch):
    attempts: list[str] = []

    def deny(*a, **k):
        attempts.append(repr(a)[:120])
        raise OSError("network disabled by test (NUI2-REAL-FEED no-network proof)")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    monkeypatch.setattr(socket, "create_connection", deny)
    return attempts


def test_real_feed_makes_no_network_connection(no_network):
    snap = RF.read_real_snapshot()
    _vms(snap)
    assert no_network == [], no_network
    assert snap.twii is not None and snap.twii_error == ""        # 真讀本地檔仍成功（不是因為被擋才「沒連」）
    assert snap.regime is not None or snap.regime_error


def test_network_guard_has_teeth(no_network):
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", 9))
    assert no_network


# ════════════════════════════════════════════════════════════════════
# §7 AppTest：預設 FAKE 不變；Real 模式四頁
# ════════════════════════════════════════════════════════════════════
def _blob(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_default_feed_is_real_after_d2a():
    """D2-A（DEC-216／#1199 comment 7052908287）：無 query、無預填 session 的首跑，預設 `ui2_feed=='real'`（取代舊『預設 FAKE』）。
    更嚴：不只 feed 值，Real 標示在、FAKE 標示不在，且一般入口仍無任何開發面控制。"""
    at = _at()
    blob = _blob(at)
    assert not at.exception and at.session_state["ui2_feed"] == "real"
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and FC.PREVIEW_BANNER_TEXT not in blob and "FAKE" not in blob
    assert f'data-ui2-scenario="{SCENARIO_REAL}"' in blob and len(at.selectbox) == 0


def test_real_mode_renders_every_page_with_the_real_banner(monkeypatch):
    from src.ui2.shell import app as shell
    n = {"reads": 0}
    orig = shell.read_real_snapshot

    def counted():
        n["reads"] += 1
        return orig()
    monkeypatch.setattr(shell, "read_real_snapshot", counted)
    at = _at(dev=True)
    assert n["reads"] == 1                                     # No-Fake：入口首跑即 Real，讀一次（不再有「FAKE 預設不讀」）
    for p in PAGE_IDS:
        before = n["reads"]
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert n["reads"] - before == 1, f"{p}: 一次 rerun 應只讀一次"
        blob = _blob(at)
        assert not at.exception
        assert T.REAL_PREVIEW_BANNER_TEXT in blob and T.REAL_PREVIEW_BANNER_NOTE in blob
        assert FC.PREVIEW_BANNER_TEXT not in blob and "FAKE" not in blob
        assert blob.count('class="ui2-banner"') == 1           # P1：單行標示，只此一個
        assert f'data-ui2-scenario="{SCENARIO_REAL}"' in blob
    at.radio(key="ui2_page").set_value(P4_MARKET).run(timeout=60)
    assert 'data-card-id="twii"' in _blob(at)
    # No-Fake（R23.177）：舊斷言「開發面存在、場景／帳戶控制 disabled、label 不含 fake」反轉為——產品入口**沒有**任何 Preview／資料來源／場景／帳戶控制，
    # `?ui2_dev=1` 也不會長出開發面（開發面已移除；位置規則見 tests/test_ui2_contract_teeth_pending.py）。
    assert [e.label for e in at.expander if e.label.startswith("Preview 控制")] == []
    assert len(at.selectbox) == 0
    assert "開發／測試工具" not in _blob(at) and 'data-ui2-dev="1"' not in _blob(at)
    assert not {"ui2_scenario", "ui2_account"} & set(at.session_state.filtered_state)


# ════════════════════════════════════════════════════════════════════
# §8 viewport 判定器（real 模式）teeth
# ════════════════════════════════════════════════════════════════════
_EVID = ROOT / "docs" / "vnext" / "newui2_realfeed"


def _evidence(name="viewport_measurements.json") -> dict:
    import json
    return json.loads((_EVID / name).read_text(encoding="utf-8"))


def test_real_threshold_registered_with_source():
    t = next(x for x in MV.THRESHOLDS if x["id"] == "real_feed_banner_on_top")
    assert "客戶 (11)" in t["source"]


@pytest.mark.parametrize("name", ["viewport_measurements.json", "viewport_measurements_streamlit156.json"])
def test_real_viewport_evidence_passed_and_is_real_mode(name):
    d = _evidence(name)
    assert d["meta"]["feed"] == "real"
    # DEC-146：五頁 → 各 viewport × (5 頁＋🎯 查一檔) ＋ 手機市場壓力態 1；V1：viewport 數由 `MV.VIEWPORTS` 推導（不寫死兩個）
    assert d["summary"]["failed"] == [] and d["summary"]["states"] == len(MV.VIEWPORTS) * (len(PAGE_IDS) + 1) + 1
    pages = {(r["viewport_name"], r["page"], r.get("mode")) for r in d["results"]}
    for vp in MV.VIEWPORTS:
        for p in PAGE_IDS:
            assert any(k[0] == vp and k[1] == p for k in pages)
    for r in d["results"]:
        if r.get("mode") != "stress":
            assert r["banner_text"].startswith(T.REAL_PREVIEW_BANNER_TEXT)


def _real_market_m() -> dict:
    d = _evidence()
    r = next(x for x in d["results"] if x["viewport_name"] == "mobile" and x["page"] == P4_MARKET
             and x.get("mode") is None)
    return r


def test_real_banner_evaluator_has_teeth():
    r = _real_market_m()
    base = _full_from_evidence(r)
    base.update(feed="real", banner_text=r["banner_text"])

    def fails(**kw):
        return MV.evaluate({**copy.deepcopy(base), **kw})["real_feed_banner_on_top"]
    assert fails() == []
    assert fails(banner_text=FC.PREVIEW_BANNER_TEXT + " x")                    # FAKE 標示 → 紅
    assert fails(banner_text=None)                                             # 缺 banner → 紅
    assert fails(title=dict(base["title"], banner_bottom=base["title"]["top"] + 30))   # 不在頁首 → 紅
    assert MV.evaluate({**copy.deepcopy(base), "feed": "fake", "banner_text": None})["real_feed_banner_on_top"] == []


def _full_from_evidence(r: dict) -> dict:
    """由證據 JSON 的 mobile 市場頁量測組回 `evaluate()` 需要的 dict（缺的導覽細節以合法值補，只為驗 banner 判定）。"""
    nav = dict(r["nav"])
    nav.update(labels=list(MV.NAV_LABELS), label_tops=[nav["top"] + 40] * 5, label_lefts=[0, 78, 156, 234, 312],
               label_heights=[44] * 5, checked_count=1, checked_index=0,
               marker_contents=['"● "', "none", "none", "none", "none"])
    b3 = r["batch3"]
    return {"viewport": r["viewport"], "page": r["page"], "scenario": r["scenario"], "nav": nav,
            "top_nav": r["top_nav"], "banner_box": r.get("banner_box"),
            "elements": r["elements"], "hscroll": r["hscroll"], "title": r["title"],
            "last_content": {"bottom": r["last_content_bottom"], "left": 14.0},
            "risk": b3["risk"], "first_block_after_l1_top": b3["first_block_after_l1_top"],
            "risk_line_height": b3["risk_line_height"], "scroll_end_bottom": b3["scroll_end_bottom"]}


def test_real_me_evaluator_rejects_a_pretend_account():
    d = _evidence()
    r = next(x for x in d["results"] if x["viewport_name"] == "mobile" and x["page"] == P4_ME)
    m = _full_from_evidence(r)
    m.update(feed="real", banner_text=r["banner_text"], account=None)
    assert MV.evaluate(m)["me_account_state_first_screen"] == []
    m2 = dict(m, account={"top": 300.0, "bottom": 340.0, "state": "signed_in"})
    assert MV.evaluate(m2)["me_account_state_first_screen"]


# ════════════════════════════════════════════════════════════════════
# §9 只有已接事實可帶值（白名單不變量；QA 2026-11-03 必修 1）——跑在注入組合上，不只 sandbox 實況
# ════════════════════════════════════════════════════════════════════
#: 允許帶「資料」（value／source／as_of／資料語意或判定態）的欄位：以 **VM 位置路徑**判斷（⛔ 用 label；複驗 P3-2）。
WIRED_PATHS = frozenset({
    (P4_MARKET, "cards/twii"), (P4_MARKET, "first/current_state"), (P4_MARKET, "sections/why/0"),
    (P4_TARGET, "first/context_rows/0"), (P4_TARGET, "lookup/snapshot/5"),
    # DEC-177 Q1=A（使用者 2026-11-18 明示核准方案 C）：🗂 資料新鮮度總覽的四個純文字計數列——精確 tuple，非前綴、非 wildcard、非其他頁。
    # 列內容的嚴格形狀／算式／僅 Real 由 tests/test_ui2_data_freshness_overview.py 補償鎖定（本檢查器對 allowlist 內路徑整個放行）。
    (P4_DATA, "first/context_rows/0"), (P4_DATA, "first/context_rows/1"),
    (P4_DATA, "first/context_rows/2"), (P4_DATA, "first/context_rows/3"),
    # W3-P1（客戶 2026-11-20「同意」＝#1199 comment 7025346343；DEC-209）：🗂「各項明細」只放行**實際攜帶 Real 資料的兩個具名列**——
    # `FRESHNESS_ITEMS` 索引 0＝twii、索引 6＝regime（由最終 VM 實證）；精確 tuple，非前綴、非 wildcard；其餘六個未接列**不入豁免**
    # （仍須是無值／無來源／無資料日的 capability `⬜ 尚未提供`）。兩列內容的精確形狀由 tests/test_ui2_data_freshness_items_w3p1.py 補償鎖定。
    (P4_DATA, "sections/data_freshness_items/0"), (P4_DATA, "sections/data_freshness_items/6"),
    # 📊 頁尾「接入狀態」（B 線方案 A；客戶授權＝#1199 comment 7167315139，依 7160953590／7162031909／7164432247）：只放行**兩個精確 tuple**
    # （非前綴、非 wildcard、非他頁；無第三欄）。allowlist 命中會跳過整欄檢查，被跳過的形狀／文案／順序檢查全部補在
    # tests/test_ui2_market_wired_status.py::shape_violations（含注入反例）。
    (P4_MARKET, "sections/market_wired_status/0"),
    (P4_MARKET, "sections/market_wired_status/1"),
})
#: 契約固定欄（位置 → 期望態／字樣）；無值、無 source／as_of。
FIXED_PATHS: dict[tuple[str, str], tuple[object, str]] = {
    (P4_MARKET, "first/context_rows/0"): (JudgementState.UNDETERMINABLE, T.TEXT_RISK_CAP_UNDETERMINABLE),
    (P4_TARGET, "first/context_rows/1"): (JudgementState.UNDETERMINABLE, T.TEXT_RISK_CAP_UNDETERMINABLE),
    (P4_HOLD, "first/context_rows/0"): (JudgementState.UNDETERMINABLE, T.TEXT_RISK_CAP_UNDETERMINABLE),
    (P4_HOLD, "first/context_rows/1"): (FieldState.MISSING, T.TEXT_MISSING_NOT_READY),
    (P4_TARGET, "lookup/snapshot/3"): (FieldState.NOT_EVALUATED, T.TEXT_NOT_DEFINED),
    (P4_TARGET, "lookup/snapshot/4"): (FieldState.NOT_EVALUATED, T.TEXT_NOT_DEFINED),
}
#: 未接線欄位的原因句不得出現數字樣式（防「把捏造值藏進原因句」）；原因句的合法數字（如「Top 10」「末 6 碼」）不是小數／百分比。
_NUMBER_LIKE = re.compile(r"\d+\.\d+|\d+\s*[%％]")


def _paths(vm: PageVM):
    fs = vm.context.first_screen
    yield "first/current_state", fs.current_state
    yield "first/action_needed", fs.action_needed
    yield "first/next_step", fs.next_step
    for i, f in enumerate(fs.context_rows):
        yield f"first/context_rows/{i}", f
    if fs.conclusion is not None:
        yield "first/conclusion", fs.conclusion
    if vm.context.main_risk is not None:
        yield "main_risk", vm.context.main_risk
    if vm.context.delta is not None:                  # B-UI2-DELTA-BELOW：未接線＝capability＋原因、無值／來源／資料日、原因句無數字
        yield "delta", vm.context.delta
    for c in vm.context.cards:
        yield f"cards/{c.card_id}", c.field
    for sec in vm.context.sections:
        for i, f in enumerate(sec.fields):
            yield f"sections/{sec.section_id}/{i}", f
    t = vm.context.target
    if t is not None:
        yield "search/name_search", t.search.name_search
        yield "lookup/summary", t.lookup.summary
        for i, f in enumerate(t.lookup.snapshot):
            yield f"lookup/snapshot/{i}", f
        for sec in t.lookup.sections:
            for i, f in enumerate(sec.fields):
                yield f"lookup/sections/{sec.section_id}/{i}", f


def check_only_wired_fields_carry_data(vms: dict[str, PageVM]) -> list[str]:
    bad: list[str] = []
    for page, vm in vms.items():
        for c in vm.context.cards:
            if c.chips and (page, f"cards/{c.card_id}") not in WIRED_PATHS:
                bad.append(f"{page}/cards/{c.card_id}: 未接線卡帶 chip")
        for path, f in _paths(vm):
            key = (page, path)
            if key in WIRED_PATHS:
                continue
            blank = f.value_text is None and f.freshness.source is None and f.freshness.as_of is None
            if key in FIXED_PATHS:
                st_, txt = FIXED_PATHS[key]
                if not (blank and f.state is st_ and f.status_text == txt):
                    bad.append(f"{page}/{path}（{f.label}）: 契約固定欄被改（state={f.state!r} value={f.value_text!r}）")
                continue
            if not (blank and f.capability is CapabilityState.NOT_PROVIDED and f.detail):
                bad.append(f"{page}/{path}（{f.label}）: 未接線欄位帶資料或缺原因（value={f.value_text!r} "
                           f"source={f.freshness.source!r} as_of={f.freshness.as_of!r} state={f.state!r}）")
            elif _NUMBER_LIKE.search(f.detail):
                bad.append(f"{page}/{path}（{f.label}）: 未接線欄位原因句含數字樣式 {f.detail!r}")
    return bad


_TWII_COMBOS = {
    "ok": dict(twii=_twii_view()),
    "missing": dict(twii=_twii_view(ok=False, close=(), as_of=None, error="讀不到")),
    "failed": dict(twii=_twii_view(ok=False, close=(), as_of=None, failed=True, error="OSError: x")),
    "stale": dict(twii=_twii_view(is_stale=True, age_days=5)),
    "stale_none": dict(twii=_twii_view(is_stale=None, age_days=None)),
    "exception": dict(twii_exc=RuntimeError("x")),
    "contract": dict(twii=_twii_view(close=())),
}
_REGIME_COMBOS = {
    "unloaded": dict(regime=_regime()),
    "breadth": dict(regime=_regime(source=RA.SOURCE_UNEVALUATED_BREADTH)),
    "failed": dict(regime_exc=RuntimeError("x")),
    "loaded_bull": dict(regime=_regime("bull", RA.SOURCE_BULL_SCORE, True, exposure_limit_pct=40)),
    "loaded_bear": dict(regime=_regime("bear", RA.SOURCE_BEAR_TREND, True)),
    "contract": dict(regime=_regime(source="mystery:branch")),
}


@pytest.mark.parametrize("tw", list(_TWII_COMBOS))
@pytest.mark.parametrize("rg", list(_REGIME_COMBOS))
def test_only_wired_fields_carry_data_across_injected_combinations(monkeypatch, tw, rg):
    snap = _feed(monkeypatch, **_TWII_COMBOS[tw], **_REGIME_COMBOS[rg])
    assert check_only_wired_fields_carry_data(_vms(snap)) == []


def test_only_wired_fields_carry_data_on_sandbox_reality():
    assert check_only_wired_fields_carry_data(_vms(RF.read_real_snapshot())) == []


@pytest.mark.parametrize("fake_value", ["0.00", "18.20"])
def test_whitelist_checker_has_teeth_against_a_fabricated_vix(monkeypatch, fake_value):
    """mutation：VIX 捏造值＋as_of＋source（例：補 0／中性或抄 FAKE 值）→ 檢查器必紅。"""
    orig = RC._market

    def fabricated(snap):
        c = orig(snap)
        c["cards"] = [({"key": "vix", "label": "VIX", "value": fake_value, "as_of": "2026-11-02", "source": "x"}
                       if x["key"] == "vix" else x) for x in c["cards"]]
        return c
    monkeypatch.setattr(RC, "_market", fabricated)
    bad = check_only_wired_fields_carry_data(_vms(_feed(monkeypatch)))
    assert any("VIX" in b for b in bad), bad


def test_whitelist_checker_is_by_position_not_label(monkeypatch):
    """複驗 P3-2：把未接線卡改名成「台股」也騙不過（以位置判斷）。"""
    orig = RC._market

    def relabeled(snap):
        c = orig(snap)
        c["cards"] = [({"key": "vix", "label": "台股", "value": "18.20", "as_of": "2026-11-02", "source": "x"}
                       if x["key"] == "vix" else x) for x in c["cards"]]
        return c
    monkeypatch.setattr(RC, "_market", relabeled)
    assert any("cards/vix" in b for b in check_only_wired_fields_carry_data(_vms(_feed(monkeypatch))))


@pytest.mark.parametrize("hidden", ["VIX 約 18.20", "利差 0.5%", "PMI 50.0"])
def test_whitelist_checker_rejects_numbers_hidden_in_reasons(monkeypatch, hidden):
    orig = RC._market

    def sneaky(snap):
        c = orig(snap)
        c["cards"] = [({**x, "reason": f"尚未接線（{hidden}）"} if x["key"] == "vix" else x) for x in c["cards"]]
        return c
    monkeypatch.setattr(RC, "_market", sneaky)
    assert any("數字樣式" in b for b in check_only_wired_fields_carry_data(_vms(_feed(monkeypatch))))


def test_whitelist_checker_has_teeth_against_a_valued_fixed_field(monkeypatch):
    orig = RC._risk_cap_row
    monkeypatch.setattr(RC, "_risk_cap_row", lambda: {**orig(), "value": "50%", "state": None})
    assert check_only_wired_fields_carry_data(_vms(_feed(monkeypatch)))


# ════════════════════════════════════════════════════════════════════
# §10 錯誤字串不上畫面（QA 2026-11-03 必修 2；NUI2-REALFEED-ERROR-SCRUB 收斂）
# ════════════════════════════════════════════════════════════════════
_SECRET = "token=SECRET123"


def _rendered_blob(vms: dict[str, PageVM]) -> str:
    return "\n".join(s for vm in vms.values() for s in _all_strings(vm))


@pytest.mark.parametrize("inject", [
    dict(twii=_twii_view(upstream_error=f"https://x.example/q?{_SECRET}")),
    dict(twii=_twii_view(ok=False, close=(), as_of=None, failed=True, error=f"OSError: /home/u/{_SECRET}")),
    dict(twii=_twii_view(ok=False, close=(), as_of=None, error=f"bad {_SECRET}")),
    dict(twii_exc=RuntimeError(f"fetch {_SECRET}")),
    dict(regime_exc=RuntimeError(f"macro_state.json {_SECRET}")),
    dict(regime=_regime(file_error=f"risk_cap_state.json {_SECRET}")),
    dict(regime=_regime(source=f"mystery {_SECRET}")),
])
def test_error_details_never_reach_the_screen_but_are_logged(monkeypatch, capsys, inject):
    snap = _feed(monkeypatch, **inject)
    assert _SECRET not in repr(snap)                                   # snapshot 本身就不收原文
    assert _SECRET not in _rendered_blob(_vms(snap))                   # 畫面不含
    assert _SECRET in capsys.readouterr().out                          # 全文只進 log


def test_upstream_error_is_shown_as_a_fixed_sentence(monkeypatch):
    f = _twii_field(_feed(monkeypatch, twii=_twii_view(upstream_error="x" * 5000)))
    assert f.detail == "上游最近一次抓取失敗" and f.state is FieldState.OK


def test_on_screen_error_text_is_bounded_even_for_huge_messages(monkeypatch):
    vms = _vms(_feed(monkeypatch, twii_exc=RuntimeError("y" * 10000), regime_exc=OSError("z" * 10000)))
    for f in (vms[P4_MARKET].context.cards[0].field, vms[P4_MARKET].context.first_screen.current_state):
        assert f.state is FieldState.UNAVAILABLE and len(f.detail) < 80 and "yyy" not in f.detail


def test_service_error_type_is_bounded_and_regex_checked():
    assert RF._type_of_service_error("OSError: disk") == "OSError"
    assert RF._type_of_service_error("bad name: x") == "ServiceError"
    assert RF._type_of_service_error("A" * 200 + ": x") == "ServiceError"
    assert RF._type_of_service_error("") == "ServiceError"


def test_exception_code_uses_class_name_without_dunder_access():
    import json as _json
    assert RC.exception_code(RuntimeError("x")) == "RuntimeError"
    assert RC.exception_code(_json.JSONDecodeError("m", "d", 0)) == "JSONDecodeError"
    assert RC.exception_code(RC.RealFeedContractError("x")) == RC.CONTRACT_ERROR == RC.RealFeedContractError.__name__



# ════════════════════════════════════════════════════════════════════
# DEC-137：證據 JSON 防沉默通過（測試規格 §2.5）——meta.source_hash 必須等於現算的 src/ui2＋app_ui2＋measure_viewport 雜湊
# ════════════════════════════════════════════════════════════════════
#: R23.178：現行證據只有兩類——
#:   (1) 產品（Real-data Preview）：`newui2_realfeed`（在清理後的 HEAD 重測）；
#:   (2) FAKE 版面回歸的**等強度重驗**：`newui2_batch3b_fixture`（夾具 launcher 驅動，meta 標 `fixture-driven, not product evidence`）。
#: 歷史 `newui2_batch3b`（FAKE 時代、產品已無法重生）**不在本清單**：它由 `test_batch3b_historical_evidence_is_pinned_byte_for_byte`
#: 以 sha256 釘住取代（見該測試 docstring 逐條理由）。
_EVIDENCE_FILES = [("newui2_realfeed", "viewport_measurements.json"), ("newui2_realfeed", "viewport_measurements_streamlit156.json"),
                   ("newui2_batch3b_fixture", "viewport_measurements_fixture_driven.json"),
                   ("newui2_batch3b_fixture", "viewport_measurements_fixture_driven_streamlit156.json")]
_FIXTURE_EVIDENCE_DIR = "newui2_batch3b_fixture"
_HISTORICAL_DIR = "newui2_batch3b"
#: 歷史原檔 sha256（R23.178：不覆寫、不改一個位元組、不洗 meta）。改任何一個位元組 → 紅燈。
_HISTORICAL_BATCH3B_SHA256 = {
    "viewport_measurements.json": "8662c4ef56cddf565d472bd6420c469b6a3087399fcc38ecbe8aa26ae9c11dcc",
    "viewport_measurements_streamlit156.json": "12121200b0ab6aef78a3d005a57a297bad69312f54d70b20ebfab97ec5c68b58",
}


def check_evidence_fresh(meta: dict) -> list[str]:
    bad = [f"meta 缺 {k}" for k in ("git_sha", "source_hash", "generated_at", "playwright_version", "chromium_version")
           if not meta.get(k)]
    if meta.get("source_hash") and meta["source_hash"] != MV.source_hash(ROOT):
        bad.append("證據過期（source_hash 不符），請重跑 measure_viewport")
    return bad


def check_evidence_kind(meta: dict, dir_name: str) -> list[str]:
    """證據性質與品質（新增，不取代 `check_evidence_fresh`）：git_sha 必須是完整 40 碼 hex；對外請求計數必須存在且為 0；
    Real 證據必須標 `product`／feed=real；夾具證據必須標 `fixture-driven, not product evidence`／feed=fake（且 note 也寫明）。"""
    import re as _re
    bad: list[str] = []
    if not _re.fullmatch(r"[0-9a-f]{40}", str(meta.get("git_sha") or "")):
        bad.append("git_sha 不是完整 40 碼")
    er = meta.get("external_requests")
    if not isinstance(er, dict) or er.get("count") != 0 or er.get("hosts") != []:
        bad.append(f"對外請求計數必須存在且為 0：{er!r}")
    if dir_name == _FIXTURE_EVIDENCE_DIR:
        if meta.get("evidence_kind") != MV.FIXTURE_EVIDENCE_KIND or meta.get("feed") != "fake":
            bad.append("夾具證據必須標 fixture-driven, not product evidence 且 feed=fake")
        if MV.FIXTURE_EVIDENCE_KIND not in str(meta.get("note", "")):
            bad.append("夾具證據 note 必須寫明 fixture-driven, not product evidence")
    else:
        if meta.get("evidence_kind") != MV.REAL_EVIDENCE_KIND or meta.get("feed") != "real":
            bad.append("產品證據必須標 product: Real-data Preview 且 feed=real")
        hs = meta.get("height_stability")
        if (not isinstance(hs, dict) or hs.get("all_stable") is not True or hs.get("measured") != 3 or hs.get("unstable") != []
                or hs.get("container") != '[data-testid="stMain"]' or (hs.get("min_wait_ms") or 0) < 350):
            bad.append(f"展開量測的高度穩定化記錄不合格（須 3 個視窗全穩定、容器為 stMain、最短等待 ≥350ms）：{hs!r}")
    return bad


def _read_evidence(d: str, name: str) -> dict:
    import json
    return json.loads((ROOT / "docs" / "vnext" / d / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("d,name", _EVIDENCE_FILES)
def test_dec137_evidence_meta_is_fresh(d, name):
    meta = _read_evidence(d, name)["meta"]
    assert check_evidence_fresh(meta) == []
    assert check_evidence_kind(meta, d) == []
    want = "1.56." if "156" in name else "1.59."
    assert meta["streamlit_version"].startswith(want)


@pytest.mark.parametrize("d,name", [x for x in _EVIDENCE_FILES if x[0] != _FIXTURE_EVIDENCE_DIR])
def test_dec137_real_evidence_expanded_records_waited_for_the_real_container_to_settle(d, name):
    recs = [r["expanded"] for r in _read_evidence(d, name)["results"] if r.get("expanded")]
    assert len(recs) == 3
    for e in recs:
        assert e["height_stable"] is True and e["collapse_height_stable"] is True
        assert e["height_wait_ms"] >= 350 and e["collapse_height_wait_ms"] >= 350       # 不短於舊固定 350ms（收合也不再是 250ms）
        assert e["height_final"] > 1000 and len(e["height_samples"]) >= 4               # 真的取到容器高度（documentElement 只會是 844／900）
        assert e["height_samples"][-1] == e["height_final"]


@pytest.mark.parametrize("d,name", _EVIDENCE_FILES)
def test_dec137_evidence_summary_is_all_pass_with_zero_external_requests(d, name):
    j = _read_evidence(d, name)
    sm = j["summary"]
    assert sm["failed"] == [] and sm["passed"] == sm["states"] == len(j["results"]) and sm["external_requests"] == 0
    assert all(r["pass"] for r in j["results"])
    assert sm["states"] == (120 if d == _FIXTURE_EVIDENCE_DIR else 19)


def test_dec137_evidence_freshness_guard_has_teeth():
    meta = _read_evidence("newui2_realfeed", "viewport_measurements.json")["meta"]
    fmeta = _read_evidence(_FIXTURE_EVIDENCE_DIR, "viewport_measurements_fixture_driven.json")["meta"]
    for m in (meta, fmeta):
        assert check_evidence_fresh(m) == []
        assert check_evidence_fresh({**m, "source_hash": "0" * 64})
        assert check_evidence_fresh({k: v for k, v in m.items() if k != "source_hash"})
        assert check_evidence_fresh({**m, "git_sha": ""})
    assert check_evidence_kind(meta, "newui2_realfeed") == [] and check_evidence_kind(fmeta, _FIXTURE_EVIDENCE_DIR) == []
    hs = meta["height_stability"]
    assert check_evidence_kind({k: v for k, v in meta.items() if k != "height_stability"}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "height_stability": {**hs, "all_stable": False}}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "height_stability": {**hs, "unstable": ["mobile/p4_data"]}}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "height_stability": {**hs, "container": "documentElement"}}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "height_stability": {**hs, "min_wait_ms": 250}}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "height_stability": {**hs, "measured": 0}}, "newui2_realfeed")
    # 證據性質／品質的 teeth（每一種都必須轉紅）
    assert check_evidence_kind({**meta, "git_sha": meta["git_sha"][:7]}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "git_sha": "G" * 40}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "external_requests": {"count": 1, "hosts": ["x.example"]}}, "newui2_realfeed")
    assert check_evidence_kind({k: v for k, v in meta.items() if k != "external_requests"}, "newui2_realfeed")
    assert check_evidence_kind({**meta, "evidence_kind": MV.FIXTURE_EVIDENCE_KIND}, "newui2_realfeed")      # 產品證據被標成夾具
    assert check_evidence_kind({**meta, "feed": "fake"}, "newui2_realfeed")
    assert check_evidence_kind(meta, _FIXTURE_EVIDENCE_DIR)                                                # 產品證據冒充夾具目錄
    assert check_evidence_kind(fmeta, "newui2_realfeed")                                                   # 夾具證據冒充產品目錄
    assert check_evidence_kind({**fmeta, "note": "全部場景為 FAKE"}, _FIXTURE_EVIDENCE_DIR)
    assert check_evidence_kind({**fmeta, "evidence_kind": MV.REAL_EVIDENCE_KIND}, _FIXTURE_EVIDENCE_DIR)


def historical_pin_problems(blobs: dict, pins: dict) -> list[str]:
    import hashlib
    bad = [f"{n}: 缺檔" for n in pins if n not in blobs]
    bad += [f"{n}: sha256 不符（歷史原檔被改動）" for n, b in blobs.items() if n in pins and hashlib.sha256(b).hexdigest() != pins[n]]
    return bad


def test_batch3b_historical_evidence_is_pinned_byte_for_byte():
    """R23.178：歷史 `newui2_batch3b`（FAKE 時代量測）**原樣保留、不改一個位元組、不洗 meta**，改由 sha256 釘住取代 DEC-137 的 source_hash 新鮮度檢查。

    為什麼可以從新鮮度清單移出（逐條）：
      1. 它是 FAKE 軸的量測，而 FAKE 軸已不在產品內（R23.177），**現行產品入口無法重生它**；強迫它跟著 source_hash 更新＝只能偽造 meta 或改寫歷史，兩者皆禁止。
      2. 它的「歷史、非現行產品證據」身分由同目錄 `README.md` 明文標示（本測試要求該註記存在並含關鍵字），meta 本身不改。
      3. 它的**證據強度**沒有因此消失：等強度重驗見 `newui2_batch3b_fixture`（同一組 120 狀態、兩個 Streamlit 版本、同 25 條門檻、
         夾具 launcher 重量，source_hash 現算比對＋teeth），`test_batch3b_fixture_revalidation_matches_the_historical_state_set` 逐項對照。
      4. 釘住比新鮮度更嚴：新鮮度只要 meta 對得上就過；sha256 釘的是**整個檔案內容**，任何位元組變動都紅。
    """
    d = ROOT / "docs" / "vnext" / _HISTORICAL_DIR
    blobs = {n: (d / n).read_bytes() for n in _HISTORICAL_BATCH3B_SHA256}
    assert historical_pin_problems(blobs, _HISTORICAL_BATCH3B_SHA256) == []
    assert not [x for x in _EVIDENCE_FILES if x[0] == _HISTORICAL_DIR]                  # 不在新鮮度清單
    readme = (d / "README.md").read_text(encoding="utf-8")
    for kw in ("歷史（HISTORICAL）", "非現行產品證據", "不改一個位元組", "newui2_batch3b_fixture", "newui2_realfeed"):
        assert kw in readme, kw
    # teeth
    n0 = "viewport_measurements.json"
    assert historical_pin_problems({**blobs, n0: blobs[n0] + b" "}, _HISTORICAL_BATCH3B_SHA256)            # 多一個位元組
    assert historical_pin_problems({**blobs, n0: blobs[n0].replace(b"1.59.2", b"1.59.3", 1)}, _HISTORICAL_BATCH3B_SHA256)   # 洗 meta
    assert historical_pin_problems({k: v for k, v in blobs.items() if k != n0}, _HISTORICAL_BATCH3B_SHA256)  # 缺檔
    assert historical_pin_problems(blobs, {**_HISTORICAL_BATCH3B_SHA256, n0: "0" * 64})


#: 歷史 PNG 清單的聚合 sha（防止「同時改 PNG 又改清單」默默過關：清單本身也被釘住）。
_HISTORICAL_PNG_MANIFEST_SHA256 = "380bc8950d0bc2bf24a3c56a9b06b1e2a562e230516761026e32e3609e23f7da"


def historical_png_problems(files: dict, pins: dict, manifest_sha: str) -> list[str]:
    import hashlib
    bad = []
    got = hashlib.sha256("\n".join(f"{k} {v}" for k, v in sorted(pins.items())).encode()).hexdigest()
    if got != manifest_sha:
        bad.append("PNG 清單被改動（聚合 sha 不符）")
    bad += [f"{n}: 缺檔" for n in pins if n not in files]
    bad += [f"{n}: 多出未登記的 PNG" for n in files if n not in pins]
    bad += [f"{n}: sha256 不符" for n, b in files.items() if n in pins and hashlib.sha256(b).hexdigest() != pins[n]]
    return bad


def test_batch3b_historical_png_pinned():
    """R23.178 補釘：歷史 `newui2_batch3b` 的 66 張 PNG 與 JSON 同樣『原樣不動』——逐檔 sha256＋清單聚合 sha，且不得多出未登記的 PNG。"""
    from tests.fixtures.ui2_batch3b_png_pins import PINS
    d = ROOT / "docs" / "vnext" / _HISTORICAL_DIR
    files = {p.name: p.read_bytes() for p in sorted(d.glob("*.png"))}
    assert len(PINS) == len(files) == 66
    assert historical_png_problems(files, PINS, _HISTORICAL_PNG_MANIFEST_SHA256) == []
    n0 = next(iter(PINS))
    assert historical_png_problems({**files, n0: files[n0] + b"\0"}, PINS, _HISTORICAL_PNG_MANIFEST_SHA256)          # 改一個位元組
    assert historical_png_problems({**files, "new.png": b"x"}, PINS, _HISTORICAL_PNG_MANIFEST_SHA256)                # 多一張
    assert historical_png_problems({k: v for k, v in files.items() if k != n0}, PINS, _HISTORICAL_PNG_MANIFEST_SHA256)  # 少一張
    assert historical_png_problems(files, {**PINS, n0: "0" * 64}, _HISTORICAL_PNG_MANIFEST_SHA256)                   # 同步改清單 → 聚合 sha 不符


@pytest.mark.parametrize("hist,fix", [("viewport_measurements.json", "viewport_measurements_fixture_driven.json"),
                                      ("viewport_measurements_streamlit156.json", "viewport_measurements_fixture_driven_streamlit156.json")])
def test_batch3b_fixture_revalidation_matches_the_historical_state_set(hist, fix):
    """等強度重驗：夾具驅動重量的狀態集合（逐筆 viewport／page／scenario／mode／account）、視窗、導覽高、**全部門檻（25 條逐字相等）**
    都與歷史原檔相同——沒有任何門檻被降低、沒有任何狀態被省略；且全數通過。"""
    h, f = _read_evidence(_HISTORICAL_DIR, hist), _read_evidence(_FIXTURE_EVIDENCE_DIR, fix)

    def key(r):
        return (r["viewport_name"], r["page"], r["scenario"], r.get("mode"), r.get("account"))
    assert [key(r) for r in f["results"]] == [key(r) for r in h["results"]] and len(f["results"]) == 120
    for k in ("viewports", "nav_mobile_h"):
        assert f["meta"][k] == h["meta"][k], k
    # R6-UI-S1（客戶核准 c7471691237 F=A 跟隨式守衛更新）：25 條門檻的 id 與順序逐字相同；23 條 rule／source 逐字相等；
    # 只有隨導覽重做而必須改寫判定敘述的 2 條（導覽版位）允許改字，且必須明載 R6-UI-S1 與核准 comment 作為出處（⛔ 刪／降門檻）。
    R6_REWORDED = {"first_screen_above_nav", "nav_fixed_five_top"}
    assert [t["id"] for t in f["meta"]["thresholds"]] == [t["id"] for t in h["meta"]["thresholds"]]
    for ft, ht in zip(f["meta"]["thresholds"], h["meta"]["thresholds"]):
        if ft["id"] in R6_REWORDED:
            assert "R6-UI-S1" in ft["rule"] and ft["source"], ft["id"]
            if ft["id"] == "nav_fixed_five_top":
                assert "c7471691237" in ft["source"], ft["source"]
        else:
            assert ft == ht, ft["id"]
    assert len(f["meta"]["thresholds"]) == 25
    assert f["summary"]["failed"] == [] and all(r["pass"] for r in f["results"])
    assert f["meta"]["streamlit_version"].split(".")[:2] == h["meta"]["streamlit_version"].split(".")[:2]
    # teeth：任何一項被動手腳都必須判出差異
    assert f["meta"]["thresholds"][1:] != h["meta"]["thresholds"]
    assert [key(r) for r in f["results"][:-1]] != [key(r) for r in h["results"]]


# ════════════════════════════════════════════════════════════════════
# Issue #1202：fail-closed 回歸（as_of 驗證／G1 殼降級／🎯 位階壞 snapshot／12 組 stale×upstream 整表）
# 以下結論為自跑，未經第二組驗證。
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("bad_as_of", ["not-a-date", "2026-02-30", "2026/01/02", "20260102", "2026-1-2", "", " 2026-01-02",
                                        "2026-13-01", "0000-01-01", 20260102,
                                        "2026-01-02\n", "２０２６-０１-０２", "2026-01-02 ", "\n2026-01-02"])
def test_1202_twii_ok_with_invalid_as_of_is_a_contract_violation(monkeypatch, capsys, bad_as_of):
    """ok=True 但 as_of 不是真實存在的 ISO 日期 → 讀取期 fail-closed（沿用 CONTRACT_ERROR 固定句，值不顯示）。"""
    snap = _feed(monkeypatch, twii=_twii_view(as_of=bad_as_of))
    assert snap.twii is None and snap.twii_error == RC.CONTRACT_ERROR
    f = _twii_field(snap)
    assert f.state is FieldState.UNAVAILABLE and f.value_text is None and "資料格式異常" in f.detail
    assert "RealFeedContractError" in capsys.readouterr().out


@pytest.mark.parametrize("bad_as_of", ["not-a-date", "2026-02-30", "2026-01-02\n", "２０２６-０１-０２", "2026-01-02 ", "\n2026-01-02"])
def test_1202_pure_validator_raises_on_invalid_as_of(bad_as_of):
    fact = TwiiFact(True, (100.0,), bad_as_of, False, "", 1, False, "", False, "s")
    with pytest.raises(RC.RealFeedContractError):
        RC.validate_twii_fact(fact)


@pytest.mark.parametrize("as_of", ["2026-01-02", "2024-02-29", None])
def test_1202_valid_iso_or_missing_as_of_does_not_raise(as_of):
    """合法 ISO 與 None（資料日未提供，誠實呈現）都不 raise。"""
    RC.validate_twii_fact(TwiiFact(True, (100.0,), as_of, False, "", 1, False, "", False, "s"))


def test_1202_not_ok_fact_does_not_validate_as_of():
    """ok=False 沒有值可顯示，as_of 不驗（維持現狀，只在 ok=True 才驗）。"""
    RC.validate_twii_fact(TwiiFact(False, (), "not-a-date", None, "", None, False, "", False, "s"))


def test_1202_known_gap_future_as_of_cannot_be_checked_without_a_clock():
    """【已解（#1202 future as_of，候選 1）；測試名保留以便追溯】services/ui2 仍禁時鐘（G2），純函式**不會**自己判斷
    「as_of 晚於今日」——那由 L3 用單一台北基準日比出 `as_of_future` 後轉述。釘新行為：
    - `as_of_future is None`（無可信基準／as_of 缺失）→ 不判未來（維持既有 fail-closed／stale 語意，不 raise）；
    - `False`（已比對、不晚於基準）→ 通過；
    - `True` → 專用子類 `RealFeedFutureAsOfError`（仍是 `RealFeedContractError`，但 `exception_code` 給專用代碼）。"""
    far = TwiiFact(True, (100.0,), "2099-01-01", True, "", None, False, "", False, "s")
    assert far.as_of_future is None
    RC.validate_twii_fact(far)                                         # 沒有基準 ⛔ 自行判斷（純函式不讀時鐘）
    RC.validate_twii_fact(dataclasses.replace(far, as_of_future=False))
    with pytest.raises(RC.RealFeedFutureAsOfError) as ei:
        RC.validate_twii_fact(dataclasses.replace(far, as_of_future=True))
    assert isinstance(ei.value, RC.RealFeedContractError)
    assert RC.exception_code(ei.value) == RC.FUTURE_AS_OF_ERROR != RC.CONTRACT_ERROR


_UP = ("", "NO_NEW_DATA", "FETCH_FAILED", "UNDETERMINED")


@pytest.mark.parametrize("is_stale", [False, True, None])
@pytest.mark.parametrize("up", _UP)
def test_1202_twii_card_spec_full_table_stale_by_upstream(is_stale, up):
    """12 組 is_stale×upstream_state：state／stale_days／reason 字樣整表釘住；值恆為最新收盤（原樣）。"""
    from shared.upstream_state import (UPSTREAM_TEXT_FETCH_FAILED, UPSTREAM_TEXT_NO_NEW_DATA,
                                       UPSTREAM_TEXT_UNDETERMINED)
    up_text = {"": "", "NO_NEW_DATA": UPSTREAM_TEXT_NO_NEW_DATA, "FETCH_FAILED": UPSTREAM_TEXT_FETCH_FAILED,
               "UNDETERMINED": UPSTREAM_TEXT_UNDETERMINED}[up]
    fact = TwiiFact(True, (100.5,), "2026-01-02", is_stale, "", 3 if is_stale else None, up == "FETCH_FAILED", "",
                    False, "s", upstream_state=up)
    spec = RC.twii_card_spec(RealFeedSnapshot(twii=fact, twii_error="", regime=None, regime_error="x"))
    assert spec["value"] == "100.50"
    if is_stale is False:
        assert "state" not in spec and spec["reason"] == (up_text or None)
    elif is_stale is True:
        assert spec["state"] == "stale" and spec["stale_days"] == 3 and spec["reason"] == (up_text or None)
    else:
        assert spec["state"] == "stale" and spec["stale_days"] is None
        assert spec["reason"] == "；".join(["新鮮度未判定", *([up_text] if up_text else [])])


@pytest.mark.parametrize("page", PAGE_IDS)
def test_1202_bad_regime_snapshot_is_unavailable_everywhere(page):
    """regime=None＋regime_error（含 🎯「市場環境」「市場位階」）→ 紅 Unavailable、無位階字（Real 模式）。"""
    snap = RealFeedSnapshot(twii=None, twii_error="OSError", regime=None, regime_error="OSError")
    vm = get_real_page_vm(page, snap)
    labels = set(REGIME_LABEL.values())
    fields = [f for f in _all_fields(vm) if f.label in ("市場環境", "市場位階", "位階說明") or "位階" in (f.label or "")]
    if page in (P4_MARKET, P4_TARGET):
        assert fields
    for f in fields:
        if f.label in ("市場環境", "市場位階"):
            assert f.state is FieldState.UNAVAILABLE, (page, f.label, f.state)
        assert f.value_text is None or f.value_text not in labels
    if page == P4_MARKET:
        assert vm.context.first_screen.current_state.state is FieldState.UNAVAILABLE
    if page == P4_TARGET:
        m, t, d = _regime_triplet({**{p: get_real_page_vm(p, snap) for p in (P4_MARKET, P4_TARGET)}})
        for f in (m, t, d):
            assert f.state is FieldState.UNAVAILABLE and f.value_text is None


def _boom_shell(monkeypatch, exc_factory=lambda: RuntimeError("secret-token")):
    from src.ui2.shell import app as shell

    def boom():
        raise exc_factory()
    monkeypatch.setattr(shell, "read_real_snapshot", boom)


_CTX_ROW_OPEN = '<div class="ui2-qrow" data-ui2-q="ctx"'


def _strip_d5_row4_value(blob: str) -> str:
    """DEC-177 D-5（C2 位置敏感版）：只剪掉第一屏 `context_rows[3]` 那一個 DOM 元素的 value span 內文**一次**。
    條件全數成立才剪（否則原樣返回＝照舊判違規）：整頁恰 4 個 ctx 列元素；第 4 個的 label＝`FRESHNESS_ROW_LABELS[3]`；
    其 value span 內文＝核准文案（跳脫後）。其他位置（他列／他區塊／detail／重複）的同字串一律保留。"""
    import html as _html
    from src.services.ui2 import data_page as _DP
    starts = [m.start() for m in re.finditer(re.escape(_CTX_ROW_OPEN), blob)]
    if len(starts) != 4:
        return blob
    m = re.compile(r'<div class="ui2-qrow" data-ui2-q="ctx"[^>]*><span class="ui2-row__label">([^<]*)</span> '
                   r'<span class="ui2-row__value">([^<]*)</span>').match(blob, starts[3])
    if m is None or m.group(1) != _html.escape(_DP.FRESHNESS_ROW_LABELS[3]) or m.group(2) != _html.escape(_approved_row4_value()):
        return blob
    return blob[:m.start(2)] + blob[m.end(2):]


def regime_label_residue(blob: str, page: str) -> list[str]:
    """降級頁不得殘留任何位階顯示字（`REGIME_LABEL` 值）。DEC-177 D-5 唯一例外：🗂 資料頁第 4 列（`first/context_rows/3`）的核准計數文案
    「🔴 來源目前不可用或資料異常 d 項｜⬜ 尚未評估 e 項」內含子字串「未評估」（＝ `REGIME_LABEL['unknown']`，不是位階顯示）。
    C2：例外**位置敏感**——只剪該列 DOM 元素的 value 內文一次（見 `_strip_d5_row4_value`）；同字串出現在別處／重複、
    該列缺失或不同、其餘四頁、其餘位階字一律照舊判違規。"""
    if page == P4_DATA:
        blob = _strip_d5_row4_value(blob)
    return [lbl for lbl in REGIME_LABEL.values() if lbl and lbl in blob]


def _legacy_whole_page_residue(blob: str, page: str) -> list[str]:
    """【C2 缺口示範專用，凍結 8f434fad 舊守衛原樣；⛔ 不得用於任何真實斷言】整頁 `blob.replace(row4, "")`＝位置不敏感。"""
    if page == P4_DATA:
        from src.services.ui2 import data_page as _DP
        row4 = _DP.freshness_rows(_DP.counts_from_states({"twii": _DP.S_UNAVAILABLE, "regime": _DP.S_UNAVAILABLE}))[3]["value"]
        blob = blob.replace(row4, "")
    return [lbl for lbl in REGIME_LABEL.values() if lbl and lbl in blob]


def _degraded_data_page_blob() -> str:
    """真實降級路徑（`read_real_snapshot` 拋 Exception）下 🗂 資料頁的整頁 DOM blob。"""
    with pytest.MonkeyPatch.context() as mp:
        _boom_shell(mp)
        at = _at(dev=True)
        at.radio(key="ui2_page").set_value(P4_DATA).run(timeout=60)
        return _blob(at)


def _approved_row4_value() -> str:
    from src.services.ui2 import data_page as _DP
    return _DP.freshness_rows(_DP.counts_from_states({"twii": _DP.S_UNAVAILABLE, "regime": _DP.S_UNAVAILABLE}))[3]["value"]


def test_c2_gap_demo_legacy_guard_tolerates_approved_string_at_wrong_position():
    """C2 缺口示範（舊守衛）：核准文案放在資料頁**任何位置**或**重複**都被整頁 replace 吞掉＝位置不敏感（本測試描述舊行為，非現行守衛）。"""
    blob = _degraded_data_page_blob()
    row4 = _approved_row4_value()
    assert _legacy_whole_page_residue(blob, P4_DATA) == []                       # 正確位置：舊守衛放行（預期）
    assert _legacy_whole_page_residue(blob + f"<p>{row4}</p>", P4_DATA) == []    # 另一位置多放一份：舊守衛仍放行 ⇒ 缺口
    assert _legacy_whole_page_residue(blob + row4 + row4, P4_DATA) == []         # 重複：舊守衛仍放行 ⇒ 缺口


@pytest.fixture(scope="module")
def _d5_blob() -> str:
    return _degraded_data_page_blob()


def test_c2_d5_correct_row4_once_passes(_d5_blob):
    assert _approved_row4_value() in _d5_blob and "未評估" in _d5_blob
    assert regime_label_residue(_d5_blob, P4_DATA) == []


def _swap_row4_value(blob: str, new_value: str) -> str:
    v = _approved_row4_value()
    assert blob.count(f'<span class="ui2-row__value">{v}</span>') == 1
    return blob.replace(f'<span class="ui2-row__value">{v}</span>', f'<span class="ui2-row__value">{new_value}</span>')


_APPROVED = "🔴 來源目前不可用或資料異常 2 項｜⬜ 尚未評估 0 項"


@pytest.mark.parametrize("where", ["q2_row", "q3_row", "cta_reason", "ctx_row0_detail", "extra_section", "tail", "ctx_row2_value"])
def test_c2_d5_approved_string_elsewhere_on_data_page_fails(_d5_blob, where):
    """核准文案出現在資料頁其他位置（他列／他區塊／CTA／尾端）→ 必須判違規（第 4 列合法那份仍在，故多出的那份被抓）。"""
    assert _approved_row4_value() == _APPROVED
    b = _d5_blob
    mut = {
        "q2_row": lambda: b.replace("本頁不產生持股動作；動作權威＝💼 持股", "本頁不產生持股動作；動作權威＝💼 持股" + _APPROVED, 1),
        "q3_row": lambda: b.replace("完整資料健康度開放後才可查看", _APPROVED, 1),
        "cta_reason": lambda: b.replace("完整資料健康度尚未開放", "完整資料健康度尚未開放" + _APPROVED, 1),
        "ctx_row0_detail": lambda: b.replace("固定清單 8 項</span>", f'固定清單 8 項</span><div class="ui2-row__detail">{_APPROVED}</div>', 1),
        "extra_section": lambda: b.replace("🔌 連線診斷", "🔌 連線診斷" + _APPROVED, 1),
        "tail": lambda: b + f"<p>{_APPROVED}</p>",
        "ctx_row2_value": lambda: b.replace("資料日在規則內 0 項｜⚠ 過期或可能已過期 0 項｜⬜ 資料未備 0 項", _APPROVED, 1),
    }[where]()
    assert mut != b
    assert regime_label_residue(mut, P4_DATA) == ["未評估"]
    assert _legacy_whole_page_residue(mut, P4_DATA) == []                        # 對照：舊守衛會放行


def test_c2_d5_duplicated_approved_string_fails(_d5_blob):
    v = f'<span class="ui2-row__value">{_APPROVED}</span>'
    assert regime_label_residue(_d5_blob.replace(v, v + _APPROVED, 1), P4_DATA) == ["未評估"]   # 同一列內重複
    assert regime_label_residue(_d5_blob + _APPROVED, P4_DATA) == ["未評估"]
    row4_detail_dup = _d5_blob.replace("不是買賣訊號。</div>", f"不是買賣訊號。{_APPROVED}</div>", 1)
    assert regime_label_residue(row4_detail_dup, P4_DATA) == ["未評估"]                       # 第 4 列 detail 夾帶


def test_c2_d5_row4_missing_or_different_fails(_d5_blob):
    assert regime_label_residue(_swap_row4_value(_d5_blob, "🔴 來源目前不可用或資料異常 1 項｜⬜ 尚未評估 1 項"), P4_DATA) == ["未評估"]
    assert regime_label_residue(_swap_row4_value(_d5_blob, "⬜ 尚未評估 0 項"), P4_DATA) == ["未評估"]
    # 第 4 列整個移除、核准字串落在別處 → 抓
    no_row4 = _d5_blob.replace(f'<span class="ui2-row__value">{_APPROVED}</span>', "", 1)
    assert regime_label_residue(no_row4, P4_DATA) == []
    assert regime_label_residue(no_row4 + _APPROVED, P4_DATA) == ["未評估"]
    # label 不對（字串在 row4 位置但標籤被換）→ 不給例外
    lbl = _d5_blob.replace('<span class="ui2-row__label">其他狀態</span>', '<span class="ui2-row__label">別的</span>', 1)
    assert regime_label_residue(lbl, P4_DATA) == ["未評估"]


def test_c2_d5_wrong_ctx_count_or_order_fails(_d5_blob):
    # 多一個 ctx 列元素（5 列）→ 不給例外
    five = _d5_blob.replace('<div class="ui2-qrow" data-ui2-q="q2"', f'{_CTX_ROW_OPEN} data-axis="data" data-state="ok"><span class="ui2-row__label">x</span> <span class="ui2-row__value">y</span></div><div class="ui2-qrow" data-ui2-q="q2"', 1)
    assert five.count(_CTX_ROW_OPEN) == 5 and regime_label_residue(five, P4_DATA) == ["未評估"]
    # 合法文案換到第 3 列（順序錯）→ 抓
    r3, r4 = ("資料日在規則內 0 項｜⚠ 過期或可能已過期 0 項｜⬜ 資料未備 0 項", _APPROVED)
    swapped = _d5_blob.replace(r3, "@@").replace(r4, r3).replace("@@", r4)
    assert regime_label_residue(swapped, P4_DATA) == ["未評估"]


@pytest.mark.parametrize("page", [p for p in PAGE_IDS if p != P4_DATA])
def test_c2_d5_other_pages_get_no_exception(_d5_blob, page):
    assert regime_label_residue(_d5_blob, page) == ["未評估"]
    assert regime_label_residue(f"<p>{_APPROVED}</p>", page) == ["未評估"]


def test_c2_d5_illegal_shapes_and_other_regime_labels_fail(_d5_blob):
    for lbl in {v for v in REGIME_LABEL.values() if v}:
        assert lbl in regime_label_residue(_d5_blob + f"<p>{lbl}</p>", P4_DATA)
        assert lbl in regime_label_residue(_d5_blob.replace("固定清單 8 項", f"固定清單 8 項{lbl}", 1), P4_DATA)
    assert regime_label_residue("", P4_DATA) == []
    assert regime_label_residue(_APPROVED, P4_DATA) == ["未評估"]                # 無 DOM 結構的裸字串不得放行
    assert regime_label_residue(f'<div class="ui2-qrow" data-ui2-q="ctx"><span class="ui2-row__value">{_APPROVED}</span></div>', P4_DATA) == ["未評估"]


@pytest.mark.parametrize("page", PAGE_IDS)
def test_1202_g1_shell_survives_read_real_snapshot_raising(monkeypatch, page):
    """#1204 G1：`read_real_snapshot` 整體拋 Exception → 五頁安全降級（固定警示＋既有 Unavailable 規則），不崩潰、不洩漏原文。"""
    _boom_shell(monkeypatch)
    at = _at(dev=True)
    at.radio(key="ui2_page").set_value(page).run(timeout=60)
    blob = _blob(at)
    assert not at.exception
    assert T.REAL_FEED_DEGRADED_TEXT == "⚠️ 真實資料讀取失敗，數值已隱藏。"
    assert blob.count(T.REAL_FEED_DEGRADED_TEXT) == 1
    assert "secret-token" not in blob and "RuntimeError" not in blob and "Traceback" not in blob
    assert "23,456" not in blob
    assert regime_label_residue(blob, page) == []                                # 無位階字樣殘留（🗂 第 4 列核准文案為唯一精確例外）
    assert "<svg" not in blob and "<rect" not in blob                            # 無日 K 圖（僅剩既有 Unavailable 說明）
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and "FAKE" not in blob and FC.PREVIEW_BANNER_TEXT not in blob
    # 警示位於導覽（橫幅）之後、本頁第一屏內容之前
    assert blob.index(T.REAL_PREVIEW_BANNER_TEXT) < blob.index(T.REAL_FEED_DEGRADED_TEXT)
    assert blob.index(T.REAL_FEED_DEGRADED_TEXT) < blob.index(f'data-ui2-scenario="{SCENARIO_REAL}"')
    assert at.session_state["ui2_feed"] == "real"


def test_1204_degraded_market_page_shows_unavailable_not_values(monkeypatch):
    _boom_shell(monkeypatch)
    at = _at(dev=True)
    at.radio(key="ui2_page").set_value(P4_MARKET).run(timeout=60)
    blob = _blob(at)
    assert "台股加權指數暫時無法讀取" in blob and "市場位階暫時無法讀取" in blob and "台股日 K暫時無法讀取" in blob


def test_1204_base_exception_is_not_swallowed(monkeypatch):
    """只接 Exception：KeyboardInterrupt 必須向上傳播（不得被降級成警示畫面）。直接呼叫 `run()`（bare mode，session_state 為替身 dict）。"""
    from src.ui2.shell import app as shell

    class _State(dict):
        def __getattr__(self, k):
            return self[k]
    st_state = _State(ui2_feed="real", ui2_page=PAGE_IDS[0])
    monkeypatch.setattr(shell.st, "session_state", st_state, raising=False)
    monkeypatch.setattr(shell.st, "markdown", lambda *a, **k: None)
    monkeypatch.setattr(shell.st, "query_params", {}, raising=False)

    def boom():
        raise KeyboardInterrupt()
    monkeypatch.setattr(shell, "read_real_snapshot", boom)
    with pytest.raises(KeyboardInterrupt):
        shell.run()


@pytest.mark.parametrize("page", PAGE_IDS)
def test_1204_control_normal_real_has_no_degraded_notice(monkeypatch, page):
    _feed(monkeypatch)       # 只為安裝注入版本的 canonical service（真 feed 路徑）
    at = _at(dev=True)
    at.radio(key="ui2_page").set_value(page).run(timeout=60)
    assert not at.exception and T.REAL_FEED_DEGRADED_TEXT not in _blob(at) and 'data-ui2-degraded' not in _blob(at)
    if page == P4_MARKET:
        assert "23,456" in _blob(at)


@pytest.mark.parametrize("page", PAGE_IDS)
def test_1204_control_fake_has_no_degraded_notice(page):
    at = _at(fake=True)
    at.radio(key="ui2_page").set_value(page).run(timeout=60)
    assert not at.exception and T.REAL_FEED_DEGRADED_TEXT not in _blob(at)


def test_1204_single_field_exception_keeps_field_protection_without_page_notice(monkeypatch):
    _feed(monkeypatch, twii_exc=RuntimeError("secret-token"))
    at = _at(dev=True)
    at.radio(key="ui2_page").set_value(P4_MARKET).run(timeout=60)
    blob = _blob(at)
    assert not at.exception and "secret-token" not in blob
    assert T.REAL_FEED_DEGRADED_TEXT not in blob and "台股加權指數暫時無法讀取" in blob


def _kbar_fact_xs(xs):  # as_of 取末根日期，隔離「末根≠as_of」旁路，使 xs 格式檢查獨立受測
    return RC.TwiiKbarFact(ok=True, failed=False, error_type="", ohlc_ok=True, ohlc_reason="", xs=xs,
                           opens=(100.0,), highs=(110.0,), lows=(95.0,), closes=(105.0,), as_of=xs[-1],
                           is_stale=False, age_days=0, stale_reason="", upstream_state="", has_upstream_error=False,
                           source="s")


def test_1202_kbar_valid_xs_control_passes():
    RC.validate_twii_kbar_fact(_kbar_fact_xs(("2026-01-02",)))


@pytest.mark.parametrize("bad_x", ["2026-01-02\n", "２０２６-０１-０２", "2026-01-02 ", "\n2026-01-02"])
def test_1202_kbar_xs_rejects_newline_and_fullwidth_dates(bad_x):
    with pytest.raises(RC.RealFeedContractError):
        RC.validate_twii_kbar_fact(_kbar_fact_xs((bad_x,)))


def test_real_target_action_needed_copy_dec220():
    """DEC-220：Real 標的頁「是否需要行動」須明說目前無法查詢是否持有、持股頁與 OneBrain Real 功能尚未開放；
    不再使用舊的「動作權威＝」工程字樣；FAKE 標的頁與 Real 資料頁字串不得被連帶改動。"""
    import inspect
    from src.services.ui2 import data_page, real_canonical
    from tests.fixtures import ui2_scenarios as scenarios
    src = inspect.getsource(real_canonical)
    new = "本頁不產生持股動作，目前也無法查詢是否持有；持股頁與 OneBrain 的 Real 功能尚未開放"
    old = "本頁不產生持股動作；動作權威＝💼 持股"
    assert src.count(new) == 1 and old not in src
    assert "動作權威" not in new and "尚未開放" in new and "無法查詢是否持有" in new
    # FAKE 側與資料頁維持原字串（本批不得改）
    assert old in inspect.getsource(scenarios)
    assert old in inspect.getsource(data_page)


def test_real_target_page_action_needed_vm_dec220():
    """DEC-220：Real 標的頁 VM 的「是否需要行動」detail 行為驗證（含 ENGINEERING_VOCAB 守衛；FAKE 側見上一則）。"""
    from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB
    a = get_real_page_vm(P4_TARGET, RF.read_real_snapshot()).context.first_screen.action_needed
    d = a.detail or ""
    assert a.capability is CapabilityState.NOT_PROVIDED
    assert "無法查詢是否持有" in d and "尚未開放" in d and "動作權威" not in d
    assert [w for w in ENGINEERING_VOCAB if w in d] == []

# -*- coding: utf-8 -*-
"""tests/test_ui2_crosspage_consistency_m7.py — R2-M7：New UI2 跨頁一致性／缺漏／過期／截斷／恢復專測（只新增測試）。

範圍：只加本檔；不改 src、不改既有測試與守衛；沿用既有 FAKE／real_feed fixture（`tests.test_ui2_data_freshness_overview` 的
`ALL_SNAPS`／`snap`／`twii`／`regime`、`tests.test_ui2_data_freshness_items_w3p1` 的 `items`／`row_text`）。
不真讀資料、不啟 flag、不連網、不讀時鐘：全部輸入都是純 `RealFeedSnapshot`。

鎖定的不變量（皆為『現行行為已成立』的跨頁性質，不新增產品語意）：
- X1 每個 台股×位階 組合（45 種）五頁都能建出 PageVM，scenario＝real，不外洩 FAKE 字樣。
- X2 位階三處呈現（📊 首屏、🎯 首屏列、🎯 查詢快照「市場環境」）逐組合一致。
- X3 缺漏≠0：台股卡無值時 value_text 為 None（不是 0／0.00），資料日與來源皆 None；🗂 該列不帶任何收盤數字。
- X4 📊 台股卡與 🗂 台股明細列的新鮮度語意逐組合一致（in_rule／stale／missing／unavailable 不互相矛盾）。
- X5 隔離：💼／👤 兩頁不隨 snapshot 改變（不外洩台股／位階）；各頁 OneBrain 槽恆 `⬜ 尚未提供`。
- X6 截斷：日 K 根數少於所選期間或與卡片不同步時，主圖不給值、不補根、不當成 0。
- X7 恢復：壞→好→壞的任何順序，好的 snapshot 的 VM 與單獨建的完全相同（無殘留、無快取汙染）。
- X8 日 K 失敗不影響台股卡與位階（兩個獨立事實）。
"""
from __future__ import annotations

import itertools
import re

import pytest

from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET, PAGE_IDS
from src.services.ui2.real_canonical import (
    RealFeedContractError, RealFeedSnapshot, TwiiKbarFact, get_real_page_vm, kbar_chart_spec, real_canonical,
)
from tests import test_ui2_data_freshness_items_w3p1 as W
from tests import test_ui2_data_freshness_overview as OV
from tests.test_ui2_real_feed import _regime_triplet, _twii_field, _vms

ALL = OV.ALL_SNAPS
VALUE_LESS = ("missing", "failed", "future", "contract", "exception")
ZEROISH = {"0", "0.0", "0.00", "0%", "0.00%"}


def _kbar(xs=("2026-11-12", "2026-11-13"), as_of="2026-11-13", **kw) -> TwiiKbarFact:
    n = len(xs)
    base = dict(ok=True, failed=False, error_type="", ohlc_ok=True, ohlc_reason="", xs=tuple(xs),
                opens=tuple(100.0 + i for i in range(n)), highs=tuple(102.0 + i for i in range(n)),
                lows=tuple(99.0 + i for i in range(n)), closes=tuple(101.0 + i for i in range(n)),
                as_of=as_of, is_stale=False, age_days=0, stale_reason="", upstream_state="",
                has_upstream_error=False, source="TWII")
    base.update(kw)
    return TwiiKbarFact(**base)


def _texts(obj, out=None):
    out = [] if out is None else out
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, (list, tuple)):
        for x in obj:
            _texts(x, out)
    elif isinstance(obj, dict):
        for x in obj.values():
            _texts(x, out)
    elif hasattr(obj, "__dataclass_fields__"):
        for f in obj.__dataclass_fields__:
            _texts(getattr(obj, f), out)
    return out


# ── X1 ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("key", sorted(ALL))
def test_x1_every_combo_builds_all_five_pages_as_real_without_fake_labels(key):
    s = ALL[key]
    vms = _vms(s)
    assert set(vms) == set(PAGE_IDS)
    for p in PAGE_IDS:
        assert real_canonical(p, s)["scenario"] == "real", (key, p)
        assert not any("FAKE" in t.upper().replace("UNFAKE", "") for t in _texts(vms[p])), (key, p)


# ── X2 ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("key", sorted(ALL))
def test_x2_regime_is_rendered_identically_on_market_and_target_first_screen_and_lookup(key):
    m, t, d = _regime_triplet(_vms(ALL[key]))
    a, b, c = ((x.value_text, x.status_text) for x in (m, t, d))
    assert a == b == c, (key, a, b, c)


# ── X3 ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("tkey", VALUE_LESS)
@pytest.mark.parametrize("rkey", sorted(OV.REGIME_COMBOS))
def test_x3_missing_twii_is_blank_not_zero_and_leaks_no_number_to_the_data_page(tkey, rkey):
    s = ALL[f"{tkey}|{rkey}"]
    f = _twii_field(s)
    assert f.value_text is None, (tkey, f.value_text)
    assert f.value_text not in ZEROISH
    assert f.freshness.as_of is None and f.status_text, (tkey, f.freshness.as_of, f.status_text)
    row = W.row_text(W.items(s)[W.TWII_I])
    assert not re.search(r"\d", row), row          # 無收盤數字、無資料日（missing≠0、不補造）


# ── X4 ────────────────────────────────────────────────────────────────
_EXPECT = {
    "fresh": W.IN_RULE, "stale": W.STALE_CHIP, "stale_none": "⚠ 可能已過期",     # 新鮮度不明＝獨立字樣，仍屬過期類
    "no_date": W.MISSING, "missing": W.MISSING,
    "failed": W.UNAVAIL, "future": W.UNAVAIL, "contract": W.UNAVAIL, "exception": W.UNAVAIL,
}


@pytest.mark.parametrize("tkey", sorted(_EXPECT))
def test_x4_market_card_and_data_page_row_agree_on_freshness_class(tkey):
    s = ALL[f"{tkey}|bull"]
    card = _twii_field(s)
    row = W.row_text(W.items(s)[W.TWII_I])
    want = _EXPECT[tkey]
    assert want in row, (tkey, row)
    for other in {v for v in _EXPECT.values() if v != want}:
        assert other not in row, (tkey, other, row)
    if tkey == "fresh":
        assert card.value_text and card.freshness.as_of == "2026-11-13" and card.status_text is None
    if tkey in ("stale", "stale_none"):
        assert card.value_text and card.status_text and "過期" in card.status_text
    if tkey in VALUE_LESS:
        assert card.value_text is None


def test_x4_a_card_value_without_a_date_is_never_called_in_rule_on_the_data_page():
    s = ALL["no_date|bull"]
    assert W.IN_RULE not in W.row_text(W.items(s)[W.TWII_I])
    assert _twii_field(s).freshness.as_of is None


# ── X5 ────────────────────────────────────────────────────────────────
def test_x5_hold_and_me_pages_do_not_change_with_the_snapshot():
    base = {p: get_real_page_vm(p, ALL["fresh|bull"]) for p in (P4_HOLD, P4_ME)}
    for key, s in ALL.items():
        for p in (P4_HOLD, P4_ME):
            assert get_real_page_vm(p, s) == base[p], (key, p)


@pytest.mark.parametrize("key", sorted(ALL))
def test_x5_onebrain_slots_stay_not_provided_whatever_the_market_data_is(key):
    vms = _vms(ALL[key])
    for p in (P4_MARKET, P4_HOLD):
        sec = [s for s in vms[p].context.sections if s.section_id == "onebrain"]
        assert len(sec) == 1 and len(sec[0].fields) == 1, (key, p)
        f = sec[0].fields[0]
        assert f.value_text is None and f.status_text == "⬜ 尚未提供", (key, p, f.value_text, f.status_text)


# ── X6 ────────────────────────────────────────────────────────────────
def test_x6_kbar_out_of_sync_with_the_card_gives_no_chart_and_no_values():
    k = _kbar(xs=("2026-11-11", "2026-11-12"), as_of="2026-11-12")     # 自洽，但比卡片（11-13）舊一天
    s = RealFeedSnapshot.of(OV.twii(), "", OV.regime("bull"), "", kbar=k)
    spec = kbar_chart_spec(s)
    assert spec is not None and spec["field"]["state"] == "unavailable"
    assert spec["field"]["value"] is None
    assert not any(isinstance(v, (list, tuple)) and v for k, v in spec.items() if k != "field")


def test_x6_kbar_last_bar_date_disagreeing_with_its_own_as_of_is_loud_not_silently_drawn():
    s = RealFeedSnapshot.of(OV.twii(), "", OV.regime("bull"), "", kbar=_kbar(as_of="2026-11-12"))
    with pytest.raises(RealFeedContractError):
        kbar_chart_spec(s)


def test_x6_kbar_ohlc_failed_never_draws_bars():
    s = RealFeedSnapshot.of(OV.twii(), "", OV.regime("bull"), "",
                            kbar=_kbar(ohlc_ok=False, ohlc_reason="EMPTY", opens=(), highs=(), lows=()))
    spec = kbar_chart_spec(s)
    assert spec is None or spec["field"]["value"] is None


def test_x6_no_kbar_fact_is_an_honest_empty_slot_not_a_zero_series():
    s = RealFeedSnapshot.of(OV.twii(), "", OV.regime("bull"), "")
    assert kbar_chart_spec(s) is None


# ── X7 ────────────────────────────────────────────────────────────────
_GOOD = ALL["fresh|bull"]
_BADS = [ALL[k] for k in ("failed|exception", "missing|unloaded", "stale|breadth", "future|contract", "no_date|bull")]


@pytest.mark.parametrize("bad", range(len(_BADS)))
def test_x7_recovery_leaves_no_residue_on_any_page(bad):
    alone = {p: get_real_page_vm(p, _GOOD) for p in PAGE_IDS}
    for order in itertools.permutations([_BADS[bad], _GOOD, _BADS[(bad + 1) % len(_BADS)]]):
        for s in order:
            for p in PAGE_IDS:
                get_real_page_vm(p, s)
    again = {p: get_real_page_vm(p, _GOOD) for p in PAGE_IDS}
    assert again == alone
    f = _twii_field(_GOOD)
    assert f.value_text == "23,456.78" and f.status_text is None and f.freshness.as_of == "2026-11-13"


def test_x7_a_recovered_snapshot_is_counted_in_rule_on_the_data_page():
    _ = [OV.counts(s) for s in _BADS]
    c = OV.counts(_GOOD)
    assert (c.in_rule, c.stale, c.missing, c.unavailable) == (1, 0, 1, 0)   # 台股在規則內；位階無資料日＝資料未備


# ── X8 ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("kerr", ["OSError", "Exception"])
def test_x8_a_failed_kbar_does_not_touch_the_card_or_the_regime(kerr):
    clean = OV.snap(OV.twii(), "", OV.regime("bull"), "")
    broken = RealFeedSnapshot.of(OV.twii(), "", OV.regime("bull"), "", kbar_error=kerr)
    assert _twii_field(broken) == _twii_field(clean)
    assert _regime_triplet(_vms(broken)) == _regime_triplet(_vms(clean))
    assert W.items(broken) == W.items(clean)

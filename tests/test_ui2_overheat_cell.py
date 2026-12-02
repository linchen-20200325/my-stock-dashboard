"""S-1（R23.155）：標的結果卡「研究證據」區第五格「乖離與RSI」（客戶核准的逐字原案）的離線測試。

值只來自證據項 `overextension_level` 的一對一映射（正常→0／2、偏熱→1／2、過熱→2／2），並與 `overheated` 交叉核對（不一致 fail closed）。
缺值／無法判定時不顯示數字、不顯示限定句；限定句走 `LocalLookupEvidenceSection.indicator_note`（⛔ 不進證據 `limitations`）。
合成資料；VM 與證據由 `tests/test_local_lookup_evidence_vm.world`（與 L3 `_assemble` 同流程）組出。不依賴 root 權限。
"""
from __future__ import annotations

import dataclasses
import html as pyhtml
import re

import pytest

import shared.ui2_contract.local_lookup_result as LL
from shared.ui2_contract import stock_research_evidence as E
from shared.ui2_contract.local_lookup_result import (
    LocalLookupCell, LocalLookupEvidenceError, LocalLookupEvidenceSection, TEXT_EVID_OVERHEAT_LABEL, TEXT_EVID_OVERHEAT_NOTE,
    TEXT_EVID_OVERHEAT_VALUE_FMT, TEXT_MISSING, with_research_evidence,
)
from shared.ui2_contract.models import FieldState as F, JudgementState as J
from shared.ui2_contract.text import TEXT_RISK_CAP_UNDETERMINABLE
from src.ui2.components import html as H
from tests.test_local_lookup_evidence_vm import _flat, _wavy, miss, sec, with_items, world
from tests.test_ui2_local_evidence_card import BASELINE_SHA256, evid_block, evid_cells, section, sha, visible
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB, hits_in

KEY = "biasrsi"
LABEL = "乖離與RSI"
NOTE = "此格只依乖離20與RSI14兩項各自是否偏高計算，不含其他資訊。"
UNDET = "⬜ 無法判定"
#: 畫面（第五格與限定句）不得出現的評級／建議字樣
FORBIDDEN = ("正常", "過熱", "偏熱", "安全", "建議", "門檻", "買", "賣", "超買", "風險", "警示", "overheat", "overext")


def _lin(i):
    return 100.0 + i


def _exp(i):
    return 100.0 * 1.06 ** i


def _zigzag21(i):                                  # 交替 +14／−6 的 21 根：乖離20≈31.4（偏高）、RSI14≈60.9（未偏高）→ 只有乖離一項偏高
    ps = [100.0]
    for k in range(1, 21):
        ps.append(ps[-1] + (14.0 if k % 2 == 0 else -6.0))
    return ps[i]


#: 真實邊界對（由 facts 管線搜得、合成價）：RSI14 兩者都「70.0」，但原值一個 ≤70、一個 >70 → 等級不同。
RSI70_NORMAL = [100.5, 103.3, 101.0, 98.1, 99.0, 100.4, 102.7, 102.6, 104.3, 105.6, 102.7, 101.7, 103.0, 102.2, 102.7, 102.8, 103.7, 106.2, 108.4, 107.4, 107.1, 104.6]
RSI70_HOT = [100.3, 103.1, 103.0, 101.7, 101.9, 99.9, 102.7, 99.8, 100.4, 99.2, 96.4, 98.4, 97.6, 97.7, 97.1, 94.2, 96.3, 95.7, 97.0, 96.9, 99.6]


def _tiny(i):                                      # 價格極小：facts 判定數值失真 → 過熱評估缺值
    return 1e-9 * (1 + 0.01 * (i % 3))


def tiny_world(n):
    return world(n, price=_tiny)


def fifth(w):
    return {c.key: c for c in sec(w).indicator_cells}[KEY]


def notes_of(w) -> list[str]:
    return list(sec(w).limitations)


def force_items(ev, **changes):
    """繞過 L0 `__post_init__`（frozen 物件直接換 items）：模擬「上游契約被破壞」的壞形狀，驗證本層自己的 fail-closed。"""
    items = tuple(changes.get(i.key, i) for i in ev.items)
    bad = dataclasses.replace(ev)                  # 拷貝（通過驗證）
    object.__setattr__(bad, "items", items)
    return bad


def _raw(key, value, status):
    """繞過 L0 `EvidenceItem.__post_init__`：先造一個合法項，再直接改欄位（模擬上游契約被破壞的壞形狀）。"""
    it = E.EvidenceItem(key, "正常" if key == "overextension_level" else False, F.OK, None)
    object.__setattr__(it, "value", value)
    object.__setattr__(it, "status", status)
    return it


def lvl(value, status=F.OK):
    return _raw("overextension_level", value, status)


def hot(value, status=F.OK):
    return _raw("overheated", value, status)


def lvl_miss(code="unknown"):
    return E.EvidenceItem("overextension_level", None, F.MISSING, code)


def hot_miss(code="unknown"):
    return E.EvidenceItem("overheated", None, F.MISSING, code)


# ════════════════════════════════════════════════════════════════════
# 1. 逐字 Copy ＋ 映射表釘死
# ════════════════════════════════════════════════════════════════════
class TestApprovedCopyIsVerbatim:
    def test_label_value_format_and_note_are_exactly_the_approved_strings(self):
        assert TEXT_EVID_OVERHEAT_LABEL == LABEL == "乖離與RSI"
        assert TEXT_EVID_OVERHEAT_NOTE == NOTE == "此格只依乖離20與RSI14兩項各自是否偏高計算，不含其他資訊。"
        assert [TEXT_EVID_OVERHEAT_VALUE_FMT.format(n=n) for n in (0, 1, 2)] == ["0／2 項偏高", "1／2 項偏高", "2／2 項偏高"]
        assert "／" in TEXT_EVID_OVERHEAT_VALUE_FMT and "/" not in TEXT_EVID_OVERHEAT_VALUE_FMT      # 全形「／」（U+FF0F），不是半形斜線
        assert "／" in TEXT_EVID_OVERHEAT_VALUE_FMT

    def test_level_mapping_is_one_to_one_and_covers_exactly_the_contract_levels(self):
        assert set(LL.EVIDENCE_OVERHEAT_LEVEL_TO_COUNT) == set(E.OVEREXTENSION_LEVELS)                # 契約多一個等級而本表漏映射＝紅燈
        assert LL.EVIDENCE_OVERHEAT_LEVEL_TO_COUNT == {"正常": 0, "偏熱": 1, "過熱": 2}

    def test_the_q1_four_cell_mapping_is_untouched(self):
        assert list(LL.EVIDENCE_EXTRA_TO_CELL_KEY) == ["ma_5", "ma_60", "ma_120", "rsi14"] and len(LL.EVIDENCE_EXTRA_TO_CELL_KEY) == 4
        assert LL.EVIDENCE_OVERHEAT_CELL_KEY == KEY and KEY not in LL.EVIDENCE_EXTRA_TO_CELL_KEY.values()
        assert KEY not in LL.INDICATOR_KEYS and len(LL.EVIDENCE_TO_CELL_KEY) == 6


# ════════════════════════════════════════════════════════════════════
# 2. 有值：三個等級（真 facts → 真證據 → 真 VM）
# ════════════════════════════════════════════════════════════════════
class TestValuedCell:
    @pytest.mark.parametrize("price,level,text", [(_wavy, "正常", "0／2 項偏高"), (_lin, "偏熱", "1／2 項偏高"), (_exp, "過熱", "2／2 項偏高")])
    @pytest.mark.parametrize("n", [21, 30, 130])
    def test_each_level_maps_to_its_count_and_carries_the_note_exactly_once(self, price, level, text, n):
        v, ev, facts = world(n, price=price)
        assert facts.overextension_level == level                                                     # 測試前提：真 facts 的等級
        w = with_research_evidence(v, ev)
        c = fifth(w)
        assert (c.label, c.value_text, c.is_missing) == (LABEL, text, False)
        assert sec(w).indicator_note == NOTE
        assert NOTE not in notes_of(w)                                                                # ⛔ 不塞進證據 limitations

    def test_the_bias_only_signal_also_counts_as_one(self):
        v, ev, facts = world(21, price=_zigzag21)
        assert facts.overextension_level == "偏熱" and facts.rsi14 < 70 and facts.bias20_pct > 25      # 只有乖離一項偏高
        assert fifth(with_research_evidence(v, ev)).value_text == "1／2 項偏高"

    def test_the_value_comes_only_from_the_level_item_not_from_rsi_or_bias_items(self):
        v, ev, _ = world(30, price=_wavy)
        ev2 = with_items(ev, rsi14=E.EvidenceItem("rsi14", 99.0, F.OK, None), bias20_pct=E.EvidenceItem("bias20_pct", 99.0, F.OK, None))
        assert fifth(with_research_evidence(v, ev2)).value_text == "0／2 項偏高"                         # 不重算、不由其他項推論

    def test_the_limitations_are_unchanged_by_the_new_cell(self):
        v, ev, _ = world(30, price=_wavy)
        w = with_research_evidence(v, ev)
        assert not any(("乖離與RSI" in x) or (NOTE in x) or ("項偏高" in x) for x in notes_of(w))
        assert [x for x in notes_of(w) if x.startswith("下列指標資料未備（")] == []


# ════════════════════════════════════════════════════════════════════
# 3. 交叉核對：level 與 overheated 不一致 → fail closed
# ════════════════════════════════════════════════════════════════════
class TestCrossCheckFailClosed:
    BAD = [
        ("偏熱但 overheated=False", lvl("偏熱"), hot(False)),
        ("過熱但 overheated=False", lvl("過熱"), hot(False)),
        ("正常但 overheated=True", lvl("正常"), hot(True)),
        ("level 有值、overheated 缺值", lvl("偏熱"), hot_miss()),
        ("level 缺值、overheated 有值", lvl_miss(), hot(True)),
        ("level OK、overheated STALE", lvl("偏熱"), hot(True, F.STALE)),
        ("level 不在固定集合", lvl("很熱"), hot(True)),
        ("overheated 不是 bool（1）", lvl("偏熱"), hot(1)),
        ("overheated 不是 bool（字串）", lvl("偏熱"), hot("True")),
        ("level 不是字串", lvl(1), hot(True)),
    ]

    @pytest.mark.parametrize("name,a,b", BAD, ids=[b[0] for b in BAD])
    def test_inconsistent_pairs_raise_the_fixed_shape_error(self, name, a, b):
        v, ev, _ = world(30, price=_lin)
        bad = force_items(ev, overextension_level=a, overheated=b)
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, bad)
        assert str(ei.value) == LL.ERR_SHAPE

    def test_the_real_l0_contract_already_rejects_the_same_pairs_so_this_is_a_second_wall(self):
        v, ev, _ = world(30, price=_lin)
        with pytest.raises(ValueError):
            with_items(ev, overextension_level=lvl("偏熱"), overheated=hot(False))

    def test_consistent_pairs_pass(self):
        v, ev, _ = world(30, price=_lin)
        for a, b, text in ((lvl("正常"), hot(False), "0／2 項偏高"), (lvl("偏熱"), hot(True), "1／2 項偏高"), (lvl("過熱"), hot(True), "2／2 項偏高")):
            assert fifth(with_research_evidence(v, with_items(ev, overextension_level=a, overheated=b))).value_text == text


# ════════════════════════════════════════════════════════════════════
# 4. 缺值：n=1／15／20／21／30、平盤、RSI 缺、數值失真 → 不顯示數字、不顯示限定句、不多印原因行
# ════════════════════════════════════════════════════════════════════
class TestMissingCell:
    @staticmethod
    def assert_missing_plain(w):
        c = fifth(w)
        assert (c.label, c.value_text, c.is_missing) == (LABEL, TEXT_MISSING, True) and TEXT_MISSING == "⬜ 資料未備"
        assert not re.search(r"[0-9]", c.value_text) and "項偏高" not in c.value_text and "／" not in c.value_text
        assert sec(w).indicator_note is None

    @pytest.mark.parametrize("n", [1, 15, 20])
    def test_short_history_is_plain_missing_without_digits_or_note(self, n):
        v, ev, facts = world(n, price=_wavy)
        assert facts.overextension_level is None
        self.assert_missing_plain(with_research_evidence(v, ev))

    @pytest.mark.parametrize("n,missing", [(1, True), (15, True), (20, True), (21, False), (30, False)])
    def test_the_threshold_is_exactly_21_bars(self, n, missing):
        v, ev, _ = world(n, price=_wavy)
        c = fifth(with_research_evidence(v, ev))
        assert c.is_missing is missing and (c.value_text == TEXT_MISSING) is missing

    @pytest.mark.parametrize("n", [21, 30, 120, 240])
    def test_flat_close_series_is_missing_and_keeps_the_existing_limitation_sentence(self, n):
        v, ev, facts = world(n, price=_flat)
        assert facts.overextension_level is None and E.LIMITATION_OVEREXT_NO_RSI in ev.limitations
        w = with_research_evidence(v, ev)
        self.assert_missing_plain(w)
        assert notes_of(w).count(E.LIMITATION_OVEREXT_NO_RSI) == 1                                    # 既有限制句維持恰一次

    @pytest.mark.parametrize("n", [14, 5])
    def test_rsi_missing_from_short_history_is_missing(self, n):
        v, ev, facts = world(n, price=_wavy)
        assert facts.rsi14 is None
        self.assert_missing_plain(with_research_evidence(v, ev))

    @pytest.mark.parametrize("n", [21, 30])
    def test_numerically_corrupt_prices_give_missing_not_zero(self, n):
        _, ev, facts = tiny_world(n)
        assert facts.overextension_level is None and facts.overheated is None                       # 測試前提：facts 判定數值失真
        v_ok, _, _ = world(n, price=_wavy)                                                            # 同代號／同資料日的正常 VM（極小價的 VM 顯示範圍外 → 無資料）
        w = with_research_evidence(v_ok, ev)
        self.assert_missing_plain(w)
        assert fifth(w).value_text != "0／2 項偏高"

    @pytest.mark.parametrize("code", ["unrepresentable", "unknown", "insufficient_bars", "no_variation"])
    def test_any_missing_reason_code_on_the_pair_is_plain_missing(self, code):
        v, ev, _ = world(30, price=_wavy)
        ev2 = with_items(ev, overextension_level=lvl_miss(code), overheated=hot_miss(code))
        self.assert_missing_plain(with_research_evidence(v, ev2))

    def test_missing_never_becomes_zero_of_two(self):
        for n in (1, 15, 20):
            for price in (_wavy, _flat, _lin):
                v, ev, _ = world(n, price=price)
                assert "0／2" not in fifth(with_research_evidence(v, ev)).value_text


# ════════════════════════════════════════════════════════════════════
# 5. Y1 回歸：這格不走缺值原因行（不多印「原因未知」／「根數不足：乖離與RSI」）
# ════════════════════════════════════════════════════════════════════
class TestNoDuplicateReasonLines:
    @pytest.mark.parametrize("n", [15, 20, 21, 30, 120, 240])
    def test_flat_series_has_no_unknown_line_and_no_line_for_the_new_cell(self, n):
        v, ev, _ = world(n, price=_flat)
        lims = notes_of(with_research_evidence(v, ev))
        assert not [x for x in lims if "原因未知" in x]
        assert not [x for x in lims if "乖離與RSI" in x]
        assert lims.count(E.LIMITATION_RSI_FLAT) == 1

    @pytest.mark.parametrize("n", [1, 5, 15, 20])
    @pytest.mark.parametrize("price", [_wavy, _lin])
    def test_short_history_adds_no_reason_line_beyond_the_facts_insufficient_sentence(self, n, price):
        v, ev, facts = world(n, price=price)
        lims = notes_of(with_research_evidence(v, ev))
        assert [x for x in lims if x.startswith("下列指標資料未備（")] == []                         # 所有缺值原因都已被 facts 的「根數不足」句涵蓋
        assert not [x for x in lims if "乖離與RSI" in x]
        assert sum(1 for x in lims if x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX)) == 1
        if n < 21:                                                                                    # 乖離與RSI 的根數不足，由 facts 句的「乖離20與過熱評估」涵蓋，不另列
            assert "乖離20與過熱評估" in [x for x in lims if x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX)][0]

    def test_numeric_failure_lists_only_the_old_cells_and_never_the_new_one(self):
        _, ev, _ = tiny_world(30)
        v, _, _ = world(30, price=_wavy)
        lims = notes_of(with_research_evidence(v, ev))
        assert not [x for x in lims if "乖離與RSI" in x]

    def test_the_new_cell_adds_no_item_to_the_reason_collection(self):
        # 同一份證據在 Q1 之前的「原因行」集合＝只由 VM 指標格＋Q1 四格決定；第五格不進入
        v, ev, _ = world(260, price=_wavy)
        ev2 = with_items(ev, overextension_level=lvl_miss(), overheated=hot_miss())
        lims = notes_of(with_research_evidence(v, ev2))
        assert [x for x in lims if x.startswith("下列指標資料未備（")] == []


# ════════════════════════════════════════════════════════════════════
# 6. 新鮮度：無法判定／STALE
# ════════════════════════════════════════════════════════════════════
class TestFreshnessStates:
    @pytest.mark.parametrize("days", [None, -1])
    @pytest.mark.parametrize("n", [30, 130])
    def test_undeterminable_freshness_shows_cannot_judge_with_no_digits_and_no_note(self, days, n):
        v, ev, _ = world(n, days=days, price=_lin)
        assert ev.freshness is J.UNDETERMINABLE
        w = with_research_evidence(v, ev)
        c = fifth(w)
        assert (c.value_text, c.is_missing) == (UNDET, True) and UNDET == TEXT_RISK_CAP_UNDETERMINABLE
        assert not re.search(r"[0-9]", c.value_text) and sec(w).indicator_note is None

    def test_undeterminable_with_short_history_is_still_plain_missing_not_cannot_judge(self):
        v, ev, _ = world(15, days=None, price=_lin)
        c = fifth(with_research_evidence(v, ev))
        assert c.value_text == TEXT_MISSING and sec(with_research_evidence(v, ev)).indicator_note is None

    @pytest.mark.parametrize("days", [8, 30])
    @pytest.mark.parametrize("price,text", [(_wavy, "0／2 項偏高"), (_lin, "1／2 項偏高"), (_exp, "2／2 項偏高")])
    def test_stale_shows_the_value_like_the_other_four_cells_and_still_carries_the_note(self, days, price, text):
        v, ev, _ = world(130, days=days, price=price)
        assert ev.freshness is F.STALE
        w = with_research_evidence(v, ev)
        c = fifth(w)
        assert (c.value_text, c.is_missing) == (text, False) and sec(w).indicator_note == NOTE
        assert sec(w).freshness_text == f"⚠ 過期 {days} 天"                                           # 過期由上方新鮮度列說明


# ════════════════════════════════════════════════════════════════════
# 7. 殘留的已知視覺落差（釘住、不解讀）：顯示值相同、但等級不同
# ════════════════════════════════════════════════════════════════════
class TestKnownRoundingGapIsPinnedNotHidden:
    """RSI14 格一位小數、乖離20 兩位小數；等級由未四捨五入的原值對固定訊號門檻判斷。因此畫面上相鄰的 RSI14 格與第五格，
    在邊界附近可能「看起來相同的數字、卻得到不同的項數」。這是客戶核准的原案（不顯示參考值）所帶來的**已知殘留**，本批不改、不遮掩。"""

    def test_rsi_70_04_and_70_00_both_display_70_0_but_the_count_differs(self):
        v, ev, _ = world(30, price=_wavy)
        a = with_items(ev, rsi14=E.EvidenceItem("rsi14", 70.04, F.OK, None), overextension_level=lvl("偏熱"), overheated=hot(True))
        b = with_items(ev, rsi14=E.EvidenceItem("rsi14", 70.00, F.OK, None), overextension_level=lvl("正常"), overheated=hot(False))
        wa, wb = with_research_evidence(v, a), with_research_evidence(v, b)
        cells_a, cells_b = {c.key: c for c in sec(wa).indicator_cells}, {c.key: c for c in sec(wb).indicator_cells}
        assert cells_a["rsi14"].value_text == cells_b["rsi14"].value_text == "70.0"
        assert (cells_a[KEY].value_text, cells_b[KEY].value_text) == ("1／2 項偏高", "0／2 項偏高")

    def test_real_facts_pipeline_series_show_rsi_70_0_with_different_counts(self):
        """不靠手改證據項：兩組真實（合成價）序列，經 facts→證據→VM，RSI14 格都顯示「70.0」，第五格卻一個 0／2、一個 1／2。"""
        out = []
        for closes in (RSI70_NORMAL, RSI70_HOT):
            v, ev, facts = world(len(closes), price=lambda i, c=closes: c[i])
            w = with_research_evidence(v, ev)
            cells = {c.key: c for c in sec(w).indicator_cells}
            out.append((facts.overextension_level, cells["rsi14"].value_text, cells[KEY].value_text))
        assert out == [("正常", "70.0", "0／2 項偏高"), ("偏熱", "70.0", "1／2 項偏高")]

    def test_bias_25_00_and_25_0x_both_display_the_same_but_the_count_differs(self):
        v1, ev1, _ = world(30, price=_wavy, vm_overrides=dict(bias20_pct=25.0))
        v2, ev2, _ = world(30, price=_wavy, vm_overrides=dict(bias20_pct=25.004))
        a = with_items(ev1, bias20_pct=E.EvidenceItem("bias20_pct", 25.0, F.OK, None), overextension_level=lvl("正常"), overheated=hot(False))
        b = with_items(ev2, bias20_pct=E.EvidenceItem("bias20_pct", 25.004, F.OK, None), overextension_level=lvl("偏熱"), overheated=hot(True))
        wa, wb = with_research_evidence(v1, a), with_research_evidence(v2, b)
        bias = lambda w: next(c for c in w.indicators if c.key == "bias20")
        assert bias(wa).value_text == bias(wb).value_text == "+25.00%"
        assert (fifth(wa).value_text, fifth(wb).value_text) == ("0／2 項偏高", "1／2 項偏高")


# ════════════════════════════════════════════════════════════════════
# 8. 字樣守衛：畫面不得出現評級／建議字樣
# ════════════════════════════════════════════════════════════════════
class TestWordingGuard:
    @pytest.mark.parametrize("price", [_wavy, _lin, _exp])
    def test_valued_cell_and_note_contain_no_rating_or_advice_wording(self, price):
        v, ev, _ = world(130, price=price)
        w = with_research_evidence(v, ev)
        blob = f"{fifth(w).label} {fifth(w).value_text} {sec(w).indicator_note}"
        for bad in FORBIDDEN:
            assert bad not in blob, bad
        assert hits_in(blob) == [] and not [wd for wd in ENGINEERING_VOCAB if wd in blob]

    @pytest.mark.parametrize("price", [_wavy, _lin, _exp])
    def test_the_rendered_evidence_block_has_no_rating_wording_for_valued_normal_history(self, price):
        v, ev, _ = world(130, price=price)
        h = H.local_lookup_result_html(with_research_evidence(v, ev))
        t = visible(evid_block(h))
        for bad in ("正常", "過熱", "偏熱", "安全", "建議", "門檻"):
            assert bad not in t, bad
        assert hits_in(t) == [] and [wd for wd in ENGINEERING_VOCAB if wd in t] == []

    def test_no_reference_value_such_as_25_or_70_is_shown_in_the_new_cell_or_note(self):
        for price in (_wavy, _lin, _exp):
            v, ev, _ = world(130, price=price)
            w = with_research_evidence(v, ev)
            blob = f"{fifth(w).value_text}{sec(w).indicator_note}"
            assert "25" not in blob and "70" not in blob and "%" not in blob


# ════════════════════════════════════════════════════════════════════
# 9. L5 渲染：第五格位置、限定句位置／次數／class、跳脫、無 style、無新 class
# ════════════════════════════════════════════════════════════════════
def render(n=30, days=1, **kw) -> str:
    v, ev, _ = world(n, days=days, **kw)
    return H.local_lookup_result_html(with_research_evidence(v, ev))


NOTE_RE = re.compile(r'<div class="ui2-ll__note" data-ll-evid-field="indicator_note">([^<]*)</div>')


class TestRendering:
    def test_five_cells_in_the_fixed_order_with_the_new_one_last(self):
        cells = evid_cells(render(30, 1, price=_lin))
        assert [c[0] for c in cells] == ["ma5", "ma60", "ma120", "rsi14", KEY]
        assert [c[1] for c in cells] == ["MA5", "MA60", "MA120", "RSI14", LABEL]

    def test_note_renders_exactly_once_after_the_grid_and_before_the_limitations(self):
        h = render(30, 1, price=_lin)
        b = evid_block(h)
        assert [pyhtml.unescape(x) for x in NOTE_RE.findall(b)] == [NOTE] and b.count(NOTE) == 1
        order = [b.index(x) for x in ('data-ll-evid-grid="1"', 'data-ll-evid-field="indicator_note"', 'data-ll-evid-field="limitations_label"',
                                      'data-ll-evid-field="query_only"')]
        assert order == sorted(order) and len(set(order)) == 4

    def test_note_is_never_inside_the_limitation_notes(self):
        b = evid_block(render(30, 1, price=_lin))
        lim_notes = [pyhtml.unescape(x) for x in re.findall(r'data-ll-evid-note="1">([^<]*)<', b)]
        assert NOTE not in lim_notes and not any("項偏高" in x for x in lim_notes)

    @pytest.mark.parametrize("n,days", [(1, 1), (15, 1), (20, 1), (30, None), (30, -1), (130, None)])
    def test_no_note_element_when_the_cell_is_missing_or_undeterminable(self, n, days):
        h = render(n, days, price=_lin)
        assert "indicator_note" not in h and NOTE not in h
        assert not re.search(r"[0-9]／[0-9]", visible(evid_block(h)))                              # 缺值／無法判定不顯示任何「N／2」數字

    def test_the_four_visible_states_of_the_cell(self):
        got = {
            "0": evid_cells(render(30, 1, price=_wavy))[-1], "1": evid_cells(render(30, 1, price=_lin))[-1], "2": evid_cells(render(30, 1, price=_exp))[-1],
            "missing": evid_cells(render(15, 1, price=_lin))[-1], "undet": evid_cells(render(30, None, price=_lin))[-1],
            "stale": evid_cells(render(30, 20, price=_lin))[-1],
        }
        assert got["0"][2:] == ("0／2 項偏高", False) and got["1"][2:] == ("1／2 項偏高", False) and got["2"][2:] == ("2／2 項偏高", False)
        assert got["missing"][2:] == (TEXT_MISSING, True) and got["undet"][2:] == (UNDET, True) and got["stale"][2:] == ("1／2 項偏高", False)

    def test_the_original_four_cells_keep_their_order_and_values(self):
        cells = evid_cells(render(21, 1, price=_lin))
        assert [(c[0], c[2]) for c in cells[:4]] == [("ma5", "118.00"), ("ma60", TEXT_MISSING), ("ma120", TEXT_MISSING), ("rsi14", "100.0")]

    def test_no_style_attribute_and_only_existing_css_classes_are_used(self):
        h = render(30, 1, price=_lin)
        b = evid_block(h)
        assert "style=" not in b and "\n" not in h
        css = H.LOCAL_LOOKUP_RESULT_CSS
        for tok in sorted({t for c in re.findall(r'class="([^"]+)"', b) for t in c.split()}):
            assert f".{tok}" in css, tok                                                          # 證據區內每個 class 都在既有 CSS 內（本批不新增 class、不改 CSS）
        assert "indicator_note" not in css and "biasrsi" not in css

    def test_note_and_cell_strings_are_escaped(self):
        v, _, _ = world(30)
        nasty = '<script>alert(1)</script>&"\''
        sec_ = section(indicator_cells=(LocalLookupCell(KEY, LABEL, "1／2 項偏高", False),), indicator_note=nasty)
        h = H.local_lookup_result_html(dataclasses.replace(v, research_evidence=sec_))
        assert "<script>" not in h and pyhtml.escape(nasty) in h

    def test_an_empty_or_none_note_draws_nothing(self):
        v, _, _ = world(30)
        for note in (None, ""):
            h = H.local_lookup_result_html(dataclasses.replace(v, research_evidence=section(indicator_note=note)))
            assert "indicator_note" not in h

    def test_the_default_note_is_none_so_hand_built_sections_are_unchanged(self):
        assert section().indicator_note is None and section().indicator_cells == ()

    @pytest.mark.parametrize("key", list(BASELINE_SHA256))
    def test_the_no_evidence_path_is_bit_for_bit_unchanged(self, key):
        n, days = key
        v, _, _ = world(n, days=days)
        assert sha(H.local_lookup_result_html(v)) == BASELINE_SHA256[key]
        assert sha(H.local_lookup_result_html(with_research_evidence(v, None))) == BASELINE_SHA256[key]

    def test_html_does_not_hardcode_the_approved_copy(self):
        src = open(H.__file__, encoding="utf-8").read()
        assert NOTE not in src and "項偏高" not in src and LABEL not in src                          # 字串只在 L0（單一真相來源）

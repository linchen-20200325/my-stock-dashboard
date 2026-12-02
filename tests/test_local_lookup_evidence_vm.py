"""`shared/ui2_contract/local_lookup_result.with_research_evidence`（L0 純呈現 helper；R23.94／R23.95 U1）的離線測試。

結果卡 VM（`LocalLookupResultVM`）＋研究證據（`StockResearchEvidence`）→ 新 VM（可選唯讀證據區）。**只攜帶顯示字串與 tone**；不 import adapter；無證據＝同一個 VM。
合成資料；VM 與證據由與 L3 `_assemble` 相同的流程組出（同一份 facts、同一個 days、fetched_at=None、declared=True）。
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
import importlib
import inspect
import pathlib
import re
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import shared.ui2_contract.local_lookup_result as LL
from shared.ui2_contract import stock_research_evidence as E
from shared.ui2_contract.local_lookup_request import LocalLookupResponse, OP_QUERY
from shared.ui2_contract.local_lookup_result import (
    EVIDENCE_REASON_TEXT, EVIDENCE_TO_CELL_KEY, LocalLookupEvidenceError, LocalLookupEvidenceSection, LocalLookupResultVM,
    TEXT_EVID_SESSION_ONLY_UI, TEXT_LIMIT_NOT_REALTIME, TEXT_LIMIT_UNADJUSTED, TEXT_MISSING, build_local_lookup_result,
    with_research_evidence,
)
from shared.ui2_contract.models import FieldState as F, JudgementState as J
from shared.ui2_contract.quote_view import QuoteViewState, TEXT_FETCHED_AT_UNKNOWN, build_quote_view
from shared.ui2_contract.target_selection import parse_ticker_input
from shared.ui2_contract.text import TEXT_RISK_CAP_UNDETERMINABLE, TEXT_STALE_DAYS_FMT
from shared.ui2_contract.tones import ChipTone
from src.compute.strategy import stock_research_facts as SF
from src.services.stock_research_evidence_adapter import build_stock_research_evidence
from src.ui2.components import html as H
from tests.test_ui2_guards import check_capability_marker_scope, check_vm_purity
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB, hits_in

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(LL.__file__)
REL = "shared/ui2_contract/local_lookup_result.py"
END = dt.date(2026, 6, 30)
NEEDLE = "SECRET_NEEDLE_9X /home/u/x.csv"
LOCAL = E.SOURCE_LABEL_LOCAL_IMPORT


def _bars(n, end=END, *, price=lambda i: 100.0 + i, volume=lambda i: 1000.0 + i):
    idx = pd.date_range(end=end, periods=n, freq="D")
    close = np.array([price(i) for i in range(n)], dtype="float64")
    return pd.DataFrame({"open": close * 0.999, "high": close * 1.001, "low": close * 0.998, "close": close,
                         "volume": np.array([volume(i) for i in range(n)], dtype="float64")}, index=idx)


def world(n=30, *, days=1, end=END, vm_overrides=None, **bars_kw):
    """與 L3 `_assemble` 同流程：同一份 facts／days；quote 的 is_stale＝(days is None or days>7)。"""
    bars = _bars(n, end, **bars_kw)
    facts = SF.build_stock_research_facts(bars, as_of=end, basis_verified=False)
    ev = build_stock_research_evidence(facts, symbol="0050", source_label=LOCAL, staleness_days=days, fetched_at=None,
                                       source_user_declared=True)
    last = bars.iloc[-1]
    is_stale = days is None or days > 7
    quote = build_quote_view(parse_ticker_input("0050"), loaded=True, fetch_error=None, close=float(last["close"]),
                             trade_date=end.isoformat(), fetched_at=None, source=LOCAL, is_stale=is_stale)
    kw = dict(open_=float(last["open"]), high=float(last["high"]), low=float(last["low"]), close=float(last["close"]),
              volume=float(last["volume"]), as_of=end.isoformat(), ma20=facts.ma.get(20), ma240=facts.ma.get(240),
              bias20_pct=facts.bias20_pct, vol_ratio5=facts.volume_ratio5, support=facts.support_20d,
              resistance=facts.resistance_20d, support_resistance_bars=facts.support_resistance_bars, source_user_declared=True)
    kw.update(vm_overrides or {})
    return build_local_lookup_result(quote, **kw), ev, facts


def cell(v, key):
    return next(c for c in (*v.ohlcv, *v.indicators) if c.key == key)


def sec(v):
    assert isinstance(v.research_evidence, LocalLookupEvidenceSection)
    return v.research_evidence


def with_items(ev, **changes):
    """以真 L0 驗證替換證據項（missing 項需帶合法原因碼）。"""
    items = tuple(changes.get(i.key, i) for i in ev.items)
    return dataclasses.replace(ev, items=items)


def miss(key, reason):
    return E.EvidenceItem(key, None, F.MISSING, reason)


# ════════════════════════════════════════════════════════════════════
# 1. 無證據＝同一個 VM；預設欄位
# ════════════════════════════════════════════════════════════════════
class TestNoEvidenceIsIdentity:
    def test_none_returns_the_very_same_vm_object(self):
        v, _, _ = world()
        assert with_research_evidence(v, None) is v
        assert v.research_evidence is None

    def test_html_and_equality_are_unchanged_without_evidence(self):
        v, _, _ = world()
        w = with_research_evidence(v, None)
        assert w == v and H.local_lookup_result_html(w) == H.local_lookup_result_html(v)

    def test_non_data_vm_is_returned_as_is_even_with_evidence(self):
        quote = build_quote_view(parse_ticker_input("0050"), loaded=False, fetch_error=None, close=None, trade_date=None,
                                 fetched_at=None, source=None, is_stale=False)
        v = build_local_lookup_result(quote, open_=None, high=None, low=None, close=None, volume=None, as_of=None, ma20=None, ma240=None,
                                      bias20_pct=None, vol_ratio5=None, support=None, resistance=None, source_user_declared=True)
        assert not v.has_data
        _, ev, _ = world()
        assert with_research_evidence(v, ev) is v and v.research_evidence is None                 # 沒有價量就不顯示證據（不顯舊證據）

    def test_the_vm_field_is_last_optional_and_defaults_to_none(self):
        names = [f.name for f in dataclasses.fields(LocalLookupResultVM)]
        assert names[-1] == "research_evidence" and names[:-1] == ["state", "chip_text", "tone", "symbol", "notice_text", "has_data", "close_text",
                                                          "as_of_text", "fetched_at_text", "source_text", "ohlcv", "indicators", "notes", "research_text"]
        assert dataclasses.fields(LocalLookupResultVM)[-1].default is None
        assert [f.name for f in dataclasses.fields(LocalLookupEvidenceSection)] == [
            "title", "source_text", "as_of_text", "fetched_at_text", "freshness_label", "freshness_text", "freshness_tone", "limitations_label",
            "limitations", "session_text", "indicator_cells", "indicator_note"]      # Q1（R23.146）：末端新增 `indicator_cells`（預設空 tuple）；S-1（R23.155）：再末端新增 `indicator_note`（預設 None）；既有 10 欄與順序不變

    def test_response_accepts_the_vm_with_evidence_and_public_response_fields_are_unchanged(self):
        v, ev, _ = world()
        w = with_research_evidence(v, ev)
        assert LocalLookupResponse(op=OP_QUERY, ok=True, vm=w).vm is w
        assert [f.name for f in dataclasses.fields(LocalLookupResponse)] == ["op", "ok", "reason_code", "filenames", "vm", "source_kind", "finmind_outcome"]   # R23.137／R23.138：末端新增受控 source_kind、封閉 finmind_outcome（預設 None；仍無 evidence／session 欄位）


# ════════════════════════════════════════════════════════════════════
# 2. 附加證據的基本內容
# ════════════════════════════════════════════════════════════════════
class TestAttach:
    def test_returns_a_new_frozen_vm_and_leaves_the_input_untouched(self):
        v, ev, _ = world()
        before = (repr(v), repr(ev))
        w = with_research_evidence(v, ev)
        assert w is not v and v.research_evidence is None and (repr(v), repr(ev)) == before
        with pytest.raises(dataclasses.FrozenInstanceError):
            w.research_evidence = None                                                                # type: ignore[misc]
        with pytest.raises(dataclasses.FrozenInstanceError):
            sec(w).freshness_text = "x"                                                      # type: ignore[misc]

    def test_deterministic(self):
        v, ev, _ = world()
        assert with_research_evidence(v, ev) == with_research_evidence(v, ev)

    def test_prices_chip_and_research_text_are_preserved_when_fresh(self):
        v, ev, _ = world()
        w = with_research_evidence(v, ev)
        assert (w.close_text, w.ohlcv, w.chip_text, w.tone, w.notice_text, w.symbol, w.state, w.has_data, w.source_text,
                w.as_of_text, w.fetched_at_text) == (v.close_text, v.ohlcv, v.chip_text, v.tone, v.notice_text, v.symbol, v.state,
                                                     v.has_data, v.source_text, v.as_of_text, v.fetched_at_text)
        assert w.research_text == "🤖 研究解釋：尚未啟用 ⬜" and "尚未啟用" not in repr(sec(w))          # 證據區與 AI 字樣明確分離

    def test_source_asof_and_fetched_at_texts(self):
        v, ev, _ = world()
        s = sec(with_research_evidence(v, ev))
        assert s.source_text == f"來源 {LOCAL}｜{LL.TEXT_SOURCE_USER_DECLARED}" and s.as_of_text == "資料日 2026-06-30"
        assert s.fetched_at_text == TEXT_FETCHED_AT_UNKNOWN == "抓取時間未知"                       # fetched_at=None＝未知（既有字樣），不以資料日代替

    def test_a_known_fetched_at_is_shown_as_given_and_a_non_declared_source_drops_the_label(self):
        v, ev, _ = world()
        fetched = dt.datetime(2026, 7, 1, 10, 0, tzinfo=dt.timezone(dt.timedelta(hours=8)))
        other = dataclasses.replace(ev, source_label=E.SOURCE_LABEL_TWSE_DAILY_11549, source_user_declared=False, fetched_at=fetched,
                                    price_basis="unverified",
                                    limitations=(E.LIMITATION_BASIS_UNVERIFIED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY))
        s = sec(with_research_evidence(v, other))
        assert s.fetched_at_text == f"抓取時間 {fetched.isoformat()}" and s.source_text == f"來源 {E.SOURCE_LABEL_TWSE_DAILY_11549}"
        assert E.LIMITATION_BASIS_UNVERIFIED in s.limitations and not any("使用者" in x or "聲明" in x for x in s.limitations)

    def test_every_section_field_is_plain_display_data(self):
        v, ev, _ = world()
        s = sec(with_research_evidence(v, ev))
        for f in dataclasses.fields(s):
            val = getattr(s, f.name)
            assert isinstance(val, (str, tuple, ChipTone)), f.name
        assert all(type(x) is str for x in s.limitations) and type(s.freshness_text) is str


# ════════════════════════════════════════════════════════════════════
# 3. 三態新鮮度
# ════════════════════════════════════════════════════════════════════
class TestFreshnessStates:
    def test_fresh_uses_the_existing_wording_and_keeps_the_normal_chip(self):
        v, ev, _ = world(days=1)
        w = with_research_evidence(v, ev)
        s = sec(w)
        assert (s.freshness_label, s.freshness_text, s.freshness_tone) == ("新鮮度", "資料日在規則內", ChipTone.NEUTRAL_INFO)
        assert w.chip_text == "資料正常" and w.state is QuoteViewState.OK

    def test_fresh_wording_equals_the_existing_data_page_constant(self):
        from src.services.ui2 import data_page
        assert LL.TEXT_EVID_FRESH == data_page.ITEM_TEXT_IN_RULE

    @pytest.mark.parametrize("days", [8, 9, 30])
    def test_stale_shows_the_existing_stale_format_and_never_the_fresh_wording(self, days):
        v, ev, _ = world(days=days)
        w = with_research_evidence(v, ev)
        s = sec(w)
        assert s.freshness_text == TEXT_STALE_DAYS_FMT.format(n=days) == f"⚠ 過期 {days} 天" and s.freshness_tone is ChipTone.WARNING
        assert "規則內" not in s.freshness_text and w.chip_text == "資料過期" and w.notice_text == v.notice_text

    @pytest.mark.parametrize("days", [None, -1, -7])
    def test_undeterminable_never_claims_normal_or_known_stale_and_keeps_the_prices(self, days):
        v, ev, _ = world(days=days)
        assert ev.freshness is J.UNDETERMINABLE
        w = with_research_evidence(v, ev)
        s = sec(w)
        assert s.freshness_text == TEXT_RISK_CAP_UNDETERMINABLE == "⬜ 無法判定" and s.freshness_tone is ChipTone.NEUTRAL_INFO
        assert w.chip_text == "⬜ 無法判定" and w.tone is ChipTone.NEUTRAL_INFO and w.notice_text is None
        blob = repr((w.chip_text, w.notice_text, s.freshness_text))
        for bad in ("資料正常", "資料過期", "已過期", "規則內", "最新", "新鮮"):
            assert bad not in blob, bad
        assert (w.close_text, w.ohlcv, w.as_of_text) == (v.close_text, v.ohlcv, v.as_of_text) and w.has_data         # 價量保留

    def test_undeterminable_only_changes_the_head_never_the_formal_state_or_numbers(self):
        v, ev, _ = world(days=-1)
        w = with_research_evidence(v, ev)
        assert w.state is v.state and w.symbol == v.symbol
        assert [c.value_text for c in w.indicators if not c.is_missing] == [c.value_text for c in v.indicators if not c.is_missing]

    def test_the_quote_and_the_evidence_must_agree_on_freshness(self):
        v_fresh, ev_fresh, _ = world(days=1)
        _, ev_stale, _ = world(days=30)
        v_stale, _, _ = world(days=30)
        for vm_, ev_ in ((v_fresh, ev_stale), (v_stale, ev_fresh)):
            with pytest.raises(LocalLookupEvidenceError) as ei:
                with_research_evidence(vm_, ev_)
            assert str(ei.value) == LL.ERR_FRESHNESS_CONFLICT

    def test_a_stale_evidence_without_days_cannot_be_built_by_the_contract(self):
        _, ev, _ = world(days=30)
        with pytest.raises(ValueError):
            dataclasses.replace(ev, staleness_days=None)                                    # L0 契約本身拒絕：stale 必有天數


# ════════════════════════════════════════════════════════════════════
# 4. 缺值原因（只依實際碼）與 VM 顯示範圍優先
# ════════════════════════════════════════════════════════════════════
class TestMissingReasons:
    """R23.102：缺值格格內一律維持「⬜ 資料未備」（無尾綴）；原因（只依實際碼）改列限制列，不得遺失。"""

    CELLS = ("ma20", "ma240", "bias20", "vol_ratio5", "support", "resistance")
    LABEL = {"ma20": "MA20", "ma240": "MA240", "bias20": "乖離20", "vol_ratio5": "量比5", "support": "支撐", "resistance": "壓力"}
    EV_KEY = {"ma20": "ma_20", "ma240": "ma_240", "bias20": "bias20_pct", "vol_ratio5": "volume_ratio5",
              "support": "support_20d", "resistance": "resistance_20d"}

    @staticmethod
    def reason_lines(w):
        return [x for x in sec(w).limitations if x.startswith("下列指標資料未備（")]

    @staticmethod
    def line(text, *names):
        return f"下列指標資料未備（{text}）：{'、'.join(names)}。"

    def test_single_bar_cells_are_plain_missing_and_the_reason_stays_visible_in_the_limitations(self):
        v, ev, _ = world(1)
        w = with_research_evidence(v, ev)
        for k in self.CELLS:
            c = cell(w, k)
            assert c.is_missing and c.value_text == TEXT_MISSING == "⬜ 資料未備" and "（" not in c.value_text, k
            assert c == cell(v, k), k                                                          # 與 main 原樣逐格相同
        assert not any(c.value_text in ("0", "0.00", "0.00%") for c in w.indicators)           # 缺值不是 0
        covering = [x for x in sec(w).limitations if x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX)]
        assert len(covering) == 1 and all(n in covering[0] for n in ("MA20", "MA240", "量比5", "乖離20", "支撐壓力"))   # 原因由證據限制句逐字承載
        assert self.reason_lines(w) == []                                                      # 已涵蓋 → 不重複新增

    def test_partial_history_only_the_missing_ones_are_plain_missing_and_the_reason_is_in_the_limitations(self):
        v, ev, _ = world(30)
        w = with_research_evidence(v, ev)
        assert cell(w, "ma20") == cell(v, "ma20") and not cell(w, "ma20").is_missing
        assert cell(w, "ma240") == cell(v, "ma240") and cell(w, "ma240").value_text == TEXT_MISSING
        assert any(x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX) and "MA240" in x for x in sec(w).limitations)
        assert self.reason_lines(w) == []

    @pytest.mark.parametrize("code,text", [("no_variation", "收盤價無變動"), ("unrepresentable", "數值無法穩定計算"), ("unknown", "原因未知")])
    @pytest.mark.parametrize("k", CELLS)
    def test_each_non_structural_reason_code_gets_exactly_one_precise_limitation_line(self, code, text, k):
        v, ev, _ = world(1)
        w = with_research_evidence(v, with_items(ev, **{self.EV_KEY[k]: miss(self.EV_KEY[k], code)}))
        assert cell(w, k).value_text == TEXT_MISSING and cell(w, k).is_missing
        assert self.reason_lines(w) == [self.line(text, self.LABEL[k])]                       # 指標名稱正確對應、只用核准短句
        for other in self.CELLS:
            assert cell(w, other).value_text == TEXT_MISSING and "（" not in cell(w, other).value_text

    @pytest.mark.parametrize("k", CELLS)
    def test_insufficient_bars_is_listed_when_the_evidence_sentence_does_not_cover_the_indicator(self, k):
        v, ev, _ = world(1)
        stripped = tuple(x for x in ev.limitations if not x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX))
        try:
            ev2 = dataclasses.replace(ev, limitations=stripped)
        except (TypeError, ValueError):
            pytest.skip("證據契約要求根數不足限制句同在（本情境不可構造）")
        w = with_research_evidence(v, ev2)
        # 全部缺值格合併為一行、依格順序（先指標格 6 個，再 Q1 證據區補顯格 MA5／MA60／MA120／RSI14）
        assert self.reason_lines(w) == [self.line("根數不足", *[self.LABEL[x] for x in self.CELLS], "MA5", "MA60", "MA120", "RSI14")]

    def test_same_code_indicators_merge_into_one_line_in_fixed_cell_order_and_distinct_codes_follow_the_code_table_order(self):
        v, ev, _ = world(1)
        ev2 = with_items(ev, ma_240=miss("ma_240", "unknown"), ma_20=miss("ma_20", "unknown"), volume_ratio5=miss("volume_ratio5", "unknown"),
                         bias20_pct=miss("bias20_pct", "no_variation"))
        w = with_research_evidence(v, ev2)
        assert self.reason_lines(w) == [self.line("收盤價無變動", "乖離20"), self.line("原因未知", "MA20", "MA240", "量比5")]
        assert len(set(self.reason_lines(w))) == len(self.reason_lines(w))

    def test_not_evaluated_is_not_a_cell_level_missing_reason_and_adds_no_line(self):
        assert E.REASON_NOT_EVALUATED in EVIDENCE_REASON_TEXT and "未評估" == EVIDENCE_REASON_TEXT["not_evaluated"]
        with pytest.raises((TypeError, ValueError)):                                           # 契約：MISSING 態不接受 not_evaluated
            E.EvidenceItem("ma_20", None, F.MISSING, "not_evaluated")
        v, ev, _ = world(30, days=-1, vm_overrides=dict(ma20=None))
        w = with_research_evidence(v, ev)
        assert cell(w, "ma20").value_text == TEXT_MISSING and self.reason_lines(w) == []        # 與修正前一樣不顯示原因（不是新遺失）

    def test_the_reason_comes_from_the_code_not_from_any_limitation_string(self):
        v, ev, _ = world(1)
        assert any(s.startswith(E.LIMITATION_INSUFFICIENT_PREFIX) and "MA20" in s for s in ev.limitations)   # 句子說 MA20「根數不足」
        w = with_research_evidence(v, with_items(ev, ma_20=miss("ma_20", "unknown")))
        assert self.line("原因未知", "MA20") in sec(w).limitations                              # 碼是 unknown：不被句子「猜」成根數不足

    def test_vm_display_range_wins_a_value_the_vm_rejected_is_not_back_filled_and_gets_no_invented_reason(self):
        v, ev, facts = world(30, vm_overrides=dict(ma20=1e9))
        assert cell(v, "ma20").is_missing and ev.items[2].key == "ma_20" and ev.items[2].value == facts.ma[20]
        w = with_research_evidence(v, ev)
        assert cell(w, "ma20") == cell(v, "ma20") and cell(w, "ma20").value_text == TEXT_MISSING   # 純「資料未備」，沒有原因尾綴
        assert not any(x.startswith("下列指標資料未備（") and "MA20" in x for x in sec(w).limitations)       # VM 缺值不從證據反補，也不造原因行

    def test_vm_missing_with_a_not_evaluated_item_gets_no_reason_either(self):
        v, ev, _ = world(30, days=-1, vm_overrides=dict(ma20=None))
        assert ev.items[2].status is F.NOT_EVALUATED
        w = with_research_evidence(v, ev)
        assert cell(w, "ma20").value_text == TEXT_MISSING

    def test_a_value_shown_by_the_vm_is_never_replaced_even_if_the_evidence_says_missing(self):
        v, ev, _ = world(30)
        w = with_research_evidence(v, with_items(ev, ma_20=miss("ma_20", "unknown")))
        assert cell(w, "ma20") == cell(v, "ma20")                                            # VM 顯示範圍優先
        assert not [x for x in sec(w).limitations if x.startswith("下列指標資料未備（")]      # 有值格不造「資料未備」原因行（R23.102）

    def test_the_mapping_and_the_reason_table_mirror_the_evidence_contract(self):
        assert set(EVIDENCE_REASON_TEXT) == set(E.MISSING_REASONS)
        assert set(EVIDENCE_TO_CELL_KEY) <= set(E.ITEM_KEYS) and set(EVIDENCE_TO_CELL_KEY.values()) <= set(LL.INDICATOR_KEYS)
        assert len(set(EVIDENCE_TO_CELL_KEY.values())) == len(EVIDENCE_TO_CELL_KEY) == 6

    def test_an_unknown_reason_code_in_the_table_fails_closed(self, monkeypatch):
        v, ev, _ = world(1)
        monkeypatch.setattr(LL, "EVIDENCE_REASON_TEXT", {k: x for k, x in EVIDENCE_REASON_TEXT.items() if k != "insufficient_bars"})
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, ev)
        assert str(ei.value) == LL.ERR_REASON_UNKNOWN


# ════════════════════════════════════════════════════════════════════
# 5. 限制句：逐字、去重、session-only 候選
# ════════════════════════════════════════════════════════════════════
class TestLimitations:
    def test_limitations_are_verbatim_and_the_declared_basis_sentence_replaces_the_hardcoded_note(self):
        v, ev, _ = world(30)
        w = with_research_evidence(v, ev)
        assert v.notes == (TEXT_LIMIT_UNADJUSTED, TEXT_LIMIT_NOT_REALTIME)
        assert w.notes == (TEXT_LIMIT_NOT_REALTIME,)                                          # 保留日K非即時；不再重複寫死的口徑句
        assert sec(w).limitations == tuple(x for x in ev.limitations if x != E.LIMITATION_SESSION_ONLY)
        assert E.LIMITATION_UNVERIFIED_DECLARED in sec(w).limitations and E.LIMITATION_MA_REFERENCE in sec(w).limitations

    def test_the_canonical_session_sentence_is_not_shown_the_ui_candidate_is(self):
        v, ev, _ = world()
        s = sec(with_research_evidence(v, ev))
        assert E.LIMITATION_SESSION_ONLY not in s.limitations and s.session_text == TEXT_EVID_SESSION_ONLY_UI == "此研究證據僅供本次查詢使用，不跨查詢保存。"
        assert "session" not in s.session_text.lower() and hits_in(s.session_text) == []
        assert "session" in E.LIMITATION_SESSION_ONLY and E.LIMITATION_SESSION_ONLY in ev.limitations   # canonical 契約句不改

    def test_duplicate_sentences_are_removed_including_those_already_in_notes(self):
        v, ev, _ = world(30)
        v2 = dataclasses.replace(v, notes=v.notes + (E.LIMITATION_MA_REFERENCE,))
        s = sec(with_research_evidence(v2, ev))
        assert E.LIMITATION_MA_REFERENCE not in s.limitations and len(s.limitations) == len(set(s.limitations))

    def test_no_limitation_is_dropped_except_the_session_sentence_and_note_duplicates(self):
        for n in (1, 12, 30, 260):
            v, ev, _ = world(n)
            s = sec(with_research_evidence(v, ev))
            assert set(s.limitations) | {E.LIMITATION_SESSION_ONLY} == set(ev.limitations)

    def test_all_displayed_strings_pass_the_engineering_vocabulary_guard(self):
        for n, days in ((1, 1), (30, 1), (30, 30), (30, -1), (30, None), (260, 1)):
            v, ev, _ = world(n, days=days)
            w = with_research_evidence(v, ev)
            s = sec(w)
            texts = [w.chip_text, w.notice_text or "", *w.notes, *(c.value_text for c in w.indicators), s.source_text, s.as_of_text,
                     s.fetched_at_text, s.freshness_label, s.freshness_text, s.limitations_label, *s.limitations, s.session_text]
            for t in texts:
                assert hits_in(t) == [], (t, hits_in(t))
                assert not [wd for wd in ENGINEERING_VOCAB if wd in t]

    def test_new_constants_pass_the_vocabulary_guard(self):
        for const in (LL.TEXT_EVID_FRESHNESS_LABEL, LL.TEXT_EVID_FRESH, LL.TEXT_EVID_STALE_FMT, LL.TEXT_EVID_UNDETERMINABLE,
                      LL.TEXT_EVID_LIMITATIONS_LABEL, LL.TEXT_EVID_SESSION_ONLY_UI, *EVIDENCE_REASON_TEXT.values()):
            assert hits_in(const) == [], const


# ════════════════════════════════════════════════════════════════════
# 6. fail-closed：型別、代號／資料日不符、壞形狀
# ════════════════════════════════════════════════════════════════════
class TestFailClosed:
    @pytest.mark.parametrize("bad_vm", [None, {}, "vm", 5, SimpleNamespace(has_data=True)])
    def test_vm_must_be_a_lookup_vm(self, bad_vm):
        _, ev, _ = world()
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(bad_vm, ev)                                               # type: ignore[arg-type]
        assert str(ei.value) == LL.ERR_VM_TYPE

    @pytest.mark.parametrize("bad_ev", [{}, "evidence", 5, [], object(), SimpleNamespace(symbol="0050"), b"x"])
    def test_evidence_must_be_the_contract_type(self, bad_ev):
        v, _, _ = world()
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, bad_ev)                                                # type: ignore[arg-type]
        assert str(ei.value) == LL.ERR_EVIDENCE_TYPE

    def test_facts_are_not_evidence(self):
        v, _, facts = world()
        with pytest.raises(LocalLookupEvidenceError):
            with_research_evidence(v, facts)                                                 # type: ignore[arg-type]

    def test_a_vm_that_already_carries_evidence_is_rejected(self):
        v, ev, _ = world()
        w = with_research_evidence(v, ev)
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(w, ev)
        assert str(ei.value) == LL.ERR_ALREADY_ATTACHED

    def test_wrong_symbol_is_rejected_and_nothing_is_attached(self):
        v, ev, _ = world()
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, dataclasses.replace(ev, symbol="0056"))
        assert str(ei.value) == LL.ERR_MISMATCH and v.research_evidence is None

    def test_wrong_data_date_is_rejected(self):
        v, ev, _ = world()
        _, other, _ = world(end=END - dt.timedelta(days=1))
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, other)
        assert str(ei.value) == LL.ERR_MISMATCH

    def test_a_broken_evidence_object_fails_closed_with_a_clean_chain(self):
        v, _, _ = world()
        broken = object.__new__(E.StockResearchEvidence)                                     # 通過 isinstance，但沒有任何欄位
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, broken)
        assert str(ei.value) == LL.ERR_SHAPE and ei.value.__cause__ is None and ei.value.__context__ is None

    def test_errors_never_echo_input_content(self):
        v, ev, _ = world()
        bad = dataclasses.replace(ev, symbol="0056")
        for call in (lambda: with_research_evidence(v, bad), lambda: with_research_evidence(NEEDLE, ev), lambda: with_research_evidence(v, NEEDLE)):
            with pytest.raises(LocalLookupEvidenceError) as ei:
                call()                                                                       # type: ignore[arg-type]
            assert NEEDLE not in str(ei.value) and "0056" not in str(ei.value) and "0050" not in str(ei.value)
            assert str(ei.value).startswith("evidence_") and " " not in str(ei.value)

    def test_the_error_is_a_value_error_so_an_except_exception_wrapper_clears_the_evidence(self):
        assert issubclass(LocalLookupEvidenceError, ValueError) and not issubclass(LocalLookupEvidenceError, KeyboardInterrupt)

    def test_a_base_exception_inside_the_helper_propagates_unchanged(self, monkeypatch):
        v, ev, _ = world()
        sentinel = KeyboardInterrupt()

        def boom(*a, **k):
            raise sentinel
        monkeypatch.setattr(LL, "_evidence_missing_reasons", boom)
        with pytest.raises(KeyboardInterrupt) as ei:
            with_research_evidence(v, ev)
        assert ei.value is sentinel
        monkeypatch.setattr(LL, "_evidence_missing_reasons", lambda *a, **k: (_ for _ in ()).throw(RuntimeError(NEEDLE)))
        with pytest.raises(LocalLookupEvidenceError) as ei2:                                 # 一般 Exception 才收斂成固定碼
            with_research_evidence(v, ev)
        assert str(ei2.value) == LL.ERR_SHAPE and NEEDLE not in repr(ei2.value) and ei2.value.__context__ is None

    def test_a_thin_entry_wrapper_pattern_clears_the_evidence_but_keeps_the_vm(self):
        v, ev, _ = world()

        def thin(vm, evidence):                                                              # A 的薄入口會這樣包
            try:
                return with_research_evidence(vm, evidence)
            except Exception:                                                                # noqa: BLE001
                return vm
        assert thin(v, dataclasses.replace(ev, symbol="0056")) is v and thin(v, ev).research_evidence is not None


# ════════════════════════════════════════════════════════════════════
# 7. 結構性守衛：純度、無 adapter、無循環 import
# ════════════════════════════════════════════════════════════════════
class TestStructure:
    def test_module_is_pure_and_scope_guards_pass(self):
        src = SRC.read_text(encoding="utf-8")
        assert check_vm_purity(src) == [] and check_capability_marker_scope(src, REL) == []
        assert "session_state" not in src and "stock_research_evidence_adapter" not in src
        imported = {n.module if isinstance(n, ast.ImportFrom) else a.name for n in ast.walk(ast.parse(src))
                    if isinstance(n, (ast.Import, ast.ImportFrom)) for a in (n.names if isinstance(n, ast.Import) else [n])}
        assert not any(m and m.split(".")[0] in {"streamlit", "requests", "os", "time", "datetime", "pathlib", "src"} for m in imported)

    def test_the_evidence_contract_is_imported_only_inside_the_function_not_at_module_level(self):
        tree = ast.parse(SRC.read_text(encoding="utf-8"))
        top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        top_mods = {(n.module if isinstance(n, ast.ImportFrom) else a.name) for n in top for a in (n.names if isinstance(n, ast.Import) else [n])}
        assert "shared.ui2_contract.stock_research_evidence" not in top_mods
        type_checking = [n for n in tree.body if isinstance(n, ast.If) and "TYPE_CHECKING" in ast.dump(n.test)]
        assert type_checking and any("stock_research_evidence" in ast.dump(n) for n in type_checking)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "with_research_evidence")
        inner = [n for n in ast.walk(fn) if isinstance(n, ast.ImportFrom)]
        assert any(n.module == "shared.ui2_contract" and any(a.name == "stock_research_evidence" for a in n.names) for n in inner)

    def test_no_project_imports_beyond_shared_and_no_l1_or_higher(self):
        mods = {n.module for n in ast.walk(ast.parse(SRC.read_text(encoding="utf-8"))) if isinstance(n, ast.ImportFrom) and n.module}
        assert not [m for m in mods if m.startswith(("src", "scripts", "app", "streamlit"))], mods

    @pytest.mark.parametrize("order", [("local_lookup_result", "stock_research_evidence"), ("stock_research_evidence", "local_lookup_result")])
    def test_both_import_orders_work_without_a_cycle(self, monkeypatch, order):
        pkg = importlib.import_module("shared.ui2_contract")
        for name in ("local_lookup_result", "stock_research_evidence"):
            monkeypatch.setattr(pkg, name, getattr(pkg, name))                          # 套件屬性也要還原：否則後續測試的 isinstance 會比到另一份重新匯入的類別
            monkeypatch.delitem(sys.modules, f"shared.ui2_contract.{name}", raising=False)
        mods = [importlib.import_module(f"shared.ui2_contract.{n}") for n in order]
        assert all(m is not None for m in mods)
        fn = mods[order.index("local_lookup_result")].with_research_evidence
        assert callable(fn)

    def test_public_surface_and_signature(self):
        sig = inspect.signature(with_research_evidence)
        assert list(sig.parameters) == ["vm", "evidence"] and all(p.default is inspect.Parameter.empty for p in sig.parameters.values())
        assert [f.name for f in dataclasses.fields(LL.LocalLookupCell)] == ["key", "label", "value_text", "is_missing"]

    def test_docstring_marks_the_new_wording_as_candidates_pending_copy_gate(self):
        assert "候選" in LL.__doc__ and "Copy Gate" in LL.__doc__ and "TEXT_EVID_SESSION_ONLY_UI" in LL.__doc__


# ════════════════════════════════════════════════════════════════════
# 8. Q1（R23.146）：證據區補顯 MA5／MA60／MA120／RSI14（既有純數值；缺值／未評估分流）
# ════════════════════════════════════════════════════════════════════
def _wavy(i):            # 非單調收盤價：RSI14 為非平凡值（嚴格上漲會是 100.0）
    return 100.0 + (i % 7) * 1.3 + i * 0.1


def extra(w):
    return {c.key: c for c in sec(w).indicator_cells}


class TestQ1ExtraIndicatorCells:
    KEYS = ("ma5", "ma60", "ma120", "rsi14")
    LABELS = ("MA5", "MA60", "MA120", "RSI14")
    MIN_BARS = {"ma5": 5, "ma60": 60, "ma120": 120, "rsi14": 15}

    @staticmethod
    def _expected(facts, key):
        v = {"ma5": facts.ma.get(5), "ma60": facts.ma.get(60), "ma120": facts.ma.get(120), "rsi14": facts.rsi14}[key]
        if v is None:
            return TEXT_MISSING
        return f"{v:.1f}" if key == "rsi14" else f"{v:,.2f}"

    def test_the_four_cells_come_in_the_fixed_order_with_the_existing_indicator_names(self):
        v, ev, _ = world(30, price=_wavy)
        s = sec(with_research_evidence(v, ev))
        # S-1（R23.155）：Q1 的四格順序與標籤不變，其後恰多第五格「乖離與RSI」（4→5）
        assert [c.key for c in s.indicator_cells] == [*self.KEYS, LL.EVIDENCE_OVERHEAT_CELL_KEY]
        assert [c.label for c in s.indicator_cells] == [*self.LABELS, "乖離與RSI"]
        assert set(self.LABELS) <= E.LIMITATION_INDICATOR_NAMES                                # 標籤＝證據契約既有指標名，非新詞
        assert list(LL.EVIDENCE_EXTRA_TO_CELL_KEY) == ["ma_5", "ma_60", "ma_120", "rsi14"] and set(LL.EVIDENCE_EXTRA_TO_CELL_KEY) <= set(E.ITEM_KEYS)
        assert list(LL.EVIDENCE_EXTRA_TO_CELL_KEY.values()) == list(self.KEYS) and LL.EVIDENCE_EXTRA_LABELS == dict(zip(self.KEYS, self.LABELS))

    def test_the_existing_indicator_cell_mapping_is_untouched_and_the_extra_one_is_separate(self):
        assert len(EVIDENCE_TO_CELL_KEY) == 6 and not set(EVIDENCE_TO_CELL_KEY) & set(LL.EVIDENCE_EXTRA_TO_CELL_KEY)
        assert not set(self.KEYS) & set(LL.INDICATOR_KEYS)                                       # 不混入指標格（INDICATOR_KEYS 不變）
        v, ev, _ = world(30, price=_wavy)
        assert with_research_evidence(v, ev).indicators == v.indicators                         # 指標格逐格原樣

    @pytest.mark.parametrize("n", [1, 5, 14, 15, 20, 21, 59, 60, 119, 120, 240])
    def test_each_bar_count_shows_exactly_what_facts_computed(self, n):
        v, ev, facts = world(n, price=_wavy)
        got = extra(with_research_evidence(v, ev))
        for k in self.KEYS:
            assert got[k].value_text == self._expected(facts, k), (n, k)
            assert got[k].is_missing is (n < self.MIN_BARS[k]), (n, k)
            if got[k].is_missing:
                assert got[k].value_text == TEXT_MISSING == "⬜ 資料未備" and "（" not in got[k].value_text, (n, k)   # 無原因尾綴（R23.102）

    def test_thirty_bars_ma60_and_ma120_are_plain_missing_and_coexist_with_the_facts_limitation_sentence(self):
        v, ev, _ = world(30, price=_wavy)
        w = with_research_evidence(v, ev)
        got = extra(w)
        assert got["ma5"].is_missing is False and got["rsi14"].is_missing is False
        assert got["ma60"].value_text == got["ma120"].value_text == TEXT_MISSING
        assert any(x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX) and "MA60" in x and "MA120" in x for x in sec(w).limitations)   # facts 限制句照舊（逐字）
        assert not [x for x in sec(w).limitations if x.startswith("下列指標資料未備（")]       # 已被限制句涵蓋 → 不重複列

    def test_formats_two_decimals_for_ma_and_one_for_rsi_and_thousands_separator(self):
        v, ev, facts = world(130, price=lambda i: 1000.0 + (i % 5) * 7.3 + i * 0.4)
        got = extra(with_research_evidence(v, ev))
        assert re.fullmatch(r"[0-9]{1,3}(,[0-9]{3})*\.[0-9]{2}", got["ma5"].value_text), got["ma5"].value_text
        assert re.fullmatch(r"[0-9]{1,3}(,[0-9]{3})*\.[0-9]{2}", got["ma120"].value_text)
        assert re.fullmatch(r"[0-9]{1,3}\.[0-9]", got["rsi14"].value_text) and got["rsi14"].value_text == f"{facts.rsi14:.1f}"
        assert got["ma5"].value_text == f"{facts.ma[5]:,.2f}"                                    # 同既有 MA20 的格式

    def test_rsi_bounds_and_negative_zero_are_shown_truthfully_and_never_as_missing(self):
        v, ev, _ = world(30, price=_wavy)
        for val, text in ((0.0, "0.0"), (-0.0, "0.0"), (100.0, "100.0"), (49.96, "50.0"), (50.04, "50.0")):
            ev2 = with_items(ev, rsi14=E.EvidenceItem("rsi14", val, F.OK, None))
            c = extra(with_research_evidence(v, ev2))["rsi14"]
            assert c.value_text == text and c.is_missing is False, val

    def test_value_comes_from_the_evidence_item_not_from_facts_or_other_cells(self):
        v, ev, facts = world(30, price=_wavy)
        ev2 = with_items(ev, ma_5=E.EvidenceItem("ma_5", 123.456, F.OK, None), rsi14=E.EvidenceItem("rsi14", 12.34, F.OK, None))
        got = extra(with_research_evidence(v, ev2))
        assert got["ma5"].value_text == "123.46" and got["rsi14"].value_text == "12.3"
        assert got["ma5"].value_text != self._expected(facts, "ma5")

    def test_a_ma_outside_the_price_display_range_is_a_plain_missing_cell_not_zero(self):
        v, ev, _ = world(30, price=_wavy)
        c = extra(with_research_evidence(v, with_items(ev, ma_5=E.EvidenceItem("ma_5", 1e9, F.OK, None))))["ma5"]
        assert c.is_missing and c.value_text == TEXT_MISSING                                    # 與既有 MA20 格同一顯示範圍規則

    @pytest.mark.parametrize("days", [8, 30])
    def test_stale_values_are_still_shown_as_values(self, days):
        v, ev, facts = world(130, days=days, price=_wavy)
        got = extra(with_research_evidence(v, ev))
        assert [got[k].value_text for k in self.KEYS] == [self._expected(facts, k) for k in self.KEYS]
        assert not any(c.is_missing for c in got.values())

    @pytest.mark.parametrize("days", [None, -1])
    @pytest.mark.parametrize("n", [1, 5, 30, 130, 260])
    def test_undeterminable_freshness_shows_cannot_judge_for_computed_items_and_not_prepared_only_for_truly_missing(self, days, n):
        """證據契約：新鮮度無法判定 ⇒ 原本有值的項改為 NOT_EVALUATED（值 None），原本就缺值的項（例：根數不足）仍是 MISSING。
        前者＝「已算出但新鮮度未知」→ 沿既有「⬜ 無法判定」（⛔ 說成「資料未備」）；後者＝真的沒有資料 → 「⬜ 資料未備」。"""
        v, ev, _ = world(n, days=days, price=_wavy)
        assert ev.freshness is J.UNDETERMINABLE
        st = {i.key: i.status for i in ev.items}
        w = with_research_evidence(v, ev)
        saw_not_evaluated = False
        for ev_key, cell_key in LL.EVIDENCE_EXTRA_TO_CELL_KEY.items():
            c = extra(w)[cell_key]
            assert c.is_missing, (n, cell_key)
            if st[ev_key] is F.NOT_EVALUATED:
                saw_not_evaluated = True
                assert c.value_text == TEXT_RISK_CAP_UNDETERMINABLE == "⬜ 無法判定" and "資料未備" not in c.value_text, (n, cell_key)
            else:
                assert st[ev_key] is F.MISSING and c.value_text == TEXT_MISSING == "⬜ 資料未備", (n, cell_key)
        if n >= 120:
            assert saw_not_evaluated                                                             # 夠長的序列：四格都是「已算出但新鮮度未知」
            assert [extra(w)[k].value_text for k in self.KEYS] == ["⬜ 無法判定"] * 4

    def test_not_evaluated_items_add_no_reason_line_and_no_invented_reason(self):
        v, ev, _ = world(130, days=None, price=_wavy)
        w = with_research_evidence(v, ev)
        assert all(i.status is F.NOT_EVALUATED for i in ev.items if i.key in LL.EVIDENCE_EXTRA_TO_CELL_KEY)
        assert [x for x in sec(w).limitations if x.startswith("下列指標資料未備（")] == []

    @pytest.mark.parametrize("code,text", [("no_variation", "收盤價無變動"), ("unrepresentable", "數值無法穩定計算"), ("unknown", "原因未知")])
    @pytest.mark.parametrize("ev_key,label", [("ma_5", "MA5"), ("ma_60", "MA60"), ("ma_120", "MA120"), ("rsi14", "RSI14")])
    def test_a_missing_item_gets_plain_missing_and_exactly_one_precise_reason_line(self, ev_key, label, code, text):
        v, ev, _ = world(260, price=_wavy)
        w = with_research_evidence(v, with_items(ev, **{ev_key: miss(ev_key, code)}))
        c = extra(w)[LL.EVIDENCE_EXTRA_TO_CELL_KEY[ev_key]]
        assert c.is_missing and c.value_text == TEXT_MISSING
        assert [x for x in sec(w).limitations if x.startswith("下列指標資料未備（")] == [f"下列指標資料未備（{text}）：{label}。"]
        others = [x for k, x in extra(w).items() if k != c.key]
        assert not any(o.is_missing for o in others)

    def test_a_flat_price_series_gives_a_missing_rsi_cell_never_zero_or_fifty(self):
        v, ev, facts = world(30, price=lambda i: 100.0)
        assert facts.rsi14 is None
        c = extra(with_research_evidence(v, ev))["rsi14"]
        assert c.is_missing and c.value_text == TEXT_MISSING and c.value_text not in ("0.0", "50.0", "0")

    def test_an_unknown_reason_code_for_an_extra_cell_fails_closed(self, monkeypatch):
        v, ev, _ = world(260, price=_wavy)
        monkeypatch.setattr(LL, "EVIDENCE_REASON_TEXT", {k: x for k, x in EVIDENCE_REASON_TEXT.items() if k != "unknown"})
        with pytest.raises(LocalLookupEvidenceError) as ei:
            with_research_evidence(v, with_items(ev, ma_5=miss("ma_5", "unknown")))
        assert str(ei.value) == LL.ERR_REASON_UNKNOWN

    def test_no_overheat_level_or_flag_or_new_wording_appears_in_the_cells(self):
        for n in (1, 30, 130, 260):
            v, ev, _ = world(n, price=_wavy)
            s = sec(with_research_evidence(v, ev))
            blob = " ".join(f"{c.key} {c.label} {c.value_text}" for c in s.indicator_cells)
            for bad in ("過熱", "偏熱", "正常", "overext", "overheat", "其他指標", "RSI>", "超買", "偏多", "偏空", "買", "賣", "建議"):
                assert bad not in blob, (n, bad)
            assert hits_in(blob) == [] and not [wd for wd in ENGINEERING_VOCAB if wd in blob]

    def test_the_extra_cells_are_plain_frozen_cells(self):
        v, ev, _ = world(30, price=_wavy)
        s = sec(with_research_evidence(v, ev))
        assert isinstance(s.indicator_cells, tuple) and all(type(c) is LL.LocalLookupCell for c in s.indicator_cells)
        with pytest.raises(dataclasses.FrozenInstanceError):
            s.indicator_cells[0].value_text = "x"                                                # type: ignore[misc]

    def test_the_section_default_is_empty_so_hand_built_sections_are_unchanged(self):
        s = LocalLookupEvidenceSection(title="t", source_text="s", as_of_text="a", fetched_at_text="f", freshness_label="n", freshness_text="x",
                                       freshness_tone=ChipTone.NEUTRAL_INFO, limitations_label="l", limitations=(), session_text="q")
        assert s.indicator_cells == ()

    def test_the_helper_stays_deterministic_and_does_not_mutate_inputs(self):
        v, ev, _ = world(130, price=_wavy)
        before = (repr(v), repr(ev))
        assert with_research_evidence(v, ev) == with_research_evidence(v, ev) and (repr(v), repr(ev)) == before


# ════════════════════════════════════════════════════════════════════
# 9. Y1（R23.148）：平盤 RSI14——facts 已有「無變動」句時，不再重列 RSI14「原因未知」（只扣 RSI14 的 unknown）
# ════════════════════════════════════════════════════════════════════
def _flat(i):
    return 100.0


UNKNOWN_PREFIX = "下列指標資料未備（原因未知）："


def unknown_lines(w):
    return [x for x in sec(w).limitations if x.startswith(UNKNOWN_PREFIX)]


class TestY1FlatRsiNoContradiction:
    @pytest.mark.parametrize("n", [15, 20, 21, 30, 120, 240])
    def test_flat_series_shows_the_facts_sentence_once_and_never_the_rsi14_unknown_line(self, n):
        v, ev, facts = world(n, price=_flat)
        assert facts.rsi14 is None and E.LIMITATION_RSI_FLAT in ev.limitations
        assert {i.key: i for i in ev.items}["rsi14"].missing_reason == "unknown"           # 證據契約現況：bar_count≥15 的 RSI 缺值一律 unknown（本修法不改契約）
        w = with_research_evidence(v, ev)
        lims = sec(w).limitations
        assert lims.count(E.LIMITATION_RSI_FLAT) == 1                                       # facts 無變動句逐字、恰一次
        assert not [x for x in lims if "RSI14" in x and x != E.LIMITATION_RSI_FLAT]         # 沒有任何其他含 RSI14 的限制句（含「原因未知」）
        assert unknown_lines(w) == [] and not any("收盤價無變動）" in x for x in lims)      # 也沒有 no_variation 行（該碼不被誤產生）
        c = extra(w)["rsi14"]
        assert c.is_missing and c.value_text == TEXT_MISSING                                # 格仍是純「⬜ 資料未備」，不補 0／50

    def test_flat_plus_other_true_unknown_indicators_still_list_those_and_only_exclude_rsi14(self):
        v, ev, _ = world(260, price=_flat)
        ev2 = with_items(ev, ma_5=miss("ma_5", "unknown"), ma_60=miss("ma_60", "unknown"))
        w = with_research_evidence(v, ev2)
        assert unknown_lines(w) == ["下列指標資料未備（原因未知）：MA5、MA60。"]             # 其他 unknown 照列、RSI14 不在其中
        assert E.LIMITATION_RSI_FLAT in sec(w).limitations

    def test_flat_plus_an_unknown_indicator_cell_in_the_old_grid_is_still_listed(self):
        v, ev, _ = world(260, price=_flat, vm_overrides=dict(ma20=None))                    # VM 格缺值＋證據 MISSING(unknown) 才會列原因
        w = with_research_evidence(v, with_items(ev, ma_20=miss("ma_20", "unknown")))
        assert unknown_lines(w) == ["下列指標資料未備（原因未知）：MA20。"]

    def test_only_the_unknown_code_of_rsi14_is_removed_other_codes_are_kept(self):
        v, ev, _ = world(260, price=_flat)
        w = with_research_evidence(v, with_items(ev, rsi14=miss("rsi14", "unrepresentable")))
        assert [x for x in sec(w).limitations if x.startswith("下列指標資料未備（數值無法穩定計算）")] == ["下列指標資料未備（數值無法穩定計算）：RSI14。"]

    def test_without_the_flat_sentence_an_rsi14_unknown_is_still_listed(self):
        v, ev, _ = world(260, price=_wavy)
        assert E.LIMITATION_RSI_FLAT not in ev.limitations
        w = with_research_evidence(v, with_items(ev, rsi14=miss("rsi14", "unknown")))
        assert unknown_lines(w) == ["下列指標資料未備（原因未知）：RSI14。"]                   # 條件是「facts 已含無變動句」，不是「看到 RSI14 unknown 就扣」

    @pytest.mark.parametrize("n", [1, 5, 14])
    def test_short_history_rsi14_keeps_the_insufficient_bars_handling_unchanged(self, n):
        v, ev, _ = world(n, price=_wavy)
        w = with_research_evidence(v, ev)
        assert extra(w)["rsi14"].value_text == TEXT_MISSING
        assert any(x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX) and "RSI14" in x for x in sec(w).limitations)
        assert unknown_lines(w) == [] and E.LIMITATION_RSI_FLAT not in sec(w).limitations

    def test_short_flat_history_is_still_insufficient_not_flat(self):
        v, ev, _ = world(14, price=_flat)                                                    # <15 根：facts 走根數不足分支（不產生無變動句）
        w = with_research_evidence(v, ev)
        assert E.LIMITATION_RSI_FLAT not in sec(w).limitations
        assert any(x.startswith(E.LIMITATION_INSUFFICIENT_PREFIX) and "RSI14" in x for x in sec(w).limitations)

    def test_non_flat_full_history_has_no_unknown_line_and_a_real_rsi_value(self):
        v, ev, facts = world(260, price=_wavy)
        w = with_research_evidence(v, ev)
        assert facts.rsi14 is not None and unknown_lines(w) == [] and not extra(w)["rsi14"].is_missing

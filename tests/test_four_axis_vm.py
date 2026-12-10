"""B-FOURAXIS-VM-S1：四軸狀態 payload → 「🗂 資料與設定」View Model（純函式）。

重點：missing≠0、bool 不當 int、②恆 fail-closed（無「正確」「通過」）、不新增第 6 態、
空／錯型別輸入 fail closed 不 raise、與真實 payload 端到端對映、VM 不 import compute／data。
"""
from __future__ import annotations

import ast
import copy
import json
from datetime import date
from pathlib import Path

import pytest

from shared.trading_days import CalendarSets
from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.text import (
    TEXT_ASOF_MISSING, TEXT_MISSING_NOT_FETCHED, TEXT_RISK_CAP_UNDETERMINABLE,
)
from src.compute.health import four_axis_data_health as H
from src.compute.health import four_axis_denominator_universe as UN
from src.compute.health import four_axis_status_payload as PL
from src.compute.health.four_axis_data_health import (
    CorrectnessRecord, Denominator, FreshnessInput, SegmentInput, assess_four_axis_data_health,
)
from src.compute.health.four_axis_status_payload import PayloadProvenance, build_four_axis_status_payload
from src.services import four_axis_data_health_service as SV
from src.services.four_axis_data_health_service import get_four_axis_status_supply
from src.services.ui2 import four_axis_vm as V
from src.services.ui2.four_axis_vm import build_four_axis_vm

VM_PATH = Path(V.__file__)
ALLOWED_STATES = {s.value for s in FieldState} | {JudgementState.UNDETERMINABLE.value}
FORBIDDEN_WORDS = ("正確", "通過")
FORBIDDEN_KEYS = {"score", "total_score", "overall", "weighted", "weight", "composite", "light", "grade"}
TODAY = date(2026, 12, 7)
CAL = CalendarSets(closed=frozenset(), trading=frozenset(), unclassified=frozenset(),
                   covered_years=frozenset({2026}))


# ── 樣本 ────────────────────────────────────────────────────────────────
def _real_supply(**over):
    kw = dict(
        as_of="2026-12-07", measured_commit="abc1234",
        segments=[SegmentInput("market", True), SegmentInput("risk_cap", False, "not_loaded"),
                  SegmentInput("holdings", True), SegmentInput("actions", True)],
        correctness_records=[CorrectnessRecord(
            record_id="r1", source="FRED", as_of="2026-12-04", unit="pct", currency="USD",
            rights_status="verified")],
        freshness_items=[FreshnessInput("a", "daily", date(2026, 12, 4), "twse"),
                         FreshnessInput("b", "daily", date(2026, 11, 20), "twse"),
                         FreshnessInput("c", "monthly", date(2026, 11, 1), "twse")],
        today=TODAY, calendar=CAL)
    kw.update(over)
    return get_four_axis_status_supply(**kw)


def _known_good_payload() -> dict:
    """①有真數字（分母 5／已取得 3／缺漏 2；另一來源 0 缺漏）、④齊備。"""
    dens = [Denominator("src_a", 5), Denominator("src_b", 2)]
    segs = [SegmentInput(s, True) for s in H.SEGMENTS]
    health = assess_four_axis_data_health(dens, {"src_a": 3, "src_b": 2}, segs)
    return build_four_axis_status_payload(
        health, None, provenance=PayloadProvenance(as_of="2026-12-07", source="unit",
                                                   measured_commit="abc")).to_plain_dict()


def _axis(vm, axis_id):
    return next(a for a in vm.axes if a.axis_id == axis_id)


def _walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k, v
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def check_invariants(vm) -> None:
    """全域不變量（突變測試共用）：違反即 AssertionError。"""
    assert [a.axis_id for a in vm.axes] == list(V.AXIS_ORDER), "四軸順序／數量被改"
    d = vm.to_plain_dict()
    pairs = list(_walk(d))
    assert not ({k for k, _ in pairs} & FORBIDDEN_KEYS), "出現總分類欄位"
    for k, v in pairs:
        if k == "state":
            assert v in ALLOWED_STATES, f"出現第 6 態：{v!r}"
    for a in vm.axes:
        for cnt in tuple(a.counts) + tuple(c for r in a.rows for c in r.cells):
            if cnt.value is None:
                assert cnt.text == TEXT_RISK_CAP_UNDETERMINABLE, "None 計數未顯示為無法判定"
            else:
                assert cnt.text != TEXT_RISK_CAP_UNDETERMINABLE
        if a.axis_id == H.AXIS_CORRECTNESS:
            blob = json.dumps(a.__class__ and _plain_axis(a), ensure_ascii=False)
            for w in FORBIDDEN_WORDS:
                assert w not in blob, f"②輸出出現「{w}」"
            assert a.summary.state is JudgementState.UNDETERMINABLE
            assert a.scope == H.SCOPE_STRUCTURAL_ONLY
            assert "rights_unverified" in [r.code for r in a.reasons]


def _plain_axis(a):
    return V._plain(a)


# ══════════════════════════════════════════════════════════════════════
# (f) 與真實 payload 端到端對映
# ══════════════════════════════════════════════════════════════════════
class TestEndToEndReal:
    def setup_method(self):
        self.supply = _real_supply()
        self.vm = build_four_axis_vm(self.supply.to_plain_dict())

    def test_invariants_and_order(self):
        check_invariants(self.vm)
        assert [a.order for a in self.vm.axes] == [1, 2, 3, 4]

    def test_provenance_carried(self):
        p = self.vm.provenance
        assert (p.as_of, p.measured_commit) == ("2026-12-07", "abc1234")
        assert p.gaps == ()

    def test_provenance_gaps_carried_and_marked(self):
        vm = build_four_axis_vm(_real_supply(as_of=None, measured_commit=None).to_plain_dict())
        assert [g.code for g in vm.provenance.gaps] == ["as_of_not_provided", "measured_commit_not_provided"]
        assert vm.provenance.as_of is None and vm.provenance.as_of_text == TEXT_ASOF_MISSING
        # 頁級 as_of 缺 ⇒ 不得影響列級：A-6 單調加嚴——不以「排除自帶 as_of 的列」豁免，而逐列精確斷言。
        # 自帶逐項血緣的列（② 一筆、③ 三筆；皆為 _real_supply fixture 原值）精確等於其自帶值；
        # 其餘所有列（①、④ 全部）維持缺漏標示（TEXT_ASOF_MISSING／TEXT_MISSING_NOT_FETCHED），不得被頁級值或空白頂替。
        own = {
            H.AXIS_CORRECTNESS: [("2026-12-04", "FRED")],
            H.AXIS_FRESHNESS: [("2026-12-04", None), ("2026-11-20", None), ("2026-11-01", None)],
        }
        for a in vm.axes:
            rows = list(a.rows)
            if a.axis_id in own:
                assert len(rows) == len(own[a.axis_id]), a.axis_id
                for r, (asof, src) in zip(rows, own[a.axis_id]):
                    assert r.as_of == asof and r.as_of_text == asof, (a.axis_id, r.as_of, r.as_of_text)
                    assert r.source == src, (a.axis_id, r.source)
                    assert r.source_text == (src if src else TEXT_MISSING_NOT_FETCHED), a.axis_id
            else:
                assert rows, a.axis_id
                for r in rows:
                    assert r.as_of is None and r.as_of_text == TEXT_ASOF_MISSING, (a.axis_id, r.as_of_text)
                    assert r.source is None and r.source_text == TEXT_MISSING_NOT_FETCHED, a.axis_id

    def test_axis1_all_undeterminable_with_reason_codes(self):
        a = _axis(self.vm, H.AXIS_ACQUISITION)
        assert a.summary.state is JudgementState.UNDETERMINABLE
        codes = [r.code for r in a.reasons]
        assert "denominator_missing" in codes and "acquired_missing" in codes
        assert all(r.text and r.draft for r in a.reasons)
        # 每一列：計數 None ⇒ 無法判定，不是 0
        assert a.rows and all(c.value is None and c.text == TEXT_RISK_CAP_UNDETERMINABLE
                              for r in a.rows for c in r.cells)
        # 逐列來源／資料日不得由頁級 provenance（R2 路徑／量測日）頂替（見 test_four_axis_vm_row_provenance.py）
        assert a.rows[0].source is None and a.rows[0].as_of is None

    def test_axis2_always_fail_closed_scope_carried(self):
        a = _axis(self.vm, H.AXIS_CORRECTNESS)
        assert a.scope == "structural_only" and a.scope_text
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert a.reasons[0].code == "rights_unverified"
        assert a.rows[0].row_id == "r1" and a.rows[0].state is JudgementState.UNDETERMINABLE

    def test_axis3_scope_fresh_stale_oos(self):
        a = _axis(self.vm, H.AXIS_FRESHNESS)
        assert a.scope == "daily_trading_day_only"
        c = {x.key: x.value for x in a.counts}
        # S3：producer 無「已核 policy 綁定」⇒ 符合時效／過期／已判／判不出一律 None（⬜），範圍外數（與 policy 無關）保留
        assert (c["fresh_count"], c["stale_count"], c["out_of_scope_count"]) == (None, None, 1)
        assert c["complete_count"] is None and c["incomplete_count"] is None
        assert "freshness_policy_unbound" in [r.code for r in a.reasons]
        # 舊：assert a.summary.state is FieldState.STALE（D1 c7476001376／AI2 B-FOURAXIS-VM-S1b）
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert "axis_aggregate_rule_undefined" in [r.code for r in a.reasons]
        by = {r.row_id: r for r in a.rows}
        # S3：未綁定 policy ⇒ 不輸出符合時效／過期（舊：a＝OK、b＝STALE）
        assert by["a"].state is JudgementState.UNDETERMINABLE and by["b"].state is JudgementState.UNDETERMINABLE
        assert "freshness_policy_unbound" in [r.code for r in by["a"].reasons]
        assert by["c"].state is JudgementState.UNDETERMINABLE
        assert [r.code for r in by["c"].reasons] == ["frequency_out_of_scope"]
        # 片B-2：單位未核 → 不外露機器碼、不冒完整數值（舊：value==1 且文字含 trading_day＝釘住機器碼外露）
        assert by["a"].cells[0].value is None and by["a"].cells[0].text == TEXT_RISK_CAP_UNDETERMINABLE
        assert "trading_day" not in by["a"].cells[0].text

    def test_axis3_no_data_is_none_not_zero(self):
        vm = build_four_axis_vm(_real_supply(freshness_items=None, today=None, calendar=None).to_plain_dict())
        a = _axis(vm, H.AXIS_FRESHNESS)
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert all(x.value is None and x.text == TEXT_RISK_CAP_UNDETERMINABLE for x in a.counts)
        check_invariants(vm)

    def test_axis4_measured_with_withheld_row(self):
        a = _axis(self.vm, H.AXIS_ONEBRAIN)
        assert a.scope == "segment_valued_ratio_only"
        # 舊：a.summary.state is FieldState.MISSING（由計數推導）→ 新：軸級無 judgement ⇒ 無法判定（D1 c7476006554／AI2 B-FOURAXIS-VM-S1b）
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert "axis_aggregate_rule_undefined" in [r.code for r in a.reasons]
        c = {x.key: x.value for x in a.counts}
        assert (c["valued_segment_count"], c["segment_count"]) == (3, 4)
        rows = {r.row_id: r for r in a.rows}
        assert rows["market"].state is FieldState.OK
        assert rows["risk_cap"].state is FieldState.MISSING
        assert [r.code for r in rows["risk_cap"].reasons] == ["not_loaded"]
        for item in H.ONEBRAIN_UNCOVERED_ITEMS:
            assert rows[item].state is FieldState.NOT_EVALUATED

    def test_axis4_without_segments_digest_coverage_missing(self):
        vm = build_four_axis_vm(_real_supply(segments=None).to_plain_dict())
        a = _axis(vm, H.AXIS_ONEBRAIN)
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert "digest_coverage_missing" in [r.code for r in a.reasons]
        assert all(r.text for r in a.reasons)

    def test_accepts_bare_payload_dict_too(self):
        bare = build_four_axis_vm(self.supply.payload.to_plain_dict())
        assert [a.summary.state for a in bare.axes] == [a.summary.state for a in self.vm.axes]

    def test_plain_dict_is_json_clean(self):
        json.dumps(self.vm.to_plain_dict(), ensure_ascii=False)

    def test_no_total_score_anywhere(self):
        assert not (set(dir(self.vm)) & FORBIDDEN_KEYS)


class TestKnownGoodNumbers:
    def test_axis1_numbers_and_zero_is_zero(self):
        vm = build_four_axis_vm(_known_good_payload())
        a = _axis(vm, H.AXIS_ACQUISITION)
        c = {x.key: x for x in a.counts}
        assert (c["denominator_count"].value, c["acquired_count"].value, c["missing_count"].value) == (7, 5, 2)
        # 舊：a.summary.state is FieldState.MISSING（由計數推導）→ 新：無法判定＋axis_aggregate_rule_undefined
        assert a.summary.state is JudgementState.UNDETERMINABLE and "2" in a.summary.headline
        assert "axis_aggregate_rule_undefined" in [r.code for r in a.reasons]
        rows = {r.row_id: r for r in a.rows}
        # 真 0 缺漏 ⇒ "0"（不是無法判定），且 OK 態
        z = next(x for x in rows["src_b"].cells if x.key == "missing_count")
        assert z.value == 0 and z.text == "0" and rows["src_b"].state is FieldState.OK
        assert rows["src_a"].state is FieldState.MISSING
        b = _axis(vm, H.AXIS_ONEBRAIN)
        # 舊：b.summary.state is FieldState.OK and b.reasons == ()（0 缺口由計數推 OK）→ 新：不推導
        assert b.summary.state is JudgementState.UNDETERMINABLE
        assert [r.code for r in b.reasons] == ["axis_aggregate_rule_undefined"]
        check_invariants(vm)


# ══════════════════════════════════════════════════════════════════════
# (a)(d) missing≠0、bool 不當 int
# ══════════════════════════════════════════════════════════════════════
class TestMissingNotZero:
    @pytest.mark.parametrize("bad", [None, True, False, 1.0, "3", -1, [], {}])
    def test_axis1_bad_counts_never_become_numbers(self, bad):
        d = _known_good_payload()
        ax1 = d["axes"][0]
        ax1["counts"]["missing_count"] = bad
        ax1["items"][0]["missing_count"] = bad
        vm = build_four_axis_vm(d)
        a = _axis(vm, H.AXIS_ACQUISITION)
        mc = next(x for x in a.counts if x.key == "missing_count")
        assert mc.value is None and mc.text == TEXT_RISK_CAP_UNDETERMINABLE
        assert a.summary.state is JudgementState.UNDETERMINABLE
        row = next(r for r in a.rows if r.row_id == "src_a")
        assert row.state is JudgementState.UNDETERMINABLE
        check_invariants(vm)

    def test_bool_not_int_in_every_axis_count(self):
        d = _real_supply().to_plain_dict()["payload"]
        for ax in d["axes"]:
            for k in list(ax["counts"]):
                ax["counts"][k] = True
        vm = build_four_axis_vm(d)
        for a in vm.axes:
            assert all(c.value is None for c in a.counts), a.axis_id
        check_invariants(vm)

    def test_bool_segment_valued_flag_not_accepted_as_int(self):
        d = _real_supply().to_plain_dict()["payload"]
        d["axes"][3]["segments"][0]["valued"] = 1          # int 不是 bool
        vm = build_four_axis_vm(d)
        r = next(r for r in _axis(vm, H.AXIS_ONEBRAIN).rows if r.row_id is None)
        assert r.state is JudgementState.UNDETERMINABLE

    def test_lag_bool_not_number(self):
        d = _real_supply().to_plain_dict()["payload"]
        d["axes"][2]["items"][0]["lag"] = True
        vm = build_four_axis_vm(d)
        c = _axis(vm, H.AXIS_FRESHNESS).rows[0].cells[0]
        assert c.value is None and c.text == TEXT_RISK_CAP_UNDETERMINABLE


# ══════════════════════════════════════════════════════════════════════
# (b) ②任何位置不得出現「正確」「通過」
# ══════════════════════════════════════════════════════════════════════
class TestAxis2NoClaim:
    def test_no_forbidden_words_in_axis2_or_its_text_table(self):
        vm = build_four_axis_vm(_real_supply().to_plain_dict())
        blob = json.dumps(V._plain(_axis(vm, H.AXIS_CORRECTNESS)), ensure_ascii=False)
        for w in FORBIDDEN_WORDS:
            assert w not in blob
        for code in ("rights_unverified", "field_missing", "records_missing", "value_not_finite"):
            for w in FORBIDDEN_WORDS:
                assert w not in V.REASON_TEXT[code].text
        for w in FORBIDDEN_WORDS:
            assert w not in V.LABEL_TEXT[H.AXIS_CORRECTNESS].text
            assert w not in V.LABEL_TEXT[V.SCOPE_STRUCTURAL_ONLY].text

    def test_even_if_payload_claims_checked_and_no_judgement_it_stays_fail_closed(self):
        d = _real_supply().to_plain_dict()["payload"]
        it = d["axes"][1]["items"][0]
        it.update(checked="structural_complete", judgement=None, reasons=[])
        d["axes"][1]["judgement"] = None
        vm = build_four_axis_vm(d)
        a = _axis(vm, H.AXIS_CORRECTNESS)
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert a.rows[0].state is JudgementState.UNDETERMINABLE
        assert "rights_unverified" in [r.code for r in a.rows[0].reasons]
        assert "structural_complete" not in json.dumps(V._plain(a))
        check_invariants(vm)

    def test_axis2_fail_closed_when_axis_missing_still_carries_scope_and_rights(self):
        d = _real_supply().to_plain_dict()["payload"]
        d["axes"] = [a for a in d["axes"] if a["axis_id"] != H.AXIS_CORRECTNESS]
        a = _axis(build_four_axis_vm(d), H.AXIS_CORRECTNESS)
        assert a.scope == "structural_only"
        assert [r.code for r in a.reasons][:2] == ["rights_unverified", "axis_missing"]


class TestAxis3AndAxis4Edges:
    def test_axis3_never_aggregates_to_ok_or_stale(self):
        for kw in ({}, {"freshness_items": [FreshnessInput("a", "daily", date(2026, 12, 4), "twse")]},
                   {"freshness_items": [FreshnessInput("b", "daily", date(2026, 11, 20), "twse")]}):
            a = _axis(build_four_axis_vm(_real_supply(**kw).to_plain_dict()), H.AXIS_FRESHNESS)
            assert a.summary.state is JudgementState.UNDETERMINABLE
            assert "axis_aggregate_rule_undefined" in [r.code for r in a.reasons]
            assert V.REASON_TEXT["axis_aggregate_rule_undefined"].draft is True

    def test_axis3_all_fresh_payload_still_undeterminable_axis_level(self):
        d = _real_supply().to_plain_dict()["payload"]
        ax = d["axes"][2]
        ax["items"] = [i for i in ax["items"] if i["item_id"] == "a"]
        ax["counts"].update(fresh_count=1, stale_count=0, out_of_scope_count=0, complete_count=1,
                            incomplete_count=0)
        a = _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS)
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert a.rows[0].state is JudgementState.UNDETERMINABLE   # S3：未綁定 policy ⇒ 不輸出符合時效
        assert "freshness_policy_unbound" in [r.code for r in a.rows[0].reasons]
        # 有「已核 policy 綁定」（policy_bound is True）才照 payload 呈現
        ax["items"][0]["policy_bound"] = True
        b = _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS)
        assert b.rows[0].state is FieldState.OK
        assert {x.key: x.value for x in b.counts}["fresh_count"] == 1
        assert "freshness_policy_unbound" not in [r.code for r in b.reasons]
        for bad in (1, "true", None):             # 只認 `is True`
            ax["items"][0]["policy_bound"] = bad
            assert _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS).rows[0].state is JudgementState.UNDETERMINABLE

    def test_axis3_partially_bound_hides_policy_counts(self):
        """任一項未綁定 ⇒ 依賴 policy 的計數整體不外露（不以部分已綁項湊計數）。"""
        d = _real_supply().to_plain_dict()["payload"]
        its = d["axes"][2]["items"]
        its[0]["policy_bound"] = True
        a = _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS)
        c = {x.key: x.value for x in a.counts}
        assert c["fresh_count"] is None and c["stale_count"] is None
        assert "freshness_policy_unbound" in [r.code for r in a.reasons]

    def test_zero_denominator_row_cells_are_all_undeterminable(self):
        """S3（R7:43）：分母 0 ⇒ 該列三格一律「無法判定」，⛔ 並排輸出「0」「0」。"""
        d = _known_good_payload()
        it = d["axes"][0]["items"][0]
        it.update(expected_count=0, acquired_count=0, missing_count=0)
        a = _axis(build_four_axis_vm(d), H.AXIS_ACQUISITION)
        cells = a.rows[0].cells
        assert [c.value for c in cells] == [None, None, None]
        assert all(c.text == TEXT_RISK_CAP_UNDETERMINABLE for c in cells)
        # 分母非 0 者不受影響
        it.update(expected_count=3, acquired_count=2, missing_count=1)
        cells = _axis(build_four_axis_vm(d), H.AXIS_ACQUISITION).rows[0].cells
        assert [c.value for c in cells] == [3, 2, 1]

    @pytest.mark.parametrize("den,code", [
        (0, "denominator_zero"), (None, "denominator_missing"), (False, "denominator_invalid"),
        (0.0, "denominator_invalid"), ("0", "denominator_invalid"), (-1, "denominator_invalid"),
        (True, "denominator_invalid"), (2.5, "denominator_invalid"), ([], "denominator_invalid"),
    ])
    def test_non_positive_int_denominator_row_fails_closed(self, den, code):
        """S3 SHOULD-S1（O1 c7592112908）：分母不是嚴格正整數 ⇒ 三格 ⬜、列不得 OK、帶分母原因碼、⛔ 顯示 0。"""
        d = _known_good_payload()
        it = d["axes"][0]["items"][0]
        it.update(expected_count=den, acquired_count=0, missing_count=0)
        it.pop("reasons", None)
        a = _axis(build_four_axis_vm(d), H.AXIS_ACQUISITION)
        r = a.rows[0]
        assert [c.value for c in r.cells] == [None, None, None]
        assert all(c.text == TEXT_RISK_CAP_UNDETERMINABLE and c.text != "0" for c in r.cells)
        assert r.state is JudgementState.UNDETERMINABLE and r.state is not FieldState.OK
        assert code in [x.code for x in r.reasons]

    def test_axis_level_all_zero_counts_are_undeterminable(self):
        """S3 SHOULD-S1：軸級三項計數全 0（分母 0）⇒ 一律「無法判定」，⛔ 顯示 0。"""
        d = _known_good_payload()
        d["axes"][0]["counts"].update(denominator_count=0, acquired_count=0, missing_count=0)
        a = _axis(build_four_axis_vm(d), H.AXIS_ACQUISITION)
        assert [c.value for c in a.counts] == [None, None, None]
        assert all(c.text == TEXT_RISK_CAP_UNDETERMINABLE for c in a.counts)
        assert "denominator_zero" in [x.code for x in a.reasons]
        assert "0" not in a.summary.headline.replace("⬜", "")

    @pytest.mark.parametrize("ai", [0, 2, 3])
    def test_no_axis_derives_state_from_counts(self, ai):
        """任何軸：即使計數「全齊」也不得推出 OK／STALE／MISSING；唯 payload 帶合法 judgement 才原樣呈現。"""
        for payload in (_known_good_payload(), _real_supply().to_plain_dict()["payload"]):
            a = build_four_axis_vm(payload).axes[ai]
            assert a.summary.state is JudgementState.UNDETERMINABLE
            if payload["axes"][ai]["judgement"] is None and ai != 1:
                assert "axis_aggregate_rule_undefined" in [r.code for r in a.reasons]

    def test_payload_judgement_only_none_or_undeterminable_accepted(self):
        # 舊：d["axes"][0]["judgement"]="ok" 原樣呈現為 FieldState.OK → 新：payload 不會產生五態 judgement，
        # 一律 fail closed 為 judgement_invalid（D1 SHOULD；出處 four_axis_status_payload 各 judgement 欄型別＋data_health 建構點）。
        d = _known_good_payload()
        for bad in ("ok", "missing", "stale", "unavailable", "not_evaluated", "partial", "safe", 1, True, []):
            d["axes"][0]["judgement"] = bad
            a = build_four_axis_vm(d).axes[0]
            assert a.summary.state is JudgementState.UNDETERMINABLE
            assert "judgement_invalid" in [r.code for r in a.reasons]
        d["axes"][0]["judgement"] = "undeterminable"
        a = build_four_axis_vm(d).axes[0]
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert "judgement_invalid" not in [r.code for r in a.reasons]

    @pytest.mark.parametrize("ai", [0, 1, 2, 3])
    def test_every_real_payload_judgement_is_none_or_undeterminable(self, ai):
        """列舉依據的實測：真實 payload（含全無法判定與有值）每個 judgement 欄只會是 None／'undeterminable'。"""
        for payload in (_known_good_payload(), _real_supply().to_plain_dict()["payload"],
                        get_four_axis_status_supply().to_plain_dict()["payload"]):
            ax = payload["axes"][ai]
            vals = [ax["judgement"]] + [i.get("judgement") for i in ax.get("items", [])]
            assert all(v in (None, "undeterminable") for v in vals), vals

    def test_axis4_zero_over_zero_with_none_judgement_is_denominator_missing(self):
        d = _known_good_payload()
        d["axes"][3]["counts"].update(valued_segment_count=0, segment_count=0)
        a = build_four_axis_vm(d).axes[3]
        assert a.summary.state is JudgementState.UNDETERMINABLE and "denominator_missing" in [r.code for r in a.reasons]

    @pytest.mark.parametrize("valued,total", [(1, 0), (5, 4), (3, 2)])
    def test_axis4_valued_greater_than_total_is_counts_missing_not_other(self, valued, total):
        """valued>total 守衛的突變牙：移除該守衛後 (1,0) 會落到 denominator_missing、(5,4)(3,2) 不帶 counts_missing。"""
        d = _known_good_payload()
        d["axes"][3]["counts"].update(valued_segment_count=valued, segment_count=total)
        a = build_four_axis_vm(d).axes[3]
        codes = [r.code for r in a.reasons]
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert "counts_missing" in codes
        assert "denominator_missing" not in codes

    @pytest.mark.parametrize("valued,total", [(0, 0), (1, 0)])
    def test_axis4_zero_denominator_not_ok(self, valued, total):
        d = _real_supply().to_plain_dict()["payload"]
        d["axes"][3]["counts"].update(valued_segment_count=valued, segment_count=total)
        a = _axis(build_four_axis_vm(d), H.AXIS_ONEBRAIN)
        assert a.summary.state is JudgementState.UNDETERMINABLE
        assert {r.code for r in a.reasons} & {"denominator_missing", "counts_missing"}


# ══════════════════════════════════════════════════════════════════════
# (c) 不新增第 6 態
# ══════════════════════════════════════════════════════════════════════
class TestNoSixthState:
    def test_state_values_closed_over_dec124(self):
        assert len(ALLOWED_STATES) == 6
        scenarios = [_real_supply().to_plain_dict(), _known_good_payload(),
                     _real_supply(segments=None, freshness_items=None, today=None,
                                  calendar=None, correctness_records=None).to_plain_dict()]
        for sc in scenarios:
            vm = build_four_axis_vm(sc)
            check_invariants(vm)
            for k, v in _walk(vm.to_plain_dict()):
                if k == "state":
                    assert v in ALLOWED_STATES

    def test_state_objects_are_enum_members(self):
        vm = build_four_axis_vm(_real_supply().to_plain_dict())
        for a in vm.axes:
            for s in [a.summary.state] + [r.state for r in a.rows]:
                assert isinstance(s, (FieldState, JudgementState))

    def test_status_text_only_from_existing_constants(self):
        vm = build_four_axis_vm(_real_supply().to_plain_dict())
        ok = {None, TEXT_MISSING_NOT_FETCHED, TEXT_RISK_CAP_UNDETERMINABLE, "⚠ 過期", "⬜ 尚未評估",
              "🔴 來源目前不可用"}
        for a in vm.axes:
            for st in [a.summary.status_text] + [r.status_text for r in a.rows]:
                assert st in ok


# ══════════════════════════════════════════════════════════════════════
# (e) 缺鍵／型別不符／[]／{}／None fail closed，不 raise
# ══════════════════════════════════════════════════════════════════════
BAD_INPUTS = [None, 0, 1, True, "x", b"x", 3.5, [], {}, (), [None], [{}], {"axes": None}, {"axes": []},
              {"axes": {}}, {"axes": "x"}, {"axes": [None, 1, "x"]}, {"payload": None}, {"payload": {}},
              {"payload": []}, {"payload": {"axes": []}}, {"provenance": {}}, {"provenance": []},
              {"axes": [], "provenance": None}]


@pytest.mark.parametrize("bad", BAD_INPUTS, ids=lambda b: repr(b)[:40])
def test_bad_top_level_inputs_fail_closed_all_four_axes(bad):
    vm = build_four_axis_vm(bad)
    check_invariants(vm)
    assert all(a.summary.state is JudgementState.UNDETERMINABLE for a in vm.axes)
    assert all(a.reasons for a in vm.axes)
    assert all(c.value is None for a in vm.axes for c in a.counts)
    json.dumps(vm.to_plain_dict(), ensure_ascii=False)


@pytest.mark.parametrize("bad", [[], {}, None, 5, "x", {"axis_id": "acquisition"},
                                 {"axis_id": "acquisition", "judgement": "weird", "counts": []},
                                 {"axis_id": "acquisition", "judgement": None, "counts": [], "items": "x"},
                                 {"axis_id": "acquisition", "judgement": None, "counts": {}, "items": [None, 1, {}]}])
@pytest.mark.parametrize("idx", [0, 1, 2, 3])
def test_corrupted_single_axis_fails_closed_others_unaffected(idx, bad):
    d = copy.deepcopy(_real_supply().to_plain_dict()["payload"])
    axis_id = d["axes"][idx]["axis_id"]
    base = build_four_axis_vm(d)
    if isinstance(bad, dict):
        bad = dict(bad, axis_id=axis_id)
    d["axes"][idx] = bad
    vm = build_four_axis_vm(d)
    check_invariants(vm)
    a = _axis(vm, axis_id)
    assert a.summary.state is JudgementState.UNDETERMINABLE and a.reasons
    assert all(c.value is None for c in a.counts)
    for other in V.AXIS_ORDER:
        if other != axis_id:
            assert V._plain(_axis(vm, other)) == V._plain(_axis(base, other))


def test_missing_keys_in_each_axis_dict_fail_closed():
    d0 = _real_supply().to_plain_dict()["payload"]
    for idx in range(4):
        for key in list(d0["axes"][idx]):
            if key == "axis_id":
                continue
            d = copy.deepcopy(d0)
            del d["axes"][idx][key]
            vm = build_four_axis_vm(d)            # 不 raise
            check_invariants(vm)


def test_duplicate_axis_ids_fail_closed():
    d = _real_supply().to_plain_dict()["payload"]
    d["axes"].append(copy.deepcopy(d["axes"][0]))
    a = _axis(build_four_axis_vm(d), H.AXIS_ACQUISITION)
    assert a.summary.state is JudgementState.UNDETERMINABLE
    assert "axis_invalid" in [r.code for r in a.reasons]


def test_wrong_scope_fails_closed_for_scoped_axes():
    d = _real_supply().to_plain_dict()["payload"]
    d["axes"][2]["scope"] = "all_frequencies"
    a = _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS)
    assert a.summary.state is JudgementState.UNDETERMINABLE
    assert "scope_unexpected" in [r.code for r in a.reasons]
    assert a.scope == "daily_trading_day_only"


def test_unknown_reason_code_has_no_invented_text():
    d = _real_supply().to_plain_dict()["payload"]
    d["axes"][0]["items"][0]["reasons"] = ["some_future_code"]
    a = _axis(build_four_axis_vm(d), H.AXIS_ACQUISITION)
    r = next(r for r in a.rows[0].reasons)
    assert r.code == "some_future_code" and r.text is None


def test_inputs_not_mutated():
    d = _real_supply().to_plain_dict()
    snap = copy.deepcopy(d)
    build_four_axis_vm(d)
    assert d == snap


# ══════════════════════════════════════════════════════════════════════
# 文案 draft 聲明／原因碼對照完整
# ══════════════════════════════════════════════════════════════════════
class TestCopyDraft:
    def test_flag_and_structure(self):
        assert V.REASON_TEXT_DRAFT is True
        assert all(isinstance(v, V.DraftText) and v.draft is True and v.text for v in V.REASON_TEXT.values())
        assert all(v.draft is True for v in V.LABEL_TEXT.values())
        assert build_four_axis_vm(None).copy_is_draft is True

    def test_every_compute_reason_code_has_text(self):
        codes = set()
        for mod, prefixes in ((H, ("REASON_", "PROBLEM_")), (UN, ("UNIV_REASON_",)),
                              (SV, ("SVC_REASON_", "GAP_")), (PL, ("REASON_",))):
            for name in dir(mod):
                if name.startswith(prefixes) and isinstance(getattr(mod, name), str):
                    codes.add(getattr(mod, name))
        codes |= set(H.WITHHELD_REASONS)
        missing = sorted(c for c in codes if c not in V.REASON_TEXT)
        assert not missing, missing

    def test_vm_constants_match_compute(self):
        assert V.AXIS_ORDER == (H.AXIS_ACQUISITION, H.AXIS_CORRECTNESS, H.AXIS_FRESHNESS, H.AXIS_ONEBRAIN)
        assert (V.SCOPE_STRUCTURAL_ONLY, V.SCOPE_DAILY_TRADING_DAY_ONLY, V.SCOPE_SEGMENT_VALUED_RATIO_ONLY) == (
            H.SCOPE_STRUCTURAL_ONLY, H.SCOPE_DAILY_TRADING_DAY_ONLY, H.ONEBRAIN_SCOPE_SEGMENT_VALUED_RATIO_ONLY)
        assert H.AXIS_ONEBRAIN == V.AXIS_ONEBRAIN


# ══════════════════════════════════════════════════════════════════════
# (g) AST 守衛自檢
# ══════════════════════════════════════════════════════════════════════
def _imported_modules(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0, "禁止相對 import"
            out.append(n.module or "")
    return out


def test_vm_imports_no_compute_data_service_streamlit_clock():
    mods = _imported_modules(ast.parse(VM_PATH.read_text(encoding="utf-8")))
    banned = ("src.compute", "src.data", "src.services", "src.ui", "streamlit", "time", "os", "random",
              "requests", "pathlib", "subprocess", "datetime")
    for m in mods:
        top_ok = m.split(".")[0] in {"__future__", "dataclasses", "enum", "typing", "shared"}
        assert top_ok or m.startswith("src.services.ui2"), f"非允許 import：{m}"
        assert not any(m == b or m.startswith(b + ".") for b in banned if b != "src.services"), m
    assert not [m for m in mods if m.startswith("src.compute") or m.startswith("src.data")]


def test_vm_has_no_clock_or_io_calls():
    tree = ast.parse(VM_PATH.read_text(encoding="utf-8"))
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            f = n.func
            assert not (isinstance(f, ast.Name) and f.id in {"open", "print", "exec", "eval"})
            assert not (isinstance(f, ast.Attribute) and f.attr in {"now", "today", "utcnow", "time"})


def test_ast_check_actually_detects_a_banned_import():
    """守衛自身有牙：注入一個 src.compute import 必須被同一套判定抓到。"""
    mods = _imported_modules(ast.parse("from src.compute.health import four_axis_data_health\n"))
    assert [m for m in mods if m.startswith("src.compute")]

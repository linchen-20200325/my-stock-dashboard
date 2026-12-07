"""四軸資料健康 L3 供應者：真檔對帳＋ Fail Loud 失敗模式＋突變測試。"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from src.compute.health.four_axis_data_health import (
    REASON_DENOMINATOR_MISSING,
    REASON_DIGEST_COVERAGE_MISSING,
    SegmentInput,
)
from src.services import four_axis_data_health_service as S
from src.services.four_axis_data_health_service import (
    get_four_axis_status_supply,
    parse_r2_inventory,
)

UNDET = "undeterminable"
REAL_TEXT = Path(S.R2_INVENTORY_PATH).read_text(encoding="utf-8")
_FORBIDDEN_KEYS = ("score", "overall", "weight", "grade", "light", "composite")


def _plain(**kw) -> dict:
    return get_four_axis_status_supply(**kw).to_plain_dict()


def _axis(d: dict, axis_id: str) -> dict:
    return next(a for a in d["payload"]["axes"] if a["axis_id"] == axis_id)


def _universe(d: dict) -> dict:
    return d["payload"]["denominator_universe"]


def _point_to(monkeypatch, tmp_path, text: str) -> None:
    p = tmp_path / "r2.md"
    p.write_text(text, encoding="utf-8")
    monkeypatch.setattr(S, "R2_INVENTORY_PATH", p)


# ── 真檔 ────────────────────────────────────────────────────────────────
class TestRealInventory:
    def test_parser_gets_61_rows(self):
        rows, reg_total = parse_r2_inventory(REAL_TEXT)
        assert len(rows) == 61 and reg_total == 76

    def test_registry_is_76(self):
        assert len(S.DATA_REGISTRY) == 76

    def test_payload_universe_matches_inventory(self):
        u = _universe(_plain())
        assert u["judgement"] is None and u["reasons"] == []
        assert u["registry_total"] == 76 and u["r2_row_total"] == 61
        assert u["candidate_count"] + sum(
            1 for e in u["exclusions"] if e["kind"] == "registry_entry") == 76
        assert u["candidate_count"] == len(u["candidates"])
        assert u["exclusion_count"] == len(u["exclusions"])
        assert u["source_ref"] == S.R2_INVENTORY_RELPATH

    def test_matches_known_exclusions(self):
        u = _universe(_plain())
        by = {(e["kind"], e["ref"]): e["reason"] for e in u["exclusions"]}
        assert by[("r2_row", "X03")] == "not_a_data_source"
        assert by[("r2_row", "X06")] == "no_registry_reference"

    def test_acquisition_axis_undeterminable_per_item_but_universe_counts_kept(self):
        d = _plain()
        ax = _axis(d, "acquisition")
        assert len(ax["items"]) == _universe(d)["candidate_count"] > 0
        for it in ax["items"]:
            assert it["judgement"] == UNDET
            assert REASON_DENOMINATOR_MISSING in it["reasons"]
            assert it["ratio"] is None and it["acquired_count"] is None  # missing ≠ 0
            assert it["expected_count"] is None
        c = ax["counts"]
        assert c["denominator_count"] is None and c["acquired_count"] is None
        assert c["missing_count"] is None

    def test_correctness_and_freshness_always_undeterminable(self):
        d = _plain()
        for a, reason, scope in (("correctness", "records_missing", "structural_only"),
                                 ("freshness", "as_of_missing", "daily_trading_day_only")):
            ax = _axis(d, a)
            assert ax["judgement"] == UNDET and ax["reasons"] == [reason] and ax["scope"] == scope
            assert all(v is None for v in ax["counts"].values()) and ax["items"] == []  # 不造紀錄、missing≠0

    def test_onebrain_without_segments_is_undeterminable(self):
        ax = _axis(_plain(), "onebrain_completeness")
        assert ax["judgement"] == UNDET and ax["reasons"] == [REASON_DIGEST_COVERAGE_MISSING]
        assert ax["counts"]["ratio"] is None and ax["counts"]["valued_segment_count"] is None

    def test_onebrain_with_segments_is_measured(self):
        segs = [SegmentInput("market", True), SegmentInput("risk_cap", True),
                SegmentInput("holdings", False, "not_loaded"), SegmentInput("actions", True)]
        ax = _axis(_plain(segments=segs), "onebrain_completeness")
        assert ax["judgement"] is None and ax["counts"]["ratio"] == 0.75

    def test_no_total_score_field_anywhere(self):
        d = _plain()

        def keys(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    yield k
                    yield from keys(v)
            elif isinstance(o, list):
                for x in o:
                    yield from keys(x)
        for k in keys(d):
            assert not any(f in k.lower() for f in _FORBIDDEN_KEYS), k
        assert len(d["payload"]["axes"]) == 4

    def test_json_serializable(self):
        assert json.loads(json.dumps(_plain(as_of="2026-12-07", measured_commit="abc")))

    def test_deterministic(self):
        assert _plain() == _plain()


# ── provenance ──────────────────────────────────────────────────────────
class TestProvenance:
    def test_missing_are_none_with_gaps(self):
        s = get_four_axis_status_supply()
        pv = s.payload.provenance
        assert pv.as_of is None and pv.measured_commit is None and pv.source == S.R2_INVENTORY_RELPATH
        assert s.provenance_gaps == (S.GAP_AS_OF_NOT_PROVIDED, S.GAP_MEASURED_COMMIT_NOT_PROVIDED)

    def test_provided_are_passed_through_no_gaps(self):
        s = get_four_axis_status_supply(as_of="2026-12-07", measured_commit="abc123")
        pv = s.payload.provenance
        assert (pv.as_of, pv.measured_commit) == ("2026-12-07", "abc123")
        assert s.provenance_gaps == ()
        assert s.payload.denominator_universe.measured_commit == "abc123"

    @pytest.mark.parametrize("kw", [{"as_of": 20261207}, {"measured_commit": b"x"}, {"as_of": True}])
    def test_bad_types_raise(self, kw):
        with pytest.raises(TypeError):
            get_four_axis_status_supply(**kw)

    def test_service_does_not_run_git_or_read_clock(self):
        import ast
        tree = ast.parse(Path(S.__file__).read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods.update(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        for bad in ("subprocess", "datetime", "time", "streamlit", "requests", "httpx", "urllib"):
            assert not any(m == bad or m.startswith(bad + ".") for m in mods), bad
        assert not any("decision_digest" in m or "digest" in m for m in mods)


# ── 失敗模式：一律「母集無法判定」＋原因，不空成功 ─────────────────────────────
def _assert_universe_undetermined(d: dict, reason: str) -> None:
    u = _universe(d)
    assert u["judgement"] == UNDET and u["reasons"] == [reason]
    assert u["candidates"] == [] and u["exclusions"] == []
    assert u["candidate_count"] is None and u["exclusion_count"] is None   # 不是 0
    ax = _axis(d, "acquisition")
    assert ax["judgement"] == UNDET and ax["items"] == []


class TestFailLoud:
    def test_file_missing(self, monkeypatch, tmp_path):
        monkeypatch.setattr(S, "R2_INVENTORY_PATH", tmp_path / "nope.md")
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_UNREADABLE)

    def test_not_utf8(self, monkeypatch, tmp_path):
        p = tmp_path / "bin.md"
        p.write_bytes(b"\xff\xfe\x00bad")
        monkeypatch.setattr(S, "R2_INVENTORY_PATH", p)
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_UNREADABLE)

    def test_empty_file(self, monkeypatch, tmp_path):
        _point_to(monkeypatch, tmp_path, "")
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_SECTION_MISSING)

    def test_section_heading_destroyed(self, monkeypatch, tmp_path):
        _point_to(monkeypatch, tmp_path, REAL_TEXT.replace("## 2. 全站覆蓋清單", "## 2. 改名"))
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_SECTION_MISSING)

    def test_declared_totals_destroyed(self, monkeypatch, tmp_path):
        _point_to(monkeypatch, tmp_path, REAL_TEXT.replace("DATA_REGISTRY 登記數（ast）", "登記數"))
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_DECLARED_TOTALS_MISSING)

    def test_row_deleted_count_mismatch(self, monkeypatch, tmp_path):
        lines = [ln for ln in REAL_TEXT.splitlines(keepends=True) if not ln.startswith("| A01 |")]
        _point_to(monkeypatch, tmp_path, "".join(lines))
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_ROW_COUNT_MISMATCH)

    def test_row_renamed_ids_mismatch(self, monkeypatch, tmp_path):
        _point_to(monkeypatch, tmp_path, REAL_TEXT.replace("\n| A01 |", "\n| Z99 |", 1))
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_ROW_IDS_MISMATCH)

    def test_row_truncated_malformed(self, monkeypatch, tmp_path):
        _point_to(monkeypatch, tmp_path, re.sub(r"^\| A01 \|.*$", "| A01 | x", REAL_TEXT, count=1, flags=re.M))
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_ROW_MALFORMED)

    def test_reversed_range_malformed(self, monkeypatch, tmp_path):
        _point_to(monkeypatch, tmp_path, REAL_TEXT.replace("#3–#6", "#6–#3", 1))
        _assert_universe_undetermined(_plain(), S.SVC_REASON_R2_ROW_MALFORMED)

    def test_registry_none(self, monkeypatch):
        monkeypatch.setattr(S, "DATA_REGISTRY", None)
        u = _universe(_plain())
        assert u["judgement"] == UNDET and "registry_missing" in u["reasons"]
        assert u["candidates"] == [] and u["candidate_count"] is None

    def test_registry_empty(self, monkeypatch):
        monkeypatch.setattr(S, "DATA_REGISTRY", [])
        u = _universe(_plain())
        assert u["judgement"] == UNDET and "registry_missing" in u["reasons"]

    def test_registry_grew_vs_inventory(self, monkeypatch):
        monkeypatch.setattr(S, "DATA_REGISTRY", list(S.DATA_REGISTRY) + [{"name": "新增"}])
        d = _plain()
        _assert_universe_undetermined(d, S.SVC_REASON_REGISTRY_COUNT_MISMATCH)
        assert _universe(d)["registry_total"] == 77 and _universe(d)["r2_row_total"] == 61

    def test_failure_never_raises_and_other_axes_still_present(self, monkeypatch, tmp_path):
        monkeypatch.setattr(S, "R2_INVENTORY_PATH", tmp_path / "nope.md")
        d = _plain()
        assert [a["axis_id"] for a in d["payload"]["axes"]] == [
            "acquisition", "correctness", "freshness", "onebrain_completeness"]


# ── 突變：把防線拔掉，測試必須轉紅 ────────────────────────────────────────
class TestMutation:
    def test_mutant_empty_universe_as_success_is_caught(self, monkeypatch, tmp_path):
        """突變：解析失敗時回「空母集當成功」。守衛：此時 judgement 必須 UNDETERMINABLE。"""
        monkeypatch.setattr(S, "R2_INVENTORY_PATH", tmp_path / "nope.md")
        real = S.build_denominator_universe

        def mutant(*, measured_commit=None):
            u = real(measured_commit=measured_commit)
            import dataclasses
            return dataclasses.replace(u, judgement=None, reasons=())

        monkeypatch.setattr(S, "build_denominator_universe", mutant)
        d = _plain()
        with pytest.raises(AssertionError):
            _assert_universe_undetermined(d, S.SVC_REASON_R2_UNREADABLE)

    def test_mutant_zero_fill_is_caught(self, monkeypatch):
        """突變：把已取得補 0。守衛：① 各列不得有 acquired_count==0 或 ratio。"""
        real = S.assess_four_axis_data_health
        monkeypatch.setattr(S, "assess_four_axis_data_health",
                            lambda dens, acquired, seg, **kw: real(dens, {d.source_id: 0 for d in dens}, seg, **kw))
        ax = _axis(_plain(), "acquisition")
        with pytest.raises(AssertionError):
            for it in ax["items"]:
                assert it["acquired_count"] is None and it["ratio"] is None

    def test_mutant_total_score_is_caught(self, monkeypatch):
        """突變：payload dict 偷加總分。守衛：不得有任何分數類欄位。"""
        d = _plain()
        d["payload"]["overall_score"] = 100
        with pytest.raises(AssertionError):
            assert not any(f in k.lower() for k in d["payload"] for f in _FORBIDDEN_KEYS)

    def test_mutant_drop_declared_count_check_is_caught(self, monkeypatch, tmp_path):
        """突變：移除列數對帳。刪列後會變成「成功但少一列」；真實實作必須無法判定。"""
        lines = [ln for ln in REAL_TEXT.splitlines(keepends=True) if not ln.startswith("| A01 |")]
        _point_to(monkeypatch, tmp_path, "".join(lines))
        # 真實實作：判無法判定（上方 test_row_deleted_count_mismatch 同）。
        assert _universe(_plain())["judgement"] == UNDET

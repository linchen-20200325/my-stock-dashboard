"""OneBrain Q7 離線切片 —— 資料日戳適配／逐指標日期／保守覆蓋日（GPT #1199 c7574516879 Q7／Q12；AI2 核定計畫）。

範圍（純函式、離線、**零 production caller**；Digest v1／ActionSourceStamp／coverage v1 凍結面不動）：
  1. `action_stamp_to_source_stamp`：`ActionSourceStamp`（as_of: str|None）→ `SourceStamp`（date），缺→None，壞格式→ValueError，
     ⛔ 不補今天／不用 generated_at／不用 read_at。
  2. `build_decision_digest(fact_stamps=…)`：加法、可選的逐指標日期；缺省時與修前**逐位相同**（golden）。
  3. `conservative_as_of`：多輸入段保守覆蓋日＝必要輸入 as_of 的最小值；任一必要缺戳→None。
作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import dataclasses
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from shared.allocation_decision import build_allocation_decision
from shared.decision_digest import MAX_ACTIONS, SCHEMA_VERSION, DataStatus, DecisionDigest
from shared.decision_digest_coverage import COVERAGE_SCHEMA_VERSION
from shared.system_action_contract import ActionSourceStamp
from src.services import decision_digest_assembly as A
from src.services.decision_digest_assembly import action_stamp_to_source_stamp, conservative_as_of
from src.services.decision_digest_builder import FACT_STAMP_KEYS, SourceStamp, build_decision_digest
from tests.test_decision_digest_builder import MACRO_STAMP, NOW, build, fact_map, macro

REPO = Path(__file__).resolve().parents[1]
S = lambda d, src="x": SourceStamp(src, d)                     # noqa: E731


# ═════════════════════ 1. 適配器 ═════════════════════
def test_adapter_none_and_missing_parts_mean_no_stamp():
    assert action_stamp_to_source_stamp(None) is None
    assert action_stamp_to_source_stamp(ActionSourceStamp()) is None
    assert action_stamp_to_source_stamp(ActionSourceStamp(as_of="2026-12-09")) is None       # 缺 source
    assert action_stamp_to_source_stamp(ActionSourceStamp(source="station")) is None         # 缺 as_of


def test_adapter_valid_roundtrip_and_fetched_at_passthrough():
    ft = datetime(2026, 12, 10, 1, 0, tzinfo=timezone.utc)
    st = action_stamp_to_source_stamp(ActionSourceStamp(as_of="2026-12-09", source="station"), fetched_at=ft)
    assert st == SourceStamp("station", date(2026, 12, 9), ft)


@pytest.mark.parametrize("bad", ["2026/12/09", "20261209", "2026-12-9", "2026-13-01", "2026-02-30",
                                 " 2026-12-09", "2026-12-09T00:00:00", "2026-12-09\n"])
def test_adapter_rejects_non_strict_or_unreal_dates_loudly(bad):
    with pytest.raises(ValueError):
        action_stamp_to_source_stamp(ActionSourceStamp(as_of=bad, source="station"))


def test_adapter_rejects_wrong_type_and_naive_fetched_at():
    with pytest.raises(TypeError):
        action_stamp_to_source_stamp("2026-12-09")                                   # type: ignore[arg-type]
    with pytest.raises(ValueError):
        action_stamp_to_source_stamp(ActionSourceStamp(as_of="2026-12-09", source="s"),
                                     fetched_at=datetime(2026, 12, 10))             # naive


def test_adapter_never_fills_today_or_generated_at():
    """負控：缺 as_of 的輸入無論如何都不會長出日期。"""
    for st in (None, ActionSourceStamp(), ActionSourceStamp(source="s")):
        assert action_stamp_to_source_stamp(st, fetched_at=NOW) is None


# ═════════════════════ 3. 保守覆蓋日 ═════════════════════
def test_conservative_as_of_is_min_of_required_and_order_free():
    a, b, c = S(date(2026, 12, 8)), S(date(2026, 12, 10)), S(date(2026, 12, 9))
    assert conservative_as_of({"m": a, "r": b, "h": c}) == date(2026, 12, 8)
    assert conservative_as_of({"h": c, "r": b, "m": a}) == date(2026, 12, 8)


def test_conservative_as_of_missing_required_stamp_fails_closed():
    assert conservative_as_of({"m": S(date(2026, 12, 8)), "h": None}) is None      # 不以其餘日期頂替
    assert conservative_as_of({}) is None
    assert conservative_as_of({"only": None}) is None


def test_conservative_as_of_rejects_wrong_types():
    with pytest.raises(TypeError):
        conservative_as_of({"m": "2026-12-08"})                                      # type: ignore[dict-item]
    with pytest.raises(TypeError):
        conservative_as_of([S(date(2026, 12, 8))])                                   # type: ignore[arg-type]


# ═════════════════════ 2. fact_stamps ═════════════════════
def _alloc():
    return build_allocation_decision(macro())


def _dump(d: DecisionDigest) -> dict:
    return d.to_dict()


@pytest.mark.parametrize("kw", [
    {},
    {"macro_state": macro(), "macro_stamp": MACRO_STAMP},
    {"macro_state": macro(), "macro_stamp": None},
    {"macro_state": macro(is_loaded=False), "macro_stamp": MACRO_STAMP},
    {"macro_state": macro(), "macro_stamp": MACRO_STAMP, "allocation": None},
])
def test_golden_fact_stamps_none_or_empty_is_bit_identical_to_before(kw):
    base = _dump(build(**kw))
    assert _dump(build(fact_stamps=None, **kw)) == base
    assert _dump(build(fact_stamps={}, **kw)) == base


def test_golden_with_allocation_unchanged():
    alloc = _alloc()
    kw = {"macro_state": macro(), "macro_stamp": MACRO_STAMP, "allocation": alloc}
    base = _dump(build(**kw))
    assert _dump(build(fact_stamps=None, **kw)) == base == _dump(build(fact_stamps={}, **kw))


def test_per_fact_dates_override_section_stamp_only_for_named_facts():
    older = SourceStamp("TWII", date(2026, 10, 23))
    d = build(macro_state=macro(), macro_stamp=MACRO_STAMP, fact_stamps={"market.health": older})
    fm = fact_map(d)
    assert fm["market.health"].provenance.as_of == date(2026, 10, 23)
    assert fm["market.health"].provenance.source == "TWII"
    assert fm["market.regime"].provenance.as_of == MACRO_STAMP.as_of          # 其餘沿用 section 戳
    assert fm["market.light"].provenance.as_of == MACRO_STAMP.as_of


def test_per_fact_stamp_can_make_a_fact_usable_without_section_stamp():
    """沒有 section 戳、但該指標有自己的日期 → 該指標可用；其餘仍缺（不連坐、不補）。"""
    d = build(macro_state=macro(), macro_stamp=None, fact_stamps={"market.health": S(date(2026, 10, 23))})
    fm = fact_map(d)
    assert fm["market.health"].status is DataStatus.OK
    assert fm["market.regime"].status is DataStatus.MISSING and fm["market.light"].status is DataStatus.MISSING


def test_per_fact_allocation_dates():
    alloc = _alloc()
    d = build(macro_state=macro(), macro_stamp=MACRO_STAMP, allocation=alloc,
              fact_stamps={"risk_cap.exposure_lo_pct": S(date(2026, 10, 20), "ALLOC")})
    assert d.risk_cap.exposure_lo_pct.provenance.as_of == date(2026, 10, 20)
    assert d.risk_cap.exposure_hi_pct.provenance.as_of == MACRO_STAMP.as_of


@pytest.mark.parametrize("bad", [{"market.nope": S(date(2026, 10, 23))}, {"risk_cap.cap_pct": S(date(2026, 10, 23))},
                                 {"market.health": "2026-10-23"}, {"market.health": None}, ["market.health"]])
def test_bad_fact_stamps_fail_loud(bad):
    with pytest.raises(ValueError):
        build(macro_state=macro(), macro_stamp=MACRO_STAMP, fact_stamps=bad)


def test_pit_guard_still_applies_to_per_fact_dates():
    """逐指標日期也受既有 lookahead 守衛：as_of 晚於 generated_at → Provenance 拒收。"""
    with pytest.raises(ValueError):
        build(macro_state=macro(), macro_stamp=MACRO_STAMP, fact_stamps={"market.health": S(date(2026, 10, 28))})


def test_generated_at_is_never_used_as_a_date():
    d = build(macro_state=macro(), macro_stamp=None)
    assert all(f.provenance.as_of is None for f in d.market.facts)


# ═════════════════════ 凍結面不動 ═════════════════════
def test_frozen_contracts_unchanged():
    assert SCHEMA_VERSION == "decision_digest.v1" and COVERAGE_SCHEMA_VERSION == "digest_coverage.v1"
    assert MAX_ACTIONS == 3
    assert {f.name for f in dataclasses.fields(DecisionDigest)} == {
        "generated_at", "market", "tw_trend", "intl_trend", "valuation", "industry", "holdings", "risk_cap",
        "actions", "ai_participation", "ai_passed_checks", "ai_failed_checks", "schema_version"}
    assert {f.name for f in dataclasses.fields(ActionSourceStamp)} == {"as_of", "source"}
    assert {f.name for f in dataclasses.fields(SourceStamp)} == {"source", "as_of", "fetched_at"}
    assert FACT_STAMP_KEYS == {"market.regime", "market.light", "market.health",
                               "risk_cap.exposure_lo_pct", "risk_cap.exposure_hi_pct"}


# ═════════════════════ 零 production caller（AST）═════════════════════
_NEW_NAMES = {"action_stamp_to_source_stamp", "conservative_as_of", "FACT_STAMP_KEYS", "fact_stamps"}
# AB1B 候選 B：`decision_digest_station_stamp.py` 是 `conservative_as_of` 唯一核准的 L3 消費者（純函式、其自身亦零 production caller，
# 由 tests/test_decision_digest_station_stamp.py::test_no_production_caller 把關）；任何其他來源檔使用這些名字仍會被此守衛擋下。
_DEFINERS = {"src/services/decision_digest_assembly.py", "src/services/decision_digest_builder.py",
             "src/services/decision_digest_station_stamp.py"}


def _production_files():
    for root in ("src", "shared", "scripts", "mcp_server"):
        yield from (REPO / root).rglob("*.py")
    for f in ("app.py", "app_ui2.py"):
        if (REPO / f).exists():
            yield REPO / f


def test_new_names_have_no_production_caller():
    offenders = []
    for p in _production_files():
        rel = p.relative_to(REPO).as_posix()
        if rel in _DEFINERS:
            continue
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            names = set()
            if isinstance(n, ast.Name):
                names.add(n.id)
            elif isinstance(n, ast.Attribute):
                names.add(n.attr)
            elif isinstance(n, ast.keyword) and n.arg:
                names.add(n.arg)
            elif isinstance(n, ast.alias):
                names.add(n.name.split(".")[-1])
            if names & _NEW_NAMES:
                offenders.append((rel, getattr(n, "lineno", 0)))
    assert not offenders, offenders


def test_assembly_new_functions_do_no_io_or_clock():
    src = (REPO / "src/services/decision_digest_assembly.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in ("action_stamp_to_source_stamp", "conservative_as_of"):
        called = {getattr(c.func, "attr", getattr(c.func, "id", "")) for c in ast.walk(fns[name]) if isinstance(c, ast.Call)}
        assert not (called & {"now", "today", "utcnow", "open", "time"}), (name, called)

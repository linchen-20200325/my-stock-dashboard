"""個股研究證據：L0 契約（`shared/ui2_contract/stock_research_evidence.py`）＋ L3 純函式 adapter
（`src/services/stock_research_evidence_adapter.py`）。R23.70～R23.73。

純合成、離線；沒有任何真資料。adapter 以**真的** `build_stock_research_facts`（合成 bars）產生 facts 餵入，
涵蓋根數不足、F1 數值失真、平盤、真 0.0、overheated=False、facts 預設 `price_basis_verified=True` 的對抗輸入。
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
import inspect
import math
import pathlib
import re
from types import MappingProxyType

import numpy as np
import pandas as pd
import pytest

from shared.decision_digest import SCHEMA_VERSION, DecisionDigest
from shared.staleness import STALE_DAYS_DAILY
from shared.ui2_contract import stock_research_evidence as E
from shared.ui2_contract.local_lookup_request import LocalLookupResponse
from shared.ui2_contract.local_lookup_result import TEXT_LIMIT_UNADJUSTED
from shared.ui2_contract.models import VALUE_BEARING_STATES, FieldState as F, JudgementState as J
from shared.ui2_contract.stock_research_evidence import (
    ITEM_KEYS, ITEM_KINDS, ITEM_UNITS, EvidenceItem, StockResearchEvidence,
)
from src.compute.strategy import stock_research_facts as SF
from src.data.stock.stock_latest_ohlcv import SOURCE_FINMIND_STOCK_PRICE
from src.data.stock.stock_local_ohlcv import SOURCE_LOCAL_IMPORT
from src.services import stock_local_lookup_service as L3svc
from src.services import stock_research_evidence_adapter as AD
from src.services.stock_research_evidence_adapter import build_stock_research_evidence
from tests.test_ui2_guards import check_capability_marker_scope, check_vm_purity
from tests.test_ui2_no_second_ai_guard import scan_no_second_ai

ROOT = pathlib.Path(__file__).resolve().parent.parent
L0_SRC = pathlib.Path(E.__file__)
AD_SRC = pathlib.Path(AD.__file__)
L0_REL = "shared/ui2_contract/stock_research_evidence.py"
ASOF = "2026-11-20"
NEEDLE = "SECRET_NEEDLE_9X"
LOCAL = E.SOURCE_LABEL_LOCAL_IMPORT
API = E.SOURCE_LABEL_FINMIND_STOCK_PRICE
FETCHED = dt.datetime(2026, 11, 21, 1, 30, tzinfo=dt.timezone.utc)


# ── 建構小工具 ───────────────────────────────────────────────────────
def _sample(key):
    kind = ITEM_KINDS[key]
    return 1.5 if kind == "float" else ("正常" if kind == "level" else False)


def ok_item(key, status=F.OK, value=None):
    return EvidenceItem(key, _sample(key) if value is None else value, status, None)


def miss_item(key, reason=E.REASON_INSUFFICIENT_BARS):
    return EvidenceItem(key, None, F.MISSING, reason)


def noeval_item(key):
    return EvidenceItem(key, None, F.NOT_EVALUATED, E.REASON_NOT_EVALUATED)


def items_of(maker):
    return tuple(maker(k) for k in ITEM_KEYS)


UNVERIFIED = (E.LIMITATION_UNVERIFIED_DECLARED, E.LIMITATION_EX_RIGHTS_DISTORTION, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY)
VERIFIED = (E.LIMITATION_VERIFIED_UNADJUSTED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY)


def evidence(**kw):
    """預設＝本機匯入、fresh、全有值的合法證據；以 kw 覆寫。"""
    base = dict(symbol="0050", as_of=ASOF, bar_count=260, first_date="2025-11-20", source_label=LOCAL, fetched_at=None,
                price_basis="unadjusted_declared", price_basis_verified=False, source_user_declared=True,
                freshness=F.OK, staleness_days=1, items=items_of(ok_item), support_resistance_bars=20, limitations=UNVERIFIED)
    base.update(kw)
    return StockResearchEvidence(**base)


def api_evidence(**kw):
    base = dict(source_label=API, source_user_declared=False, price_basis="unadjusted", price_basis_verified=True,
                limitations=VERIFIED, fetched_at=FETCHED)
    base.update(kw)
    return evidence(**base)


# ════════════════════════════════════════════════════════════════════
# 1. 固定詞彙／鏡像
# ════════════════════════════════════════════════════════════════════
def test_item_keys_and_vocab_verbatim():
    assert ITEM_KEYS == ("close", "ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "rsi14", "volume_ratio5", "bias20_pct",
                         "support_20d", "resistance_20d", "overextension_level", "overheated")
    assert E.MISSING_REASONS == ("insufficient_bars", "no_variation", "unrepresentable", "unknown", "not_evaluated")
    assert E.MISSING_REASON_SET == frozenset(E.MISSING_REASONS)
    assert E.STATUS_REASONS == {F.MISSING: frozenset({"insufficient_bars", "no_variation", "unrepresentable", "unknown"}),
                                F.NOT_EVALUATED: frozenset({"not_evaluated"})}
    assert E.OVEREXTENSION_LEVELS == frozenset({"正常", "偏熱", "過熱"})
    assert set(ITEM_UNITS) == set(ITEM_KINDS) == set(ITEM_KEYS)
    assert E.SR_BARS_MIN == 5 and E.SR_BARS_MAX == 20
    assert E.SOURCE_LABELS == frozenset({"FinMind:TaiwanStockPrice:raw_http", "本機匯入（使用者提供檔案）"})
    assert E.PRICE_BASES == frozenset({"unadjusted", "unadjusted_declared"})


def test_item_keys_are_existing_facts_fields_and_no_invented_key():
    fields = {f.name for f in dataclasses.fields(SF.StockResearchFacts)}
    direct = {"close", "rsi14", "volume_ratio5", "bias20_pct", "support_20d", "resistance_20d", "overextension_level", "overheated"}
    assert direct <= fields and "ma" in fields and "support_resistance_bars" in fields
    assert set(ITEM_KEYS) == direct | {f"ma_{w}" for w in SF.MA_WINDOWS}                # facts 沒有的 key 不建
    assert not any("volume_shares" in k or "path" in k or "file" in k or "row" in k for k in ITEM_KEYS)


def test_source_labels_equal_the_existing_l1_constants_verbatim():
    assert E.SOURCE_LABEL_FINMIND_STOCK_PRICE == SOURCE_FINMIND_STOCK_PRICE
    assert E.SOURCE_LABEL_LOCAL_IMPORT == SOURCE_LOCAL_IMPORT


def test_status_vocabulary_adds_no_new_enum_member():
    assert {s.value for s in F} == {"ok", "missing", "stale", "unavailable", "not_evaluated"}
    assert {s.value for s in J} == {"undeterminable"}
    assert VALUE_BEARING_STATES == frozenset({F.OK, F.STALE})
    assert E.FRESHNESS_STATES == frozenset({F.OK, F.STALE, J.UNDETERMINABLE})
    assert E.FRESHNESS_FRESH is F.OK and E.FRESHNESS_STALE is F.STALE and E.FRESHNESS_UNDETERMINABLE is J.UNDETERMINABLE
    assert not [n for n, v in vars(E).items() if inspect.isclass(v) and v.__module__ == E.__name__ and hasattr(v, "__members__")]
    assert E.ITEM_STATUSES == frozenset({F.OK, F.STALE, F.MISSING, F.NOT_EVALUATED})


def test_limitation_mirrors_equal_facts_sentences():
    assert E.LIMITATION_VERIFIED_UNADJUSTED == SF.LIMITATION_UNADJUSTED
    assert E.LIMITATION_UNVERIFIED_DECLARED == SF.LIMITATION_UNADJUSTED_DECLARED
    assert E.LIMITATION_EX_RIGHTS_DISTORTION == SF.LIMITATION_EX_RIGHTS_DISTORTION
    assert E.LIMITATION_MA_REFERENCE == SF.LIMITATION_MA_REFERENCE
    assert E.LIMITATION_RSI_FLAT == SF._LIMITATION_RSI_FLAT and E.LIMITATION_OVEREXT_NO_RSI == SF._LIMITATION_OVEREXT_NO_RSI
    assert E.LIMITATION_INSUFFICIENT_PREFIX == SF._LIMITATION_INSUFFICIENT_PREFIX and E.LIMITATION_NUMERIC_PREFIX == SF._LIMITATION_NUMERIC_PREFIX
    assert E.PRICE_BASIS_UNADJUSTED == SF.PRICE_BASIS_UNADJUSTED and E.PRICE_BASIS_UNADJUSTED_DECLARED == SF.PRICE_BASIS_UNADJUSTED_DECLARED
    assert TEXT_LIMIT_UNADJUSTED in E.UNVERIFIED_BASIS_SENTENCES and E.LIMITATION_VERIFIED_UNADJUSTED not in E.UNVERIFIED_BASIS_SENTENCES


# ════════════════════════════════════════════════════════════════════
# 2. EvidenceItem
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("key", ITEM_KEYS)
@pytest.mark.parametrize("status", [F.OK, F.STALE])
def test_item_bearing_positive(key, status):
    it = ok_item(key, status)
    assert it.value is not None and it.missing_reason is None


@pytest.mark.parametrize("key", [k for k in ITEM_KEYS if ITEM_KINDS[k] == "float"])
@pytest.mark.parametrize("v", [0.0, -0.0, -3.5, 1e300, 1e-300])
def test_true_zero_and_extreme_floats_are_valid(key, v):
    it = EvidenceItem(key, v, F.OK, None)
    assert it.value == v and math.copysign(1.0, it.value) == math.copysign(1.0, v)


def test_true_zero_false_and_none_are_three_distinct_things():
    zero = EvidenceItem("volume_ratio5", 0.0, F.OK, None)
    false = EvidenceItem("overheated", False, F.OK, None)
    none = miss_item("overheated", E.REASON_UNKNOWN)
    assert zero.value == 0.0 and false.value is False and none.value is None
    assert len({repr(zero), repr(false), repr(none)}) == 3 and false != none
    for bad in (EvidenceItem, ):
        with pytest.raises(ValueError):
            bad("overheated", False, F.MISSING, E.REASON_UNKNOWN)                  # 缺值不得偽裝成 False
        with pytest.raises(ValueError):
            bad("volume_ratio5", 0.0, F.MISSING, E.REASON_UNKNOWN)                 # 缺值不得偽裝成 0.0


@pytest.mark.parametrize("level", ["正常", "偏熱", "過熱"])
def test_level_values(level):
    assert EvidenceItem("overextension_level", level, F.OK, None).value == level


@pytest.mark.parametrize("key,value,exc", [
    ("close", 1, TypeError), ("close", True, TypeError), ("close", "1.5", TypeError), ("close", None, ValueError),
    ("close", float("nan"), ValueError), ("close", float("inf"), ValueError), ("close", float("-inf"), ValueError),
    ("close", [1.5], TypeError), ("rsi14", np.int64(5), TypeError),
    ("overheated", 1, TypeError), ("overheated", 0, TypeError), ("overheated", "False", TypeError), ("overheated", 0.0, TypeError),
    ("overextension_level", True, TypeError), ("overextension_level", 1.0, TypeError), ("overextension_level", "資料不足", ValueError),
    ("overextension_level", "", ValueError), ("overextension_level", "OVERHEATED", ValueError),
    ("rsi14", "正常", TypeError), ("overheated", "正常", TypeError),
])
def test_item_bearing_value_negative(key, value, exc):
    with pytest.raises(exc):
        EvidenceItem(key, value, F.OK, None)


@pytest.mark.parametrize("kw,exc", [
    (dict(key=5), TypeError), (dict(key="rsi"), ValueError), (dict(key="ma20"), ValueError), (dict(key="volume_shares"), ValueError),
    (dict(key="path"), ValueError), (dict(key=""), ValueError),
    (dict(status="ok"), TypeError), (dict(status=J.UNDETERMINABLE), TypeError), (dict(status=None), TypeError),
    (dict(status=F.UNAVAILABLE), ValueError),
    (dict(missing_reason="insufficient_bars"), ValueError), (dict(missing_reason=5), TypeError),
])
def test_item_field_negative(kw, exc):
    base = dict(key="ma_20", value=1.5, status=F.OK, missing_reason=None)
    base.update(kw)
    with pytest.raises(exc):
        EvidenceItem(**base)


@pytest.mark.parametrize("kw", [
    dict(value=0.0), dict(value=1.5), dict(value=False), dict(value=float("nan")),
    dict(missing_reason=None), dict(missing_reason="nope"), dict(missing_reason=""), dict(missing_reason="not_evaluated"),
    dict(missing_reason="numerically_unstable"), dict(missing_reason="source_unavailable")])
def test_item_missing_negative(kw):
    base = dict(key="ma_20", value=None, status=F.MISSING, missing_reason=E.REASON_INSUFFICIENT_BARS)
    base.update(kw)
    with pytest.raises((TypeError, ValueError)):
        EvidenceItem(**base)


@pytest.mark.parametrize("reason", ["insufficient_bars", "no_variation", "unrepresentable", "unknown"])
def test_item_missing_all_reasons_ok(reason):
    assert miss_item("rsi14", reason).missing_reason == reason


@pytest.mark.parametrize("reason", ["insufficient_bars", "no_variation", "unrepresentable", "unknown", None, "bogus"])
def test_item_not_evaluated_accepts_only_its_reason(reason):
    if reason is None or reason != "not_evaluated":
        with pytest.raises(ValueError):
            EvidenceItem("ma_20", None, F.NOT_EVALUATED, reason)
    assert noeval_item("ma_20").missing_reason == "not_evaluated"
    with pytest.raises(ValueError):
        EvidenceItem("ma_20", None, F.MISSING, "not_evaluated")


def test_item_frozen_fields_order():
    it = ok_item("close")
    with pytest.raises(dataclasses.FrozenInstanceError):
        it.value = 0.0                                                             # type: ignore[misc]
    assert [f.name for f in dataclasses.fields(EvidenceItem)] == ["key", "value", "status", "missing_reason"]
    assert it == ok_item("close") and hash(it) == hash(ok_item("close"))


# ════════════════════════════════════════════════════════════════════
# 3. StockResearchEvidence：形狀、來源、口徑、取得時間
# ════════════════════════════════════════════════════════════════════
def test_evidence_valid_forms_and_field_order():
    assert evidence().is_session_only is True and api_evidence().source_user_declared is False
    assert [f.name for f in dataclasses.fields(StockResearchEvidence)] == [
        "symbol", "as_of", "bar_count", "first_date", "source_label", "fetched_at", "price_basis", "price_basis_verified",
        "source_user_declared", "freshness", "staleness_days", "items", "support_resistance_bars", "limitations", "is_session_only"]
    assert evidence().is_session_only is True


@pytest.mark.parametrize("sym", ["0050", "2330", "00980A", "00631L"])
def test_symbol_verbatim(sym):
    assert evidence(symbol=sym).symbol == sym


@pytest.mark.parametrize("kw,exc", [
    (dict(symbol=50), TypeError), (dict(symbol=None), TypeError), (dict(symbol="50"), ValueError), (dict(symbol=""), ValueError),
    (dict(symbol=" 0050"), ValueError), (dict(symbol="00a0"), ValueError), (dict(symbol="../x"), ValueError),
    (dict(symbol="0050.csv"), ValueError),
    (dict(as_of=20261120), TypeError), (dict(as_of=dt.date(2026, 11, 20)), TypeError), (dict(as_of="2026-13-01"), ValueError),
    (dict(as_of="2026/11/20"), ValueError), (dict(as_of=""), ValueError), (dict(as_of="2026-11-20T00:00:00"), ValueError),
    (dict(first_date=dt.date(2025, 11, 20)), TypeError), (dict(first_date="2025-02-30"), ValueError),
    (dict(first_date="2026-11-21"), ValueError),                                       # 晚於 as_of
    (dict(bar_count=True), TypeError), (dict(bar_count=2.0), TypeError), (dict(bar_count="3"), TypeError),
    (dict(bar_count=0), ValueError), (dict(bar_count=-1), ValueError),
    (dict(source_label=5), TypeError), (dict(source_label="finmind"), ValueError), (dict(source_label="FinMind"), ValueError),
    (dict(source_label="/home/u/a.csv"), ValueError), (dict(source_label="a.csv"), ValueError), (dict(source_label=""), ValueError),
    (dict(source_label=NEEDLE), ValueError), (dict(source_label="本機匯入"), ValueError),
    (dict(source_label="C:\\data\\0050.csv"), ValueError), (dict(source_label=API + "/x"), ValueError),
    (dict(price_basis=5), TypeError), (dict(price_basis="adjusted"), ValueError), (dict(price_basis="unadjusted"), ValueError),
    (dict(price_basis_verified=1), TypeError), (dict(price_basis_verified=None), TypeError),
    (dict(source_user_declared=1), TypeError), (dict(source_user_declared="True"), TypeError),
    (dict(freshness="ok"), TypeError), (dict(freshness=None), TypeError), (dict(freshness=F.MISSING), ValueError),
    (dict(freshness=F.UNAVAILABLE), ValueError), (dict(freshness=F.NOT_EVALUATED), ValueError),
    (dict(is_session_only=False), ValueError), (dict(is_session_only=0), TypeError), (dict(is_session_only=None), TypeError),
    (dict(items=list(items_of(ok_item))), TypeError), (dict(items=()), ValueError), (dict(items=items_of(ok_item)[:-1]), ValueError),
    (dict(items=tuple(reversed(items_of(ok_item)))), ValueError), (dict(items=items_of(ok_item) + (ok_item("close"),)), ValueError),
    (dict(items=("x",) * 13), TypeError),
    (dict(support_resistance_bars=True), TypeError), (dict(support_resistance_bars=4), ValueError),
    (dict(support_resistance_bars=21), ValueError), (dict(support_resistance_bars=20.0), TypeError),
    (dict(support_resistance_bars=None), ValueError),                                  # 支撐壓力有值卻無根數
    (dict(bar_count=10, support_resistance_bars=20), ValueError),
    (dict(limitations=list(UNVERIFIED)), TypeError), (dict(limitations=(5,)), TypeError),
    (dict(limitations=UNVERIFIED + ("買進",)), ValueError), (dict(limitations=UNVERIFIED + ("自由文字",)), ValueError),
    (dict(limitations=UNVERIFIED + (E.LIMITATION_MA_REFERENCE,)), ValueError),         # 重複
    (dict(limitations=UNVERIFIED[:-1]), ValueError),                                    # 缺 session-only 字樣
])
def test_evidence_negative(kw, exc):
    with pytest.raises(exc):
        evidence(**kw)


def test_support_resistance_bars_not_required_when_values_absent():
    items = tuple(miss_item(k) if k in ("support_20d", "resistance_20d") else ok_item(k) for k in ITEM_KEYS)
    assert evidence(items=items, support_resistance_bars=None).support_resistance_bars is None
    assert evidence(items=items, support_resistance_bars=7).support_resistance_bars == 7


# ── 來源與口徑 ───────────────────────────────────────────────────────
@pytest.mark.parametrize("declared,verified", [(True, True)])
def test_user_declared_never_coexists_with_verified(declared, verified):
    with pytest.raises(ValueError):
        evidence(source_user_declared=declared, price_basis_verified=verified, price_basis="unadjusted", limitations=VERIFIED)
    with pytest.raises(ValueError):
        api_evidence(source_user_declared=True)                                          # API 來源不能是使用者聲明


def test_basis_flag_and_price_basis_agree_both_directions():
    with pytest.raises(ValueError):
        evidence(price_basis="unadjusted", price_basis_verified=False)                   # 升格（口徑字串說已驗證）
    with pytest.raises(ValueError):
        api_evidence(price_basis="unadjusted_declared", price_basis_verified=True)       # 旗標說已驗證但口徑字串是聲明
    with pytest.raises(ValueError):
        api_evidence(price_basis="unadjusted", price_basis_verified=False, limitations=UNVERIFIED)


def test_local_source_requires_declared_and_not_verified():
    with pytest.raises(ValueError):
        evidence(source_user_declared=False)                                             # 本機匯入必為使用者聲明
    with pytest.raises(ValueError):
        evidence(price_basis_verified=True, price_basis="unadjusted", limitations=VERIFIED)
    assert evidence().price_basis_verified is False


@pytest.mark.parametrize("label", ["finmind", "FinMind", "FinMind:TaiwanStockPrice", "/home/u/a.csv", "a.csv", NEEDLE, ""])
def test_non_controlled_label_rejected_even_when_other_coupling_would_pass(label):
    with pytest.raises(ValueError):
        api_evidence(source_label=label)                                                     # declared=False：只剩受控集合這道會擋


def test_api_source_may_be_unverified_but_never_declared():
    ev = api_evidence(price_basis="unadjusted_declared", price_basis_verified=False, limitations=UNVERIFIED)
    assert ev.price_basis_verified is False and ev.source_user_declared is False


def test_unverified_basis_limitations_rules():
    with pytest.raises(ValueError):
        evidence(limitations=(E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY))            # 缺「系統未驗證」
    with pytest.raises(ValueError):
        evidence(limitations=UNVERIFIED + (E.LIMITATION_VERIFIED_UNADJUSTED,))                  # 把口徑寫成事實
    assert evidence(limitations=(TEXT_LIMIT_UNADJUSTED, E.LIMITATION_SESSION_ONLY)).price_basis_verified is False
    with pytest.raises(ValueError):
        api_evidence(limitations=VERIFIED + (E.LIMITATION_UNVERIFIED_DECLARED,))                # 已驗證卻帶未驗證句
    with pytest.raises(ValueError):
        api_evidence(limitations=VERIFIED + (TEXT_LIMIT_UNADJUSTED,))


# ── fetched_at ──────────────────────────────────────────────────────
def test_fetched_at_none_means_unknown_and_is_the_only_local_value():
    assert evidence(fetched_at=None).fetched_at is None
    for v in (FETCHED, dt.datetime(2026, 11, 21, 1, 30), "2026-11-21T01:30:00Z", "2026-11-21", ASOF, 0, True):
        with pytest.raises((TypeError, ValueError)):
            evidence(fetched_at=v)


def test_api_fetched_at_must_be_aware_datetime_or_none():
    assert api_evidence(fetched_at=None).fetched_at is None and api_evidence().fetched_at == FETCHED
    for v in (dt.datetime(2026, 11, 21, 1, 30), "2026-11-21T01:30:00Z", dt.date(2026, 11, 21), 5):
        with pytest.raises((TypeError, ValueError)):
            api_evidence(fetched_at=v)


def test_as_of_may_not_be_later_than_fetched_at():
    assert api_evidence(fetched_at=dt.datetime(2026, 11, 20, 20, 0, tzinfo=dt.timezone.utc)).as_of == ASOF
    with pytest.raises(ValueError):
        api_evidence(fetched_at=dt.datetime(2026, 11, 18, 1, 30, tzinfo=dt.timezone.utc))


# ── 新鮮度三態 ───────────────────────────────────────────────────────
@pytest.mark.parametrize("days,fresh", [(None, J.UNDETERMINABLE), (0, F.OK), (1, F.OK), (STALE_DAYS_DAILY, F.OK),
                                        (STALE_DAYS_DAILY + 1, F.STALE), (30, F.STALE)])
def test_freshness_must_match_staleness_days(days, fresh):
    items = items_of(noeval_item) if fresh is J.UNDETERMINABLE else items_of(lambda k: ok_item(k, F.OK if fresh is F.OK else F.STALE))
    assert evidence(freshness=fresh, staleness_days=days, items=items).freshness is fresh
    for other in E.FRESHNESS_STATES - {fresh}:
        with pytest.raises(ValueError):
            evidence(freshness=other, staleness_days=days, items=items)


def test_threshold_is_the_existing_ssot():
    assert STALE_DAYS_DAILY == 7
    src = L0_SRC.read_text(encoding="utf-8")
    assert "STALE_DAYS_DAILY" in src
    for path in (L0_SRC, AD_SRC):                                                           # 只看程式碼（AST），不看 docstring
        for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Compare):
                assert not [c for c in [n.left, *n.comparators] if isinstance(c, ast.Constant) and c.value == 7], path.name


@pytest.mark.parametrize("days", [True, False, 1.0, "3", -1, -100])
def test_staleness_days_type_and_range(days):
    with pytest.raises((TypeError, ValueError)):
        evidence(staleness_days=days)


def test_stale_is_not_fresh_no_ok_items_allowed():
    ev = evidence(freshness=F.STALE, staleness_days=30, items=items_of(lambda k: ok_item(k, F.STALE)))
    assert ev.freshness is F.STALE
    mixed = tuple(ok_item(k, F.OK if k == "close" else F.STALE) for k in ITEM_KEYS)
    with pytest.raises(ValueError):
        evidence(freshness=F.STALE, staleness_days=30, items=mixed)
    with pytest.raises(ValueError):
        evidence(freshness=F.STALE, staleness_days=30, items=items_of(ok_item))               # 過期卻標 ok


def test_fresh_forbids_stale_items():
    with pytest.raises(ValueError):
        evidence(items=items_of(lambda k: ok_item(k, F.STALE)))


def test_undeterminable_is_not_fresh_and_has_no_value_bearing_items():
    ev = evidence(freshness=J.UNDETERMINABLE, staleness_days=None, items=items_of(noeval_item))
    assert ev.freshness is J.UNDETERMINABLE and not [i for i in ev.items if i.status in VALUE_BEARING_STATES]
    for st in (F.OK, F.STALE):
        with pytest.raises(ValueError):
            evidence(freshness=J.UNDETERMINABLE, staleness_days=None, items=items_of(lambda k: ok_item(k, st)))
    with pytest.raises(ValueError):
        evidence(freshness=F.OK, staleness_days=None)                                         # None 不得當 fresh
    with pytest.raises(ValueError):
        evidence(freshness=F.STALE, staleness_days=None, items=items_of(lambda k: ok_item(k, F.STALE)))


def test_not_evaluated_items_only_when_undeterminable():
    with pytest.raises(ValueError):
        evidence(items=tuple(noeval_item(k) if k == "close" else ok_item(k) for k in ITEM_KEYS))
    mixed = tuple(miss_item(k) if k == "rsi14" else noeval_item(k) for k in ITEM_KEYS)
    assert evidence(freshness=J.UNDETERMINABLE, staleness_days=None, items=mixed, support_resistance_bars=None)


# ── limitations ─────────────────────────────────────────────────────
@pytest.mark.parametrize("s", [
    "下列指標根數不足而無法計算：MA60、MA120、MA240。", "下列指標根數不足而無法計算：RSI14。",
    "下列指標因數值超出可穩定計算的範圍而不予輸出：收盤價、MA20。", "支撐與壓力實際僅涵蓋 7 根日K，少於標準 20 根。",
    E.LIMITATION_RSI_FLAT, E.LIMITATION_OVEREXT_NO_RSI])
def test_facts_style_sentences_allowed(s):
    assert E.limitation_allowed(s) and evidence(limitations=UNVERIFIED + (s,)).limitations[-1] == s


@pytest.mark.parametrize("s", [
    "", " ", "買進", "建議買進 0050", "偏多", "下列指標根數不足而無法計算：MA7。", "下列指標根數不足而無法計算：MA20、",
    "下列指標根數不足而無法計算：MA20。\n", "支撐與壓力實際僅涵蓋 123 根日K，少於標準 20 根。", "價格為未調整原始價",
    "/tmp/a.csv", NEEDLE, 5, None])
def test_free_text_sentences_rejected(s):
    assert not E.limitation_allowed(s)


# ── frozen／repr／訊息 ───────────────────────────────────────────────
def test_frozen_and_hashable():
    ev = evidence()
    with pytest.raises(dataclasses.FrozenInstanceError):
        ev.freshness = F.STALE                                                               # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        ev.is_session_only = False                                                           # type: ignore[misc]
    with pytest.raises(AttributeError):
        ev.items.append(1)                                                                   # type: ignore[attr-defined]
    assert evidence() == evidence() and hash(evidence()) == hash(evidence())


def test_error_messages_never_echo_input():
    calls = [
        lambda: evidence(symbol=NEEDLE), lambda: evidence(as_of=NEEDLE), lambda: evidence(first_date=NEEDLE),
        lambda: evidence(source_label=NEEDLE), lambda: evidence(source_label="/home/SECRET/" + NEEDLE + ".csv"),
        lambda: evidence(price_basis=NEEDLE), lambda: evidence(limitations=UNVERIFIED + (NEEDLE,)),
        lambda: evidence(freshness=NEEDLE), lambda: evidence(items=(NEEDLE,) * 13), lambda: evidence(bar_count=NEEDLE),
        lambda: evidence(staleness_days=NEEDLE), lambda: evidence(fetched_at=NEEDLE),
        lambda: EvidenceItem(NEEDLE, 1.0, F.OK, None), lambda: EvidenceItem("close", NEEDLE, F.OK, None),
        lambda: EvidenceItem("close", 1.0, F.OK, NEEDLE), lambda: EvidenceItem("close", None, F.MISSING, NEEDLE),
        lambda: EvidenceItem("overextension_level", NEEDLE, F.OK, None), lambda: EvidenceItem("close", 123456.789, F.MISSING, "x"),
    ]
    for c in calls:
        with pytest.raises((TypeError, ValueError)) as ei:
            c()
        assert NEEDLE not in str(ei.value) and "123456" not in str(ei.value) and "/home" not in str(ei.value), str(ei.value)


def test_repr_contains_no_path_or_raw_markers():
    text = repr(evidence()) + str(evidence())
    for bad in (".csv", "stock_id", "open,high", "volume_shares", "/home", "C:\\"):
        assert bad not in text, bad


# ════════════════════════════════════════════════════════════════════
# 4. adapter：以真 facts 驗證
# ════════════════════════════════════════════════════════════════════
def _bars(n, *, price=lambda i: 100.0 + i, volume=lambda i: 1000.0 + i, end="2026-11-20"):
    idx = pd.date_range(end=end, periods=n, freq="D")
    close = np.array([price(i) for i in range(n)], dtype="float64")
    return pd.DataFrame({"open": close * 0.999, "high": close * 1.001, "low": close * 0.998, "close": close,
                         "volume": np.array([volume(i) for i in range(n)], dtype="float64")}, index=idx)


def facts_of(n=30, *, verified=False, **kw):
    return SF.build_stock_research_facts(_bars(n, **kw), as_of="2026-11-20", basis_verified=verified)


def build(facts, **kw):
    base = dict(symbol="0050", source_label=LOCAL, staleness_days=1, fetched_at=None, source_user_declared=True)
    base.update(kw)
    return build_stock_research_evidence(facts, **base)


def by(ev):
    return {i.key: i for i in ev.items}


def test_adapter_signature_is_locked_and_has_no_basis_parameter():
    sig = inspect.signature(build_stock_research_evidence)
    assert list(sig.parameters) == ["facts", "symbol", "source_label", "staleness_days", "fetched_at", "source_user_declared"]
    assert [p.kind.name for p in sig.parameters.values()] == ["POSITIONAL_OR_KEYWORD"] + ["KEYWORD_ONLY"] * 5
    assert all(p.default is inspect.Parameter.empty for p in sig.parameters.values())            # 無預設值（不會悄悄走預設）
    assert not [n for n in sig.parameters if "basis" in n or "verified" in n]


@pytest.mark.parametrize("n", [1, 4, 5, 6, 14, 15, 20, 21, 30, 59, 60, 119, 120, 239, 240, 260])
def test_adapter_maps_real_facts_for_every_bar_count(n):
    f = facts_of(n)
    ev = build(f)
    d = by(ev)
    assert ev.bar_count == n and ev.as_of == "2026-11-20" and ev.first_date == f.first_date.isoformat()
    assert ev.price_basis_verified is False and ev.price_basis == "unadjusted_declared" and ev.source_user_declared is True
    assert ev.limitations == tuple(f.limitations) + (E.LIMITATION_SESSION_ONLY,)
    assert ev.freshness is F.OK and ev.staleness_days == 1 and ev.support_resistance_bars == f.support_resistance_bars
    for w in SF.MA_WINDOWS:
        it = d[f"ma_{w}"]
        assert (it.status is F.OK) == (n >= w)
        if n < w:
            assert it.value is None and it.missing_reason == "insufficient_bars"
        else:
            assert it.value == f.ma[w]
    assert (d["rsi14"].status is F.OK) == (n >= SF.MIN_BARS_RSI) and (d["volume_ratio5"].status is F.OK) == (n >= SF.MIN_BARS_VOLUME_RATIO)
    assert (d["bias20_pct"].status is F.OK) == (n >= SF.MIN_BARS_OVEREXT)
    assert (d["support_20d"].status is F.OK) == (n >= SF.SR_MIN_BARS)
    for k in ("rsi14", "volume_ratio5", "bias20_pct", "support_20d", "resistance_20d", "overextension_level", "overheated"):
        if d[k].status is not F.OK:
            assert d[k].missing_reason == "insufficient_bars" and d[k].value is None
    assert d["close"].value == f.close and d["close"].status is F.OK


def test_adapter_values_equal_facts_and_use_python_floats():
    f = facts_of(260)
    ev = build(f)
    for it in ev.items:
        if ITEM_KINDS[it.key] == "float":
            assert type(it.value) is float
    d = by(ev)
    assert (d["rsi14"].value, d["volume_ratio5"].value, d["bias20_pct"].value, d["support_20d"].value, d["resistance_20d"].value) == (
        f.rsi14, f.volume_ratio5, f.bias20_pct, f.support_20d, f.resistance_20d)
    assert d["overextension_level"].value == f.overextension_level and d["overheated"].value is f.overheated


def test_adapter_true_zero_false_and_none_stay_distinct():
    flat = build(facts_of(30, price=lambda i: 100.0))                       # 平盤：bias=0.0 合法；RSI 無定義→None
    d = by(flat)
    assert d["bias20_pct"].status is F.OK and d["bias20_pct"].value == 0.0 and d["bias20_pct"].missing_reason is None
    assert d["rsi14"].status is F.MISSING and d["rsi14"].value is None and d["rsi14"].missing_reason == "unknown"
    assert d["overheated"].status is F.MISSING and d["overheated"].value is None                 # None 不被當成 False
    calm = by(build(facts_of(260, price=lambda i: 100.0 + (i % 3) * 0.01)))
    assert calm["overheated"].status is F.OK and calm["overheated"].value is False             # False ≠ None
    assert d["bias20_pct"] != d["rsi14"]


def test_adapter_zero_volume_ratio_is_missing_unknown_not_zero():
    d = by(build(facts_of(30, volume=lambda i: 0.0)))
    assert d["volume_ratio5"].status is F.MISSING and d["volume_ratio5"].value is None and d["volume_ratio5"].missing_reason == "unknown"


def test_adapter_f1_numeric_unstable_is_missing_unknown_never_a_false_zero():
    d = by(build(facts_of(30, volume=lambda i: 1.7e308)))
    vr = d["volume_ratio5"]
    assert vr.status is F.MISSING and vr.value is None and vr.missing_reason == "unknown"
    tiny = build(facts_of(30, price=lambda i: 1e-300 * (1 + i)))
    for it in tiny.items:
        if ITEM_KINDS[it.key] == "float" and it.value is not None:
            assert it.value > 0.0 or it.key in ("bias20_pct", "rsi14", "volume_ratio5")


def test_adapter_reason_is_structural_not_parsed_from_limitation_strings():
    f = facts_of(30)                                                       # ma_240 因根數不足為 None
    base = build(f)
    other_lims = (E.LIMITATION_UNVERIFIED_DECLARED, "下列指標因數值超出可穩定計算的範圍而不予輸出：MA240、收盤價、量比5。",
                  "下列指標根數不足而無法計算：RSI14、量比5。", E.LIMITATION_MA_REFERENCE)
    f2 = dataclasses.replace(f, limitations=other_lims)
    again = build(f2)
    assert [(i.key, i.value, i.status, i.missing_reason) for i in again.items] == [(i.key, i.value, i.status, i.missing_reason) for i in base.items]
    assert by(again)["ma_240"].missing_reason == "insufficient_bars"       # 由 bar_count 判斷，與句子無關
    # 句子說「根數不足：MA20」但 bar_count 足夠且值為 None → unknown（不信句子）
    f3 = dataclasses.replace(facts_of(260), ma=MappingProxyType({**facts_of(260).ma, 20: None}),
                             limitations=(E.LIMITATION_UNVERIFIED_DECLARED, "下列指標根數不足而無法計算：MA20。"))
    assert by(build(f3))["ma_20"].missing_reason == "unknown"


def test_adapter_never_emits_unprovable_reasons():
    seen = set()
    for n in (1, 5, 15, 21, 60, 240, 260):
        for kw in ({}, {"price": lambda i: 100.0}, {"volume": lambda i: 0.0}, {"volume": lambda i: 1.7e308}):
            for it in build(facts_of(n, **kw)).items:
                seen.add(it.missing_reason)
    assert seen <= {None, "insufficient_bars", "unknown"} and "no_variation" not in seen and "unrepresentable" not in seen


# ── 新鮮度 ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("days,fresh,status", [(0, F.OK, F.OK), (7, F.OK, F.OK), (8, F.STALE, F.STALE), (40, F.STALE, F.STALE)])
def test_adapter_freshness_from_staleness_days_and_ssot(days, fresh, status):
    ev = build(facts_of(260), staleness_days=days)
    assert ev.freshness is fresh and ev.staleness_days == days
    assert all(i.status in (status, F.MISSING) for i in ev.items) and any(i.status is status for i in ev.items)


def test_adapter_none_days_is_undeterminable_and_drops_values_to_not_evaluated():
    f = facts_of(30)
    ev = build(f, staleness_days=None)
    assert ev.freshness is J.UNDETERMINABLE and ev.staleness_days is None
    d = by(ev)
    assert not [i for i in ev.items if i.status in VALUE_BEARING_STATES]
    assert d["close"].status is F.NOT_EVALUATED and d["close"].missing_reason == "not_evaluated" and d["close"].value is None
    assert d["ma_240"].status is F.MISSING and d["ma_240"].missing_reason == "insufficient_bars"       # 真缺值仍是缺值
    assert F.OK not in {i.status for i in ev.items}                                                     # 不當 fresh


@pytest.mark.parametrize("days", [True, False, 1.0, "3", -1])
def test_adapter_rejects_bad_staleness_days(days):
    with pytest.raises((TypeError, ValueError)):
        build(facts_of(30), staleness_days=days)


# ── 口徑不得升格（含 facts 預設 True 的對抗輸入）─────────────────────────
def test_adapter_user_declared_with_verified_facts_fails_closed():
    f_default_true = facts_of(30, verified=True)                               # 等同「漏傳旗標」得到的預設 True
    assert f_default_true.price_basis_verified is True
    with pytest.raises(ValueError):
        build(f_default_true, source_user_declared=True)
    positional = SF.StockResearchFacts(f_default_true.as_of, 30, f_default_true.first_date, "unadjusted", 1.0,
                                       MappingProxyType({5: None, 20: None, 60: None, 120: None, 240: None}), None, None, None,
                                       None, None, None, None, None, (E.LIMITATION_VERIFIED_UNADJUSTED, E.LIMITATION_MA_REFERENCE))
    assert positional.price_basis_verified is True                              # 位置式建構漏傳旗標＝預設 True
    with pytest.raises(ValueError):
        build(positional, source_user_declared=True)


def test_adapter_reads_the_real_flag_and_never_upgrades():
    unver = build(facts_of(30, verified=False))
    assert unver.price_basis_verified is False and unver.price_basis == "unadjusted_declared"
    assert E.LIMITATION_VERIFIED_UNADJUSTED not in unver.limitations
    assert set(unver.limitations) & E.UNVERIFIED_BASIS_SENTENCES
    ver = build(facts_of(30, verified=True), source_label=API, source_user_declared=False, fetched_at=FETCHED)
    assert ver.price_basis_verified is True and not set(ver.limitations) & E.UNVERIFIED_BASIS_SENTENCES


def test_adapter_missing_or_nonbool_flag_fails_closed_never_defaults_true():
    f = facts_of(30)
    for bad in (None, 1, 0, "False", np.bool_(False)):
        broken = type("F", (), {})()                                              # 非 facts 型別
        with pytest.raises(TypeError):
            build(broken)                                                         # type: ignore[arg-type]
        hacked = dataclasses.replace(f)
        object.__setattr__(hacked, "price_basis_verified", bad)                   # 以繞過 frozen 的方式塞壞值
        with pytest.raises(TypeError):
            build(hacked)
    absent = dataclasses.replace(f)
    object.__delattr__(absent, "price_basis_verified")
    # 缺欄位時 dataclass 類別預設仍會讓 getattr 取得 True：必須由 L0 契約（declared＋verified）擋下
    with pytest.raises(ValueError):
        build(absent, source_user_declared=True)


def test_adapter_missing_flag_attribute_fails_closed_not_default_true(monkeypatch):
    f = facts_of(30, verified=True)
    object.__delattr__(f, "price_basis_verified")
    monkeypatch.delattr(SF.StockResearchFacts, "price_basis_verified", raising=False)       # 連類別預設也移除＝真的缺欄位
    assert getattr(f, "price_basis_verified", None) is None
    with pytest.raises(TypeError):
        build(f, source_label=API, source_user_declared=False, fetched_at=FETCHED)           # 缺旗標不得被當成已驗證


def test_adapter_requires_normalized_symbol_and_does_not_rewrite_it():
    f = facts_of(30)
    assert build(f, symbol="00980A").symbol == "00980A"
    with pytest.raises(ValueError):
        build(f, symbol="00980a")                                                            # 不替呼叫端改寫代號


def test_adapter_source_label_must_be_controlled():
    f = facts_of(30)
    for bad in (NEEDLE, "/home/u/a.csv", "a.csv", "FinMind", "", None, 5, SOURCE_LOCAL_IMPORT + " "):
        with pytest.raises((TypeError, ValueError)):
            build(f, source_label=bad)
    assert build(f, source_label=LOCAL).source_label == SOURCE_LOCAL_IMPORT
    assert build(facts_of(30, verified=True), source_label=API, source_user_declared=False, fetched_at=FETCHED).source_label == SOURCE_FINMIND_STOCK_PRICE


def test_adapter_fetched_at_is_passed_through_and_local_must_be_none():
    f = facts_of(30)
    assert build(f).fetched_at is None
    with pytest.raises(ValueError):
        build(f, fetched_at=FETCHED)                                              # 本機匯入不得帶取得時間
    ev = build(facts_of(30, verified=True), source_label=API, source_user_declared=False, fetched_at=FETCHED)
    assert ev.fetched_at == FETCHED and ev.as_of == "2026-11-20"                   # as_of 沒被 fetched_at 取代


def test_adapter_type_errors_and_fixed_messages():
    f = facts_of(30)
    with pytest.raises(TypeError):
        build_stock_research_evidence({"close": 1}, symbol="0050", source_label=LOCAL, staleness_days=1, fetched_at=None,
                                      source_user_declared=True)                  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        build(f, source_user_declared=1)                                          # type: ignore[arg-type]
    with pytest.raises(TypeError):
        build(f, source_user_declared="True")                                     # type: ignore[arg-type]
    for call in (lambda: build(f, symbol=NEEDLE), lambda: build(f, source_label=NEEDLE), lambda: build(f, staleness_days=NEEDLE),
                 lambda: build(f, fetched_at=NEEDLE), lambda: build(f, source_user_declared=NEEDLE)):
        with pytest.raises((TypeError, ValueError)) as ei:
            call()
        assert NEEDLE not in str(ei.value)


def test_adapter_is_pure_does_not_mutate_facts_and_same_in_same_out():
    f = facts_of(260)
    before = (f, tuple(f.ma.items()), f.limitations)
    a, b = build(f), build(f)
    assert a == b and hash(a) == hash(b)
    assert (f, tuple(f.ma.items()), f.limitations) == before and isinstance(f.ma, MappingProxyType)
    with pytest.raises(TypeError):
        f.ma[5] = 1.0                                                               # type: ignore[index]


def test_adapter_output_never_contains_path_filename_or_raw_markers():
    ev = build(facts_of(260))
    blob = repr(ev) + str(ev) + " ".join(ev.limitations)
    for bad in (".csv", "/home", "stock_id", "volume_shares", "C:\\"):
        assert bad not in blob


def test_evidence_has_no_score_advice_or_directional_fields_or_wording():
    fields = {f.name for cls in (EvidenceItem, StockResearchEvidence) for f in dataclasses.fields(cls)}
    assert not fields & {"score", "rating", "signal", "advice", "action", "recommendation", "path", "filename", "rows", "raw",
                         "volume_shares", "basis_verified"}
    for src in (L0_SRC, AD_SRC):
        tree = ast.parse(src.read_text(encoding="utf-8"))
        doc_ids = {id(n.body[0].value) for n in ast.walk(tree)
                   if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)
                   and isinstance(n.body[0].value, ast.Constant)}
        consts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc_ids]
        for c in consts:
            for w in ("買進", "賣出", "加碼", "減碼", "全出", "偏多", "偏空", "看多", "看空", "建議", "評分", "分數", "信心", "目標價", "停損"):
                assert w not in c, (w, c)


# ════════════════════════════════════════════════════════════════════
# 5. 純度／守衛／凍結面
# ════════════════════════════════════════════════════════════════════
def _imports(src):
    mods = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0
            mods.add(n.module or "")
    return mods


def test_l0_module_purity_and_scope_guards():
    src = L0_SRC.read_text(encoding="utf-8")
    assert check_vm_purity(src) == [] and check_capability_marker_scope(src, L0_REL) == [] and scan_no_second_ai(src) == []
    mods = _imports(src)
    assert {m.split(".")[0] for m in mods} <= {"__future__", "datetime", "dataclasses", "math", "re", "typing", "shared"}, mods
    assert all(m.startswith("shared.") or m in {"__future__", "datetime", "dataclasses", "math", "re", "typing"} for m in mods), mods
    assert not {m.split(".")[0] for m in mods} & {"streamlit", "os", "pathlib", "time", "socket", "requests", "src", "pandas", "numpy",
                                                   "subprocess", "json", "csv", "io", "logging", "random", "urllib", "http"}
    names = {n.id for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Name)}
    assert not names & {"open", "exec", "eval", "__import__", "print", "input", "getattr", "setattr", "globals"}
    assert "session_state" not in src and not [m for m in mods if "decision_digest" in m or "onebrain" in m]
    clock = [n.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Attribute) and n.attr in {"now", "utcnow", "today", "time"}]
    assert clock == []                                                                      # L0 不讀時鐘


def test_adapter_module_purity():
    src = AD_SRC.read_text(encoding="utf-8")
    assert scan_no_second_ai(src) == []
    mods = _imports(src)
    assert mods <= {"__future__", "datetime", "shared.staleness", "shared.ui2_contract.stock_research_evidence",
                    "shared.ui2_contract.models", "src.compute.strategy.stock_research_facts"}, mods
    assert not {m.split(".")[0] for m in mods} & {"streamlit", "os", "pathlib", "time", "socket", "requests", "pandas", "numpy",
                                                   "subprocess", "json", "csv", "io", "logging", "random", "urllib", "http"}
    tree = ast.parse(src)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert not names & {"open", "exec", "eval", "__import__", "print", "input", "globals", "setattr"}
    assert "session_state" not in src
    assert [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in {"now", "utcnow", "today", "time"}] == []
    kw = [k.arg for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords]
    assert "basis_verified" not in kw                                                       # adapter 不呼叫任何帶 basis_verified 的函式
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.keyword) and n.arg == "price_basis_verified"
                and isinstance(n.value, ast.Constant)]                                       # 口徑旗標不得以常數傳入


def test_digest_v1_surface_is_frozen():
    assert SCHEMA_VERSION == "decision_digest.v1"
    assert {f.name for f in dataclasses.fields(DecisionDigest)} == {
        "generated_at", "market", "tw_trend", "intl_trend", "valuation", "industry", "holdings", "risk_cap",
        "actions", "ai_participation", "ai_passed_checks", "ai_failed_checks", "schema_version"}


def test_public_response_and_run_local_lookup_surface_unchanged_and_no_ui_or_session_reference():
    assert [f.name for f in dataclasses.fields(LocalLookupResponse)] == ["op", "ok", "reason_code", "filenames", "vm"]
    assert list(inspect.signature(L3svc.run_local_lookup).parameters) == ["request", "environ", "now", "repo_root", "cwd", "os_name"]
    for rel in ("src/services/stock_local_lookup_service.py", "app_ui2.py", "src/ui2/views/target.py", "src/ui2/shell/app.py"):
        assert "stock_research_evidence" not in (ROOT / rel).read_text(encoding="utf-8"), rel
    for p in (ROOT / "src" / "ui2").rglob("*.py"):
        assert "stock_research_evidence" not in p.read_text(encoding="utf-8"), p

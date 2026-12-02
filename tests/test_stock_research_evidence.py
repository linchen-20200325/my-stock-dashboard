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
from src.data.stock.twse_daily_ohlcv import SOURCE_LABEL as SOURCE_TWSE_DAILY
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
TWSE = E.SOURCE_LABEL_TWSE_DAILY_11549
LOCAL_TWSE = E.SOURCE_LABEL_LOCAL_TWSE_DAILY_11549          # #1199 R23.123 具名核准：使用者提交的 11549 本機檔
FM_LOCAL = E.SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT              # #1199 R23.136 具名核准：本機免費 FinMind 帳號取得（P F7）
FETCHED = dt.datetime(2026, 11, 21, 1, 30, tzinfo=dt.timezone.utc)
FETCHED_TPE = dt.datetime(2026, 11, 21, 9, 30, tzinfo=dt.timezone(dt.timedelta(hours=8)))      # 同一時刻的台北時區表示（R23.136：FinMind 路徑傳台北時間）


@pytest.fixture(autouse=True)
def _gate_open_for_invariant_tests(request, monkeypatch):
    """核准組合表（R23.78）只放行兩個（本機匯入／FinMind unverified）。除了專測閘本身的 `TestSourceBasisGate`，其餘測試要驗的是
    其他不變式（新鮮度、fetched_at、口徑旗標一致性…），故在測試內暫時放行所有組合，使那些不變式不會被閘「連帶蓋過」而失去牙齒。"""
    if request.cls is not None and request.cls.__name__ in ("TestSourceBasisGate", "TestLocal11549Approval",
                                                                  "TestFinmindLocalAccountApproval"):
        return
    monkeypatch.setattr(E, "APPROVED_SOURCE_BASIS_COMBOS", frozenset(
        (lab, d, v, pb) for lab in (API, TWSE, LOCAL) for d in (True, False) for v in (True, False) for pb in E.PRICE_BASES))   # 全放行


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
UNV_NEUTRAL = (E.LIMITATION_BASIS_UNVERIFIED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY)


def evidence(**kw):
    """預設＝本機匯入、fresh、全有值的合法證據；以 kw 覆寫。"""
    base = dict(symbol="0050", as_of=ASOF, bar_count=260, first_date="2025-11-20", source_label=LOCAL, fetched_at=None,
                price_basis="unadjusted_declared", price_basis_verified=False, source_user_declared=True,
                freshness=F.OK, staleness_days=1, items=items_of(ok_item), support_resistance_bars=20, limitations=UNVERIFIED)
    base.update(kw)
    return StockResearchEvidence(**base)


def api_evidence(**kw):
    """核准的 FinMind 離線候選組合：declared=False、verified=False、price_basis='unverified'（中性口徑句）。"""
    base = dict(source_label=API, source_user_declared=False, price_basis="unverified", price_basis_verified=False,
                limitations=UNV_NEUTRAL, fetched_at=FETCHED)
    base.update(kw)
    return evidence(**base)


def api_verified_evidence(**kw):
    """已驗證口徑的 FinMind 組合（核准表不收；僅在閘全放行的測試內用來驗其他不變式）。"""
    base = dict(price_basis="unadjusted", price_basis_verified=True, limitations=VERIFIED)
    base.update(kw)
    return api_evidence(**base)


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
    assert E.SOURCE_LABELS == frozenset({"FinMind:TaiwanStockPrice:raw_http", "本機匯入（使用者提供檔案）",
                                         "證交所（TWSE）上市個股日成交資訊｜資料集 11549｜OGDL 第1版",
                                         "使用者提交檔｜證交所上市個股日成交資訊（資料集 11549）｜授權 OGDL 第1版｜官方下載路徑未驗證",
                                         "FinMind 資料集 TaiwanStockPrice（您的帳號取得）"})                    # R23.136：第五個具名核准顯示值（舊 FinMind 標籤保留）
    assert E.PRICE_BASES == frozenset({"unadjusted", "unadjusted_declared", "unverified"})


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


def test_new_basis_constants_mirror_facts_verbatim():
    assert E.PRICE_BASIS_UNVERIFIED == SF.PRICE_BASIS_UNVERIFIED == "unverified"
    assert E.LIMITATION_BASIS_UNVERIFIED == SF.LIMITATION_BASIS_UNVERIFIED == "價格口徑尚未經系統驗證；除權息日前後指標可能失真。"
    assert E.LIMITATION_SESSION_ONLY == SF.LIMITATION_EVIDENCE_NOT_PERSISTED == "此研究證據僅供本次查詢使用，不跨 session 保存。"
    assert E.PRICE_BASES == frozenset({SF.PRICE_BASIS_UNADJUSTED, SF.PRICE_BASIS_UNADJUSTED_DECLARED, SF.PRICE_BASIS_UNVERIFIED})
    assert E.LIMITATION_BASIS_UNVERIFIED in E.UNVERIFIED_BASIS_SENTENCES and E.LIMITATION_BASIS_UNVERIFIED in E.FIXED_LIMITATIONS
    assert E.DECLARED_BASIS_SENTENCES == frozenset({SF.LIMITATION_UNADJUSTED_DECLARED, TEXT_LIMIT_UNADJUSTED})
    assert E.LIMITATION_BASIS_UNVERIFIED not in E.DECLARED_BASIS_SENTENCES
    assert all(w not in E.LIMITATION_BASIS_UNVERIFIED and w not in E.LIMITATION_SESSION_ONLY and w not in E.LIMITATION_MA_REFERENCE
               for w in E.DECLARED_WORDING)                                                    # 中性句／session 句／均線句都不含「聲明」「使用者」


# ════════════════════════════════════════════════════════════════════
# 2. EvidenceItem
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("key", ITEM_KEYS)
@pytest.mark.parametrize("status", [F.OK, F.STALE])
def test_item_bearing_positive(key, status):
    it = ok_item(key, status)
    assert it.value is not None and it.missing_reason is None


_PLAIN_FLOAT_KEYS = ["bias20_pct"]                                                      # 無界；其餘數值項見合理性範圍測試
_POSITIVE_KEYS = ["close", "ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "support_20d", "resistance_20d"]


@pytest.mark.parametrize("key", _PLAIN_FLOAT_KEYS)
@pytest.mark.parametrize("v", [0.0, -0.0, -3.5, 1e300, 1e-300])
def test_true_zero_and_extreme_floats_are_valid(key, v):
    it = EvidenceItem(key, v, F.OK, None)
    assert it.value == v and math.copysign(1.0, it.value) == math.copysign(1.0, v)


@pytest.mark.parametrize("key", _POSITIVE_KEYS)
@pytest.mark.parametrize("v", [1e-300, 0.01, 1e300])
def test_positive_price_keys_accept_positive(key, v):
    assert EvidenceItem(key, v, F.OK, None).value == v


@pytest.mark.parametrize("key", _POSITIVE_KEYS)
@pytest.mark.parametrize("v", [0.0, -0.0, -1e-300, -3.5])
@pytest.mark.parametrize("status", [F.OK, F.STALE])
def test_positive_price_keys_reject_zero_and_negative(key, v, status):
    with pytest.raises(ValueError):
        EvidenceItem(key, v, status, None)                                              # facts 驗價格皆 >0；0／負是矛盾


@pytest.mark.parametrize("key,v", [("close", 1e-300), ("close", 1e300), ("rsi14", 0.0), ("rsi14", -0.0), ("rsi14", 100.0),
                                   ("volume_ratio5", 0.0), ("volume_ratio5", -0.0), ("volume_ratio5", 1e300)])
def test_sanity_ranges_boundaries_valid(key, v):
    assert EvidenceItem(key, v, F.OK, None).value == v                                  # 真 0.0（量比、RSI）合法


@pytest.mark.parametrize("key,v", [("rsi14", -1e-9), ("rsi14", 100.0000001), ("rsi14", 1e300), ("rsi14", -3.5),
                                   ("volume_ratio5", -1e-9), ("volume_ratio5", -3.5)])
def test_sanity_ranges_violations_rejected(key, v):
    with pytest.raises(ValueError):
        EvidenceItem(key, v, F.OK, None)
    with pytest.raises(ValueError):
        EvidenceItem(key, v, F.STALE, None)                                            # STALE 有值態同樣檢查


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
def test_non_controlled_label_rejected_even_when_other_coupling_would_pass(label, monkeypatch):
    monkeypatch.setattr(E, "APPROVED_SOURCE_BASIS_COMBOS", frozenset(E.APPROVED_SOURCE_BASIS_COMBOS | {(label, False, True)}))  # 閘放行，單測受控集合
    with pytest.raises(ValueError):
        api_evidence(source_label=label)                                                     # declared=False：只剩受控集合這道會擋


def test_api_source_unverified_basis_is_neutral_and_never_declared():
    ev = api_evidence()
    assert ev.price_basis == "unverified" and ev.price_basis_verified is False and ev.source_user_declared is False
    for bad_basis in ("unadjusted_declared",):                                           # MF-1 矛盾：非聲明來源配「由使用者聲明」口徑
        with pytest.raises(ValueError):
            api_evidence(price_basis=bad_basis, price_basis_verified=False, limitations=UNVERIFIED)
        with pytest.raises(ValueError):
            api_evidence(price_basis=bad_basis, limitations=UNV_NEUTRAL)


def test_unverified_basis_limitations_rules():
    with pytest.raises(ValueError):
        evidence(limitations=(E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY))            # 缺「系統未驗證」
    with pytest.raises(ValueError):
        evidence(limitations=UNVERIFIED + (E.LIMITATION_VERIFIED_UNADJUSTED,))                  # 把口徑寫成事實
    assert evidence(limitations=(TEXT_LIMIT_UNADJUSTED, E.LIMITATION_SESSION_ONLY)).price_basis_verified is False
    with pytest.raises(ValueError):
        api_verified_evidence(limitations=VERIFIED + (E.LIMITATION_UNVERIFIED_DECLARED,))       # 已驗證卻帶未驗證句
    with pytest.raises(ValueError):
        api_verified_evidence(limitations=VERIFIED + (TEXT_LIMIT_UNADJUSTED,))
    with pytest.raises(ValueError):
        api_verified_evidence(limitations=VERIFIED + (E.LIMITATION_BASIS_UNVERIFIED,))          # 已驗證卻帶中性未驗證句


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


def facts_src(n, source, **kw):
    """帶明確 basis_source 的真 facts（C 的 diff）：'user_declared'／'verified'／'unverified'；basis_verified 依語意明確傳入。"""
    return SF.build_stock_research_facts(_bars(n, **kw), as_of="2026-11-20", basis_verified=(source == "verified"), basis_source=source)


def facts_unv(n=30, **kw):
    return facts_src(n, "unverified", **kw)


def build(facts, **kw):
    base = dict(symbol="0050", source_label=LOCAL, staleness_days=1, fetched_at=None, source_user_declared=True)
    base.update(kw)
    return build_stock_research_evidence(facts, **base)


def build_api(facts, **kw):
    """核准的 FinMind 離線候選呼叫形：declared=False；取得時間為 aware。"""
    base = dict(source_label=API, source_user_declared=False, fetched_at=FETCHED)
    base.update(kw)
    return build(facts, **base)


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


@pytest.mark.parametrize("days", [True, False, 1.0, "3", b"3", [1], 7.0, np.int64(3)])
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
    assert mods <= {"__future__", "collections.abc", "numbers", "datetime", "shared.staleness", "shared.ui2_contract.stock_research_evidence",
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
    assert [f.name for f in dataclasses.fields(LocalLookupResponse)] == ["op", "ok", "reason_code", "filenames", "vm", "source_kind", "finmind_outcome"]   # R23.137／R23.138：末端新增受控 source_kind、封閉 finmind_outcome（預設 None；仍無 evidence／session 欄位）
    assert list(inspect.signature(L3svc.run_local_lookup).parameters) == ["request", "environ", "now", "repo_root", "cwd", "os_name"]
    # R23.94 U1：唯一例外＝L3 `stock_local_lookup_service`（見下方 test_the_only_l3_caller_is_the_local_lookup_service）；其餘一律維持禁止。
    for rel in ("app_ui2.py", "src/ui2/views/target.py", "src/ui2/shell/app.py"):
        assert "stock_research_evidence" not in (ROOT / rel).read_text(encoding="utf-8"), rel
    for p in (ROOT / "src" / "ui2").rglob("*.py"):
        assert "stock_research_evidence" not in p.read_text(encoding="utf-8"), p


def test_the_only_l3_caller_is_the_local_lookup_service():
    """R23.94 U1：證據 adapter 的**唯一** production caller＝`stock_local_lookup_service`（只 import `build_stock_research_evidence`，
    外加 L0 契約型別 `StockResearchEvidence` 作回傳型別標註）；`src/` 其餘檔（含 `src/services/*` 其他 L3、`src/ui*`）與 `app*.py`、`scripts/` 仍零引用。"""
    own = {"src/services/stock_research_evidence_adapter.py", "src/services/stock_local_lookup_service.py",
           "shared/ui2_contract/stock_research_evidence.py"}
    #: 必要的 L0 契約型別使用者（B 的 R23.94 L0 切片）：只可 import 契約模組（型別），**不得** import adapter。
    contract_type_users = {"shared/ui2_contract/local_lookup_result.py"}

    def imported_modules(path: pathlib.Path) -> list[str]:                                  # 以 AST 找 import（註解／docstring 的字樣不算引用）
        out: list[str] = []
        for n in ast.walk(ast.parse(path.read_text(encoding="utf-8", errors="replace"))):
            if isinstance(n, ast.Import):
                out += [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                out += [n.module or ""] + [f"{n.module}.{a.name}" for a in n.names]
        return [m for m in out if "stock_research_evidence" in m]

    files = [p for base in ("src", "shared", "scripts", "infra", "mcp_server", "tools") if (ROOT / base).is_dir()
             for p in (ROOT / base).rglob("*.py")] + list(ROOT.glob("*.py"))
    hits = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if rel in own:
            continue
        mods = imported_modules(p)
        if rel in contract_type_users:
            mods = [m for m in mods if "stock_research_evidence_adapter" in m]               # 契約型別可用，adapter 不可
        if mods:
            hits.append(rel)
    assert hits == []
    tree = ast.parse((ROOT / "src/services/stock_local_lookup_service.py").read_text(encoding="utf-8"))
    imported = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and "stock_research_evidence" in n.module:
            imported.setdefault(n.module, set()).update(a.name for a in n.names)
    assert imported == {"src.services.stock_research_evidence_adapter": {"build_stock_research_evidence",
                                                                         "build_stock_research_evidence_from_assembly"},   # R23.122：TWSE 11549 路徑的來源綁定入口
                        "shared.ui2_contract.stock_research_evidence": {"StockResearchEvidence", "SOURCE_LABEL_USER_SUBMITTED_11549",
                                                                        "USER_SUBMITTED_11549_LIMITATIONS",   # R23.123：L0 的兩個封閉常數（別名，見 L0）
                                                                        "SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT", "LIMITATION_FINMIND_VOLUME_UNIT"}}   # R23.136：FinMind 帳號取得路徑的兩個封閉常數（唯一新增的合法路徑）
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Import) and any("stock_research_evidence" in a.name for a in n.names)]


# ════════════════════════════════════════════════════════════════════
# 6. MF-1／R23.78：來源與口徑互相一致＋核准組合（unverified 口徑）
# ════════════════════════════════════════════════════════════════════
_BASIS_LIMS = {"unadjusted": VERIFIED, "unadjusted_declared": UNVERIFIED, "unverified": UNV_NEUTRAL}
_ALL_COMBOS = [(lab, d, v, pb) for lab in (API, TWSE, LOCAL, LOCAL_TWSE, FM_LOCAL) for d in (True, False) for v in (True, False)
               for pb in ("unadjusted", "unadjusted_declared", "unverified")]
_APPROVED = {(LOCAL, True, False, "unadjusted_declared"), (API, False, False, "unverified"), (TWSE, False, False, "unverified"),
             (LOCAL_TWSE, False, False, "unverified"), (FM_LOCAL, False, False, "unverified")}
_INVARIANT_VALID = _APPROVED | {(API, False, True, "unadjusted"), (TWSE, False, True, "unadjusted"), (LOCAL_TWSE, False, True, "unadjusted"),
                                (FM_LOCAL, False, True, "unadjusted")}                      # 閘全放行時，僅靠不變式能建構的集合


def _combo_evidence(lab, d, v, pb):
    return evidence(source_label=lab, source_user_declared=d, price_basis_verified=v, price_basis=pb,
                    limitations=_BASIS_LIMS[pb], fetched_at=None if lab in (LOCAL, LOCAL_TWSE) else FETCHED)


class TestSourceBasisGate:
    """本類別使用真實核准表（不放行所有組合；見 autouse fixture）。"""

    def test_approved_set_is_exactly_five_and_message_is_fixed(self):
        assert E.APPROVED_SOURCE_BASIS_COMBOS == frozenset(_APPROVED)
        assert E.MSG_SOURCE_BASIS_NOT_APPROVED == "口徑來源說明未核准，暫不支援"
        assert E.SOURCE_LABELS == frozenset({API, TWSE, LOCAL, LOCAL_TWSE, FM_LOCAL})      # 受控標籤＝三個既有常數的逐字鏡像＋R23.123 具名核准的本機 11549 顯示值＋R23.136 具名核准的 FinMind 帳號取得顯示值
        for combo in _ALL_COMBOS:
            assert E.source_basis_combination_allowed(*combo) is (combo in _APPROVED), combo
        assert not [c for c in E.APPROVED_SOURCE_BASIS_COMBOS if c[2] is True]            # 任何 verified=True 都不核准

    def test_l0_constructs_exactly_the_approved_combinations(self):
        for combo in _ALL_COMBOS:
            if combo in _APPROVED:
                ev = _combo_evidence(*combo)
                assert (ev.source_label, ev.source_user_declared, ev.price_basis_verified, ev.price_basis) == combo
            else:
                with pytest.raises(ValueError):
                    _combo_evidence(*combo)

    def test_l0_invariants_alone_allow_only_nine_combinations_when_gate_open(self, monkeypatch):
        monkeypatch.setattr(E, "APPROVED_SOURCE_BASIS_COMBOS", frozenset(_ALL_COMBOS))
        ok = set()
        for combo in _ALL_COMBOS:
            try:
                _combo_evidence(*combo)
                ok.add(combo)
            except ValueError:
                pass
        assert ok == _INVARIANT_VALID

    def test_verified_true_is_never_approved_for_finmind_or_anything(self):
        for lab in (API, TWSE, LOCAL, LOCAL_TWSE, FM_LOCAL):
            for d in (True, False):
                with pytest.raises(ValueError):
                    _combo_evidence(lab, d, True, "unadjusted")

    def test_mf1_contradiction_finmind_with_user_declared_basis_is_rejected(self):
        with pytest.raises(ValueError) as ei:
            api_evidence(price_basis="unadjusted_declared", limitations=UNVERIFIED)
        assert "口徑" in str(ei.value)
        f = facts_of(30, verified=False)                                                    # 真 facts：'unadjusted_declared'＋「由使用者聲明」句
        assert f.price_basis == "unadjusted_declared" and f.limitations[0] == SF.LIMITATION_UNADJUSTED_DECLARED
        with pytest.raises(ValueError) as ei2:
            build(f, source_label=API, source_user_declared=False, fetched_at=FETCHED)
        assert str(ei2.value) == E.MSG_SOURCE_BASIS_NOT_APPROVED

    def test_local_combination_constructible(self):
        ev = evidence()
        assert ev.source_label == LOCAL and ev.source_user_declared is True and ev.price_basis_verified is False

    def test_gate_messages_never_echo_input(self):
        with pytest.raises(ValueError) as ei:
            build(facts_of(30, verified=False), symbol="0050", source_label=API, source_user_declared=False)
        assert NEEDLE not in str(ei.value) and "0050" not in str(ei.value) and "unadjusted" not in str(ei.value) and API not in str(ei.value)

    def test_docstrings_describe_the_consistency_rule_and_pending_items(self):
        for m in (E, AD):
            doc = m.__doc__ or ""
            assert "unverified" in doc and "11549" in doc and "verified=True" in doc, m.__name__

    # ── 真 facts 窮舉（來源 × declared × facts 口徑）──────────────────────────
    def test_adapter_exhaustive_matrix_with_real_facts_only_approved_pass(self):
        variants = {
            "default_verified": facts_of(30, verified=True),
            "legacy_declared": facts_of(30, verified=False),
            "user_declared": facts_src(30, "user_declared"),
            "unverified": facts_unv(30),
            "verified_source": facts_src(30, "verified"),
        }
        assert variants["default_verified"].price_basis == "unadjusted" and variants["verified_source"].price_basis == "unadjusted"
        assert variants["legacy_declared"].price_basis == variants["user_declared"].price_basis == "unadjusted_declared"
        assert variants["unverified"].price_basis == "unverified"
        passed = set()
        for name, f in variants.items():
            for lab in (API, TWSE, LOCAL):
                for d in (True, False):
                    for fetched in ((None,) if lab == LOCAL else (None, FETCHED)):
                        try:
                            ev = build(f, source_label=lab, source_user_declared=d, fetched_at=fetched)
                        except ValueError as e:
                            assert str(e) == E.MSG_SOURCE_BASIS_NOT_APPROVED or "口徑" in str(e) or "取得時間" in str(e) or "fetched_at" in str(e), str(e)
                            continue
                        passed.add((name, lab, d))
                        assert (ev.source_label, ev.source_user_declared, ev.price_basis_verified, ev.price_basis) in _APPROVED
        assert passed == {("legacy_declared", LOCAL, True), ("user_declared", LOCAL, True), ("unverified", API, False),
                          ("unverified", TWSE, False)}

    def test_twse_source_is_controlled_literal_and_mirrors_a_module_constant(self):
        assert E.SOURCE_LABEL_TWSE_DAILY_11549 == SOURCE_TWSE_DAILY == "證交所（TWSE）上市個股日成交資訊｜資料集 11549｜OGDL 第1版"
        for bad in ("已驗證", "即時", "FinMind", "聲明", "使用者"):
            assert bad not in E.SOURCE_LABEL_TWSE_DAILY_11549
        assert E.SOURCE_LABEL_TWSE_DAILY_11549 not in E.LOCAL_SOURCE_LABELS
        for off_by_one in (TWSE + " ", TWSE[:-1], TWSE.replace("11549", "11371"), TWSE.replace("第1版", "第2版")):
            with pytest.raises(ValueError):
                api_evidence(source_label=off_by_one)

    def test_twse_fetched_at_is_caller_supplied_none_or_aware_and_never_inferred(self):
        base = dict(source_label=TWSE)
        assert api_evidence(fetched_at=None, **base).fetched_at is None                     # 未知＝None，不以 as_of／today 代替
        assert api_evidence(fetched_at=FETCHED, **base).fetched_at == FETCHED
        for bad in (dt.datetime(2026, 11, 21, 1, 30), ASOF, dt.date(2026, 11, 21), 0):      # naive／字串／date／數字
            with pytest.raises((TypeError, ValueError)):
                api_evidence(fetched_at=bad, **base)
        with pytest.raises(ValueError):
            api_evidence(fetched_at=dt.datetime(2026, 11, 18, 1, 30, tzinfo=dt.timezone.utc), **base)   # 資料日晚於取得時間
        ev = build_api(facts_unv(30), source_label=TWSE, fetched_at=None)
        assert ev.fetched_at is None and ev.as_of == "2026-11-20"

    def test_twse_never_combines_with_declared_or_verified(self):
        for kw in (dict(source_user_declared=True, price_basis="unadjusted_declared", limitations=UNVERIFIED),
                   dict(price_basis="unadjusted", price_basis_verified=True, limitations=VERIFIED),
                   dict(price_basis="unadjusted_declared", limitations=UNVERIFIED)):
            with pytest.raises(ValueError):
                api_evidence(source_label=TWSE, **kw)

    def test_unverified_facts_with_user_declared_true_is_rejected(self):
        f = facts_unv(30)
        for lab in (API, TWSE, LOCAL):
            with pytest.raises(ValueError):
                build(f, source_label=lab, source_user_declared=True, fetched_at=None)

    def test_declared_facts_with_declared_false_is_rejected_both_sources(self):
        for f in (facts_of(30, verified=False), facts_src(30, "user_declared")):
            for lab in (API, TWSE, LOCAL):
                with pytest.raises(ValueError):
                    build(f, source_label=lab, source_user_declared=False, fetched_at=None)

    def test_verified_facts_are_rejected_for_every_source_and_declared(self):
        for f in (facts_of(30, verified=True), facts_src(30, "verified")):
            for lab in (API, TWSE, LOCAL):
                for d in (True, False):
                    with pytest.raises(ValueError):
                        build(f, source_label=lab, source_user_declared=d, fetched_at=None)

    def test_unverified_path_output_is_neutral_and_session_sentence_appears_once(self):
        for n in (1, 12, 30, 260):
            f = facts_unv(n)
            ev = build_api(f)
            assert ev.price_basis == "unverified" and ev.price_basis_verified is False and ev.source_user_declared is False
            assert ev.limitations[:3] == UNV_NEUTRAL and ev.limitations == tuple(f.limitations)             # facts 已含 → 不重複附加
            assert ev.limitations.count(E.LIMITATION_SESSION_ONLY) == 1
            for sentence in ev.limitations:
                assert "聲明" not in sentence and "使用者" not in sentence
            assert not set(ev.limitations) & (E.DECLARED_BASIS_SENTENCES | {E.LIMITATION_VERIFIED_UNADJUSTED})

    def test_declared_path_still_appends_the_session_sentence_exactly_once(self):
        for f in (facts_of(30, verified=False), facts_src(30, "user_declared")):
            ev = build(f)
            assert ev.limitations == tuple(f.limitations) + (E.LIMITATION_SESSION_ONLY,)
            assert ev.limitations.count(E.LIMITATION_SESSION_ONLY) == 1
            assert E.LIMITATION_BASIS_UNVERIFIED not in ev.limitations

    def test_session_only_dedup_only_when_the_sentence_is_already_present(self):
        f = facts_unv(30)
        assert E.LIMITATION_SESSION_ONLY in f.limitations
        stripped = dataclasses.replace(f, limitations=tuple(x for x in f.limitations if x != E.LIMITATION_SESSION_ONLY))
        ev = build_api(stripped)
        assert ev.limitations.count(E.LIMITATION_SESSION_ONLY) == 1 and ev.limitations[-1] == E.LIMITATION_SESSION_ONLY
        doubled = dataclasses.replace(f, limitations=tuple(f.limitations) + (E.LIMITATION_SESSION_ONLY,))
        with pytest.raises(ValueError):
            build_api(doubled)                                                                  # facts 自帶重複句＝矛盾，不默默去重

    def test_unverified_values_match_the_declared_path_values(self):
        a = build(facts_src(260, "user_declared"))
        b = build_api(facts_unv(260))
        assert [(i.key, i.value, i.status, i.missing_reason) for i in a.items] == [(i.key, i.value, i.status, i.missing_reason) for i in b.items]
        assert (a.bar_count, a.as_of, a.first_date, a.freshness, a.staleness_days) == (b.bar_count, b.as_of, b.first_date, b.freshness, b.staleness_days)

    # ── L0 限制句規則（三種口徑）────────────────────────────────────────
    def test_unverified_basis_limitations_rules(self):
        assert api_evidence()
        for bad in (UNV_NEUTRAL[1:],                                                            # 缺中性句
                    UNV_NEUTRAL + (E.LIMITATION_UNVERIFIED_DECLARED,),                           # 含「由使用者聲明」句
                    UNV_NEUTRAL + (TEXT_LIMIT_UNADJUSTED,),
                    (E.LIMITATION_UNVERIFIED_DECLARED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY),   # 只有聲明句
                    UNV_NEUTRAL + (E.LIMITATION_VERIFIED_UNADJUSTED,),
                    UNV_NEUTRAL[:2]):                                                            # 缺 session 句
            with pytest.raises(ValueError):
                api_evidence(limitations=bad)

    def test_declared_basis_must_not_use_the_neutral_sentence_alone_or_together(self):
        with pytest.raises(ValueError):
            evidence(limitations=UNV_NEUTRAL)                                                    # 聲明口徑只有中性句：缺「由使用者聲明」句
        with pytest.raises(ValueError):
            evidence(limitations=UNVERIFIED + (E.LIMITATION_BASIS_UNVERIFIED,))                  # 兩種句子並存

    @pytest.mark.parametrize("extra", ["此為使用者提供之說明。", "此為聲明之說明。"])
    def test_declared_wording_is_rejected_by_itself_even_if_a_sentence_were_otherwise_allowed(self, monkeypatch, extra):
        # 字樣檢查的獨立牙齒：假設固定句集合日後混入含「聲明」「使用者」的句子，unverified 口徑仍必須拒絕（不靠固定集合排除）。
        monkeypatch.setattr(E, "FIXED_LIMITATIONS", frozenset(E.FIXED_LIMITATIONS | {extra}))
        assert E.limitation_allowed(extra)
        with pytest.raises(ValueError):
            api_evidence(limitations=UNV_NEUTRAL + (extra,))
        assert evidence(limitations=UNVERIFIED + (extra,)).limitations[-1] == extra            # 聲明口徑不受此字樣限制

    def test_hand_made_contradictory_facts_are_rejected(self):
        f = facts_unv(30)
        for bad in (dataclasses.replace(f, price_basis_verified=True),                         # unverified 配 verified=True
                    dataclasses.replace(facts_of(30, verified=True), price_basis="unverified"),
                    dataclasses.replace(facts_of(30, verified=False), price_basis="unadjusted")):
            for kw in (dict(source_label=API, source_user_declared=False, fetched_at=FETCHED), dict()):
                with pytest.raises(ValueError):
                    build(bad, **kw)

    def test_every_unverified_limitation_sentence_is_free_of_declared_wording(self):
        ev = api_evidence(limitations=UNV_NEUTRAL + ("下列指標根數不足而無法計算：MA240。", "支撐與壓力實際僅涵蓋 7 根日K，少於標準 20 根。"))
        assert all(w not in sentence for sentence in ev.limitations for w in E.DECLARED_WORDING)


# ════════════════════════════════════════════════════════════════════
# 7. SF-1：負 staleness_days 維持 fail closed（行為不改，只標明與 A 的語意差異）
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("days", [-1, -7, -10 ** 6, -10 ** 400])
def test_negative_staleness_days_is_mapped_to_undeterminable_not_fresh_not_zero(days):
    # 來源原值負值（資料比預期新；`shared.staleness` 明載可能為負；A 的 `_assemble` 視為 fresh）：證據層映成 undeterminable／None，
    # 不強制 0、不當 fresh；不改舊本機／全站門檻。
    ev = build(facts_of(30), staleness_days=days)
    assert ev.freshness is J.UNDETERMINABLE and ev.staleness_days is None and ev.freshness is not F.OK
    assert not [i for i in ev.items if i.status in VALUE_BEARING_STATES]
    assert by(ev)["close"].status is F.NOT_EVALUATED and by(ev)["close"].missing_reason == "not_evaluated"
    assert by(ev)["ma_240"].status is F.MISSING                                          # 真缺值仍是缺值
    assert F.OK not in {i.status for i in ev.items}
    assert ev == build(facts_of(30), staleness_days=None)                                # 與「未知」完全相同的輸出


def test_negative_days_never_become_zero_and_boundaries_unchanged():
    assert build(facts_of(30), staleness_days=0).freshness is F.OK and build(facts_of(30), staleness_days=0).staleness_days == 0
    assert build(facts_of(30), staleness_days=STALE_DAYS_DAILY).freshness is F.OK
    assert build(facts_of(30), staleness_days=STALE_DAYS_DAILY + 1).freshness is F.STALE
    huge = build(facts_of(30), staleness_days=10 ** 400)
    assert huge.freshness is F.STALE and huge.staleness_days == 10 ** 400                # 既有行為：巨大正值＝過期


def test_l0_record_field_still_rejects_negative_days_and_docs_state_the_mapping():
    for d in (-1, -7):
        with pytest.raises(ValueError):
            evidence(staleness_days=d)                                                   # 欄位語意＝已落後幾天；來源原值須先映射
    for m in (E, AD):
        doc = m.__doc__ or ""
        assert "undeterminable" in doc and "不改舊本機／全站門檻" in doc and "負" in doc, m.__name__
    assert "_assemble" in (AD.__doc__ or "")


# ════════════════════════════════════════════════════════════════════
# 8. SF-2：跨欄位合理性（只用既有範圍；overheated／等級互斥依 assess_price_overextension 原始碼核對）
# ════════════════════════════════════════════════════════════════════
def _replace_items(**vals):
    out = []
    for k in ITEM_KEYS:
        if k in vals:
            v = vals[k]
            out.append(v if isinstance(v, EvidenceItem) else EvidenceItem(k, v, F.OK, None))
        else:
            out.append(ok_item(k))
    return tuple(out)


@pytest.mark.parametrize("status", [F.OK, F.STALE])
def test_support_must_not_exceed_resistance(status):
    fresh = F.OK if status is F.OK else F.STALE
    kw = dict(freshness=fresh, staleness_days=1 if status is F.OK else 30)

    def mk(sup, res):
        return tuple(EvidenceItem(k, sup if k == "support_20d" else (res if k == "resistance_20d" else _sample(k)), status, None)
                     for k in ITEM_KEYS)
    assert evidence(items=mk(10.0, 11.0), **kw)
    assert evidence(items=mk(10.0, 10.0), **kw)                                          # 相等合法
    with pytest.raises(ValueError):
        evidence(items=mk(11.0, 10.0), **kw)
    with pytest.raises(ValueError):
        evidence(items=mk(10.000001, 10.0), **kw)


def test_support_resistance_check_skipped_when_either_side_missing():
    items = _replace_items(support_20d=99.0, resistance_20d=miss_item("resistance_20d"))
    assert evidence(items=items)                                                         # 缺值端不比較（不把缺值當 0）
    items = _replace_items(support_20d=miss_item("support_20d"), resistance_20d=1.0)
    assert evidence(items=items)


def test_sr_bars_required_when_only_one_side_has_value():
    items = _replace_items(support_20d=miss_item("support_20d"), resistance_20d=5.0)
    with pytest.raises(ValueError):
        evidence(items=items, support_resistance_bars=None)
    items = _replace_items(support_20d=5.0, resistance_20d=miss_item("resistance_20d"))
    with pytest.raises(ValueError):
        evidence(items=items, support_resistance_bars=None)
    assert evidence(items=items, support_resistance_bars=20)


@pytest.mark.parametrize("level,hot,ok", [("正常", False, True), ("偏熱", True, True), ("過熱", True, True),
                                          ("正常", True, False), ("偏熱", False, False), ("過熱", False, False)])
def test_overheated_and_level_must_agree(level, hot, ok):
    items = _replace_items(overextension_level=level, overheated=hot)
    if ok:
        assert evidence(items=items)
    else:
        with pytest.raises(ValueError):
            evidence(items=items)


@pytest.mark.parametrize("hot_item", [miss_item("overheated", E.REASON_UNKNOWN), noeval_item("overheated")])
def test_level_valued_but_overheated_not_valued_is_rejected(hot_item):
    with pytest.raises(ValueError):
        evidence(items=_replace_items(overheated=hot_item))                              # 單邊有值＝不完整


@pytest.mark.parametrize("lvl_item", [miss_item("overextension_level", E.REASON_UNKNOWN), noeval_item("overextension_level")])
def test_overheated_valued_but_level_not_valued_is_rejected(lvl_item):
    for hot in (True, False):
        with pytest.raises(ValueError):
            evidence(items=_replace_items(overextension_level=lvl_item, overheated=hot))


def test_overextension_pair_both_absent_or_both_present_is_accepted():
    both_missing = _replace_items(overextension_level=miss_item("overextension_level", E.REASON_UNKNOWN),
                                  overheated=miss_item("overheated", E.REASON_UNKNOWN))
    assert evidence(items=both_missing)
    assert evidence(items=_replace_items(overextension_level="正常", overheated=False))        # 真 False（正常）≠ None
    assert evidence(freshness=J.UNDETERMINABLE, staleness_days=None, items=items_of(noeval_item), support_resistance_bars=None)


def test_adapter_rejects_one_sided_facts_in_every_direction_and_freshness():
    f = facts_of(260)
    assert f.overextension_level is not None and f.overheated is not None
    for days in (1, 30, None, -3):
        for bad in (dataclasses.replace(f, overheated=None), dataclasses.replace(f, overextension_level=None)):
            with pytest.raises(ValueError) as ei:
                build(bad, staleness_days=days)
            assert "成對" in str(ei.value) and NEEDLE not in str(ei.value)
    flat = facts_of(30, price=lambda i: 100.0)
    assert flat.overextension_level is None and flat.overheated is None                    # 兩者皆 None：合法（RSI 無定義）
    assert by(build(flat))["overheated"].value is None
    calm = by(build(facts_of(260, price=lambda i: 100.0 + (i % 3) * 0.01)))
    assert calm["overheated"].value is False and calm["overextension_level"].value == "正常"   # 真 False 不是 None


def test_overheated_level_relation_matches_facts_source_for_all_real_inputs():
    # 對照 facts 原始碼語意：過熱評估等級由訊號數決定，overheated＝訊號數≥1 ⇒ True 與「正常」互斥。
    for n in (21, 30, 60, 260):
        for price in (lambda i: 100.0 + i, lambda i: 100.0 + (i % 3) * 0.01, lambda i: 100.0 * (1.08 ** i) if i < 40 else 100.0 * 1.08 ** 40):
            d = by(build(facts_of(n, price=price)))
            if d["overheated"].status is F.OK:
                assert d["overheated"].value is (d["overextension_level"].value != "正常")


def test_real_facts_always_satisfy_the_sanity_checks():
    for n in (1, 5, 6, 15, 21, 30, 60, 240, 260):
        for kw in ({}, {"price": lambda i: 100.0}, {"volume": lambda i: 0.0}, {"price": lambda i: 1e-9 * (1 + i)},
                   {"price": lambda i: 1e6 - i}, {"price": lambda i: 100.0 * (1.1 ** (i % 30))}):
            assert build(facts_of(n, **kw))


# ════════════════════════════════════════════════════════════════════
# 9. SF-3：手工壞 facts／極端值只丟固定訊息的 TypeError／ValueError
# ════════════════════════════════════════════════════════════════════
class _BoomMap(__import__("collections").abc.Mapping):
    def __getitem__(self, k):
        raise KeyboardInterrupt
    def __iter__(self):
        return iter(SF.MA_WINDOWS)
    def __len__(self):
        return len(SF.MA_WINDOWS)


_SECRET_MARKERS = (NEEDLE, "400", "NoneType", "datetime", "0x", "Traceback")


def _broken_cases():
    f = facts_of(30)
    ma_ok = dict(f.ma)
    return [
        ("close=10**400", dataclasses.replace(f, close=10 ** 400), ValueError),
        ("close=str", dataclasses.replace(f, close=NEEDLE), TypeError),
        ("close=list", dataclasses.replace(f, close=[NEEDLE]), TypeError),
        ("close=bytes", dataclasses.replace(f, close=b"1"), TypeError),
        ("close=bytearray", dataclasses.replace(f, close=bytearray(b"1")), TypeError),
        ("rsi=numeric str", dataclasses.replace(f, rsi14="50"), TypeError),
        ("ma has extra window", dataclasses.replace(f, ma={**dict(f.ma), 10: 1.0}), ValueError),
        ("ma missing window", dataclasses.replace(f, ma={w: v for w, v in dict(f.ma).items() if w != 5}), ValueError),
        ("close=nan", dataclasses.replace(f, close=float("nan")), ValueError),
        ("close=inf", dataclasses.replace(f, close=float("inf")), ValueError),
        ("rsi=Decimal-like obj", dataclasses.replace(f, rsi14=object()), TypeError),
        ("as_of=str", dataclasses.replace(f, as_of="2026-11-20"), TypeError),
        ("as_of=None", dataclasses.replace(f, as_of=None), TypeError),
        ("first_date=str", dataclasses.replace(f, first_date=NEEDLE), TypeError),
        ("ma=None", dataclasses.replace(f, ma=None), TypeError),
        ("ma=list", dataclasses.replace(f, ma=[1, 2]), TypeError),
        ("ma value=str", dataclasses.replace(f, ma={**ma_ok, 5: NEEDLE}), TypeError),
        ("ma value=10**400", dataclasses.replace(f, ma={**ma_ok, 5: 10 ** 400}), ValueError),
        ("limitations=None", dataclasses.replace(f, limitations=None), TypeError),
        ("limitations=str", dataclasses.replace(f, limitations=NEEDLE), TypeError),
        ("limitations=[5]", dataclasses.replace(f, limitations=(5,)), TypeError),
        ("limitations free text", dataclasses.replace(f, limitations=tuple(f.limitations) + (NEEDLE,)), ValueError),
        ("bar_count=str", dataclasses.replace(f, bar_count=NEEDLE), TypeError),
        ("bar_count=float", dataclasses.replace(f, bar_count=30.0), TypeError),
        ("bar_count=True", dataclasses.replace(f, bar_count=True), TypeError),
        ("price_basis=str", dataclasses.replace(f, price_basis=NEEDLE), ValueError),
        ("overheated=np.bool_", dataclasses.replace(f, overheated=np.bool_(True)), TypeError),
        ("level=garbage", dataclasses.replace(f, overextension_level=NEEDLE), ValueError),
    ]


@pytest.mark.parametrize("name,bad,exc", _broken_cases(), ids=lambda x: x if isinstance(x, str) else None)
def test_broken_facts_raise_only_typeerror_or_valueerror_with_fixed_messages(name, bad, exc):
    with pytest.raises((TypeError, ValueError)) as ei:
        build(bad)
    msg = str(ei.value)
    assert isinstance(ei.value, exc), (name, type(ei.value))
    for m in _SECRET_MARKERS:
        assert m not in msg, (name, msg)
    assert type(ei.value) in (TypeError, ValueError)                                      # 不是 OverflowError／AttributeError／KeyError 等子類以外的型別


def test_fetched_at_extremes_become_fixed_valueerror_not_overflow():
    far_east = dt.timezone(dt.timedelta(hours=14))
    for v in (dt.datetime.max.replace(tzinfo=dt.timezone.utc), dt.datetime.min.replace(tzinfo=far_east)):
        with pytest.raises(ValueError) as ei:
            api_evidence(fetched_at=v)
        assert type(ei.value) is ValueError and "OverflowError" not in str(ei.value) and "date value" not in str(ei.value)
        with pytest.raises(ValueError):
            build(facts_of(30, verified=True), source_label=API, source_user_declared=False, fetched_at=v)


def test_keyboard_interrupt_is_not_swallowed():
    f = dataclasses.replace(facts_of(30), ma=_BoomMap())
    with pytest.raises(KeyboardInterrupt):
        build(f)


def test_adapter_has_no_bare_except_or_baseexception_catch():
    tree = ast.parse(AD_SRC.read_text(encoding="utf-8"))
    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler):
            assert n.type is not None
            names = [e.id for e in (n.type.elts if isinstance(n.type, ast.Tuple) else [n.type]) if isinstance(e, ast.Name)]
            assert names and not {"BaseException", "Exception"} & set(names), names


# ════════════════════════════════════════════════════════════════════
# 10. SF-4：存活突變補洞
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("n,key,kw", [
    (SF.MIN_BARS_RSI, "rsi14", {"price": lambda i: 100.0}),                      # 恰在最少根數、RSI 無定義→None
    (SF.MIN_BARS_OVEREXT, "overheated", {"price": lambda i: 100.0}),             # 恰在最少根數、RSI 無定義→整體不判定
    (SF.MIN_BARS_VOLUME_RATIO, "volume_ratio5", {"volume": lambda i: 0.0}),      # 恰在最少根數、前 5 日均量為 0→None
    (5, "ma_5", {"price": lambda i: 1e-9 * (1 + i)}),                            # 恰等於窗口、數值失真→None
    (20, "ma_20", {"price": lambda i: 1e-9 * (1 + i)}),
])
def test_exactly_at_min_bars_none_value_is_unknown_not_insufficient(n, key, kw):
    f = facts_of(n, **kw)
    it = by(build(f))[key]
    assert f.bar_count == n and it.status is F.MISSING and it.value is None and it.missing_reason == "unknown"


@pytest.mark.parametrize("n,key,kw", [
    (SF.MIN_BARS_RSI - 1, "rsi14", {}), (SF.MIN_BARS_OVEREXT - 1, "overheated", {}),
    (SF.MIN_BARS_VOLUME_RATIO - 1, "volume_ratio5", {}), (4, "ma_5", {}), (19, "ma_20", {}),
    (SF.SR_MIN_BARS - 1, "support_20d", {}),
])
def test_one_below_min_bars_is_insufficient(n, key, kw):
    assert by(build(facts_of(n, **kw)))[key].missing_reason == "insufficient_bars"


@pytest.mark.parametrize("bc", [0, -1, -10])
def test_bar_count_below_one_rejected_on_its_own(bc):
    items = tuple(miss_item(k) if k in ("support_20d", "resistance_20d") else ok_item(k) for k in ITEM_KEYS)
    with pytest.raises(ValueError):
        evidence(bar_count=bc, support_resistance_bars=None, items=items)            # 排除 sr_bars>bar_count 的連帶攔截
    assert evidence(bar_count=1, first_date=ASOF, support_resistance_bars=None, items=items).bar_count == 1


@pytest.mark.parametrize("as_of,ok", [("2026-11-20", True), ("2026-11-21", True), ("2026-11-22", False)])
def test_as_of_vs_fetched_at_day_boundary(as_of, ok):
    fetched = dt.datetime(2026, 11, 20, 12, 0, tzinfo=dt.timezone.utc)
    kw = dict(as_of=as_of, first_date="2025-11-20", fetched_at=fetched)
    if ok:
        assert api_evidence(**kw).as_of == as_of
    else:
        with pytest.raises(ValueError):
            api_evidence(**kw)


def test_as_of_vs_fetched_at_uses_utc_date_of_aware_value():
    tz = dt.timezone(dt.timedelta(hours=-5))
    fetched = dt.datetime(2026, 11, 20, 23, 30, tzinfo=tz)                          # = 2026-11-21 04:30 UTC
    assert api_evidence(as_of="2026-11-22", fetched_at=fetched).as_of == "2026-11-22"
    with pytest.raises(ValueError):
        api_evidence(as_of="2026-11-23", fetched_at=fetched)


class _NoOffsetTZ(dt.tzinfo):
    """tzinfo 不為 None，但 utcoffset() 回 None → 技術上仍是 naive，必須拒絕。"""
    def utcoffset(self, d):
        return None
    def dst(self, d):
        return None
    def tzname(self, d):
        return "X"


def test_aware_datetime_requires_real_utcoffset():
    naive_like = dt.datetime(2026, 11, 21, 1, 0, tzinfo=_NoOffsetTZ())
    assert naive_like.tzinfo is not None and naive_like.utcoffset() is None
    with pytest.raises(ValueError):
        api_evidence(fetched_at=naive_like)
    assert api_evidence(fetched_at=dt.datetime(2026, 11, 21, 1, 0, tzinfo=dt.timezone.utc))


@pytest.mark.parametrize("s", ["下列指標根數不足而無法計算：MA20、MA20。", "下列指標因數值超出可穩定計算的範圍而不予輸出：收盤價、收盤價。",
                               "下列指標根數不足而無法計算：RSI14、量比5、RSI14。"])
def test_duplicate_indicator_names_in_a_sentence_rejected(s):
    assert not E.limitation_allowed(s)
    with pytest.raises(ValueError):
        evidence(limitations=UNVERIFIED + (s,))
    assert E.limitation_allowed(s.replace("、MA20", "").replace("、收盤價", "").replace("、RSI14", ""))


@pytest.mark.parametrize("key,v", [("close", np.float64(1.5)), ("ma_20", np.float64(1.5)), ("rsi14", np.float32(50.0)),
                                   ("overheated", np.bool_(False))])
def test_l0_rejects_numpy_scalars_but_accepts_the_python_float_of_the_same_value(key, v):
    with pytest.raises(TypeError):
        EvidenceItem(key, v, F.OK, None)                                              # 負控：L0 不收 numpy 型別
    if not isinstance(v, np.bool_):
        assert EvidenceItem(key, float(v), F.OK, None).value == float(v)


def test_adapter_normalizes_numpy_facts_to_python_float():
    f = facts_of(260)
    npf = dataclasses.replace(f, close=np.float64(f.close), rsi14=np.float64(f.rsi14), volume_ratio5=np.float32(f.volume_ratio5),
                              bias20_pct=np.float64(f.bias20_pct), support_20d=np.float64(f.support_20d),
                              resistance_20d=np.float64(f.resistance_20d), ma={w: np.float64(v) for w, v in f.ma.items()})
    d = by(build(npf))
    for it in d.values():
        if ITEM_KINDS[it.key] == "float":
            assert type(it.value) is float, it.key
    assert d["close"].value == f.close and d["ma_20"].value == f.ma[20]
    assert d["volume_ratio5"].value == float(np.float32(f.volume_ratio5))
    assert build(npf).items[0].value.__class__ is float


# ── 閘與型別檢查的獨立性（兩層各自有牙齒；避免被另一層蓋過）───────────────────────
def test_adapter_gate_is_independent_of_the_l0_gate(monkeypatch):
    # L0 閘全放行（autouse fixture）；adapter 自己的閘仍須擋下（縱深防禦）。
    monkeypatch.setattr(AD, "source_basis_combination_allowed", lambda *a: False)
    with pytest.raises(ValueError) as ei:
        build(facts_of(30))
    assert str(ei.value) == E.MSG_SOURCE_BASIS_NOT_APPROVED


def test_missing_attribute_on_facts_becomes_fixed_typeerror():
    f = facts_of(30)
    object.__delattr__(f, "close")
    with pytest.raises(TypeError) as ei:
        build(f)
    assert str(ei.value) == "facts 內容不合法" and type(ei.value) is TypeError


def test_ma_must_be_a_real_mapping_not_just_something_with_get():
    class Duck:
        def get(self, k, d=None):
            return 1.5
    with pytest.raises(TypeError) as ei:
        build(dataclasses.replace(facts_of(30), ma=Duck()))
    assert str(ei.value) == "facts.ma 必須是 Mapping"


def test_as_of_must_be_a_real_date_not_just_something_with_isoformat():
    class FakeDate:
        def isoformat(self):
            return "2026-11-20"
    f = facts_of(30)
    for bad in (dataclasses.replace(f, as_of=FakeDate()), dataclasses.replace(f, first_date=FakeDate())):
        with pytest.raises(TypeError) as ei:
            build(bad)
        assert str(ei.value) == "facts.as_of／first_date 必須是 date"


def test_bar_count_type_error_message_is_fixed_not_a_comparison_error():
    f = facts_of(30)
    for bad in (NEEDLE, True, 30.0):
        with pytest.raises(TypeError) as ei:
            build(dataclasses.replace(f, bar_count=bad, rsi14=None))                   # rsi14=None 會走到 bar_count 比較
        assert str(ei.value) == "facts.bar_count 必須是 int"


# ════════════════════════════════════════════════════════════════════
# 11. R23.78／R23.79 T1：(c) bytes 數值 (d) 跨欄位依據 (e) 不吞內部錯誤 (f) 剩餘小缺口
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("bad", [b"1", b"1.5", bytearray(b"1"), "1.5", memoryview(b"1"), b"", "nan", None.__class__])
@pytest.mark.parametrize("key", ["close", "ma_20", "rsi14", "volume_ratio5", "bias20_pct", "support_20d", "resistance_20d"])
def test_l0_numeric_fields_reject_bytes_and_str(key, bad):
    with pytest.raises(TypeError):
        EvidenceItem(key, bad, F.OK, None)
    with pytest.raises(TypeError):
        EvidenceItem(key, bad, F.STALE, None)


@pytest.mark.parametrize("bad", [b"1", bytearray(b"1"), memoryview(b"1"), "1.5", b"\xff", [1.0], (1.0,), {"a": 1}, object(),
                                 complex(1, 0), None.__class__])
def test_adapter_numeric_whitelist_rejects_non_numbers_with_fixed_typeerror(bad):
    f = facts_of(260)
    for field in ("close", "rsi14", "volume_ratio5", "bias20_pct", "support_20d", "resistance_20d"):
        with pytest.raises(TypeError) as ei:
            build(dataclasses.replace(f, **{field: bad}))
        assert type(ei.value) is TypeError
        assert "\\xff" not in str(ei.value) and NEEDLE not in str(ei.value)
    with pytest.raises(TypeError):
        build(dataclasses.replace(f, ma={**dict(f.ma), 20: bad}))


def test_adapter_numeric_whitelist_accepts_int_float_numpy_and_rejects_bool_as_number():
    f = facts_of(260)
    ok = dataclasses.replace(f, close=int(f.close), rsi14=np.int64(50), volume_ratio5=np.float32(1.5), bias20_pct=np.float64(1.25))
    d = by(build(ok))
    assert d["close"].value == float(int(f.close)) and type(d["close"].value) is float
    assert d["rsi14"].value == 50.0 and type(d["rsi14"].value) is float
    with pytest.raises(TypeError):
        build(dataclasses.replace(f, rsi14=True))                                          # bool 不是數值（交 L0 拒絕）
    with pytest.raises(TypeError):
        build(dataclasses.replace(f, ma={**dict(f.ma), 20: True}))


def test_float_of_bytes_would_have_passed_without_the_whitelist():
    assert float(b"1") == 1.0                                                              # 說明為何需要白名單（Python 的 float(bytes) 會通過）


@pytest.mark.parametrize("key", ["ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "support_20d", "resistance_20d", "close"])
def test_adapter_rejects_hand_made_nonpositive_price_values(key):
    f = facts_of(260)
    if key.startswith("ma_"):
        bad = dataclasses.replace(f, ma={**dict(f.ma), int(key[3:]): 0.0})
    elif key == "close":
        bad = dataclasses.replace(f, close=0.0)
    else:
        bad = dataclasses.replace(f, **{key: -1.0})
    with pytest.raises(ValueError):
        build(bad)


def test_real_facts_prices_are_always_positive_when_valued_source_basis_for_positive_rule():
    # 依據：facts `_validate_bars` 要求 open/high/low/close 皆 >0；MA／支撐壓力有值時必 >0（四捨五入成 0.0 的正值已改 None）。
    for n in (5, 20, 60, 240, 260):
        for kw in ({}, {"price": lambda i: 1e-9 * (1 + i)}, {"price": lambda i: 1e-3 * (1 + i)}, {"price": lambda i: 1e6 - i}):
            f = facts_of(n, **kw)
            vals = [f.close, *f.ma.values(), f.support_20d, f.resistance_20d]
            assert all(v is None or v > 0.0 for v in vals), (n, vals)
            build(f)


def test_adapter_ma_window_set_must_match_exactly():
    f = facts_of(260)
    assert set(f.ma) == set(SF.MA_WINDOWS)
    for bad_ma in ({**dict(f.ma), 7: 1.0}, {w: v for w, v in dict(f.ma).items() if w != 240}, {}):
        with pytest.raises(ValueError):
            build(dataclasses.replace(f, ma=bad_ma))
    d = by(build(f))
    for w in SF.MA_WINDOWS:
        assert d[f"ma_{w}"].value == f.ma[w]                                               # 視窗與值一一對應


def test_bar_count_vs_date_span_is_deliberately_not_checked():
    # 日K有休市日，bar_count 與日期跨度無必然關係；無證據不造門檻（QA 要求不要加）。
    f = facts_of(30)
    assert build(dataclasses.replace(f, first_date=dt.date(2000, 1, 1)))                   # 跨度遠大於 30 根：不拒絕


# ── (e) 不吞 L0 內部程式錯誤 ─────────────────────────────────────────
def test_internal_l0_attribute_error_surfaces_unchanged(monkeypatch):
    class Boom(Exception):
        pass

    def broken_l0(*a, **k):
        raise AttributeError("L0 internal bug")
    monkeypatch.setattr(AD, "StockResearchEvidence", broken_l0)
    with pytest.raises(AttributeError, match="L0 internal bug"):
        build(facts_of(30))
    monkeypatch.setattr(AD, "StockResearchEvidence", lambda *a, **k: (_ for _ in ()).throw(KeyError("k")))
    with pytest.raises(KeyError):
        build(facts_of(30))
    monkeypatch.setattr(AD, "StockResearchEvidence", lambda *a, **k: (_ for _ in ()).throw(OverflowError("o")))
    with pytest.raises(OverflowError):
        build(facts_of(30))


def test_internal_item_construction_attribute_error_surfaces_unchanged(monkeypatch):
    def broken_item(*a, **k):
        raise AttributeError("EvidenceItem internal bug")
    monkeypatch.setattr(AD, "EvidenceItem", broken_item)
    with pytest.raises(AttributeError, match="internal bug"):
        build(facts_of(30))


def test_facts_read_errors_still_become_fixed_typeerror():
    f = facts_of(30)
    object.__delattr__(f, "first_date")
    with pytest.raises(TypeError) as ei:
        build(f)
    assert str(ei.value) == "facts 內容不合法"


def test_only_the_facts_reading_helper_has_an_except_and_l0_construction_is_outside_it():
    tree = ast.parse(AD_SRC.read_text(encoding="utf-8"))
    handlers = [(fn.name, h) for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) for h in ast.walk(fn) if isinstance(h, ast.ExceptHandler)]
    owners = {n for n, _ in handlers}
    assert owners <= {"_to_float", "_read_facts", "build_stock_research_evidence_from_assembly"}, owners
    asm = next(fn for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) and fn.name == "build_stock_research_evidence_from_assembly")
    for t in [n for n in ast.walk(asm) if isinstance(n, ast.Try)]:
        assert not [c for stmt in t.body for c in ast.walk(stmt) if isinstance(c, ast.Call)]                       # 例外轉換段只含屬性讀取，不含任何呼叫（含 L0 建構）
    for fn in ast.walk(tree):
        if isinstance(fn, ast.FunctionDef) and fn.name == "_read_facts":
            called = {c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
            assert not called & {"StockResearchEvidence", "EvidenceItem", "_to_item"}      # 讀取段內不得建構 L0 物件
    main = next(fn for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) and fn.name == "build_stock_research_evidence")
    assert not [h for h in ast.walk(main) if isinstance(h, ast.ExceptHandler)]


# ── (f) 剩餘小缺口 ───────────────────────────────────────────────────
def test_adapter_gate_receives_real_values_not_constants(monkeypatch):
    seen = []

    def spy(label, declared, verified, basis):
        seen.append((label, declared, verified, basis))
        return True
    monkeypatch.setattr(AD, "source_basis_combination_allowed", spy)
    for facts, expected_basis, facts_verified in ((facts_of(30, verified=False), "unadjusted_declared", False),
                                                  (facts_of(30, verified=True), "unadjusted", True),
                                                  (facts_unv(30), "unverified", False)):
        for declared in (True, False):
            seen.clear()
            try:                                                                            # 後段 L0 檢查可能拒絕；只看閘收到的引數
                build(facts, source_user_declared=declared)
            except ValueError:
                pass
            assert seen == [(LOCAL, declared, facts_verified, expected_basis)], seen
    seen.clear()
    build_api(facts_of(30, verified=True))                                                  # 閘被 spy 放行、L0 測試期全放行
    assert seen == [(API, False, True, "unadjusted")]
    build(facts_of(30))                                                                     # 通過組合：正常建出
    assert seen[-1] == (LOCAL, True, False, "unadjusted_declared")


@pytest.mark.parametrize("make", [
    lambda: api_evidence(fetched_at=dt.datetime.max.replace(tzinfo=dt.timezone.utc)),
    lambda: api_evidence(fetched_at=dt.datetime.min.replace(tzinfo=dt.timezone(dt.timedelta(hours=14)))),
    lambda: api_evidence(fetched_at=dt.datetime(2026, 11, 18, 1, 30, tzinfo=dt.timezone.utc)),     # as_of 晚於取得時間
    lambda: api_evidence(fetched_at=dt.datetime(2026, 11, 21, 1, 30)),                              # naive
    lambda: api_evidence(fetched_at=dt.datetime(2026, 11, 21, 1, 30, tzinfo=_NoOffsetTZ())),
    lambda: evidence(fetched_at=FETCHED),                                                           # 本機匯入不得帶
])
def test_fetched_at_error_messages_never_echo_the_time_value(make):
    with pytest.raises((TypeError, ValueError)) as ei:
        make()
    msg = str(ei.value)
    for frag in ("9999", "0001", "2026", "+00:00", "+14:00", "UTC", "tzinfo", "datetime.datetime", "T01"):
        assert frag not in msg, (frag, msg)


@pytest.mark.parametrize("bad", [["a"], {"a": 1}, {"a"}, b"x", bytearray(b"x"), 5, None, 1.5, ("a",)])
def test_unhashable_or_wrong_type_source_label_gets_fixed_typeerror_everywhere(bad):
    f = facts_of(30)
    with pytest.raises(TypeError) as ei:
        build(f, source_label=bad)
    assert str(ei.value) == "source_label 必須是 str"
    with pytest.raises(TypeError) as ei2:
        evidence(source_label=bad)
    assert "unhashable" not in str(ei2.value)
    assert E.source_basis_combination_allowed(bad, True, False, "unadjusted_declared") is False   # 閘函式本身不丟內建錯誤


def test_gate_function_rejects_nonbool_flags_and_nonstr_basis_without_raising():
    for d, v in ((1, False), (True, 0), (None, False), ("True", False), (True, None), (np.bool_(True), False)):
        assert E.source_basis_combination_allowed(LOCAL, d, v, "unadjusted_declared") is False
    for pb in (None, 5, ["unverified"], b"unverified", {"a"}):
        assert E.source_basis_combination_allowed(API, False, False, pb) is False
        assert E.source_basis_combination_allowed(LOCAL, True, False, pb) is False


# ════════════════════════════════════════════════════════════════════
# 7. #1199 R23.123：本機 11549 使用者提交檔 — 一個封閉來源顯示值＋一個精確組合＋兩條固定限制句
#    （總管逐字核准；使用者提交＝取得方式，非口徑聲明；本類別使用真實核准表）
# ════════════════════════════════════════════════════════════════════
_L11549_LABEL = "使用者提交檔｜證交所上市個股日成交資訊（資料集 11549）｜授權 OGDL 第1版｜官方下載路徑未驗證"
_L11549_SINGLE = "僅單日一根，均線等指標需更多日資料，未補 0。"
_L11549_UNIT = "量為檔內「成交股數」欄原值，單位未經系統驗證。"
_L11549_ITEMS = (E.LIMITATION_BASIS_UNVERIFIED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY)
_FM_LABEL = "FinMind 資料集 TaiwanStockPrice（您的帳號取得）"
_FM_UNIT = "量為資料來源回傳的原值，單位未經系統驗證。"


def local11549_evidence(**kw):
    """核准的本機 11549 組合：declared=False、verified=False、unverified、fetched_at=None、單日一根。"""
    base = dict(source_label=LOCAL_TWSE, source_user_declared=False, price_basis="unverified", price_basis_verified=False,
                fetched_at=None, bar_count=1, first_date=ASOF, items=items_of(noeval_item_or_missing),
                support_resistance_bars=None, limitations=_L11549_ITEMS + (_L11549_SINGLE, _L11549_UNIT))
    base.update(kw)
    return evidence(**base)


def noeval_item_or_missing(key):
    return EvidenceItem(key, 1.5, F.OK, None) if key == "close" else miss_item(key)


class TestLocal11549Approval:
    def test_label_is_verbatim_and_within_source_max_len(self):
        from shared.ui2_contract.quote_view import SOURCE_MAX_LEN
        assert E.SOURCE_LABEL_LOCAL_TWSE_DAILY_11549 == _L11549_LABEL
        assert 0 < len(_L11549_LABEL) <= SOURCE_MAX_LEN and _L11549_LABEL == _L11549_LABEL.strip()
        assert _L11549_LABEL in E.SOURCE_LABELS
        assert _L11549_LABEL not in E.LOCAL_SOURCE_LABELS                                  # 不沿用舊本機「declared=True／fetched_at=None」語意
        assert TWSE != _L11549_LABEL and LOCAL != _L11549_LABEL                           # 既有三個 label 一字不動
        assert LOCAL == "本機匯入（使用者提供檔案）" and TWSE == "證交所（TWSE）上市個股日成交資訊｜資料集 11549｜OGDL 第1版"

    def test_exact_combo_is_approved_and_constructible(self):
        combo = (_L11549_LABEL, False, False, "unverified")
        assert combo in E.APPROVED_SOURCE_BASIS_COMBOS and E.source_basis_combination_allowed(*combo) is True
        ev = local11549_evidence()
        assert (ev.source_label, ev.source_user_declared, ev.price_basis_verified, ev.price_basis) == combo
        assert ev.fetched_at is None and ev.bar_count == 1

    def test_old_three_combos_unchanged_and_five_total(self):
        assert E.APPROVED_SOURCE_BASIS_COMBOS == frozenset({
            (LOCAL, True, False, "unadjusted_declared"), (API, False, False, "unverified"), (TWSE, False, False, "unverified"),
            (_L11549_LABEL, False, False, "unverified"), (_FM_LABEL, False, False, "unverified")})
        assert E.MSG_SOURCE_BASIS_NOT_APPROVED == "口徑來源說明未核准，暫不支援"

    def test_negative_other_combos_for_the_new_label_are_rejected(self):
        for d, v, pb in [(True, False, "unadjusted_declared"), (True, False, "unverified"), (False, False, "unadjusted_declared"),
                         (False, True, "unadjusted"), (True, True, "unadjusted"), (True, False, "unadjusted")]:
            assert E.source_basis_combination_allowed(_L11549_LABEL, d, v, pb) is False, (d, v, pb)
            with pytest.raises(ValueError):
                _combo_evidence(_L11549_LABEL, d, v, pb)

    def test_negative_unapproved_or_off_by_one_labels_are_rejected(self):
        for bad in (_L11549_LABEL + " ", _L11549_LABEL[:-1], _L11549_LABEL.replace("11549", "11371"), _L11549_LABEL.replace("第1版", "第2版"),
                    _L11549_LABEL.replace("未驗證", "已驗證"), "使用者提交檔", "使用者提交檔｜任意文字", ""):
            assert E.source_basis_combination_allowed(bad, False, False, "unverified") is False
            with pytest.raises(ValueError):
                local11549_evidence(source_label=bad)

    def test_l3_alias_names_are_the_same_objects_and_do_not_widen_anything(self):
        assert E.SOURCE_LABEL_USER_SUBMITTED_11549 is E.SOURCE_LABEL_LOCAL_TWSE_DAILY_11549 and E.SOURCE_LABEL_USER_SUBMITTED_11549 == _L11549_LABEL
        assert E.USER_SUBMITTED_11549_LIMITATIONS == (_L11549_SINGLE, _L11549_UNIT)             # 有序 tuple：單日句在前
        assert isinstance(E.USER_SUBMITTED_11549_LIMITATIONS, tuple) and set(E.USER_SUBMITTED_11549_LIMITATIONS) == set(E.LOCAL_11549_LIMITATIONS)
        assert len([n for n in E.SOURCE_LABELS if "11549" in n]) == 2 and len(E.SOURCE_LABELS) == 5   # 別名沒有新增任何 label（5＝4＋R23.136 的 FinMind 帳號取得）
        assert len(E.APPROVED_SOURCE_BASIS_COMBOS) == 5 and len(E.FIXED_LIMITATIONS) == 12

    def test_two_limitations_verbatim_and_closed_set(self):
        assert E.LIMITATION_LOCAL_11549_SINGLE_BAR == _L11549_SINGLE and E.LIMITATION_LOCAL_11549_VOLUME_UNIT == _L11549_UNIT
        assert E.LOCAL_11549_LIMITATIONS == frozenset({_L11549_SINGLE, _L11549_UNIT})
        assert E.limitation_allowed(_L11549_SINGLE) and E.limitation_allowed(_L11549_UNIT)
        assert E.FIXED_LIMITATIONS >= E.LOCAL_11549_LIMITATIONS
        assert len(E.FIXED_LIMITATIONS) == 12                                              # 原 9 句＋本機 11549 兩句＋R23.136 的 FinMind 量單位一句；未放寬其他句
        for s_ in E.LOCAL_11549_LIMITATIONS:
            assert all(w not in s_ for w in E.DECLARED_WORDING)                            # 不含「聲明」「使用者」
            assert s_ not in E.UNVERIFIED_BASIS_SENTENCES and s_ not in E.DECLARED_BASIS_SENTENCES

    def test_near_miss_sentences_are_still_rejected(self):
        for bad in (_L11549_SINGLE[:-1], _L11549_SINGLE.replace("單日", "兩日"), _L11549_SINGLE + " ", _L11549_UNIT.replace("未經", "已經"),
                    _L11549_UNIT.replace("原值", "調整值"), "量為檔內「成交股數」欄原值。", "僅單日一根。"):
            assert E.limitation_allowed(bad) is False, bad
            with pytest.raises(ValueError):
                local11549_evidence(limitations=_L11549_ITEMS + (bad,))

    def test_sentences_accepted_only_for_the_new_source(self):
        for sent in (_L11549_SINGLE, _L11549_UNIT):
            with pytest.raises(ValueError):
                api_evidence(limitations=UNV_NEUTRAL + (sent,))
            with pytest.raises(ValueError):
                api_evidence(source_label=TWSE, limitations=UNV_NEUTRAL + (sent,))
            with pytest.raises(ValueError):
                evidence(limitations=UNVERIFIED + (sent,))                                 # 舊本機匯入來源也不可含
            with pytest.raises(ValueError):
                evidence(source_label=FM_LOCAL, source_user_declared=False, price_basis="unverified", price_basis_verified=False,
                         fetched_at=FETCHED, limitations=UNV_NEUTRAL + (sent,))            # R23.136：新 FinMind 來源也不可含 11549 專用句
        assert local11549_evidence(limitations=_L11549_ITEMS + (_L11549_UNIT,)).limitations[-1] == _L11549_UNIT

    def test_single_bar_sentence_requires_bar_count_one(self):
        with pytest.raises(ValueError):
            local11549_evidence(bar_count=2, first_date="2026-11-19")
        assert local11549_evidence(bar_count=2, first_date="2026-11-19", limitations=_L11549_ITEMS + (_L11549_UNIT,)).bar_count == 2

    def test_duplicate_and_declared_wording_still_rejected_for_new_source(self):
        with pytest.raises(ValueError):
            local11549_evidence(limitations=_L11549_ITEMS + (_L11549_SINGLE, _L11549_SINGLE))
        with pytest.raises(ValueError):
            local11549_evidence(limitations=_L11549_ITEMS + (E.LIMITATION_UNVERIFIED_DECLARED,))   # 含「聲明」「使用者」仍拒
        with pytest.raises(ValueError):
            local11549_evidence(limitations=(E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY, _L11549_UNIT))  # 缺中性口徑句仍拒



# ════════════════════════════════════════════════════════════════════
# 8. #1199 R23.136：本機 FinMind 帳號取得 — 一個封閉來源顯示值＋一個精確組合＋一條量單位限制句（總管逐字核准；P F6／F7）
#    本類別使用真實核准表。「您的帳號取得」是取得方式，不是口徑聲明，也不構成第三方資料權利授權。
# ════════════════════════════════════════════════════════════════════
_FM_ITEMS = (E.LIMITATION_BASIS_UNVERIFIED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY)
_FORBIDDEN_FM_WORDS = ("使用者", "聲明", "自述", "查無", "停牌", "無成交", "無交易", "已驗證", "官方", "保證", "即時", "raw_http")


def fm_evidence(**kw):
    """核准的 FinMind 帳號取得組合：declared=False、verified=False、unverified；fetched_at 為台北時區的 aware datetime（真值轉換）。"""
    base = dict(source_label=FM_LOCAL, source_user_declared=False, price_basis="unverified", price_basis_verified=False,
                fetched_at=FETCHED_TPE, limitations=_FM_ITEMS + (_FM_UNIT,))
    base.update(kw)
    return evidence(**base)


class TestFinmindLocalAccountApproval:
    def test_label_is_verbatim_and_within_source_max_len(self):
        from shared.ui2_contract.quote_view import SOURCE_MAX_LEN
        assert E.SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT == _FM_LABEL == FM_LOCAL
        assert 0 < len(_FM_LABEL) <= SOURCE_MAX_LEN and _FM_LABEL == _FM_LABEL.strip()
        assert _FM_LABEL in E.SOURCE_LABELS and _FM_LABEL not in E.LOCAL_SOURCE_LABELS
        assert not [w for w in _FORBIDDEN_FM_WORDS if w in _FM_LABEL]                      # 不冒稱使用者聲明／官方／即時／已驗證，也不含工程字樣 raw_http

    def test_old_finmind_label_and_its_combo_are_kept_verbatim(self):
        assert API == "FinMind:TaiwanStockPrice:raw_http" and API != _FM_LABEL
        assert (API, False, False, "unverified") in E.APPROVED_SOURCE_BASIS_COMBOS
        assert api_evidence().source_label == API

    def test_exact_combo_is_approved_and_constructible(self):
        combo = (_FM_LABEL, False, False, "unverified")
        assert combo in E.APPROVED_SOURCE_BASIS_COMBOS and E.source_basis_combination_allowed(*combo) is True
        ev = fm_evidence()
        assert (ev.source_label, ev.source_user_declared, ev.price_basis_verified, ev.price_basis) == combo
        assert ev.fetched_at is not None and ev.fetched_at.utcoffset() == dt.timedelta(hours=8) and ev.fetched_at == FETCHED

    def test_negative_other_combos_for_the_new_label_are_rejected(self):
        for d, v, pb in [(True, False, "unadjusted_declared"), (True, False, "unverified"), (False, False, "unadjusted_declared"),
                         (False, True, "unadjusted"), (True, True, "unadjusted"), (True, False, "unadjusted")]:
            assert E.source_basis_combination_allowed(_FM_LABEL, d, v, pb) is False, (d, v, pb)
            with pytest.raises(ValueError):
                _combo_evidence(_FM_LABEL, d, v, pb)

    def test_negative_off_by_one_labels_are_rejected(self):
        for bad in (_FM_LABEL + " ", _FM_LABEL[:-1], _FM_LABEL.replace("您的", "使用者的"), _FM_LABEL.replace("TaiwanStockPrice", "TaiwanStockInfo"),
                    _FM_LABEL.replace("您的帳號取得", "官方直連"), "FinMind 資料集 TaiwanStockPrice", "FinMind", ""):
            assert E.source_basis_combination_allowed(bad, False, False, "unverified") is False
            with pytest.raises(ValueError):
                fm_evidence(source_label=bad)

    def test_volume_unit_sentence_verbatim_closed_set_and_wording(self):
        assert E.LIMITATION_FINMIND_VOLUME_UNIT == _FM_UNIT
        assert E.FINMIND_LOCAL_LIMITATIONS == frozenset({_FM_UNIT}) and E.limitation_allowed(_FM_UNIT)
        assert _FM_UNIT in E.FIXED_LIMITATIONS and _FM_UNIT not in E.LOCAL_11549_LIMITATIONS
        assert all(w not in _FM_UNIT for w in E.DECLARED_WORDING)
        assert _FM_UNIT not in E.UNVERIFIED_BASIS_SENTENCES and _FM_UNIT not in E.DECLARED_BASIS_SENTENCES
        assert "股" not in _FM_UNIT and "張" not in _FM_UNIT                                  # 單位 NV：不寫股／張

    def test_sentence_accepted_only_for_the_new_source(self):
        assert fm_evidence().limitations[-1] == _FM_UNIT
        assert fm_evidence(limitations=_FM_ITEMS).limitations == _FM_ITEMS                    # 允許含、非強制（證據層沒有量欄位）
        with pytest.raises(ValueError):
            api_evidence(limitations=UNV_NEUTRAL + (_FM_UNIT,))                               # 舊 FinMind 離線候選標籤不可含
        with pytest.raises(ValueError):
            api_evidence(source_label=TWSE, limitations=UNV_NEUTRAL + (_FM_UNIT,))
        with pytest.raises(ValueError):
            evidence(limitations=UNVERIFIED + (_FM_UNIT,))                                    # 舊本機匯入來源也不可含
        with pytest.raises(ValueError):
            local11549_evidence(limitations=_L11549_ITEMS + (_FM_UNIT,))                      # 本機 11549 也不可含

    def test_near_miss_sentences_are_still_rejected(self):
        for bad in (_FM_UNIT[:-1], _FM_UNIT.replace("未經", "已經"), _FM_UNIT.replace("原值", "調整值"), _FM_UNIT + " ",
                    "量為資料來源回傳的原值，單位為股。", "量為資料來源回傳的原值。", "量單位未驗證。"):
            assert E.limitation_allowed(bad) is False, bad
            with pytest.raises(ValueError):
                fm_evidence(limitations=_FM_ITEMS + (bad,))

    def test_duplicate_declared_wording_and_missing_neutral_sentence_still_rejected(self):
        with pytest.raises(ValueError):
            fm_evidence(limitations=_FM_ITEMS + (_FM_UNIT, _FM_UNIT))
        with pytest.raises(ValueError):
            fm_evidence(limitations=_FM_ITEMS + (E.LIMITATION_UNVERIFIED_DECLARED,))         # 含「聲明」「使用者」仍拒
        with pytest.raises(ValueError):
            fm_evidence(limitations=(E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY, _FM_UNIT))   # 缺中性口徑句仍拒

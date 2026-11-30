"""研究證據端到端合成整合（R23.80／R23.81）：TWSE 11549 中文表頭 CSV bytes → A 的解析器 → `OhlcvRow` → `rows_to_bars_frame`
→ A 的 `assemble_twse_source_facts`（同一次真 `build_stock_research_facts(basis_verified=False, basis_source='unverified')`）
→ B 的來源綁定入口 `build_stock_research_evidence_from_assembly`（R23.84）。

全離線、純函式、合成資料（沿 A 的合成契約；**不證明官方實檔能被解析**，見 `twse_daily_ohlcv` 的 NV 清單）。`pipeline()` 走 A 的橋接
（同一次 facts＋來源／as_of／fetched_at／天數成對）；`pipeline_manual()` 保留底層入口（直接餵 facts）供「口徑組合」負控使用。

證據層本身不含成交量；原始成交股數不除千改以 facts 前的 bars 核對。
"""
from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import io
import sys
from types import SimpleNamespace

import pandas as pd
import pytest

import src.data.stock.twse_daily_ohlcv as tw
import src.services.stock_research_source_adapter as bridge
from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract import stock_research_evidence as E
from shared.ui2_contract.models import VALUE_BEARING_STATES, FieldState as F, JudgementState as J
from src.compute.strategy import stock_research_facts as SF
from src.data.stock.stock_latest_ohlcv import (
    SOURCE_FINMIND_STOCK_PRICE, STATE_INVALID_DATA, STATE_INVALID_SYMBOL, STATE_NO_DATA, STATE_OK, StockLatestOhlcv,
    rows_to_bars_frame,
)
from src.data.stock.stock_local_ohlcv import SOURCE_LOCAL_IMPORT
from src.services.stock_research_evidence_adapter import (
    MSG_ASSEMBLY_INCONSISTENT, MSG_ASSEMBLY_SHAPE, MSG_SOURCE_LABEL_MISMATCH, build_stock_research_evidence,
    build_stock_research_evidence_from_assembly,
)

TODAY = dt.date(2026, 7, 1)                   # 週三
D = dt.date(2026, 6, 30)                      # 週二：預期最新交易日 7/1 → 落後 1 天
FETCHED = dt.datetime(2026, 7, 1, 10, 0, tzinfo=dt.timezone(dt.timedelta(hours=8)))
HEADER = ["日期", "證券代號", "證券名稱", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數"]
NEEDLE = "ZZSECRETMARKZZ"
TWSE = E.SOURCE_LABEL_TWSE_DAILY_11549


def _row(code="0050", *, date_="2026-06-30", vol="1234567", open_="130.5", high="131", low="129.5", close="130"):
    return [date_, code, "名稱", vol, "160000000", open_, high, low, close, "0.5", "5000"]


def _csv(rows=None, header=None) -> bytes:
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(HEADER if header is None else header)
    for r in (rows if rows is not None else [_row()]):
        w.writerow(r)
    return out.getvalue().encode("utf-8")


class Out:
    """串接結果：`parsed` 一定有；失敗時其餘為 None（失敗不進 facts、不產證據）。"""
    def __init__(self, parsed, bars=None, facts=None, evidence=None, days=None, assembly=None):
        self.parsed, self.bars, self.facts, self.evidence, self.days, self.assembly = parsed, bars, facts, evidence, days, assembly


def pipeline(data, symbol="0050", *, today=TODAY, fetched_at=FETCHED, declared=False, label=None):
    """A 的橋接（assemble_twse_source_facts）→ B 的來源綁定入口。`label=None`＝用組裝物所載來源。"""
    parsed = tw.parse_twse_daily_ohlcv_csv(data, symbol, today=today, fetched_at=fetched_at)
    if parsed.state != STATE_OK:
        return Out(parsed)
    asm = bridge.assemble_twse_source_facts(parsed, today=today)
    ev = build_stock_research_evidence_from_assembly(asm, source_label=asm.source if label is None else label,
                                                     source_user_declared=declared)
    return Out(parsed, rows_to_bars_frame(parsed.rows), asm.facts, ev, asm.staleness_days, asm)


def pipeline_manual(data, symbol="0050", *, today=TODAY, fetched_at=FETCHED, declared=False, label=None, facts_kw=None):
    """底層入口：公開函式串接、直接餵 facts（不綁定來源）；供口徑組合負控。"""
    parsed = tw.parse_twse_daily_ohlcv_csv(data, symbol, today=today, fetched_at=fetched_at)
    if parsed.state != STATE_OK:
        return Out(parsed)
    bars = rows_to_bars_frame(parsed.rows)
    kw = dict(basis_verified=False, basis_source="unverified") if facts_kw is None else facts_kw
    facts = SF.build_stock_research_facts(bars, as_of=parsed.data_date, **kw)
    days = staleness_days(parsed.data_date, today=today)
    ev = build_stock_research_evidence(facts, symbol=parsed.symbol, source_label=parsed.source if label is None else label,
                                       staleness_days=days, fetched_at=parsed.fetched_at, source_user_declared=declared)
    return Out(parsed, bars, facts, ev, days)


def by(ev):
    return {i.key: i for i in ev.items}


# ════════════════════════════════════════════════════════════════════
# 1. 成功路徑（單日一根）
# ════════════════════════════════════════════════════════════════════
class TestHappyPath:
    def test_source_label_is_the_parsers_own_label_and_is_controlled(self):
        o = pipeline(_csv())
        assert o.parsed.source == tw.SOURCE_LABEL == E.SOURCE_LABEL_TWSE_DAILY_11549 == o.evidence.source_label
        assert o.evidence.source_user_declared is False and o.evidence.price_basis_verified is False
        assert o.evidence.price_basis == "unverified"

    def test_single_bar_close_is_ok_and_every_history_indicator_is_missing_insufficient_bars(self):
        o = pipeline(_csv())
        d = by(o.evidence)
        assert o.facts.bar_count == o.evidence.bar_count == 1 and len(o.bars) == 1
        assert d["close"].status is F.OK and d["close"].value == 130.0 and d["close"].missing_reason is None
        for k in ("ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "rsi14", "volume_ratio5", "bias20_pct",
                  "support_20d", "resistance_20d", "overextension_level", "overheated"):
            assert d[k].status is F.MISSING and d[k].value is None and d[k].missing_reason == "insufficient_bars", k
        assert o.evidence.support_resistance_bars is None

    def test_no_value_is_zero_or_false_for_missing_indicators(self):
        for it in pipeline(_csv()).evidence.items:
            if it.key != "close":
                assert it.value is None and it.value != 0.0 and it.value is not False

    def test_limitations_neutral_basis_sentence_and_session_sentence_exactly_once_and_no_declared_wording(self):
        ev = pipeline(_csv()).evidence
        assert ev.limitations[:3] == (E.LIMITATION_BASIS_UNVERIFIED, E.LIMITATION_MA_REFERENCE, E.LIMITATION_SESSION_ONLY)
        assert ev.limitations.count(E.LIMITATION_BASIS_UNVERIFIED) == 1 and ev.limitations.count(E.LIMITATION_SESSION_ONLY) == 1
        assert any(s.startswith(E.LIMITATION_INSUFFICIENT_PREFIX) for s in ev.limitations)
        for s in ev.limitations:
            assert "聲明" not in s and "使用者" not in s
        assert not set(ev.limitations) & (E.DECLARED_BASIS_SENTENCES | {E.LIMITATION_VERIFIED_UNADJUSTED})

    def test_fetched_at_is_reported_as_given_and_data_date_is_separate(self):
        o = pipeline(_csv(), fetched_at=FETCHED)
        assert o.evidence.fetched_at == FETCHED and o.evidence.as_of == D.isoformat() != TODAY.isoformat()
        assert o.evidence.first_date == D.isoformat()

    def test_unknown_fetched_at_stays_none_never_inferred_from_as_of_or_today(self):
        o = pipeline(_csv(), fetched_at=None)
        assert o.parsed.fetched_at is None and o.evidence.fetched_at is None
        assert o.evidence.as_of == D.isoformat()

    @pytest.mark.parametrize("symbol,code", [("0050", "0050"), ("00631L", "00631L"), ("00980A", "00980A"), ("2330", "2330")])
    def test_leading_zeros_and_suffix_letters_are_preserved_end_to_end(self, symbol, code):
        o = pipeline(_csv([_row(code)]), symbol)
        assert o.evidence.symbol == code and o.parsed.symbol == code

    def test_picks_only_the_requested_row_when_the_file_has_many(self):
        data = _csv([_row("2330", close="900", high="905", low="890", open_="895"), _row("0050"),
                     _row("2317", close="100", high="101", low="99", open_="100")])
        assert by(pipeline(data).evidence)["close"].value == 130.0
        assert by(pipeline(data, "2330").evidence)["close"].value == 900.0

    def test_raw_share_volume_is_not_divided_by_a_thousand(self):
        o = pipeline(_csv([_row(vol="1234567")]))
        assert o.parsed.rows[0].volume_shares == 1234567.0
        assert float(o.bars["volume"].iloc[-1]) == 1234567.0

    def test_true_zero_volume_is_a_valid_zero_not_missing(self):
        o = pipeline(_csv([_row(vol="0")]))
        assert o.parsed.state == STATE_OK and float(o.bars["volume"].iloc[-1]) == 0.0
        assert o.evidence.items[0].value == 130.0

    def test_single_day_is_not_duplicated_into_fake_history(self):
        o = pipeline(_csv())
        assert len(o.parsed.rows) == 1 and o.bars.shape[0] == 1 and o.facts.bar_count == 1
        assert o.facts.ma[5] is None and o.facts.rsi14 is None

    def test_evidence_is_built_from_the_real_facts_values(self):
        o = pipeline(_csv())
        assert by(o.evidence)["close"].value == o.facts.close == 130.0
        assert o.evidence.limitations == tuple(o.facts.limitations)                      # unverified 路徑：facts 已含 session 句，不重複附加

    def test_outputs_contain_no_raw_rows_paths_or_other_symbols(self):
        data = _csv([_row("2330", close="900", high="905", low="890", open_="895"), _row("0050")])
        blob = repr(pipeline(data).evidence)
        for bad in ("2330", "900", "名稱", "160000000", "1234567", ".csv", "ZZ"):
            assert bad not in blob, bad


# ════════════════════════════════════════════════════════════════════
# 2. 新鮮度（以 shared.staleness 與固定 today 計算）
# ════════════════════════════════════════════════════════════════════
class TestFreshness:
    def test_one_day_behind_is_fresh(self):
        o = pipeline(_csv())
        assert o.days == 1 and o.evidence.freshness is F.OK and o.evidence.staleness_days == 1
        assert by(o.evidence)["close"].status is F.OK

    @pytest.mark.parametrize("raw,days,fresh", [("2026-06-24", 7, True), ("2026-06-23", 8, False), ("2026-06-15", 16, False)])
    def test_stale_boundary_follows_the_existing_threshold(self, raw, days, fresh):
        assert STALE_DAYS_DAILY == 7
        o = pipeline(_csv([_row(date_=raw)]))
        assert o.days == days
        assert o.evidence.freshness is (F.OK if fresh else F.STALE)
        assert by(o.evidence)["close"].status is (F.OK if fresh else F.STALE)

    def test_stale_data_is_never_marked_fresh(self):
        o = pipeline(_csv([_row(date_="2026-06-01")]))
        assert o.evidence.freshness is F.STALE
        assert F.OK not in {i.status for i in o.evidence.items}
        assert by(o.evidence)["close"].value == 130.0                                       # 值仍可看，但標 STALE

    def test_data_dated_after_the_expected_trading_day_is_undeterminable_not_fresh(self):
        sat = dt.date(2026, 7, 4)                                                           # 週六：預期最新交易日＝週五 7/3
        o = pipeline(_csv([_row(date_="2026-07-04")]), today=sat, fetched_at=dt.datetime(2026, 7, 4, 10, 0, tzinfo=dt.timezone.utc))
        assert o.parsed.state == STATE_OK and o.days == -1
        assert o.evidence.freshness is J.UNDETERMINABLE and o.evidence.staleness_days is None
        assert not [i for i in o.evidence.items if i.status in VALUE_BEARING_STATES]

    def test_weekend_today_counts_back_to_the_last_trading_day(self):
        sun = dt.date(2026, 7, 5)                                                           # 週日；資料日週五 7/3 → 0 天
        o = pipeline(_csv([_row(date_="2026-07-03")]), today=sun, fetched_at=dt.datetime(2026, 7, 5, 10, 0, tzinfo=dt.timezone.utc))
        assert o.days == 0 and o.evidence.freshness is F.OK

    def test_future_dated_row_is_rejected_by_the_parser_and_never_reaches_facts(self):
        o = pipeline(_csv([_row(date_="2026-07-02")]), today=TODAY)
        assert o.parsed.state == STATE_INVALID_DATA and o.facts is None and o.evidence is None


# ════════════════════════════════════════════════════════════════════
# 3. 失敗不假成功（不進 facts、不產證據）
# ════════════════════════════════════════════════════════════════════
class TestFailuresNeverBecomeEvidence:
    @pytest.fixture(autouse=True)
    def _facts_must_not_run(self, monkeypatch):
        monkeypatch.setattr(SF, "build_stock_research_facts", lambda *a, **k: pytest.fail("facts built for a failed parse"))
        monkeypatch.setattr(sys.modules[__name__], "build_stock_research_evidence",
                            lambda *a, **k: pytest.fail("evidence built for a failed parse"))

    @pytest.mark.parametrize("name,data,symbol,state,reason", [
        ("symbol not in file", _csv([_row("2330")]), "0050", STATE_NO_DATA, tw.REASON_SYMBOL_NOT_IN_FILE),
        ("header only", _csv([]), "0050", STATE_NO_DATA, tw.REASON_NO_DATA_ROWS),
        ("no trade price", _csv([_row(open_="--", high="--", low="--", close="--")]), "0050", STATE_INVALID_DATA, tw.REASON_NO_TRADE_PRICE),
        ("date missing", _csv([_row(date_="--")]), "0050", STATE_INVALID_DATA, tw.REASON_DATE_MISSING),
        ("date empty", _csv([_row(date_="")]), "0050", STATE_INVALID_DATA, tw.REASON_DATE_MISSING),
        ("duplicate rows", _csv([_row(), _row()]), "0050", STATE_INVALID_DATA, tw.REASON_DUPLICATE_SYMBOL_ROWS),
        ("english header", _csv(header=["Date", "Code", "Name", "TradeVolume", "TradeValue", "OpeningPrice", "HighestPrice",
                                        "LowestPrice", "ClosingPrice", "Change", "Transaction"]), "0050", STATE_INVALID_DATA, None),
        ("zero price", _csv([_row(close="0")]), "0050", STATE_INVALID_DATA, None),
        ("negative volume", _csv([_row(vol="-1")]), "0050", STATE_INVALID_DATA, None),
        ("garbage bytes", b"\xff\xfe\x00garbage", "0050", STATE_INVALID_DATA, None),
        ("invalid symbol", _csv(), "..", STATE_INVALID_SYMBOL, None),
        ("empty file", b"", "0050", STATE_INVALID_DATA, None),
    ])
    def test_failed_parse_yields_no_facts_and_no_evidence(self, name, data, symbol, state, reason):
        o = pipeline(data, symbol)
        assert o.parsed.state == state, name
        assert o.parsed.rows == () and o.facts is None and o.evidence is None and o.bars is None
        if reason is not None:
            assert reason in o.parsed.reasons, (name, o.parsed.reasons)
        with pytest.raises(ValueError):
            rows_to_bars_frame(o.parsed.rows)                                                # 空 rows 不可能被誤轉成 bars

    def test_failure_reasons_never_echo_other_rows_or_marks(self):
        o = pipeline(_csv([_row(NEEDLE), _row("0050", close="--", open_="--", high="--", low="--")]))
        assert NEEDLE not in repr(o.parsed)


# ════════════════════════════════════════════════════════════════════
# 4. 來源／口徑一致性（不回歸 FinMind 與本機路徑；不得升格）
# ════════════════════════════════════════════════════════════════════
class TestSourceBasisConsistency:
    def test_twse_with_declared_true_is_rejected(self):
        with pytest.raises(ValueError):
            pipeline(_csv(), declared=True)

    def test_twse_with_user_declared_facts_and_declared_true_is_rejected(self):
        for kw in (dict(basis_verified=False), dict(basis_verified=False, basis_source="user_declared")):
            with pytest.raises(ValueError):
                pipeline_manual(_csv(), declared=True, facts_kw=kw)                                 # 本機語意只屬本機匯入來源

    def test_twse_with_legacy_declared_facts_is_rejected(self):
        with pytest.raises(ValueError):
            pipeline_manual(_csv(), facts_kw=dict(basis_verified=False))                            # 「由使用者聲明」口徑不能掛 TWSE 來源

    def test_twse_with_user_declared_source_facts_is_rejected(self):
        with pytest.raises(ValueError):
            pipeline_manual(_csv(), facts_kw=dict(basis_verified=False, basis_source="user_declared"))

    @pytest.mark.parametrize("kw", [dict(), dict(basis_verified=True), dict(basis_verified=True, basis_source="verified")])
    def test_twse_with_verified_facts_is_rejected(self, kw):
        with pytest.raises(ValueError):
            pipeline_manual(_csv(), facts_kw=kw)                                                    # 沒有證據欄位可證明為何已驗證

    def test_finmind_label_with_same_bars_still_works_with_unverified_facts(self):
        o = pipeline_manual(_csv(), label=SOURCE_FINMIND_STOCK_PRICE)                              # 底層入口：不綁定 facts 來源
        assert o.evidence.source_label == SOURCE_FINMIND_STOCK_PRICE and o.evidence.price_basis == "unverified"
        assert o.evidence.limitations == pipeline(_csv()).evidence.limitations

    def test_local_import_path_unchanged_for_the_same_bars(self):
        parsed = tw.parse_twse_daily_ohlcv_csv(_csv(), "0050", today=TODAY, fetched_at=None)
        bars = rows_to_bars_frame(parsed.rows)
        facts = SF.build_stock_research_facts(bars, as_of=parsed.data_date, basis_verified=False)       # 本機匯入＝使用者聲明
        ev = build_stock_research_evidence(facts, symbol="0050", source_label=SOURCE_LOCAL_IMPORT, staleness_days=1,
                                           fetched_at=None, source_user_declared=True)
        assert ev.source_label == E.SOURCE_LABEL_LOCAL_IMPORT and ev.price_basis == "unadjusted_declared"
        assert E.LIMITATION_UNVERIFIED_DECLARED in ev.limitations and E.LIMITATION_BASIS_UNVERIFIED not in ev.limitations
        assert ev.limitations.count(E.LIMITATION_SESSION_ONLY) == 1
        assert [(i.key, i.value, i.status) for i in ev.items] == [(i.key, i.value, i.status) for i in pipeline(_csv()).evidence.items]

    def test_local_label_with_unverified_facts_is_rejected(self):
        with pytest.raises(ValueError):
            pipeline_manual(_csv(), label=SOURCE_LOCAL_IMPORT, fetched_at=None)

    def test_uncontrolled_source_label_is_rejected_end_to_end(self):
        with pytest.raises(ValueError):
            pipeline(_csv(), label=tw.SOURCE_LABEL + " ")
        with pytest.raises(ValueError):
            pipeline(_csv(), label="證交所（TWSE）上市個股日成交資訊")

    def test_attribution_text_is_not_leaked_into_the_evidence(self):
        o = pipeline(_csv())
        assert o.parsed.attribution and o.parsed.attribution not in repr(o.evidence)

    def test_evidence_is_deterministic_for_the_same_input(self):
        assert pipeline(_csv()).evidence == pipeline(_csv()).evidence

    def test_pipeline_does_not_mutate_the_parsed_result_or_bars(self):
        o = pipeline(_csv())
        before = (o.parsed, o.bars.copy())
        pipeline(_csv())
        assert o.parsed == before[0] and o.bars.equals(before[1]) and isinstance(o.bars, pd.DataFrame)


# ════════════════════════════════════════════════════════════════════
# 5. 來源綁定（R23.84；封閉 A SF-1／B SF-3）：標籤必須與組裝物所載來源一致
# ════════════════════════════════════════════════════════════════════
def _result_from_rows(source, *, fetched_at=FETCHED):
    """同一組 TWSE 解析出的 bars，包成 FinMind／本機形狀的 `StockLatestOhlcv`（只為造出另一來源的組裝物）。"""
    parsed = tw.parse_twse_daily_ohlcv_csv(_csv(), "0050", today=TODAY, fetched_at=None)
    rows = parsed.rows
    return StockLatestOhlcv(state=STATE_OK, symbol="0050", rows=rows, latest=rows[-1], as_of=rows[-1].date, fetched_at=fetched_at,
                            source=source, authenticated=False, error_code=None, reasons=(), n_rows=len(rows))


def _asm(source):
    if source == "twse":
        return bridge.assemble_twse_source_facts(tw.parse_twse_daily_ohlcv_csv(_csv(), "0050", today=TODAY, fetched_at=FETCHED), today=TODAY)
    if source == "finmind":
        return bridge.assemble_source_facts(_result_from_rows(SOURCE_FINMIND_STOCK_PRICE), today=TODAY, basis_verified=False,
                                            basis_source="unverified")
    return bridge.assemble_source_facts(_result_from_rows(SOURCE_LOCAL_IMPORT), today=TODAY, basis_verified=False, basis_source="unverified")


_LABELS = {"twse": E.SOURCE_LABEL_TWSE_DAILY_11549, "finmind": E.SOURCE_LABEL_FINMIND_STOCK_PRICE, "local": E.SOURCE_LABEL_LOCAL_IMPORT}


class TestSourceBinding:
    def test_labels_mirror_the_bridge_constants_verbatim(self):
        assert bridge.SOURCE_LABEL_TWSE_11549 == tw.SOURCE_LABEL == E.SOURCE_LABEL_TWSE_DAILY_11549
        assert E.SOURCE_LABEL_FINMIND_STOCK_PRICE == SOURCE_FINMIND_STOCK_PRICE and E.SOURCE_LABEL_LOCAL_IMPORT == SOURCE_LOCAL_IMPORT
        for k, a in (("twse", _asm("twse")), ("finmind", _asm("finmind")), ("local", _asm("local"))):
            assert a.source == _LABELS[k]

    @pytest.mark.parametrize("asm_src", ["twse", "finmind"])
    def test_matching_label_is_accepted_for_the_two_approved_unverified_sources(self, asm_src):
        ev = build_stock_research_evidence_from_assembly(_asm(asm_src), source_label=_LABELS[asm_src], source_user_declared=False)
        assert ev.source_label == _LABELS[asm_src] and ev.price_basis == "unverified" and ev.source_user_declared is False

    @pytest.mark.parametrize("asm_src,label_src", [(a, b) for a in ("twse", "finmind", "local") for b in ("twse", "finmind", "local") if a != b])
    @pytest.mark.parametrize("declared", [False, True])
    def test_every_cross_source_label_is_rejected_with_the_fixed_code(self, asm_src, label_src, declared):
        with pytest.raises(ValueError) as ei:
            build_stock_research_evidence_from_assembly(_asm(asm_src), source_label=_LABELS[label_src], source_user_declared=declared)
        assert str(ei.value) == MSG_SOURCE_LABEL_MISMATCH == "source_label_mismatch"
        assert NEEDLE not in str(ei.value) and "TWSE" not in str(ei.value) and "FinMind" not in str(ei.value)

    def test_twse_facts_with_finmind_label_and_finmind_facts_with_twse_label_are_the_two_headline_cases(self):
        with pytest.raises(ValueError):
            pipeline(_csv(), label=E.SOURCE_LABEL_FINMIND_STOCK_PRICE)
        with pytest.raises(ValueError):
            build_stock_research_evidence_from_assembly(_asm("finmind"), source_label=E.SOURCE_LABEL_TWSE_DAILY_11549, source_user_declared=False)

    def test_low_level_entry_alone_would_have_accepted_the_mislabel_which_is_why_integration_uses_the_bound_entry(self):
        a = _asm("twse")
        ev = build_stock_research_evidence(a.facts, symbol=a.symbol, source_label=E.SOURCE_LABEL_FINMIND_STOCK_PRICE,
                                           staleness_days=a.staleness_days, fetched_at=a.fetched_at, source_user_declared=False)
        assert ev.source_label == E.SOURCE_LABEL_FINMIND_STOCK_PRICE                      # 這正是 SF-1／SF-3：底層入口不綁來源

    @pytest.mark.parametrize("mut", [lambda x: x.lower(), lambda x: x.swapcase(), lambda x: x + " ", lambda x: " " + x, lambda x: x + "\n",
                                     lambda x: x.replace("｜", "|"), lambda x: x.replace("TWSE", "twse"), lambda x: x[:-1], lambda x: "",
                                     lambda x: x.replace("（", "(").replace("）", ")"), lambda x: x.replace("11549", "１１５４９")])
    def test_label_must_equal_the_assembly_source_byte_for_byte(self, mut):
        a = _asm("twse")
        bad = mut(a.source)
        assert bad != a.source
        with pytest.raises(ValueError) as ei:
            build_stock_research_evidence_from_assembly(a, source_label=bad, source_user_declared=False)
        assert str(ei.value) == MSG_SOURCE_LABEL_MISMATCH

    @pytest.mark.parametrize("bad", [None, 5, b"x", ["a"], {"a": 1}, ("a",)])
    def test_non_str_label_is_a_fixed_typeerror(self, bad):
        with pytest.raises(TypeError) as ei:
            build_stock_research_evidence_from_assembly(_asm("twse"), source_label=bad, source_user_declared=False)       # type: ignore[arg-type]
        assert "unhashable" not in str(ei.value)

    @pytest.mark.parametrize("bad", [None, {}, {"facts": 1}, "x", 5, [], object(), SimpleNamespace(),
                                     SimpleNamespace(facts=1, symbol="0050", source="s", as_of=D, fetched_at=None, staleness_days=1)])
    def test_bad_assembly_shape_is_a_fixed_typeerror(self, bad):
        with pytest.raises(TypeError) as ei:
            build_stock_research_evidence_from_assembly(bad, source_label=E.SOURCE_LABEL_TWSE_DAILY_11549, source_user_declared=False)
        assert str(ei.value) == MSG_ASSEMBLY_SHAPE

    def test_assembly_with_wrong_attribute_types_is_rejected(self):
        a = _asm("twse")
        base = dict(facts=a.facts, symbol=a.symbol, source=a.source, as_of=a.as_of, fetched_at=a.fetched_at, staleness_days=a.staleness_days)
        for key, val in (("symbol", 50), ("source", None), ("as_of", dt.datetime(2026, 6, 30)), ("as_of", "2026-06-30"), ("facts", a.facts.close)):
            with pytest.raises(TypeError):
                build_stock_research_evidence_from_assembly(SimpleNamespace(**{**base, key: val}), source_label=a.source, source_user_declared=False)

    def test_assembly_as_of_must_equal_its_facts_as_of(self):
        a = _asm("twse")
        ns = SimpleNamespace(facts=a.facts, symbol=a.symbol, source=a.source, as_of=D - dt.timedelta(days=1), fetched_at=a.fetched_at,
                             staleness_days=a.staleness_days)
        with pytest.raises(ValueError) as ei:
            build_stock_research_evidence_from_assembly(ns, source_label=a.source, source_user_declared=False)
        assert str(ei.value) == MSG_ASSEMBLY_INCONSISTENT

    def test_evidence_values_come_from_the_assembly_facts_and_facts_are_not_recomputed(self, monkeypatch):
        a = _asm("twse")
        monkeypatch.setattr(SF, "build_stock_research_facts", lambda *x, **k: pytest.fail("facts recomputed from flat fields"))
        ev = build_stock_research_evidence_from_assembly(a, source_label=a.source, source_user_declared=False)
        assert by(ev)["close"].value == a.facts.close == 130.0
        assert ev.limitations == tuple(a.facts.limitations) and ev.bar_count == a.facts.bar_count == 1

    def test_pack_flattened_from_the_same_assembly_never_drives_the_evidence(self):
        a = _asm("twse")
        pack_fields = {f.name for f in dataclasses.fields(bridge.StockResearchSourcePack)}
        assert "facts" not in pack_fields                                                   # pack 是攤平，無原 facts：不能當證據入口
        assert not hasattr(build_stock_research_evidence_from_assembly, "pack")
        with pytest.raises(TypeError):
            build_stock_research_evidence_from_assembly(bridge.build_stock_research_source_pack(
                _result_from_rows(SOURCE_FINMIND_STOCK_PRICE), today=TODAY), source_label=a.source, source_user_declared=False)

    def test_freshness_comes_from_staleness_days_not_the_assemblys_own_freshness_string(self):
        a = _asm("twse")
        for fresh_str, days, expect in (("fresh", -1, J.UNDETERMINABLE), ("stale", 1, F.OK), ("fresh", 30, F.STALE), ("unknown", 1, F.OK)):
            ns = SimpleNamespace(facts=a.facts, symbol=a.symbol, source=a.source, as_of=a.as_of, fetched_at=a.fetched_at,
                                 staleness_days=days, freshness=fresh_str)
            ev = build_stock_research_evidence_from_assembly(ns, source_label=a.source, source_user_declared=False)
            assert ev.freshness is expect, (fresh_str, days)
            assert ev.staleness_days == (None if days < 0 else days)

    def test_negative_days_from_a_saturday_dated_row_end_up_undeterminable_via_the_bound_entry(self):
        sat = dt.date(2026, 7, 4)
        o = pipeline(_csv([_row(date_="2026-07-04")]), today=sat, fetched_at=dt.datetime(2026, 7, 4, 10, 0, tzinfo=dt.timezone.utc))
        assert o.assembly.staleness_days == -1 and o.evidence.freshness is J.UNDETERMINABLE and o.evidence.staleness_days is None

    def test_assembly_today_earlier_than_the_data_date_is_unknown_and_never_fresh_in_the_evidence(self):
        parsed = tw.parse_twse_daily_ohlcv_csv(_csv(), "0050", today=TODAY, fetched_at=FETCHED)            # 解析時 today 正常
        a = bridge.assemble_twse_source_facts(parsed, today=D - dt.timedelta(days=1))                      # 組裝時時鐘不一致：資料日晚於 today
        assert a.freshness == bridge.FRESHNESS_UNKNOWN and a.staleness_days is None
        ev = build_stock_research_evidence_from_assembly(a, source_label=a.source, source_user_declared=False)
        assert ev.freshness is J.UNDETERMINABLE and ev.staleness_days is None and F.OK not in {i.status for i in ev.items}

    def test_unknown_fetched_at_and_dates_are_carried_not_inferred_by_the_bound_entry(self):
        o = pipeline(_csv(), fetched_at=None)
        assert o.assembly.fetched_at is None and o.evidence.fetched_at is None and o.evidence.as_of == D.isoformat()

    def test_failed_parse_gives_no_assembly_and_the_bridge_returns_none(self):
        failed = tw.parse_twse_daily_ohlcv_csv(_csv([_row("2330")]), "0050", today=TODAY, fetched_at=None)
        assert failed.state == STATE_NO_DATA and bridge.assemble_twse_source_facts(failed, today=TODAY) is None
        o = pipeline(_csv([_row("2330")]))
        assert o.assembly is None and o.evidence is None

    def test_leading_zero_and_single_bar_through_the_bound_entry(self):
        o = pipeline(_csv([_row("00631L")]), "00631L")
        assert o.evidence.symbol == o.assembly.symbol == "00631L"
        d = by(o.evidence)
        assert d["close"].status is F.OK and all(d[k].missing_reason == "insufficient_bars" for k in ("ma_5", "rsi14", "support_20d"))

    def test_bound_entry_does_not_import_the_bridge_module_and_signature_is_stable(self):
        import inspect
        import src.services.stock_research_evidence_adapter as AD
        src_text = inspect.getsource(AD)
        assert "stock_research_source_adapter" not in src_text and "StockResearchSourcePack" not in src_text
        assert list(inspect.signature(build_stock_research_evidence).parameters) == [
            "facts", "symbol", "source_label", "staleness_days", "fetched_at", "source_user_declared"]
        assert list(inspect.signature(build_stock_research_evidence_from_assembly).parameters) == ["assembly", "source_label", "source_user_declared"]

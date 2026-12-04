"""P3 個人持股唯讀接入 Phase 3 —— L1 讀取「計數」與資料層 `PortfolioReadTally` 等價（假 transport；零網路）。

Phase 3 需求 1：讀取走 tally 層——**不先壓成 rows、不去重、不排序、不預先過濾**；列數、五種丟列計數、空白保留數、非有限值數、重複數
必須與資料層 `load_portfolio_tallied(keep_blank=True)` 的內部計算（`_load_portfolio_tallied_rows`，以假 worksheet 驅動，⛔ 不連線）
在**同一張表**上逐欄相同。結論為作者自跑，未經第二組驗證。

據實標明的刻意差異（各有測試釘住，⛔ 不是漂移）：
- 不規則的逗號（`1,05`）：資料層（gspread `numericise_all`）會去掉所有逗號轉成 105；P3 只認規則千分位，不規則的視為非數值（不猜，更嚴）。
- JSON 布林：P3 當非數值（資料層取得的是字串，不會出現布林；`float(True)` 會變 1.0）。
- 組合名分區：P3 沒有「選定組合名」概念，計數涵蓋整張分頁（`blank_name_rows`／`other_name_rows` 恆 0）。
"""
from __future__ import annotations

import dataclasses
import json

import pytest

import src.data.portfolio.gsheet_portfolio as GSP
from shared import sheet_readonly_oauth_policy as P
from src.data.portfolio import sheet_readonly_client as C
from tests.fixtures.sheet_readonly_fake_transport import HEADER_ROW, SYNTH_NOW, FakeTransport, make_config
from src.data.portfolio.sheet_readonly_client import HttpResponse

NOW = lambda: SYNTH_NOW  # noqa: E731
NAME = "核心"
NAN, INF = float("nan"), float("inf")

#: 比較的欄位（資料層 tally 的全部計數欄位；`sheet_data_rows`／`blank_rows` 也含）。
COUNT_FIELDS = ("sheet_data_rows", "blank_rows", "blank_name_rows", "other_name_rows", "raw", "kept", "dropped_by_reason",
                "kept_with_missing_value", "kept_non_finite", "kept_clean", "duplicate_source_rows", "duplicate_kept_rows",
                "duplicate_tickers", "keep_blank", "status")


def _tokens():
    return C.HoldingsReadonlyTokens(access_token="SYNTHETIC_TOKEN", expires_at=SYNTH_NOW + 3000)


def p3_read(values) -> C.SheetReadResult:
    body = json.dumps({"values": values})                          # 允許 NaN／Infinity 字面（與 json.loads 對稱）
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, HttpResponse(200, body))
    return C.read_portfolio_sheet(_tokens(), make_config(), t, now=NOW)


class _FakeWorksheet:
    def __init__(self, values):
        self._values = values

    def get_all_values(self):
        return self._values


def legacy_tally(monkeypatch, values) -> GSP.PortfolioReadTally:
    """資料層的 tally 內部計算（同一張表；假 worksheet；⛔ 不連線、不走 OAuth／快取）。"""
    monkeypatch.setattr(GSP, "_ws", lambda *, sheet_id=None, worksheet_name="portfolios": _FakeWorksheet(values))
    return GSP._load_portfolio_tallied_rows(name=NAME, sheet_id="SYNTH", keep_blank=True)


def grid(*rows):
    return [HEADER_ROW, *rows]


def r(ticker, lots="1", avg="10", name=NAME):
    return [name, ticker, lots, avg, ""]


# 每個 case 是一張表（全部同名組合 NAME，讓資料層的「選定組合」與 P3 的「整張分頁」涵蓋同一批列）
CASES = {
    "clean": grid(r("2330", "3", "600.5"), r("0050", "10", "150"), r("00878", "5", "21.5")),
    "blank_lots_and_avg": grid(r("2330", "", "600"), r("0050", "3", ""), r("2317", "", "")),
    "blank_ticker": grid(r("", "1", "1"), r("   ", "1", "1"), r("2330", "1", "1")),
    "non_numeric": grid(r("A", "x", "1"), r("B", "1", "y"), r("C", "一張", "1"), r("2330", "1", "1")),
    "zero_and_negative": grid(r("A", "0", "1"), r("B", "-1", "1"), r("C", "1", "0"), r("D", "1", "-0.5"), r("2330", "1", "1")),
    "neg_inf": grid(r("A", "-inf", "1"), r("B", "1", "-Infinity"), r("2330", "1", "1")),
    "nan_and_pos_inf_kept_and_counted": grid(r("A", "nan", "1"), r("B", "1", "inf"), r("C", "1e999", "1"), r("2330", "1", "1")),
    "duplicates_not_deduped_not_sorted": grid(r("2330", "1", "1"), r("0050", "2", "2"), r("2330", "3", "3"), r("0050", "4", "4"),
                                              r("9999", "5", "5")),
    "all_blank_rows_and_short_rows": grid(["", "", "", "", ""], [], r("2330", "1", "1"), [NAME, "0050", 5, 21.5], ["", " ", None, None]),
    "native_json_numbers_and_unusual_cells": grid([NAME, "2330", 3, 600.5, ""], [NAME, "0050", 0, 1, ""], [NAME, "2317", NAN, 10, ""],
                                                  [NAME, "2454", INF, 10, ""], [NAME, "1101", -INF, 10, ""]),
    "thousand_separators_and_underscores_and_exponent": grid(r("A", "1,050", "1,234,567.8"), r("B", "1_0", "5"), r("C", "1e3", "2"),
                                                              r("2330", " 3 ", "600")),
    "only_header": [HEADER_ROW],
    "mixed_everything": grid(r("2330", "3", "600.5"), r("", "1", "1"), r("A", "x", "1"), r("B", "-inf", "1"), r("C", "0", "1"),
                             r("D", "", "5"), r("E", "nan", "1"), r("2330", "9", "9"), ["", "", "", "", ""], r("00878", "5", "21.5")),
}


# ════════════════════════════════════════════════════════════════════
# 等價：同一張表，P3 的 tally 與資料層 tally 逐欄相同
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("case", sorted(CASES))
def test_p3_tally_equals_legacy_tally_on_the_same_grid(monkeypatch, case):
    values = CASES[case]
    mine = p3_read(values).tally
    theirs = legacy_tally(monkeypatch, values)
    assert type(mine) is GSP.PortfolioReadTally                                   # 就是資料層的型別（日後 adapter 轉換直接吃）
    for name in COUNT_FIELDS:
        assert getattr(mine, name) == getattr(theirs, name), (case, name)
    # 保留列逐列相同（含順序、含重複、含 NaN／+inf 的保留列）；NaN 不能用 == 比，改以 repr 比
    assert repr([dict(x) for x in mine.rows]) == repr([{k: v for k, v in dict(x).items()} for x in theirs.rows])


def test_equivalence_is_not_vacuous_the_mixed_case_exercises_every_counter(monkeypatch):
    t = p3_read(CASES["mixed_everything"]).tally
    assert t.status == "ok" and t.keep_blank is True
    d = t.dropped
    assert (d["blank_ticker"], d["non_numeric"], d["non_finite"], d["non_positive"], d["blank_value"]) == (1, 1, 1, 1, 0)
    assert t.kept_with_missing_value == 1 and t.kept_non_finite == 1                      # 空白保留數、非有限（NaN）保留數
    assert t.duplicate_source_rows == 2 and t.duplicate_tickers == ("2330",)
    assert t.blank_rows == 1 and t.raw == 9 and t.sheet_data_rows == 10 and t.kept == 5
    assert t.blank_name_rows == 0 and t.other_name_rows == 0                               # 沒有選定組合名：分區恆 0（未解，見模組說明）


def test_identities_hold_for_every_case():
    for values in CASES.values():
        t = p3_read(values).tally
        assert t.sheet_data_rows == t.blank_rows + t.blank_name_rows + t.other_name_rows + t.raw
        assert t.raw == t.kept + sum(dict(t.dropped_by_reason).values())
        assert t.kept == t.kept_clean + t.kept_with_missing_value + t.kept_non_finite == len(t.rows)


# ════════════════════════════════════════════════════════════════════
# 「不先壓成 rows、不去重、不排序、不預先過濾」
# ════════════════════════════════════════════════════════════════════
def test_tally_rows_are_not_deduped_not_sorted_and_keep_source_order():
    res = p3_read(CASES["duplicates_not_deduped_not_sorted"])
    assert [x["ticker"] for x in res.tally.rows] == ["2330", "0050", "2330", "0050", "9999"]
    assert [x["ticker"] for x in res.records] == ["2330", "0050", "2330", "0050", "9999"]   # 顯示用也不去重、不排序
    assert res.tally.duplicate_source_rows == 4 and res.tally.duplicate_kept_rows == 4 and res.tally.duplicate_tickers == ("0050", "2330")


def test_non_finite_rows_stay_in_the_tally_but_never_in_the_displayable_records():
    res = p3_read(CASES["nan_and_pos_inf_kept_and_counted"])
    assert res.tally.kept_non_finite == 3 and res.tally.dropped["non_finite"] == 0
    assert [x["ticker"] for x in res.tally.rows] == ["A", "B", "C", "2330"]                  # 資料層現況：只揭露、不過濾
    assert [x["ticker"] for x in res.records] == ["2330"]                                    # 顯示層：非有限值不可出現
    assert (res.rows_seen, res.rows_dropped) == (4, 3)                                       # 不顯示的列有計數，⛔ 不靜默


def test_the_tally_covers_every_nonblank_row_not_only_the_displayable_ones():
    res = p3_read(CASES["mixed_everything"])
    assert res.tally.raw == res.rows_seen == 9
    assert len(res.records) == 4 and res.rows_dropped == 5                                   # 顯示 4 列：2330 ×2、D（缺張數）、00878；其餘 5 列不顯示


def test_blank_cells_are_missing_values_not_zero():
    res = p3_read(CASES["blank_lots_and_avg"])
    assert res.tally.kept_with_missing_value == 3 and res.tally.dropped["blank_value"] == 0
    assert all(x["lots"] is None or x["lots"] > 0 for x in res.records) and res.records[0]["lots"] is None
    assert not any(v == 0 for x in res.records for v in (x["lots"], x["avg_price"]) if v is not None)


# ════════════════════════════════════════════════════════════════════
# 整張空表 vs 只有表頭（分開記錄）
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("values", [[], [[]], [["", " "]], None])
def test_whole_blank_sheet_is_recorded_as_empty_with_an_ok_zero_tally(values):
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX,
                              HttpResponse(200, json.dumps({"values": values} if values is not None else {})))
    res = C.read_portfolio_sheet(_tokens(), make_config(), t, now=NOW)
    assert res.header_state == "empty" and res.records == () and (res.rows_seen, res.rows_dropped) == (0, 0)
    assert res.tally.status == "ok" and res.tally.raw == 0 and res.tally.rows == ()          # 與資料層一致：空表＝ok 且全 0


def test_header_only_is_ok_with_zero_rows_and_is_distinguishable_from_a_whole_blank_sheet():
    header_only = p3_read([HEADER_ROW])
    blank = p3_read([])
    assert header_only.header_state == "ok" and blank.header_state == "empty"
    assert header_only.tally.raw == 0 == blank.tally.raw                                     # 計數相同，所以「分開記錄」靠 header_state
    assert dataclasses.replace(header_only.tally) == dataclasses.replace(blank.tally)


# ════════════════════════════════════════════════════════════════════
# 據實標明的刻意差異（不是漂移）
# ════════════════════════════════════════════════════════════════════
def test_deliberate_difference_irregular_commas_are_not_guessed_in_p3(monkeypatch):
    values = grid(r("2330", "1", "1,05"))
    mine = p3_read(values).tally
    assert mine.kept == 0 and mine.dropped["non_numeric"] == 1                              # P3：不規則逗號不猜
    legacy = legacy_tally(monkeypatch, values)
    assert legacy.kept == 1 and dict(legacy.rows[0])["avg_price"] == 105                    # 資料層（gspread）：去掉所有逗號→105


def test_deliberate_difference_json_booleans_are_not_numbers():
    res = p3_read([HEADER_ROW, [NAME, "2330", True, 10, ""], [NAME, "0050", 1, False, ""]])
    assert res.tally.kept == 0 and res.tally.dropped["non_numeric"] == 2 and res.records == ()


def test_deliberate_difference_no_portfolio_name_partition_whole_sheet_scope():
    values = grid(r("2330", name="甲"), r("0050", name="乙"), r("9999", name=""), r("1101", name="甲"))
    res = p3_read(values)
    assert res.tally.raw == 4 and res.tally.blank_name_rows == 0 and res.tally.other_name_rows == 0
    assert res.portfolio_names == ("甲", "乙") and res.unnamed_rows == 1                     # 只揭露：多組合與無名列（⛔ 不依名篩選）
    # 資料層若指定組合「甲」，raw 會是 2；P3 沒有選定組合，故 raw 是 4（未解，見報告）


# ════════════════════════════════════════════════════════════════════
# 非 ok：L1 不回任何結果物件（不會有 [] 或 0 持股）
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("status,reason", [(401, P.REASON_HTTP_401), (403, P.REASON_HTTP_403), (404, P.REASON_HTTP_404),
                                           (429, P.REASON_HTTP_429), (500, P.REASON_HTTP_5XX), (503, P.REASON_HTTP_5XX),
                                           (400, P.REASON_HTTP_OTHER), (302, P.REASON_HTTP_OTHER)])
def test_l1_non_ok_http_raises_and_returns_no_result_object(status, reason):
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, HttpResponse(status, json.dumps({"values": [HEADER_ROW]})))
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(_tokens(), make_config(), t, now=NOW)
    assert e.value.reason == reason and len(t.calls) == 1                                    # 不重試


def test_l1_network_failure_and_header_mismatch_and_expiry_raise_with_distinct_reasons():
    boom = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, [OSError("down")])
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(_tokens(), make_config(), boom, now=NOW)
    assert e.value.reason == P.REASON_NETWORK
    with pytest.raises(C.SheetReadonlyError) as e:
        p3_read([["name", "ticker"], r("2330")])
    assert e.value.reason == P.REASON_HEADER_MISMATCH
    quiet = FakeTransport()
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(C.HoldingsReadonlyTokens("T", expires_at=SYNTH_NOW + 10), make_config(), quiet, now=NOW)
    assert e.value.reason == P.REASON_TOKEN_EXPIRED and quiet.calls == []


def test_schema_mismatch_tally_is_unknown_not_zero():
    t = C.schema_mismatch_tally()
    assert t.status == "schema_mismatch" and t.rows is None and t.raw is None and t.kept is None and t.dropped is None
    assert t.sheet_data_rows is None and t.duplicate_tickers is None


def test_tally_repr_never_prints_rows():
    t = p3_read(CASES["clean"]).tally
    assert "2330" not in repr(t) and "600.5" not in repr(t)                                 # rows 欄位 repr=False（資料層既有隱私設計）

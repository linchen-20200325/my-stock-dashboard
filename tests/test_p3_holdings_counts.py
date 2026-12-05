"""P3 個人持股唯讀接入 —— L1 讀取的「簡單計數」（`rows_seen`／`rows_dropped`／`records`／`portfolio_names`；假 transport；零網路）。

（原 `test_p3_holdings_tally.py`；2026-12 依 ENG 總管裁定撤回 tally 層後改名改寫：L1 不再呼叫資料層的 tally 分類，
只回「可顯示的列」加簡單計數，計數直接取自同一次解析結果。）

每個 case 的期望值是**手算**（不是跑出來再貼）：每列寫明「顯示／不顯示」與原因。
據實標明的刻意行為（各有測試釘住）：
- 不規則的逗號（`1,05`）：P3 只認規則千分位，不規則的視為非數值而整列丟（不猜）。
- JSON 布林：P3 當非數值（`float(True)` 會變 1.0）。
- 組合名：P3 沒有「選定組合名」概念，計數涵蓋整張分頁。
- `rows_dropped` 只有總數，不分原因（P3 來源到不了「空白 ticker／非數值／非正數／非有限值」的分項）。
"""
from __future__ import annotations

import json

import pytest

from shared import sheet_readonly_oauth_policy as P
from src.data.portfolio import sheet_readonly_client as C
from tests.fixtures.sheet_readonly_fake_transport import HEADER_ROW, SYNTH_NOW, FakeTransport, make_config
from src.data.portfolio.sheet_readonly_client import HttpResponse

NOW = lambda: SYNTH_NOW  # noqa: E731
NAME = "核心"
NAN, INF = float("nan"), float("inf")


def _tokens():
    return C.HoldingsReadonlyTokens(access_token="SYNTHETIC_TOKEN", expires_at=SYNTH_NOW + 3000)


def p3_read(values) -> C.SheetReadResult:
    body = json.dumps({"values": values})                          # 允許 NaN／Infinity 字面（與 json.loads 對稱）
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, HttpResponse(200, body))
    return C.read_portfolio_sheet(_tokens(), make_config(), t, now=NOW)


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
# 手算期望：(顯示的 ticker 依序, rows_seen, rows_dropped)
# ════════════════════════════════════════════════════════════════════
EXPECTED = {
    "clean": (["2330", "0050", "00878"], 3, 0),
    "blank_lots_and_avg": (["2330", "0050", "2317"], 3, 0),                       # 空白格＝缺值，三列都留
    "blank_ticker": (["2330"], 3, 2),                                            # 空白／全空白字元的 ticker → 丟
    "non_numeric": (["2330"], 4, 3),                                             # x／y／「一張」→ 丟
    "zero_and_negative": (["2330"], 5, 4),                                       # 有填但 0／負數 → 丟（只放寬「空白」）
    "neg_inf": (["2330"], 3, 2),                                                 # -inf／-Infinity ≤ 0 → 丟
    "nan_and_pos_inf_kept_and_counted": (["2330"], 4, 3),                        # nan／inf／1e999 不可顯示 → 不顯示但計入丟列
    "duplicates_not_deduped_not_sorted": (["2330", "0050", "2330", "0050", "9999"], 5, 0),
    "all_blank_rows_and_short_rows": (["2330", "0050"], 2, 0),                   # 整列空白（含 []）不算「列」
    "native_json_numbers_and_unusual_cells": (["2330"], 5, 4),                   # 0／NaN／+inf／-inf 皆不顯示
    "thousand_separators_and_underscores_and_exponent": (["A", "B", "C", "2330"], 4, 0),
    "only_header": ([], 0, 0),
    "mixed_everything": (["2330", "D", "2330", "00878"], 9, 5),
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_hand_derived_expectations_for_every_case(case):
    tickers, seen, dropped = EXPECTED[case]
    res = p3_read(CASES[case])
    assert [x["ticker"] for x in res.records] == tickers, case                   # 順序＝來源順序；不去重、不排序
    assert (res.rows_seen, res.rows_dropped) == (seen, dropped), case
    assert res.rows_seen - res.rows_dropped == len(res.records)                   # 丟列數＝讀到的列數 − 顯示的列數（一個恆等式，直接可驗）


def test_every_case_has_a_hand_derived_expectation():
    assert set(CASES) == set(EXPECTED)


def test_the_mixed_case_is_not_vacuous():
    res = p3_read(CASES["mixed_everything"])
    assert res.rows_seen == 9 and len(res.records) == 4 and res.rows_dropped == 5
    assert [x["lots"] for x in res.records] == [3.0, None, 9.0, 5.0]               # D（空白張數）以 None 保留，不是 0


# ════════════════════════════════════════════════════════════════════
# 「不去重、不排序、不預先過濾」；非有限值不顯示
# ════════════════════════════════════════════════════════════════════
def test_records_are_not_deduped_not_sorted_and_keep_source_order():
    res = p3_read(CASES["duplicates_not_deduped_not_sorted"])
    assert [x["ticker"] for x in res.records] == ["2330", "0050", "2330", "0050", "9999"]
    assert (res.rows_seen, res.rows_dropped) == (5, 0)


def test_non_finite_rows_are_never_displayed_but_are_counted_as_dropped():
    res = p3_read(CASES["nan_and_pos_inf_kept_and_counted"])
    assert [x["ticker"] for x in res.records] == ["2330"]                         # 顯示層：非有限值不可出現
    assert (res.rows_seen, res.rows_dropped) == (4, 3)                            # 不顯示的列有計數，⛔ 不靜默
    for rec in res.records:
        assert all(v is None or v == v and abs(v) != INF for v in (rec["lots"], rec["avg_price"]))


def test_blank_cells_are_missing_values_not_zero():
    res = p3_read(CASES["blank_lots_and_avg"])
    assert res.rows_dropped == 0 and len(res.records) == 3                        # 缺值 ≠ 不可顯示
    assert all(x["lots"] is None or x["lots"] > 0 for x in res.records) and res.records[0]["lots"] is None
    assert [x["avg_price"] for x in res.records] == [600.0, None, None]
    assert not any(v == 0 for x in res.records for v in (x["lots"], x["avg_price"]) if v is not None)


# ════════════════════════════════════════════════════════════════════
# 整張空表 vs 只有表頭（分開記錄）
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("values", [[], [[]], [["", " "]], None])
def test_whole_blank_sheet_is_recorded_as_empty_with_zero_counts(values):
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX,
                              HttpResponse(200, json.dumps({"values": values} if values is not None else {})))
    res = C.read_portfolio_sheet(_tokens(), make_config(), t, now=NOW)
    assert res.header_state == "empty" and res.records == () and (res.rows_seen, res.rows_dropped) == (0, 0)


def test_header_only_is_ok_with_zero_rows_and_is_distinguishable_from_a_whole_blank_sheet():
    header_only = p3_read([HEADER_ROW])
    blank = p3_read([])
    assert header_only.header_state == "ok" and blank.header_state == "empty"
    assert header_only.rows_seen == 0 == blank.rows_seen and header_only.records == () == blank.records   # 計數相同，所以「分開記錄」靠 header_state


# ════════════════════════════════════════════════════════════════════
# 據實標明的刻意行為（不猜）
# ════════════════════════════════════════════════════════════════════
def test_irregular_commas_are_not_guessed_in_p3():
    res = p3_read(grid(r("2330", "1", "1,05")))
    assert res.records == () and (res.rows_seen, res.rows_dropped) == (1, 1)                # 不規則逗號不猜成 105：整列丟、計入丟列


def test_json_booleans_are_not_numbers():
    res = p3_read([HEADER_ROW, [NAME, "2330", True, 10, ""], [NAME, "0050", 1, False, ""]])
    assert res.records == () and (res.rows_seen, res.rows_dropped) == (2, 2)                # TRUE 不是 1 張


def test_no_selected_portfolio_name_the_counts_cover_the_whole_sheet():
    values = grid(r("2330", name="甲"), r("0050", name="乙"), r("9999", name=""), r("1101", name="甲"))
    res = p3_read(values)
    assert (res.rows_seen, res.rows_dropped) == (4, 0)                                       # 整張分頁：多組合加總，沒有依組合名篩選
    assert [x["ticker"] for x in res.records] == ["2330", "0050", "9999", "1101"]
    assert res.portfolio_names == ("甲", "乙")                                                # 只揭露涉及的組合名（無名列不入名單；⛔ 不依名篩選）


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

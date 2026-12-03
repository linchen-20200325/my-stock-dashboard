"""tests/test_twse_market_day.py — `src/data/stock/twse_market_day.py`（官方 OpenAPI 大盤日資料的純解析／驗證／配對）。

⚠️ 本檔所有資料都是**合成，不是官方回應**：欄位名依 R23.159 調查所記的官方 JSON 形狀，數值與日期為測試自創
（日期與已知的歷史快取窗口重疊〔例如 1150803～1150807〕，但**數值全為合成、非官方回應**；不得當作真實資料或真實行情）。
官方 JSON 的值是字串或 JSON 數字、有無千分位屬 NV，故兩種形狀、各種壞值都測。
純離線：被測模組不連網、不取時鐘。
"""
from __future__ import annotations

import dataclasses
import json
import math
from datetime import date, datetime, timedelta, timezone

import pytest

from src.data.stock import twse_market_day as m

TODAY = date(2026, 8, 31)                                   # 台北日（週一）
FETCHED = datetime(2026, 8, 31, 8, 0, tzinfo=timezone.utc)
FETCHED_B = datetime(2026, 8, 31, 8, 5, tzinfo=timezone.utc)

# 合成日期：2026-08-03(一) 04(二) 05(三) 06(四) 07(五) 08(六，週末)
D_MON, D_TUE, D_WED, D_THU, D_FRI, D_SAT = "1150803", "1150804", "1150805", "1150806", "1150807", "1150808"


def fm(d=D_MON, vol="1000", val="2000", tx="30", taiex="21000.50", chg="12.34") -> dict:
    return {"Date": d, "TradeVolume": vol, "TradeValue": val, "Transaction": tx, "TAIEX": taiex, "Change": chg}


def oh(d=D_MON, o="20900.10", h="21100.00", lo="20800.00", c="21000.50") -> dict:
    return {"Date": d, "OpeningIndex": o, "HighestIndex": h, "LowestIndex": lo, "ClosingIndex": c}


def body(obj) -> bytes:
    return json.dumps(obj).encode("utf-8")


def parse_f(obj, today=TODAY, fetched_at=FETCHED):
    return m.parse_fmtqik(obj if isinstance(obj, (bytes, bytearray)) else body(obj), today=today, fetched_at=fetched_at)


def parse_o(obj, today=TODAY, fetched_at=FETCHED):
    return m.parse_mi_5mins_hist(obj if isinstance(obj, (bytes, bytearray)) else body(obj), today=today, fetched_at=fetched_at)


def invalid(res, *reasons):
    assert res.state == m.STATE_INVALID_DATA
    assert res.rows == () and res.as_of is None
    assert res.error_code == m.ERR_INVALID_DATA
    for r in reasons:
        assert r in res.reasons, (r, res.reasons)
    return res


# ═════════════════════ 1. 正常路徑與欄位語意 ═════════════════════
class TestOkPath:
    def test_single_row_fmtqik(self):
        r = parse_f([fm()])
        assert r.state == m.STATE_OK and r.error_code is None and r.reasons == ()
        assert r.endpoint_id == m.ENDPOINT_FMTQIK and r.source == m.SOURCE_FMTQIK
        assert r.n_rows_received == 1 and len(r.rows) == 1
        row = r.rows[0]
        assert row == m.MarketFactsRow(date=date(2026, 8, 3), trade_volume_raw=1000.0, trade_value_raw=2000.0,
                                       transactions_raw=30.0, taiex_close_points=21000.50, change_points=12.34)
        assert r.as_of == date(2026, 8, 3)

    def test_single_row_ohlc(self):
        r = parse_o([oh()])
        assert r.state == m.STATE_OK and r.source == m.SOURCE_MI_5MINS_HIST and r.endpoint_id == m.ENDPOINT_MI_5MINS_HIST
        assert r.rows[0] == m.IndexOhlcRow(date=date(2026, 8, 3), open_points=20900.10, high_points=21100.0,
                                           low_points=20800.0, close_points=21000.50)

    def test_as_of_and_fetched_at_are_separate_and_fetched_at_is_utc(self):
        tpe = timezone(timedelta(hours=8))
        r = parse_f([fm()], fetched_at=datetime(2026, 8, 31, 16, 0, tzinfo=tpe))
        assert r.fetched_at == datetime(2026, 8, 31, 8, 0, tzinfo=timezone.utc)
        assert r.fetched_at.utcoffset() == timedelta(0)
        assert r.as_of == date(2026, 8, 3) and r.as_of != r.fetched_at.date()

    def test_only_received_rows_no_padding(self):
        for n in (1, 2, 5):
            rows = [fm(d=x) for x in (D_MON, D_TUE, D_WED, D_THU, D_FRI)[:n]]
            r = parse_f(rows)
            assert len(r.rows) == n == r.n_rows_received
            assert r.as_of == r.rows[-1].date

    def test_roc_year_conversion(self):
        r = parse_f([fm(d="1150803")])
        assert r.rows[0].date == date(2026, 8, 3)

    def test_cross_year_ascending(self):
        r = parse_f([fm(d="1141231"), fm(d="1150102")])        # 2025-12-31(三) → 2026-01-02(五)
        assert [x.date for x in r.rows] == [date(2025, 12, 31), date(2026, 1, 2)]

    def test_json_numbers_equal_string_numbers(self):
        a = parse_f([fm(vol="1000", val="2000", tx="30", taiex="21000.5", chg="-3.5")])
        b = parse_f([fm(vol=1000, val=2000, tx=30, taiex=21000.5, chg=-3.5)])
        assert a.rows == b.rows and a.state == b.state == m.STATE_OK

    @pytest.mark.parametrize("chg,expected", [("+12.5", 12.5), ("-3", -3.0), ("0", 0.0), ("-0.00", 0.0), (-3.5, -3.5), (0, 0.0)])
    def test_change_allows_leading_sign_and_zero(self, chg, expected):
        r = parse_f([fm(chg=chg)])
        assert r.state == m.STATE_OK and r.rows[0].change_points == expected

    def test_empty_array_is_no_data_not_ok_and_not_zero_rows_ok(self):
        r = parse_f([])
        assert r.state == m.STATE_NO_DATA and r.rows == () and r.n_rows_received == 0
        assert r.error_code == m.ERR_NO_DATA and r.as_of is None

    def test_units_not_declared_flag_and_raw_names(self):
        assert m.UNITS_DECLARED_BY_OFFICIAL is False
        names = {f.name for f in dataclasses.fields(m.MarketFactsRow)}
        assert {"trade_volume_raw", "trade_value_raw", "transactions_raw", "taiex_close_points", "change_points"} <= names
        # 欄位沒有任何單位換算後的名字
        assert not any(w in n for n in names for w in ("yi", "twd", "shares", "million", "lots"))

    def test_no_unit_scaling_values_are_passed_through(self):
        r = parse_f([fm(vol="123456789012", val="987654321098", tx="1234567")])
        assert r.rows[0].trade_volume_raw == 123456789012.0 and r.rows[0].trade_value_raw == 987654321098.0
        assert r.rows[0].transactions_raw == 1234567.0

    def test_volume_and_value_are_never_substituted_for_each_other(self):
        r = parse_f([fm(vol="111", val="222")])
        assert (r.rows[0].trade_volume_raw, r.rows[0].trade_value_raw) == (111.0, 222.0)

    def test_source_strings_have_no_verified_or_realtime_claims(self):
        for s in (m.SOURCE_FMTQIK, m.SOURCE_MI_5MINS_HIST):
            assert s.startswith("TWSE:openapi/")
            assert not any(w in s for w in ("已驗證", "即時", "verified", "realtime", "real-time", "live"))


# ═════════════════════ 2. 日期規則 ═════════════════════
class TestRawTextFields:
    """R23.172 N-B6：FMTQIK 列新增 `taiex_close_raw_text`／`change_raw_text`（**JSON 解碼後的字串值**；純新增、不改既有 float 欄位與比較語意）。
    ⚠️ 不是位元組級原文（JSON 跳脫字元已解碼）；用途只有一個：讓下游能檢查 float 轉換有沒有丟位數。"""

    @pytest.mark.parametrize("taiex,chg", [("21000.50", "+12.34"), ("21000.500", "-0.0"), ("21000", "0"), ("21000.5000000000000001", "12.0000000000000004")])
    def test_string_values_are_kept_as_the_decoded_string(self, taiex, chg):
        r = parse_f([fm(taiex=taiex, chg=chg)])
        assert r.state == m.STATE_OK
        assert r.rows[0].taiex_close_raw_text == taiex and r.rows[0].change_raw_text == chg                 # 含前導「+」、尾端零、超出 double 精度的位數

    def test_the_float_fields_are_unchanged_and_show_exactly_what_the_float_cannot_prove(self):
        r = parse_f([fm(taiex="21000.5000000000000001", chg="12.0000000000000004")])
        assert r.rows[0].taiex_close_points == 21000.5 and r.rows[0].change_points == 12.0      # float 已丟位數；字串值還在
        assert r.rows[0].taiex_close_raw_text != "21000.5" and r.rows[0].change_raw_text != "12.0"

    def test_json_number_literals_keep_their_literal_text(self):
        raw = b'[{"Date":"1150803","TradeVolume":1000,"TradeValue":2000,"Transaction":30,"TAIEX":21000.50,"Change":-0.0}]'
        r = m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED)
        assert r.state == m.STATE_OK and r.rows[0].taiex_close_raw_text == "21000.50" and r.rows[0].change_raw_text == "-0.0"
        assert (r.rows[0].taiex_close_points, r.rows[0].change_points) == (21000.5, -0.0)
        raw = b'[{"Date":"1150803","TradeVolume":1000,"TradeValue":2000,"Transaction":30,"TAIEX":21000,"Change":5}]'
        r = m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED)
        assert r.rows[0].taiex_close_raw_text == "21000" and r.rows[0].change_raw_text == "5"

    def test_json_escapes_are_decoded_so_this_is_not_byte_level_text(self):
        raw = b'[{"Date":"1150803","TradeVolume":"1","TradeValue":"2","Transaction":"3","TAIEX":"\\u0032\\u0031000.5","Change":"1"}]'
        r = m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED)
        assert r.state == m.STATE_OK and r.rows[0].taiex_close_raw_text == "21000.5"          # 解碼後；原文是跳脫序列（所以不能稱逐字）

    def test_the_new_fields_do_not_take_part_in_equality(self):
        a = parse_f([fm()]).rows[0]
        b = m.MarketFactsRow(date=a.date, trade_volume_raw=a.trade_volume_raw, trade_value_raw=a.trade_value_raw,
                             transactions_raw=a.transactions_raw, taiex_close_points=a.taiex_close_points, change_points=a.change_points)
        assert b.taiex_close_raw_text is None and b.change_raw_text is None and a == b and hash(a) == hash(b)

    def test_no_raw_text_on_rows_that_are_not_ok(self):
        assert parse_f([fm(taiex="abc")]).rows == () and parse_f([]).rows == ()

    def test_ohlc_rows_are_untouched(self):
        names = {f.name for f in dataclasses.fields(m.IndexOhlcRow)}
        assert names == {"date", "open_points", "high_points", "low_points", "close_points"}

    def test_integer_and_float_parsing_behaviour_is_unchanged(self):
        raw = b'[{"Date":"1150803","TradeVolume":1e3,"TradeValue":2000,"Transaction":30,"TAIEX":21000.5,"Change":1.5}]'
        assert parse_f(raw).state == m.STATE_INVALID_DATA                                      # 科學記號仍拒
        raw = b'[{"Date":"1150803","TradeVolume":' + b"9" * 5000 + b',"TradeValue":2000,"Transaction":30,"TAIEX":21000.5,"Change":1.5}]'
        assert parse_f(raw).state == m.STATE_INVALID_DATA                                      # 超長整數仍拒
        r = parse_f(b'[{"Date":"1150803","TradeVolume":7,"TradeValue":2000,"Transaction":30,"TAIEX":21000.5,"Change":1.5}]')
        assert r.rows[0].trade_volume_raw == 7.0 and type(r.rows[0].trade_volume_raw) is float and type(r.rows[0].taiex_close_points) is float


class TestRawTextLeadingZeroAndNegativeZero:
    """R23.172 後續（O 牙口缺口 1／2）。

    (1) JSON／字串的 `0.x` 小數：raw 文字**保留前導 0**（`0.5`→`"0.5"`，不是 `".5"`）。這很重要：下游 `format_points` 的字串格式檢查不接受 `.5`，
        若 raw 在某處被改成 `.5` 就會整批「無法判定」。本類只斷言現行、已被 O 差分驗證的行為。
    (2) 負零：**現狀特徵化，裁示前不得視為最終語意**——負零是否應 fail closed 待總管裁示；本類只釘住「現在 raw 與 float 各是什麼」，不表態它是否正確。
        現狀：JSON 整數 `-0`→float 為 **+0.0**（整數沒有負零）但 raw 保留 `"-0"`；JSON 小數 `-0.0`→float `-0.0`、raw `"-0.0"`；字串 `"-0.00"`→float `-0.0`、raw `"-0.00"`。
    """

    @staticmethod
    def _row(chg: bytes, taiex: bytes = b'"21000.5"'):
        raw = (b'[{"Date":"1150803","TradeVolume":"1","TradeValue":"2","Transaction":"3","TAIEX":' + taiex + b',"Change":' + chg + b'}]')
        return m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED)

    @pytest.mark.parametrize("literal,raw_text,value", [
        (b"0.5", "0.5", 0.5), (b"-0.5", "-0.5", -0.5), (b"0.05", "0.05", 0.05), (b"0.0", "0.0", 0.0), (b"0.50", "0.50", 0.5),
        (b'"0.5"', "0.5", 0.5), (b'"+0.5"', "+0.5", 0.5), (b'"0.05"', "0.05", 0.05),
    ])
    def test_leading_zero_decimals_keep_their_leading_zero(self, literal, raw_text, value):
        r = self._row(literal)
        assert r.state == m.STATE_OK
        assert r.rows[0].change_raw_text == raw_text and r.rows[0].change_points == value
        assert not r.rows[0].change_raw_text.lstrip("+-").startswith(".")

    def test_taiex_leading_zero_decimal_keeps_its_leading_zero_too(self):
        r = self._row(b"1", b"0.5")
        assert r.state == m.STATE_OK and r.rows[0].taiex_close_raw_text == "0.5"

    @pytest.mark.parametrize("literal", [b'".5"', b'"-.5"', b'"+.5"', b'"5."', b'"0."'])
    def test_strings_without_digits_on_both_sides_of_the_point_make_the_whole_batch_invalid(self, literal):
        """現行：字串值要 `數字(.數字)?`；`.5`／`5.` 不是數字 → 整批 invalid_data（這就是「raw 變 .5 會整批無法判定」的上游依據）。"""
        r = self._row(literal)
        assert r.state == m.STATE_INVALID_DATA and r.rows == () and m.reason_value("change_points", "not_numeric") in r.reasons

    def test_a_bare_dot_json_number_is_invalid_json(self):
        r = self._row(b".5")
        assert r.state == m.STATE_INVALID_DATA and r.reasons == (m.REASON_JSON_INVALID,)

    # ── 負零（現狀特徵化，裁示前不得視為最終語意）──
    def test_json_integer_minus_zero_current_state_float_has_lost_the_sign_but_raw_keeps_it(self):
        row = self._row(b"-0").rows[0]
        assert row.change_raw_text == "-0" and row.change_points == 0.0 and math.copysign(1.0, row.change_points) == 1.0

    def test_json_decimal_minus_zero_current_state_keeps_sign_in_float_and_raw(self):
        row = self._row(b"-0.0").rows[0]
        assert row.change_raw_text == "-0.0" and row.change_points == 0.0 and math.copysign(1.0, row.change_points) == -1.0

    @pytest.mark.parametrize("literal,raw_text", [(b'"-0.00"', "-0.00"), (b'"-0"', "-0"), (b'"-0.0"', "-0.0")])
    def test_string_minus_zero_current_state_keeps_sign_in_float_and_raw(self, literal, raw_text):
        row = self._row(literal).rows[0]
        assert row.change_raw_text == raw_text and math.copysign(1.0, row.change_points) == -1.0

    def test_plus_zero_and_plain_zero_have_no_negative_sign_anywhere(self):
        for literal, raw_text in ((b"0", "0"), (b'"+0"', "+0"), (b'"0.00"', "0.00")):
            row = self._row(literal).rows[0]
            assert row.change_raw_text == raw_text and math.copysign(1.0, row.change_points) == 1.0

    def test_minus_zero_on_the_unsigned_close_field_is_not_positive_and_invalid(self):
        r = self._row(b"1", b"-0")
        assert r.state == m.STATE_INVALID_DATA and m.REASON_TAIEX_NOT_POSITIVE in r.reasons


class TestDates:
    def test_duplicate_date_rejected(self):
        invalid(parse_f([fm(d=D_MON), fm(d=D_MON)]), m.REASON_DATE_DUPLICATE)

    def test_descending_rejected_and_not_sorted(self):
        r = invalid(parse_f([fm(d=D_TUE), fm(d=D_MON)]), m.REASON_DATE_NOT_ASCENDING)
        assert r.rows == ()                                      # 沒有「自動排序後放行」

    def test_non_adjacent_regression_rejected(self):
        invalid(parse_f([fm(d=D_MON), fm(d=D_WED), fm(d=D_TUE)]), m.REASON_DATE_NOT_ASCENDING)

    def test_weekend_rejected(self):
        assert date(2026, 8, 8).weekday() == 5
        invalid(parse_f([fm(d=D_SAT)]), m.REASON_DATE_WEEKEND)
        invalid(parse_f([fm(d="1150809")]), m.REASON_DATE_WEEKEND)

    def test_future_date_rejected_but_today_ok(self):
        invalid(parse_f([fm(d=D_TUE)], today=date(2026, 8, 3)), m.REASON_DATE_IN_FUTURE)
        assert parse_f([fm(d=D_MON)], today=date(2026, 8, 3)).state == m.STATE_OK

    @pytest.mark.parametrize("bad", [
        "115080", "11508031", "", " 1150803", "1150803 ", "115-08-03", "２０２６０８０３", "１１５０８０３",
        "1150230", "1151301", "1150800", "0000803", "0001231", "abc1803", None, 1150803, 1150803.0, True, ["1150803"],
        "2026-08-03", "20260803"])
    def test_unparseable_dates_rejected(self, bad):
        invalid(parse_f([fm(d=bad)]), m.REASON_DATE_UNPARSEABLE)

    def test_roc_year_zero_is_not_a_date(self):
        invalid(parse_f([fm(d="0000101")]), m.REASON_DATE_UNPARSEABLE)

    def test_leap_day_valid_and_invalid(self):
        assert date(2028, 2, 29).weekday() == 1                  # 週二 → 民國 117
        assert parse_f([fm(d="1170229")], today=date(2028, 12, 31)).state == m.STATE_OK
        invalid(parse_f([fm(d="1150229")]), m.REASON_DATE_UNPARSEABLE)   # 2026 非閏年


# ═════════════════════ 3. 數值規則 ═════════════════════
BAD_VALUES = [
    ("", "missing"), (None, "missing"),
    ("--", "not_numeric"), ("---", "not_numeric"), ("N/A", "not_numeric"), ("n/a", "not_numeric"), ("-", "not_numeric"),
    ("1,000", "not_numeric"), ("1,000.5", "not_numeric"), ("(5)", "not_numeric"), ("1e5", "not_numeric"), ("1E5", "not_numeric"),
    (" 100", "not_numeric"), ("100 ", "not_numeric"), ("１００", "not_numeric"), ("0x10", "not_numeric"), (".5", "not_numeric"),
    ("5.", "not_numeric"), ("nan", "not_numeric"), ("inf", "not_numeric"), ("Infinity", "not_numeric"),
    ("1_000", "not_numeric"), ("++1", "not_numeric"), ("1.2.3", "not_numeric"),
    (True, "not_numeric"), (False, "not_numeric"), ([], "not_numeric"), ({}, "not_numeric"), ([1], "not_numeric"),
]
UNSIGNED_ONLY_BAD = [("+100", "not_numeric"), ("-100", "not_numeric"), (-100, "negative"), (-0.5, "negative")]
FM_FIELDS = [("vol", "trade_volume_raw"), ("val", "trade_value_raw"), ("tx", "transactions_raw"), ("taiex", "taiex_close_points")]


class TestNumbers:
    @pytest.mark.parametrize("bad,kind", BAD_VALUES)
    @pytest.mark.parametrize("arg,field", FM_FIELDS + [("chg", "change_points")])
    def test_bad_values_rejected_with_field_reason_never_zero(self, arg, field, bad, kind):
        res = parse_f([fm(**{arg: bad})])
        invalid(res, m.reason_value(field, kind))

    @pytest.mark.parametrize("bad,kind", UNSIGNED_ONLY_BAD)
    @pytest.mark.parametrize("arg,field", FM_FIELDS)
    def test_signs_rejected_on_unsigned_fields(self, arg, field, bad, kind):
        invalid(parse_f([fm(**{arg: bad})]), m.reason_value(field, kind))

    @pytest.mark.parametrize("bad", ["1,000", "--", "", None, "1e3", "-5"])
    @pytest.mark.parametrize("arg,field", [("o", "open_points"), ("h", "high_points"), ("lo", "low_points"), ("c", "close_points")])
    def test_ohlc_bad_values_rejected(self, arg, field, bad):
        res = parse_o([oh(**{arg: bad})])
        assert res.state == m.STATE_INVALID_DATA and res.rows == ()
        assert any(code.startswith(field) for code in res.reasons)

    def test_json_scientific_number_is_rejected(self):
        raw = b'[{"Date":"1150803","TradeVolume":1e3,"TradeValue":2000,"Transaction":30,"TAIEX":21000.5,"Change":1.5}]'
        invalid(parse_f(raw), m.REASON_JSON_INVALID)

    @pytest.mark.parametrize("token", [b"NaN", b"Infinity", b"-Infinity", b"1e999"])
    def test_json_nan_and_infinity_rejected(self, token):
        raw = b'[{"Date":"1150803","TradeVolume":' + token + b',"TradeValue":2000,"Transaction":30,"TAIEX":21000.5,"Change":1.5}]'
        invalid(parse_f(raw), m.REASON_JSON_INVALID)

    def test_huge_digit_string_does_not_crash(self):
        res = parse_f([fm(vol="9" * 400)])
        assert res.state == m.STATE_INVALID_DATA and res.rows == ()

    def test_huge_json_integer_does_not_crash(self):
        raw = b'[{"Date":"1150803","TradeVolume":' + b"9" * 5000 + b',"TradeValue":2000,"Transaction":30,"TAIEX":21000.5,"Change":1.5}]'
        assert parse_f(raw).state == m.STATE_INVALID_DATA

    def test_trade_volume_zero_is_suspect_not_a_valid_number(self):
        for zero in ("0", 0, "0.0", 0.0, "000"):
            r = invalid(parse_f([fm(vol=zero)]), m.REASON_TRADE_VOLUME_ZERO)
            assert r.rows == ()

    def test_taiex_must_be_positive(self):
        invalid(parse_f([fm(taiex="0")]), m.REASON_TAIEX_NOT_POSITIVE)

    def test_missing_never_becomes_zero_anywhere(self):
        r = parse_f([fm(val="")])
        assert r.rows == () and r.state == m.STATE_INVALID_DATA


class TestOhlcInvariants:
    @pytest.mark.parametrize("arg,field", [("o", "open_points"), ("h", "high_points"), ("lo", "low_points"), ("c", "close_points")])
    @pytest.mark.parametrize("v", ["0", "0.00", 0])
    def test_non_positive_rejected(self, arg, field, v):
        invalid(parse_o([oh(**{arg: v})]), m.reason_value(field, "not_positive"))

    def test_negative_ohlc_rejected_via_negative_code(self):
        res = parse_o([oh(lo=-5)])
        assert res.state == m.STATE_INVALID_DATA

    def test_high_below_low(self):
        invalid(parse_o([oh(h="20000", lo="20800")]), m.REASON_HIGH_BELOW_LOW)

    def test_open_and_close_outside_range(self):
        invalid(parse_o([oh(o="22000")]), m.REASON_OPEN_OUTSIDE_RANGE)
        invalid(parse_o([oh(c="19000")]), m.REASON_CLOSE_OUTSIDE_RANGE)

    def test_boundary_values_ok(self):
        assert parse_o([oh(o="20800.00", h="21100.00", lo="20800.00", c="21100.00")]).state == m.STATE_OK


# ═════════════════════ 4. 結構規則 ═════════════════════
class TestStructure:
    def test_top_level_must_be_list(self):
        for payload in ({"Date": "1150803"}, "x", 5, None, True):
            invalid(parse_f(body(payload)), m.REASON_BODY_NOT_LIST)

    def test_row_must_be_object(self):
        for rows in ([5], ["x"], [None], [[]], [fm(), 3]):
            invalid(parse_f(rows), m.REASON_ROW_NOT_OBJECT)

    def test_unknown_key_rejects_whole_batch_and_does_not_echo_the_key(self):
        row = fm()
        row["LEAKMARK_UnknownKey"] = "1"
        r = invalid(parse_f([fm(d=D_MON), {**row, "Date": D_TUE}]), m.REASON_UNKNOWN_KEY)
        assert "LEAKMARK" not in repr(r)

    def test_missing_key_rejects_whole_batch(self):
        for k in ("Date", "TradeVolume", "TradeValue", "Transaction", "TAIEX", "Change"):
            row = fm()
            del row[k]
            invalid(parse_f([row]), m.reason_missing_key(k))
        for k in ("Date", "OpeningIndex", "HighestIndex", "LowestIndex", "ClosingIndex"):
            row = oh()
            del row[k]
            invalid(parse_o([row]), m.reason_missing_key(k))

    def test_other_endpoints_keys_are_unknown_keys(self):
        invalid(parse_f([oh()]), m.REASON_UNKNOWN_KEY)
        invalid(parse_o([fm()]), m.REASON_UNKNOWN_KEY)

    def test_key_case_sensitive(self):
        row = fm()
        row["taiex"] = row.pop("TAIEX")
        invalid(parse_f([row]), m.REASON_UNKNOWN_KEY, m.reason_missing_key("TAIEX"))

    def test_duplicate_keys_rejected(self):
        raw = (b'[{"Date":"1150803","TradeVolume":"1","TradeValue":"2","Transaction":"3","TAIEX":"4","TAIEX":"5","Change":"1"}]')
        invalid(parse_f(raw), m.REASON_JSON_INVALID)

    @pytest.mark.parametrize("raw", [b"", b"{", b"[", b"not json", b"[1,]", b"\xef\xbb\xbf[]", b"[] []", b"[" * 100000])
    def test_invalid_json_is_invalid_not_a_crash(self, raw):
        res = parse_f(raw)
        assert res.state == m.STATE_INVALID_DATA and res.rows == () and res.n_rows_received == 0

    def test_bad_utf8_rejected(self):
        invalid(parse_f(b"[\xff\xfe]"), m.REASON_UTF8_INVALID)

    @pytest.mark.parametrize("raw", ["[]", None, 5, [], {}])
    def test_non_bytes_input_rejected(self, raw):
        invalid(m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED), m.REASON_BODY_NOT_BYTES)

    def test_bytearray_is_accepted_as_bytes(self):
        assert parse_f(bytearray(body([fm()]))).state == m.STATE_OK

    def test_n_rows_received_is_honest_even_when_invalid(self):
        r = invalid(parse_f([fm(d=D_MON), fm(d=D_MON), fm(d=D_TUE)]), m.REASON_DATE_DUPLICATE)
        assert r.n_rows_received == 3

    def test_one_bad_row_rejects_the_whole_batch_no_partial_output(self):
        r = parse_f([fm(d=D_MON), fm(d=D_TUE, vol="--"), fm(d=D_WED)])
        assert r.state == m.STATE_INVALID_DATA and r.rows == ()

    def test_remote_text_never_appears_in_result(self):
        marker = "REMOTE-TEXT-MARKER-91"
        r = parse_f([fm(vol=marker, d=marker)])
        assert marker not in repr(r)
        r2 = parse_f(f'[{{"Date":"1150803","TradeVolume":"{marker}"}}]'.encode())
        assert marker not in repr(r2)

    def test_reasons_are_deduped_and_in_first_seen_order(self):
        r = parse_f([fm(vol="--"), fm(d=D_TUE, vol="--")])
        assert r.reasons.count("trade_volume_raw_not_numeric") == 1
        assert list(r.reasons) == list(dict.fromkeys(r.reasons))


# ═════════════════════ 5. 參數錯誤 ═════════════════════
class TestArgs:
    def test_naive_fetched_at_rejected(self):
        with pytest.raises(ValueError):
            parse_f([fm()], fetched_at=datetime(2026, 8, 31, 8, 0))

    def test_datetime_today_rejected(self):
        with pytest.raises(ValueError):
            parse_f([fm()], today=datetime(2026, 8, 31))

    def test_non_date_today_rejected(self):
        for bad in ("2026-08-31", None, 20260831):
            with pytest.raises(ValueError):
                parse_f([fm()], today=bad)

    def test_unknown_endpoint_rejected(self):
        with pytest.raises(ValueError):
            m.parse_market_day("other", b"[]", today=TODAY, fetched_at=FETCHED)

    def test_result_dataclass_rejects_inconsistent_construction(self):
        ok = parse_f([fm()])
        with pytest.raises(ValueError):
            dataclasses.replace(ok, reasons=("x",))
        with pytest.raises(ValueError):
            dataclasses.replace(ok, state=m.STATE_INVALID_DATA)
        with pytest.raises(ValueError):
            dataclasses.replace(ok, source="TWSE:openapi/other")
        with pytest.raises(ValueError):
            dataclasses.replace(ok, state="bogus")
        with pytest.raises(ValueError):
            dataclasses.replace(ok, fetched_at=datetime(2026, 8, 31, 8, 0))
        with pytest.raises(ValueError):
            dataclasses.replace(ok, fetched_at=datetime(2026, 8, 31, 16, 0, tzinfo=timezone(timedelta(hours=8))))

    def test_results_are_frozen(self):
        r = parse_f([fm()])
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.state = "x"        # type: ignore[misc]


# ═════════════════════ 6. 原因碼集合鎖定 ═════════════════════
class TestReasonCodeSet:
    EXPECTED = {
        "body_not_bytes", "utf8_invalid", "json_invalid", "body_not_list", "row_not_object", "unknown_key",
        "date_unparseable", "date_weekend", "date_in_future", "date_duplicate", "date_not_ascending",
        "trade_volume_zero_suspect", "taiex_close_not_positive", "high_below_low", "open_outside_low_high",
        "close_outside_low_high", "taiex_close_mismatch", "pair_date_mismatch", "pair_date_in_future",
    }

    def test_fixed_reason_constants(self):
        got = {getattr(m, n) for n in dir(m) if n.startswith("REASON_")}
        assert got == self.EXPECTED

    def test_state_and_fetch_error_codes(self):
        assert m.ALL_STATES == ("ok", "no_data", "fetch_failed", "invalid_data")
        assert m.FETCH_ERROR_CODES == ("refused", "rejected", "transient")

    def test_all_reasons_emitted_are_known_shape(self):
        # 任一失敗輸入產出的原因碼，皆為固定集合或 `<固定欄名>_<固定後綴>` / `missing_key_<固定官方欄名>`
        suffixes = ("_missing", "_not_numeric", "_negative", "_not_positive")
        fixed = {"Date", "TradeVolume", "TradeValue", "Transaction", "TAIEX", "Change",
                 "OpeningIndex", "HighestIndex", "LowestIndex", "ClosingIndex"}
        samples = [parse_f([fm(vol="x", tx=None, taiex=-1, val="")]), parse_o([oh(o="--", lo=0, h=-1)]),
                   parse_f([{"A": 1}]), parse_f([fm(d="x")])]
        for res in samples:
            for code in res.reasons:
                assert (code in self.EXPECTED or code.endswith(suffixes)
                        or (code.startswith("missing_key_") and code[len("missing_key_"):] in fixed)), code


# ═════════════════════ 7. result_from_fetch ═════════════════════
class _F:
    def __init__(self, endpoint_id, ok, body=None, error_code=None, fetched_at=FETCHED):
        self.endpoint_id, self.ok, self.body, self.error_code, self.fetched_at = endpoint_id, ok, body, error_code, fetched_at


class TestResultFromFetch:
    @pytest.mark.parametrize("code", ["refused", "rejected", "transient"])
    def test_failed_fetch_is_fetch_failed_with_code(self, code):
        r = m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, False, error_code=code), today=TODAY)
        assert r.state == m.STATE_FETCH_FAILED and r.error_code == code and r.rows == () and r.n_rows_received == 0

    def test_ok_fetch_is_parsed(self):
        r = m.result_from_fetch(_F(m.ENDPOINT_MI_5MINS_HIST, True, body=body([oh()])), today=TODAY)
        assert r.state == m.STATE_OK and r.rows[0].close_points == 21000.50

    def test_unknown_error_code_or_endpoint_rejected(self):
        with pytest.raises(ValueError):
            m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, False, error_code="REMOTE TEXT"), today=TODAY)
        with pytest.raises(ValueError):
            m.result_from_fetch(_F(None, False, error_code="refused"), today=TODAY)
        with pytest.raises(ValueError):
            m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, None, error_code="refused"), today=TODAY)

    def test_ok_fetch_with_none_body_is_invalid_not_crash(self):
        r = m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, True, body=None), today=TODAY)
        assert r.state == m.STATE_INVALID_DATA


# ═════════════════════ 8. 配對 ═════════════════════
def pf(rows, **kw):
    return parse_f(rows, **kw)


def po(rows, **kw):
    return parse_o(rows, **kw)


class TestPair:
    def test_same_date_and_matching_close_pairs(self):
        p = m.pair_facts_and_ohlc(pf([fm()], fetched_at=FETCHED), po([oh()], fetched_at=FETCHED_B), today=TODAY)
        assert p.state == m.STATE_OK and p.reasons == () and p.error_code is None
        assert p.as_of == date(2026, 8, 3) and p.facts.date == p.ohlc.date == p.as_of
        assert p.facts_fetched_at == FETCHED and p.ohlc_fetched_at == FETCHED_B and p.facts_fetched_at != p.ohlc_fetched_at
        assert (p.facts_source, p.ohlc_source) == (m.SOURCE_FMTQIK, m.SOURCE_MI_5MINS_HIST)
        assert (p.facts_n_rows_received, p.ohlc_n_rows_received) == (1, 1)

    def test_taiex_vs_closing_mismatch_is_invalid_and_picks_neither(self):
        p = m.pair_facts_and_ohlc(pf([fm(taiex="21000.50")]), po([oh(c="21000.60")]), today=TODAY)
        assert p.state == m.STATE_INVALID_DATA and p.reasons == (m.REASON_TAIEX_MISMATCH,)
        assert p.facts is None and p.ohlc is None and p.as_of is None and p.error_code == m.ERR_INVALID_DATA

    def test_tolerance_edge_is_two_decimal_precision(self):
        assert m.TAIEX_RECONCILE_ABS_TOL == 0.005
        ok = m.pair_facts_and_ohlc(pf([fm(taiex="21000.50")]), po([oh(c="21000.504")]), today=TODAY)
        assert ok.state == m.STATE_OK
        bad = m.pair_facts_and_ohlc(pf([fm(taiex="21000.50")]), po([oh(c="21000.51")]), today=TODAY)
        assert bad.state == m.STATE_INVALID_DATA

    def test_different_latest_dates_do_not_pair_and_do_not_pick_nearest(self):
        p = m.pair_facts_and_ohlc(pf([fm(d=D_MON)]), po([oh(d=D_TUE)]), today=TODAY)
        assert p.state == m.STATE_NO_DATA and p.reasons == (m.REASON_PAIR_DATE_MISMATCH,) and p.as_of is None
        assert p.facts.date == date(2026, 8, 3) and p.ohlc.date == date(2026, 8, 4)      # 各自保有自己的日期，沒被拉成同一天

    def test_window_with_extra_day_on_one_side_does_not_pair_on_older_common_date(self):
        facts = pf([fm(d=D_MON), fm(d=D_TUE)])
        ohlc = po([oh(d=D_MON)])
        p = m.pair_facts_and_ohlc(facts, ohlc, today=TODAY)
        assert p.state == m.STATE_NO_DATA and p.reasons == (m.REASON_PAIR_DATE_MISMATCH,)

    def test_older_common_date_mismatch_is_also_caught(self):
        facts = pf([fm(d=D_MON, taiex="21000.50"), fm(d=D_TUE, taiex="21100.00")])
        ohlc = po([oh(d=D_MON, c="20000.00", o="20000.00", h="21200.00", lo="19900.00"), oh(d=D_TUE, o="21050.00", h="21200.00", lo="21000.00", c="21100.00")])
        p = m.pair_facts_and_ohlc(facts, ohlc, today=TODAY)
        assert p.state == m.STATE_INVALID_DATA and p.reasons == (m.REASON_TAIEX_MISMATCH,)

    def test_multi_day_window_pairs_latest(self):
        facts = pf([fm(d=D_MON, taiex="21000.50"), fm(d=D_TUE, taiex="21100.00")])
        ohlc = po([oh(d=D_MON), oh(d=D_TUE, o="21050.00", h="21200.00", lo="21000.00", c="21100.00")])
        p = m.pair_facts_and_ohlc(facts, ohlc, today=TODAY)
        assert p.state == m.STATE_OK and p.as_of == date(2026, 8, 4) and (p.facts_n_rows_received, p.ohlc_n_rows_received) == (2, 2)

    @pytest.mark.parametrize("bad_state_builder,reason,state", [
        (lambda: pf([]), "facts_no_data", m.STATE_NO_DATA),
        (lambda: pf([fm(vol="--")]), "facts_invalid_data", m.STATE_INVALID_DATA),
        (lambda: m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, False, error_code="transient"), today=TODAY), "facts_fetch_failed", m.STATE_FETCH_FAILED),
    ])
    def test_facts_side_unavailable_returns_only_ohlc_with_reason(self, bad_state_builder, reason, state):
        p = m.pair_facts_and_ohlc(bad_state_builder(), po([oh()]), today=TODAY)
        assert p.state == state and reason in p.reasons and p.as_of is None
        assert p.facts is None and p.ohlc is not None and p.ohlc.date == date(2026, 8, 3)

    @pytest.mark.parametrize("bad_state_builder,reason,state", [
        (lambda: po([]), "ohlc_no_data", m.STATE_NO_DATA),
        (lambda: po([oh(o="--")]), "ohlc_invalid_data", m.STATE_INVALID_DATA),
        (lambda: m.result_from_fetch(_F(m.ENDPOINT_MI_5MINS_HIST, False, error_code="rejected"), today=TODAY), "ohlc_fetch_failed", m.STATE_FETCH_FAILED),
    ])
    def test_ohlc_side_unavailable_returns_only_facts_with_reason(self, bad_state_builder, reason, state):
        p = m.pair_facts_and_ohlc(pf([fm()]), bad_state_builder(), today=TODAY)
        assert p.state == state and reason in p.reasons and p.as_of is None
        assert p.ohlc is None and p.facts is not None

    def test_fetch_failed_pair_carries_the_failing_error_code(self):
        a = m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, False, error_code="rejected"), today=TODAY)
        p = m.pair_facts_and_ohlc(a, po([oh()]), today=TODAY)
        assert p.error_code == "rejected"

    def test_both_unavailable(self):
        p = m.pair_facts_and_ohlc(pf([]), po([]), today=TODAY)
        assert p.state == m.STATE_NO_DATA and p.facts is None and p.ohlc is None
        assert set(p.reasons) == {"facts_no_data", "ohlc_no_data"}

    def test_invalid_outranks_fetch_failed_and_no_data(self):
        a = m.result_from_fetch(_F(m.ENDPOINT_FMTQIK, False, error_code="transient"), today=TODAY)
        p = m.pair_facts_and_ohlc(a, po([oh(o="--")]), today=TODAY)
        assert p.state == m.STATE_INVALID_DATA

    def test_stale_today_in_pair_is_rejected(self):
        p = m.pair_facts_and_ohlc(pf([fm()]), po([oh()]), today=date(2026, 8, 2))
        assert p.state == m.STATE_INVALID_DATA and p.reasons == (m.REASON_PAIR_FUTURE_DATE,)

    def test_wrong_argument_types_rejected(self):
        with pytest.raises(ValueError):
            m.pair_facts_and_ohlc(po([oh()]), pf([fm()]), today=TODAY)          # 順序顛倒
        with pytest.raises(ValueError):
            m.pair_facts_and_ohlc(pf([fm()]), None, today=TODAY)                # type: ignore[arg-type]
        with pytest.raises(ValueError):
            m.pair_facts_and_ohlc(pf([fm()]), po([oh()]), today=datetime(2026, 8, 31))

    def test_pair_dataclass_rejects_inconsistent_construction(self):
        p = m.pair_facts_and_ohlc(pf([fm()]), po([oh()]), today=TODAY)
        with pytest.raises(ValueError):
            dataclasses.replace(p, ohlc=None)
        with pytest.raises(ValueError):
            dataclasses.replace(p, state=m.STATE_NO_DATA)


# ═════════════════════ 9. 純度 ═════════════════════
class TestPurity:
    def test_parse_does_not_mutate_or_depend_on_wall_clock(self):
        raw = body([fm()])
        a = m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED)
        b = m.parse_fmtqik(raw, today=TODAY, fetched_at=FETCHED)
        assert a == b and raw == body([fm()])

    def test_module_imports_no_network_or_ui_libs(self):
        import ast
        from pathlib import Path
        tree = ast.parse(Path(m.__file__).read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        assert mods == {"__future__", "json", "math", "re", "dataclasses", "datetime", "typing", "shared.roc_calendar"}, mods

"""`src/data/stock/twse_daily_ohlcv.parse_twse_daily_ohlcv_csv` 的離線測試（R23.79；TWSE 開放資料 11549）。

全離線、純函式、合成 CSV。⚠️ **CSV 實際表頭／編碼／日期格式／千分位／停牌標記皆未以官方實檔核對**：本檔的合成表頭採 G 複核的資料集頁面中文欄名
（OpenAPI 英文 JSON 鍵一律被拒；見被測模組 docstring 的 NV 清單）；因此本檔**不證明**官方 CSV 能被解析，只證明「依該欄名表」的行為。
"""
from __future__ import annotations

import ast
import dataclasses
import io
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.data.stock.twse_daily_ohlcv as tw
from src.data.stock.stock_latest_ohlcv import (
    ERR_INVALID_DATA,
    ERR_INVALID_SYMBOL,
    ERR_NO_DATA,
    STATE_INVALID_DATA,
    STATE_INVALID_SYMBOL,
    STATE_NO_DATA,
    STATE_OK,
    OhlcvRow,
    rows_to_bars_frame,
)

ROOT = Path(__file__).resolve().parent.parent
MOD_PATH = ROOT / "src" / "data" / "stock" / "twse_daily_ohlcv.py"
TODAY = date(2026, 7, 1)
D = date(2026, 6, 30)
FETCHED = datetime(2026, 7, 1, 10, 0, tzinfo=timezone(timedelta(hours=8)))
HEADER = ["日期", "證券代號", "證券名稱", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數"]
EN_HEADER = ["Date", "Code", "Name", "TradeVolume", "TradeValue", "OpeningPrice", "HighestPrice", "LowestPrice",
             "ClosingPrice", "Change", "Transaction"]
EN_TO_ZH = dict(zip(EN_HEADER, HEADER))
COLUMN_DATE, COLUMN_CODE, COLUMN_VOLUME = tw.COLUMN_DATE, tw.COLUMN_CODE, tw.COLUMN_VOLUME
COLUMN_OPEN, COLUMN_CLOSE = tw.COLUMN_OPEN, tw.COLUMN_CLOSE
MARK = "ZZSECRETMARKZZ"


def _row(code="0050", *, date_="2026-06-30", name="元大台灣50", vol="1234567", open_="130.5", high="131", low="129.5",
         close="130", chg="0.5", txn="5000", value="160000000") -> list[str]:
    return [date_, code, name, vol, value, open_, high, low, close, chg, txn]


def _csv(rows: list[list[str]] | None = None, header: list[str] | None = None, eol: str = "\n", bom: bool = False,
         quote_all: bool = False) -> bytes:
    import csv as _csv_mod
    out = io.StringIO(newline="")
    w = _csv_mod.writer(out, lineterminator=eol, quoting=_csv_mod.QUOTE_ALL if quote_all else _csv_mod.QUOTE_MINIMAL)
    w.writerow(HEADER if header is None else header)
    for r in (rows if rows is not None else [_row()]):
        w.writerow(r)
    data = out.getvalue().encode("utf-8")
    return (b"\xef\xbb\xbf" + data) if bom else data


def _run(data, symbol="0050", **kw):
    kw.setdefault("today", TODAY)
    return tw.parse_twse_daily_ohlcv_csv(data, symbol, **kw)


def _with(**changes) -> bytes:
    return _csv([_row(**changes)])


# ═══ OK 路徑 ═══════════════════════════════════════════════════════════
class TestOk:
    def test_basic_row_maps_every_field_verbatim(self):
        r = _run(_csv(), fetched_at=FETCHED)
        assert (r.state, r.symbol, r.market, r.data_date, r.n_rows) == (STATE_OK, "0050", "TWSE", D, 1)
        assert r.error_code is None and r.reasons == () and r.fetched_at is FETCHED
        assert r.rows == (OhlcvRow(D, 130.5, 131.0, 129.5, 130.0, 1234567.0),)
        assert r.data_date == r.rows[0].date

    def test_volume_is_raw_shares_not_divided_by_thousand(self):
        assert _run(_with(vol="1234567")).rows[0].volume_shares == 1234567.0

    @pytest.mark.parametrize("symbol,code", [("0050", "0050"), ("00631L", "00631L"), ("2330", "2330"), ("0056", "0056"),
                                             (" 0050 ", "0050"), ("0050\n", "0050"), ("00631l", "00631L"), ("00980A", "00980A")])
    def test_symbol_canonical_and_leading_zero_kept(self, symbol, code):
        r = _run(_csv([_row(code)]), symbol)
        assert r.state == STATE_OK and r.symbol == code

    def test_file_code_cell_with_spaces_or_lowercase_still_matches(self):
        assert _run(_csv([_row(" 0050 ")])).state == STATE_OK
        assert _run(_csv([_row("00631l")]), "00631L").state == STATE_OK

    def test_picks_only_the_requested_row_among_many(self):
        rows = [_row("2330", close="900", high="905", low="890", open_="895"), _row("0050"), _row("2317", close="100", high="101", low="99", open_="100")]
        r = _run(_csv(rows))
        assert r.rows[0].close == 130.0 and r.n_rows == 1

    @pytest.mark.parametrize("raw", ["2026-06-30", "20260630", "1150630"])
    def test_accepted_date_formats(self, raw):
        assert _run(_with(date_=raw)).data_date == D

    @pytest.mark.parametrize("raw,expect", [("0011127", date(1912, 11, 27)), ("19120101", date(1912, 1, 1)), ("1912-01-01", date(1912, 1, 1)),
                                            ("0010101", date(1912, 1, 1))])
    def test_year_floor_is_roc_year_one_and_nothing_more(self, raw, expect):
        """下限＝`roc_to_gregorian_year(1)`＝1912，不自創門檻：民國 1 年可、民國 0 年／西元 < 1912 不可。"""
        from shared.roc_calendar import roc_to_gregorian_year
        assert roc_to_gregorian_year(1) == 1912
        assert _run(_with(date_=raw)).data_date == expect

    @pytest.mark.parametrize("raw", ["", " ", "--", "-", "---", "N/A", "n/a", "NA", "null", " -- "])
    def test_missing_date_is_its_own_code_before_any_row_is_built(self, raw):
        r = _run(_with(date_=raw), fetched_at=FETCHED)
        assert (r.state, r.error_code, r.reasons) == (STATE_INVALID_DATA, ERR_INVALID_DATA, (tw.REASON_DATE_MISSING,))
        assert r.rows == () and r.data_date is None and r.n_rows == 0
        assert r.fetched_at is FETCHED and r.data_date != TODAY                  # 不以 today／fetched_at 代替

    def test_missing_date_wins_over_every_other_defect_and_never_reaches_validation(self, monkeypatch):
        monkeypatch.setattr(tw, "validate_ohlcv_frame", lambda *a, **k: pytest.fail("validation reached with a missing date"))
        r = _run(_csv([_row(date_="--", open_="--", high="--", low="--", close="--", vol="abc")]))
        assert r.reasons == (tw.REASON_DATE_MISSING,)

    def test_unparseable_date_is_not_reported_as_missing(self):
        assert tw.REASON_DATE_MISSING not in _run(_with(date_="abc")).reasons
        assert tw.REASON_DATE_UNPARSEABLE in _run(_with(date_="abc")).reasons

    @pytest.mark.parametrize("raw", ["2026/06/30", "115/06/30", "2026-6-30", "20260230", "2026-02-30", "1150230", "1150631",
                                     "abc", "２０２６０６３０", "2026-06-30T00:00", "115063", "0000630", "202606300",
                                     "11511127", "0001127", "1911-12-31", "19111231", "0000101", "1900-01-01", "18000101"])
    def test_other_date_formats_are_rejected(self, raw):
        r = _run(_with(date_=raw))
        assert (r.state, r.error_code) == (STATE_INVALID_DATA, ERR_INVALID_DATA) and tw.REASON_DATE_UNPARSEABLE in r.reasons
        assert r.rows == () and r.data_date is None

    def test_future_date_is_rejected_using_explicit_today(self):
        r = _run(_with(date_="2026-07-02"))
        assert r.state == STATE_INVALID_DATA and "date_in_future" in r.reasons
        assert _run(_with(date_="2026-07-02"), today=date(2026, 7, 2)).state == STATE_OK

    def test_today_itself_is_allowed(self):
        assert _run(_with(date_="2026-07-01")).state == STATE_OK

    def test_real_zero_volume_is_valid_and_distinct_from_missing(self):
        r = _run(_with(vol="0"))
        assert r.state == STATE_OK and r.rows[0].volume_shares == 0.0
        assert _run(_with(vol="0.0")).state == STATE_OK
        assert _run(_with(vol="--")).state == STATE_INVALID_DATA

    def test_attributes_are_constants_and_not_constructor_arguments(self):
        r = _run(_csv())
        assert (r.market, r.source, r.attribution) == ("TWSE", tw.SOURCE_LABEL, tw.ATTRIBUTION)
        names = {f.name: f for f in dataclasses.fields(r)}
        assert not any(names[n].init for n in ("market", "source", "attribution"))

    def test_bom_crlf_and_quotes(self):
        for kw in ({"bom": True}, {"eol": "\r\n"}, {"quote_all": True}, {"bom": True, "eol": "\r\n", "quote_all": True}):
            assert _run(_csv(**kw)).state == STATE_OK, kw

    def test_quoted_name_with_comma_and_newline_inside_other_column(self):
        assert _run(_csv([_row(name='A,B "x"\nnext')])).state == STATE_OK

    def test_bytearray_and_memoryview_inputs(self):
        data = _csv()
        assert _run(bytearray(data)).state == STATE_OK and _run(memoryview(data)).state == STATE_OK

    def test_blank_lines_are_ignored(self):
        data = b"\n" + _csv()[:-1] + b"\n\n\n"
        assert _run(data).state == STATE_OK

    def test_extra_unknown_columns_are_ignored_and_order_is_free(self):
        header = ["Zextra", "收盤價", "證券代號", "日期", "成交股數", "開盤價", "最高價", "最低價"]
        row = [MARK, "130", "0050", "2026-06-30", "1000", "130.5", "131", "129.5"]
        r = _run(_csv([row], header=header))
        assert r.state == STATE_OK and r.rows[0].close == 130.0 and MARK not in repr(r)

    def test_fetched_at_passthrough_and_none(self):
        assert _run(_csv()).fetched_at is None
        assert _run(_csv(), fetched_at=FETCHED).fetched_at is FETCHED
        assert _run(_csv(), fetched_at=None).fetched_at is None


# ═══ 代號 ═══════════════════════════════════════════════════════════════
class TestSymbol:
    @pytest.mark.parametrize("symbol", ["12", "abc", "0050.TW", "", None, 50, b"0050", ["0050"], "0 050", "ＡＢＣＤ", "A050", "1234567"])
    def test_invalid_symbol_never_parses_the_file(self, symbol):
        r = _run(object(), symbol)                                    # file_bytes 型別都不被看
        assert (r.state, r.symbol, r.error_code, r.rows, r.data_date) == (STATE_INVALID_SYMBOL, None, ERR_INVALID_SYMBOL, (), None)

    def test_invalid_symbol_ignores_file_content(self):
        assert _run(b"\x00\xff garbage", "12").state == STATE_INVALID_SYMBOL

    def test_symbol_rule_has_parity_with_the_l1_ssot(self):
        """不 import 私有符號：以 L1 公開的 `parse_local_ohlcv_csv(b"", symbol)` 當對照（INVALID_SYMBOL 與否）。"""
        from src.data.stock.stock_local_ohlcv import parse_local_ohlcv_csv
        samples = ["0050", "00631L", "00631l", " 0050 ", "2330", "12", "abc", "0050.TW", "A050", "", "１２３４", "1234567", "0050\n", "00 50",
                   "9999", "00980A", "0050.", "-050", "00_50", "٠٠٥٠"]
        for s in samples:
            l1 = parse_local_ohlcv_csv(b"", s, today=TODAY).state == STATE_INVALID_SYMBOL
            mine = _run(object(), s).state == STATE_INVALID_SYMBOL
            assert l1 == mine, s


# ═══ 單列選取 ═══════════════════════════════════════════════════════════
class TestRowSelection:
    def test_symbol_absent_is_no_data_with_fixed_code_not_a_claim_about_the_stock(self):
        r = _run(_csv([_row("2330")]))
        assert (r.state, r.error_code, r.reasons) == (STATE_NO_DATA, ERR_NO_DATA, (tw.REASON_SYMBOL_NOT_IN_FILE,))
        assert r.rows == () and r.data_date is None and r.symbol == "0050"
        assert "查無" not in repr(r)

    @pytest.mark.parametrize("code", ["50", "5", "050", "0", "0050A", "00500", " 5 "])
    def test_short_or_different_codes_never_match_the_leading_zero_symbol(self, code):
        r = _run(_csv([_row(code)]))
        assert (r.state, r.reasons) == (STATE_NO_DATA, (tw.REASON_SYMBOL_NOT_IN_FILE,))

    def test_symbol_not_in_file_wording_makes_no_guess_about_why(self):
        r = _run(_csv([_row("2330")]))
        assert r.reasons == ("symbol_not_in_file",) and r.error_code == ERR_NO_DATA
        for guess in ("otc", "suspend", "halt", "delist", "上櫃", "停牌", "下市"):
            assert guess not in repr(r).lower() and guess not in "".join(r.reasons)
        assert "不推測" in (tw.__doc__ or "")

    def test_header_only_is_no_data_rows(self):
        r = _run(_csv([]))
        assert (r.state, r.reasons) == (STATE_NO_DATA, (tw.REASON_NO_DATA_ROWS,))

    def test_invalid_symbol_with_empty_bytes_is_still_invalid_symbol(self):
        for bad in ("12", "", None, "abc"):
            r = _run(b"", bad)
            assert (r.state, r.symbol, r.error_code) == (STATE_INVALID_SYMBOL, None, ERR_INVALID_SYMBOL)

    def test_empty_file_is_invalid_data(self):
        r = _run(b"")
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tw.REASON_EMPTY_FILE,))
        assert _run(b"\n\n\r\n").reasons == (tw.REASON_EMPTY_FILE,)
        assert _run(b"\xef\xbb\xbf").reasons == (tw.REASON_EMPTY_FILE,)

    @pytest.mark.parametrize("dups", [[_row(), _row()], [_row(), _row(close="131")], [_row(), _row(" 0050 ")]])
    def test_duplicate_rows_for_the_symbol_are_invalid_data(self, dups):
        r = _run(_csv(dups))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tw.REASON_DUPLICATE_SYMBOL_ROWS,)) and r.rows == ()

    def test_duplicate_of_another_symbol_does_not_matter(self):
        assert _run(_csv([_row("2330"), _row("2330"), _row("0050")])).state == STATE_OK

    @pytest.mark.parametrize("bad_other", [
        _row("2330", close="--", high="--", low="--", open_="--", vol="--"),            # 停牌
        _row("2330", date_="garbage"), _row("2330", vol="1,234"), _row("2330", close="-5"), _row("2330", close="0"),
        _row("2330", high="1", low="9"), _row("2330", date_="2099-01-01"), _row("2330", vol="abc"),
        _row("2330", name=MARK), _row("2330", chg="--", txn="--")])
    def test_other_rows_can_be_arbitrarily_broken_without_affecting_the_result(self, bad_other):
        good = _run(_csv([_row()]))
        assert _run(_csv([bad_other, _row(), bad_other])) == good

    def test_other_rows_with_wrong_length_are_ignored_but_not_ours(self):
        data = _csv([["x"], _row("2330")[:5], _row()])
        assert _run(data).state == STATE_OK
        short_ours = _row()[:6]
        r = _run(_csv([short_ours]))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tw.REASON_ROW_LENGTH_MISMATCH,))
        long_ours = _row() + ["extra"]
        assert _run(_csv([long_ours])).reasons == (tw.REASON_ROW_LENGTH_MISMATCH,)

    def test_row_too_short_to_have_a_code_cell_is_ignored(self):
        assert _run(_csv([["2026-06-30"], _row()])).state == STATE_OK

    def test_other_rows_dates_may_differ(self):
        assert _run(_csv([_row("2330", date_="2026-06-29"), _row(), _row("2317", date_="1150628")])).data_date == D


# ═══ 表頭／編碼／檔案層 ═════════════════════════════════════════════════════════
class TestFileLevel:
    @pytest.mark.parametrize("col", tw.REQUIRED_COLUMNS)
    def test_each_required_column_missing_is_rejected_with_its_name(self, col):
        header = [c for c in HEADER if c != col]
        rows = [[v for c, v in zip(HEADER, _row()) if c != col]]
        r = _run(_csv(rows, header=header))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (f"missing_column_{col}",))

    def test_all_required_missing_lists_every_name(self):
        r = _run(_csv([["a", "b"]], header=["x", "y"]))
        assert set(r.reasons) == {f"missing_column_{c}" for c in tw.REQUIRED_COLUMNS}

    @pytest.mark.parametrize("col", ["證券名稱", "成交金額", "漲跌價差", "成交筆數"])
    def test_unused_columns_may_be_absent(self, col):
        header = [c for c in HEADER if c != col]
        rows = [[v for c, v in zip(HEADER, _row()) if c != col]]
        assert _run(_csv(rows, header=header)).state == STATE_OK

    def test_english_json_keys_are_rejected_with_the_chinese_names(self):
        r = _run(_csv([_row()], header=EN_HEADER))
        assert r.state == STATE_INVALID_DATA and r.rows == ()
        assert set(r.reasons) == {f"missing_column_{c}" for c in tw.REQUIRED_COLUMNS}

    @pytest.mark.parametrize("col", EN_HEADER[:1] + ["Code", "TradeVolume", "OpeningPrice", "HighestPrice", "LowestPrice", "ClosingPrice"])
    def test_one_english_key_among_chinese_headers_is_a_missing_chinese_column(self, col):
        zh = EN_TO_ZH[col]
        header = [col if c == zh else c for c in HEADER]
        r = _run(_csv([_row()], header=header))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (f"missing_column_{zh}",))

    def test_mixed_chinese_and_english_headers(self):
        mixed = ["日期", "Code", "證券名稱", "TradeVolume", "成交金額", "開盤價", "HighestPrice", "最低價", "收盤價", "漲跌價差", "成交筆數"]
        r = _run(_csv([_row()], header=mixed))
        assert set(r.reasons) == {"missing_column_證券代號", "missing_column_成交股數", "missing_column_最高價"}

    def test_complete_chinese_header_with_extra_english_keys_is_still_read_by_chinese_names(self):
        header = HEADER + ["Date", "Code"]
        r = _run(_csv([_row() + ["1999-01-01", "9999"]], header=header))
        assert r.state == STATE_OK and r.data_date == D and r.symbol == "0050"       # 英文鍵只是被忽略的額外欄

    @pytest.mark.parametrize("col", tw.REQUIRED_COLUMNS)
    def test_one_chinese_name_missing_from_an_otherwise_chinese_header(self, col):
        header = [c for c in HEADER if c != col]
        rows = [[v for c, v in zip(HEADER, _row()) if c != col]]
        assert _run(_csv(rows, header=header)).reasons == (f"missing_column_{col}",)

    @pytest.mark.parametrize("col", tw.REQUIRED_COLUMNS)
    def test_same_name_twice_is_duplicate_column_for_every_required_column(self, col):
        r = _run(_csv([_row() + ["x"]], header=HEADER + [col]))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tw.REASON_DUPLICATE_COLUMN,))

    @pytest.mark.parametrize("variant", [
        "證券代碼", "证券代号", "證 券 代 號", "證券代號：", "（證券代號）", "證券代號\u200b", "証券代號", "ＣＯＤＥ", "證券代號(1)",
        "日 期", "日期\u200b", "成交股数", "成交 股數", "開盤價格", "收盤", "收盤价"])
    def test_variant_spellings_are_not_tolerated(self, variant):
        base = {"證券代碼": COLUMN_CODE, "证券代号": COLUMN_CODE, "證 券 代 號": COLUMN_CODE, "證券代號：": COLUMN_CODE, "（證券代號）": COLUMN_CODE,
                "證券代號\u200b": COLUMN_CODE, "証券代號": COLUMN_CODE, "ＣＯＤＥ": COLUMN_CODE, "證券代號(1)": COLUMN_CODE,
                "日 期": COLUMN_DATE, "日期\u200b": COLUMN_DATE, "成交股数": COLUMN_VOLUME, "成交 股數": COLUMN_VOLUME,
                "開盤價格": COLUMN_OPEN, "收盤": COLUMN_CLOSE, "收盤价": COLUMN_CLOSE}[variant]
        header = [variant if c == base else c for c in HEADER]
        r = _run(_csv([_row()], header=header))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (f"missing_column_{base}",))

    def test_only_surrounding_whitespace_is_tolerated_in_header_names(self):
        for pad in (" ", "\t", "　", "\u00a0"):
            assert _run(_csv([_row()], header=[f"{pad}{c}{pad}" for c in HEADER])).state == STATE_OK

    def test_column_table_is_the_documented_chinese_names(self):
        assert (tw.COLUMN_DATE, tw.COLUMN_CODE, tw.COLUMN_VOLUME, tw.COLUMN_OPEN, tw.COLUMN_HIGH, tw.COLUMN_LOW, tw.COLUMN_CLOSE) == (
            "日期", "證券代號", "成交股數", "開盤價", "最高價", "最低價", "收盤價")
        assert not any(re_en in "".join(tw.REQUIRED_COLUMNS) for re_en in ("Date", "Code", "Price", "Volume"))

    def test_header_whitespace_is_stripped(self):
        assert _run(_csv([_row()], header=[f" {c} " for c in HEADER])).state == STATE_OK

    def test_duplicate_header_names(self):
        assert _run(_csv([_row() + ["x"]], header=HEADER + ["證券代號"])).reasons == (tw.REASON_DUPLICATE_COLUMN,)

    def test_double_bom_is_not_accepted(self):
        r = _run(b"\xef\xbb\xbf" + _csv(bom=True))
        assert r.state == STATE_INVALID_DATA and "missing_column_日期" in r.reasons

    def test_nul_byte(self):
        assert _run(_csv() + b"\x00").reasons == (tw.REASON_CONTAINS_NUL,)
        assert _run("Date,Code\n".encode("utf-16")).reasons == (tw.REASON_CONTAINS_NUL,)

    @pytest.mark.parametrize("raw", ["Date,Code,Name\n2026-06-30,0050,元大\n".encode("big5"), b"\xff\xfe\xfa", b"Date,Code\n\xe4\xb8"])
    def test_non_utf8_is_rejected_not_guessed(self, raw):
        assert _run(raw).reasons == (tw.REASON_ENCODING_NOT_UTF8,)

    def test_unterminated_quote_is_csv_malformed(self):
        assert _run(_csv() + b'"unterminated\n').reasons == (tw.REASON_CSV_MALFORMED,)

    def test_malformed_csv_in_another_row_fails_the_whole_file(self):
        assert _run(_csv([_row("2330"), _row()]) + b'2026-06-30,"bad\n').reasons == (tw.REASON_CSV_MALFORMED,)

    def test_oversize_cell_is_csv_malformed(self):
        assert _run(_csv([_row(name="x" * 200_000)])).reasons == (tw.REASON_CSV_MALFORMED,)

    @pytest.mark.parametrize("bad", [None, "text", 123, ["x"], object()])
    def test_non_bytes_input(self, bad):
        r = _run(bad)
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tw.REASON_INPUT_NOT_BYTES,))

    def test_released_memoryview(self):
        mv = memoryview(b"abc")
        mv.release()
        assert _run(mv).reasons == (tw.REASON_INPUT_NOT_BYTES,)

    def test_limits_are_named_constants_with_documented_values(self):
        assert tw.MAX_FILE_BYTES == 2 * 1024 * 1024 and tw.MAX_DATA_ROWS == 50_000

    def test_file_size_boundary(self):
        rows = [_row("2330", name="x" * 70_000) for _ in range(29)] + [_row()]
        data = _csv(rows)
        pad = tw.MAX_FILE_BYTES - len(data)
        assert pad >= 0
        rows2 = [_row("2330", name="x" * 70_000 + "y" * (pad // 29 + (1 if i < pad % 29 else 0))) for i in range(29)] + [_row()]
        exact = _csv(rows2)
        assert len(exact) == tw.MAX_FILE_BYTES and _run(exact).state == STATE_OK
        over = _run(exact + b"\n")
        assert over.reasons == (tw.REASON_FILE_TOO_LARGE,) and over.state == STATE_INVALID_DATA

    def test_too_large_is_rejected_before_decoding(self):
        assert _run(b"\xff" * (tw.MAX_FILE_BYTES + 1)).reasons == (tw.REASON_FILE_TOO_LARGE,)

    def test_row_limit_boundary(self, monkeypatch):
        monkeypatch.setattr(tw, "MAX_DATA_ROWS", 4)
        ok = _csv([_row("2330")] * 3 + [_row()])
        assert _run(ok).state == STATE_OK
        over = _csv([_row("2330")] * 4 + [_row()])
        assert _run(over).reasons == (tw.REASON_TOO_MANY_ROWS,)

    def test_row_limit_counts_all_rows_not_just_ours(self, monkeypatch):
        monkeypatch.setattr(tw, "MAX_DATA_ROWS", 2)
        assert _run(_csv([_row("2330"), _row("2317"), _row()])).reasons == (tw.REASON_TOO_MANY_ROWS,)


# ═══ 數值與缺值（沿 validate_ohlcv_frame；不補 0）══════════════════════════════════
class TestValues:
    @pytest.mark.parametrize("marker", ["", " ", "-", "--", "---", "N/A", "n/a", "NA", "na", "null", "NULL", " -- "])
    @pytest.mark.parametrize("field,code", [("open_", "open_missing"), ("high", "high_missing"), ("low", "low_missing"),
                                            ("close", "close_missing"), ("vol", "volume_shares_missing")])
    def test_missing_markers_are_missing_not_zero(self, marker, field, code):
        r = _run(_csv([_row(**{field: marker})]))
        assert r.state == STATE_INVALID_DATA and code in r.reasons and r.rows == ()

    @pytest.mark.parametrize("marker", ["", "--", "-", "N/A", " -- "])
    def test_no_trade_price_when_all_four_prices_are_empty_or_dashes(self, marker):
        r = _run(_csv([_row(open_=marker, high=marker, low=marker, close=marker, vol="0")]))
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tw.REASON_NO_TRADE_PRICE,))
        assert r.rows == () and r.data_date is None
        for generic in ("open_missing", "high_missing", "low_missing", "close_missing"):
            assert generic not in r.reasons

    def test_no_trade_price_keeps_an_independent_volume_defect(self):
        r = _run(_csv([_row(open_="--", high="--", low="--", close="--", vol="--")]))
        assert r.reasons == (tw.REASON_NO_TRADE_PRICE, "volume_shares_missing")
        assert _run(_csv([_row(open_="--", high="--", low="--", close="--", vol="1,0")])).reasons == (
            tw.REASON_NO_TRADE_PRICE, "volume_shares_not_numeric")

    @pytest.mark.parametrize("n_missing,fields", [(1, ["close"]), (2, ["open_", "close"]), (3, ["open_", "high", "low"]), (3, ["high", "low", "close"]), (3, ["open_", "low", "close"])])
    def test_partial_missing_prices_keep_the_generic_per_field_codes(self, n_missing, fields):
        r = _run(_csv([_row(**{f: "--" for f in fields})]))
        codes = {"open_": "open_missing", "high": "high_missing", "low": "low_missing", "close": "close_missing"}
        assert tw.REASON_NO_TRADE_PRICE not in r.reasons
        assert {codes[f] for f in fields} <= set(r.reasons)

    def test_no_trade_price_is_not_confused_with_zero_prices(self):
        r = _run(_csv([_row(open_="0", high="0", low="0", close="0", vol="0")]))
        assert tw.REASON_NO_TRADE_PRICE not in r.reasons and "close_not_positive" in r.reasons

    def test_missing_date_and_no_trade_price_are_distinct_codes(self):
        assert tw.REASON_DATE_MISSING != tw.REASON_NO_TRADE_PRICE
        assert _run(_csv([_row(date_="--", close="--", high="--", low="--", open_="--")])).reasons == (tw.REASON_DATE_MISSING,)

    def test_all_zero_prices_are_not_positive(self):
        r = _run(_csv([_row(open_="0", high="0", low="0", close="0", vol="0")]))
        assert r.state == STATE_INVALID_DATA and {"open_not_positive", "close_not_positive"} <= set(r.reasons)

    @pytest.mark.parametrize("kw,code", [
        ({"close": "0"}, "close_not_positive"), ({"open_": "-1"}, "price_negative"), ({"low": "-0.5"}, "low_not_positive"),
        ({"vol": "-1"}, "volume_negative"), ({"high": "100", "low": "120", "open_": "110", "close": "110"}, "high_below_low"),
        ({"open_": "200"}, "open_outside_low_high"), ({"close": "50"}, "close_outside_low_high")])
    def test_validation_reasons(self, kw, code):
        r = _run(_csv([_row(**kw)]))
        assert r.state == STATE_INVALID_DATA and code in r.reasons

    @pytest.mark.parametrize("raw", ["1,234,567", "1,234", "١٢٣", "1_000", "0x10", "1e3", "１２３", "12 3", "+-5", "1.2.3", "inf", "nan", "Infinity", "$5"])
    def test_non_decimal_shapes_are_not_numeric(self, raw):
        r = _run(_csv([_row(vol=raw)]))
        assert r.state == STATE_INVALID_DATA and ("volume_shares_not_numeric" in r.reasons or "volume_shares_missing" in r.reasons)
        assert r.rows == ()

    def test_thousand_separator_is_rejected_not_swallowed(self):
        assert "volume_shares_not_numeric" in _run(_csv([_row(vol="1,234,567")])).reasons
        assert "close_not_numeric" in _run(_csv([_row(close="1,300.5", high="1,400", low="1,200", open_="1,300")])).reasons

    @pytest.mark.parametrize("raw", ["-0", "-0.0", "-000", "0." + "0" * 400 + "1"])
    def test_negative_zero_and_underflow_never_become_a_silent_zero(self, raw):
        r = _run(_csv([_row(vol=raw)]))
        assert r.state == STATE_INVALID_DATA and "volume_shares_not_numeric" in r.reasons

    def test_enormous_but_finite_digits_are_not_finite(self):
        r = _run(_csv([_row(vol="9" * 400)]))
        assert r.state == STATE_INVALID_DATA and "volume_shares_not_finite" in r.reasons

    @pytest.mark.parametrize("raw,expect", [("0", 0.0), ("0.0", 0.0), ("00", 0.0), ("+5", 5.0), (".5", 0.5), ("5.", 5.0), ("1234567890", 1234567890.0)])
    def test_decimal_forms_that_are_accepted(self, raw, expect):
        assert _run(_csv([_row(vol=raw)])).rows[0].volume_shares == expect

    def test_other_columns_values_never_reach_the_result(self):
        r = _run(_csv([_row(name=MARK, chg=MARK, txn=MARK, value=MARK)]))
        assert r.state == STATE_OK and MARK not in repr(r)


# ═══ 呼叫端型別 ═══════════════════════════════════════════════════════════
class TestCallerTypes:
    @pytest.mark.parametrize("today", ["2026-07-01", None, 20260701, datetime(2026, 7, 1, 10, 0), 1.5, object()])
    def test_bad_today(self, today):
        with pytest.raises(ValueError) as ei:
            tw.parse_twse_daily_ohlcv_csv(_csv(), "0050", today=today)       # type: ignore[arg-type]
        assert str(ei.value) == tw.TODAY_TYPE_MESSAGE

    @pytest.mark.parametrize("fetched", [datetime(2026, 7, 1, 10, 0), "2026-07-01", 1700000000, object()])
    def test_bad_fetched_at(self, fetched):
        with pytest.raises(TypeError) as ei:
            _run(_csv(), fetched_at=fetched)
        assert str(ei.value) == tw.FETCHED_AT_TYPE_MESSAGE

    def test_today_is_required_keyword(self):
        with pytest.raises(TypeError):
            tw.parse_twse_daily_ohlcv_csv(_csv(), "0050")                   # type: ignore[call-arg]
        with pytest.raises(TypeError):
            tw.parse_twse_daily_ohlcv_csv(_csv(), "0050", TODAY)            # type: ignore[misc]

    def test_validation_order_today_before_symbol(self):
        with pytest.raises(ValueError):
            tw.parse_twse_daily_ohlcv_csv(object(), "12", today="x")          # type: ignore[arg-type]


# ═══ 結果型別 ═══════════════════════════════════════════════════════════
class TestResultType:
    def test_frozen_and_value_equal(self):
        a, b = _run(_csv()), _run(_csv())
        assert a == b and hash(a) == hash(b)
        with pytest.raises(dataclasses.FrozenInstanceError):
            a.state = "x"                                                # type: ignore[misc]

    def test_input_bytes_are_not_mutated(self):
        data = bytearray(_csv())
        before = bytes(data)
        _run(data)
        assert bytes(data) == before

    def test_deterministic(self):
        assert repr(_run(_csv())) == repr(_run(_csv()))

    def _base(self, **kw):
        base = dict(state=STATE_OK, symbol="0050", data_date=D, rows=(OhlcvRow(D, 1.0, 2.0, 1.0, 1.5, 0.0),), fetched_at=None,
                    error_code=None, reasons=(), n_rows=1)
        return {**base, **kw}

    def test_constructor_invariants(self):
        tw.TwseDailyOhlcv(**self._base())
        row = OhlcvRow(D, 1.0, 2.0, 1.0, 1.5, 0.0)
        for bad, exc in [({"state": "weird"}, ValueError), ({"rows": (row, row), "n_rows": 2}, ValueError), ({"n_rows": 0}, ValueError),
                         ({"data_date": D - timedelta(days=1)}, ValueError), ({"error_code": "x"}, ValueError),
                         ({"reasons": ("r",)}, ValueError), ({"symbol": None}, ValueError), ({"reasons": ["r"]}, TypeError),
                         ({"fetched_at": datetime(2026, 1, 1)}, TypeError), ({"symbol": 5}, TypeError),
                         ({"state": STATE_NO_DATA}, ValueError)]:
            with pytest.raises(exc):
                tw.TwseDailyOhlcv(**self._base(**bad))
        with pytest.raises(ValueError):
            tw.TwseDailyOhlcv(**self._base(state=STATE_NO_DATA, rows=(), n_rows=0, data_date=None, error_code=None))
        with pytest.raises(ValueError):
            tw.TwseDailyOhlcv(**self._base(state=STATE_NO_DATA, error_code="no_data"))          # 非 OK 不得帶資料

    @pytest.mark.parametrize("kw,exc", [
        ({"rows": (OhlcvRow(D, float("nan"), 2.0, 1.0, 1.5, 0.0),)}, ValueError),
        ({"rows": (OhlcvRow(D, 1.0, float("inf"), 1.0, 1.5, 0.0),)}, ValueError),
        ({"rows": (OhlcvRow(D, 1.0, 2.0, 1.0, 1.5, float("nan")),)}, ValueError),
        ({"rows": (OhlcvRow(D, 0.0, 2.0, 1.0, 1.5, 0.0),)}, ValueError),
        ({"rows": (OhlcvRow(D, 1.0, 2.0, -1.0, 1.5, 0.0),)}, ValueError),
        ({"rows": (OhlcvRow(D, 1.0, 2.0, 1.0, 1.5, -1.0),)}, ValueError),
        ({"rows": (OhlcvRow(D, 1.0, 2.0, 1.0, True, 0.0),)}, ValueError),
        ({"rows": (OhlcvRow(D, 1.0, 2.0, 1.0, "1.5", 0.0),)}, ValueError),
        ({"rows": (OhlcvRow(datetime(2026, 6, 30), 1.0, 2.0, 1.0, 1.5, 0.0),), "data_date": datetime(2026, 6, 30)}, TypeError),
        ({"rows": ("not a row",)}, TypeError),
        ({"symbol": "12"}, ValueError), ({"symbol": "abc"}, ValueError), ({"symbol": "0050.TW"}, ValueError), ({"symbol": ""}, ValueError)])
    def test_ok_post_init_validates_the_row_and_symbol(self, kw, exc):
        with pytest.raises(exc):
            tw.TwseDailyOhlcv(**self._base(**kw))

    def test_ok_post_init_accepts_a_real_zero_volume_and_a_leading_zero_symbol(self):
        r = tw.TwseDailyOhlcv(**self._base(symbol="00631L", rows=(OhlcvRow(D, 1.0, 2.0, 1.0, 1.5, 0.0),)))
        assert r.rows[0].volume_shares == 0.0 and r.symbol == "00631L"

    def test_unknown_state_is_rejected_even_when_everything_else_looks_like_a_failure(self):
        for s in ("weird", "OK", "failed", ""):
            with pytest.raises(ValueError):
                tw.TwseDailyOhlcv(state=s, symbol="0050", data_date=None, rows=(), fetched_at=None, error_code="no_data",
                                  reasons=("symbol_not_in_file",), n_rows=0)

    def test_constructing_with_an_unknown_state_is_a_value_error(self):
        for s in ("weird", "OK", "Ok", "", "fetch_failed"):
            with pytest.raises(ValueError):
                tw.TwseDailyOhlcv(**self._base(state=s))

    def test_market_source_attribution_cannot_be_overridden(self):
        with pytest.raises(TypeError):
            tw.TwseDailyOhlcv(**self._base(), market="TPEX")                      # type: ignore[call-arg]
        with pytest.raises(TypeError):
            tw.TwseDailyOhlcv(**self._base(), source="FinMind")                   # type: ignore[call-arg]

    def test_source_label_cites_the_dataset_and_never_claims_verification_or_finmind(self):
        from shared.ui2_contract.quote_view import SOURCE_MAX_LEN
        s = tw.SOURCE_LABEL
        for need in ("證交所（TWSE）上市個股日成交資訊", "資料集 11549"):
            assert need in s
        assert "OGDL" not in s and "授權" not in s            # 11549 定稿（GPT c7581270667）：來源標示不含授權版本宣稱
        for forbidden in ("已驗證", "即時", "FinMind", "finmind", "驗證通過"):
            assert forbidden not in s and forbidden not in tw.ATTRIBUTION
        assert 0 < len(s) <= SOURCE_MAX_LEN and s == s.strip()

    def test_attribution_follows_the_ogdl_template(self):
        a = tw.ATTRIBUTION
        for need in ("資料集 11549", "OGDL 第1版", "政府資料開放授權條款", "Open Government Data License", "https://data.gov.tw/license"):
            assert need in a

    def test_all_codes_come_from_a_fixed_set(self):
        known = {getattr(tw, n) for n in dir(tw) if n.startswith("REASON_")}
        known |= {f"missing_column_{c}" for c in tw.REQUIRED_COLUMNS}
        known |= {"open_missing", "high_missing", "low_missing", "close_missing", "volume_shares_missing", "date_in_future",
                  "open_not_positive", "high_not_positive", "low_not_positive", "close_not_positive", "price_negative",
                  "high_below_low", "open_outside_low_high", "close_outside_low_high", "volume_negative",
                  "volume_shares_not_numeric", "open_not_numeric", "high_not_numeric", "low_not_numeric", "close_not_numeric",
                  "volume_shares_not_finite", "open_not_finite", "high_not_finite", "low_not_finite", "close_not_finite"}
        samples = [b"", _csv([]), _csv([_row("2330")]), _csv([_row(), _row()]), _csv([_row(vol="x")]), _csv([_row(date_="x")]),
                   b"\xff", b"\x00", _csv() + b'"', _csv([_row(close="--")]), _csv([_row(high="1", low="9")])]
        for s in samples:
            for code in _run(s).reasons:
                assert code in known, code


# ═══ 與 facts 的銜接：單日只出有證事實 ═════════════════════════════════════════════
class TestFactsBridge:
    def _facts(self, **kw):
        from src.compute.strategy.stock_research_facts import build_stock_research_facts
        r = _run(_csv(**kw))
        assert r.state == STATE_OK
        bars = rows_to_bars_frame(r.rows)
        return r, bars, build_stock_research_facts(bars, as_of=r.data_date, basis_verified=False)

    def test_single_bar_frame_not_duplicated(self):
        r, bars, _ = self._facts()
        assert len(bars) == 1 and bars.index[-1].date() == r.data_date
        assert list(bars.columns) == ["open", "high", "low", "close", "volume"]

    def test_only_evidenced_facts_and_missing_everything_else(self):
        r, bars, f = self._facts()
        assert (f.bar_count, f.first_date, f.as_of) == (1, D, D) and f.close == 130.0
        assert dict(f.ma) == {5: None, 20: None, 60: None, 120: None, 240: None}
        assert f.bias20_pct is None and f.volume_ratio5 is None and f.rsi14 is None
        assert f.support_20d is None and f.resistance_20d is None and f.support_resistance_bars is None
        assert f.overextension_level is None and f.overheated is None
        for v in (f.bias20_pct, f.volume_ratio5, f.rsi14, f.support_20d, f.resistance_20d):
            assert v is None and v != 0

    def test_basis_is_not_verified_and_not_declared_by_this_layer(self):
        r, _, f = self._facts()
        assert f.price_basis_verified is False and f.price_basis == "unadjusted_declared"
        assert not hasattr(r, "price_basis") and not hasattr(r, "price_basis_verified")
        fields = {x.name for x in dataclasses.fields(r)}
        assert not any("basis" in n for n in fields)

    def test_limitations_report_insufficient_bars(self):
        _, _, f = self._facts()
        joined = "".join(f.limitations)
        for token in ("MA5", "MA20", "MA240"):
            assert token in joined

    def test_zero_volume_day_still_gives_facts_without_inventing_ratio(self):
        from src.compute.strategy.stock_research_facts import build_stock_research_facts
        r = _run(_with(vol="0"))
        f = build_stock_research_facts(rows_to_bars_frame(r.rows), as_of=r.data_date, basis_verified=False)
        assert f.bar_count == 1 and f.volume_ratio5 is None

    def test_non_ok_states_cannot_be_turned_into_bars(self):
        for data in (_csv([_row("2330")]), _csv([_row(close="--")]), b""):
            r = _run(data)
            assert r.state != STATE_OK
            with pytest.raises(ValueError):
                rows_to_bars_frame(r.rows)                                     # rows=() → 固定錯誤，不回空表


# ═══ 洩漏與副作用 ═════════════════════════════════════════════════════════════
class TestNoLeakNoSideEffects:
    def test_marker_in_other_rows_and_unused_columns_does_not_leak(self):
        rows = [_row("2330", name=MARK, chg=MARK, txn=MARK), _row(name=MARK), _row("2317", date_=MARK, vol=MARK)]
        r = _run(_csv(rows), fetched_at=FETCHED)
        assert r.state == STATE_OK and MARK not in repr(r) and MARK not in repr(dataclasses.asdict(r))

    def test_marker_in_failure_paths_does_not_leak(self):
        for data in (_csv([_row(vol=MARK)]), _csv([_row(date_=MARK)]), _csv([_row(close=MARK)]), _csv([_row("2330", name=MARK)]),
                     _csv([_row(name=MARK), _row(name=MARK)]), MARK.encode() + b",x\n", _csv() + MARK.encode() + b'"', _csv([_row(MARK)])):
            r = _run(data)
            assert MARK not in repr(r) and MARK not in " ".join(r.reasons), data[:20]

    def test_marker_in_symbol_argument_does_not_leak(self):
        for sym in (MARK, MARK + "\n", f"00{MARK}"):
            r = _run(_csv(), sym)
            assert r.state == STATE_INVALID_SYMBOL and MARK not in repr(r)

    def test_no_io_no_clock_at_call_time(self, monkeypatch):
        import builtins
        import os

        def boom(*a, **k):
            raise AssertionError("I/O at parse time")
        with monkeypatch.context() as m:
            for name in ("open", "scandir", "listdir", "stat", "lstat", "getcwd", "readlink", "read", "write"):
                m.setattr(os, name, boom)
            m.setattr(builtins, "open", boom)
            r = _run(_csv(), fetched_at=FETCHED)
        assert r.state == STATE_OK

    def test_does_not_read_environment_or_logging(self, monkeypatch, caplog, capsys):
        import os
        monkeypatch.setattr(os.environ.__class__, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("env read")), raising=False)
        caplog.set_level("DEBUG")
        _run(_csv())
        monkeypatch.undo()
        assert caplog.text == "" and capsys.readouterr().out == ""


# ═══ 靜態守衛（AST／grep）═════════════════════════════════════════════════════
def _tree() -> ast.Module:
    return ast.parse(MOD_PATH.read_text(encoding="utf-8"))


class TestStaticGuards:
    ALLOWED = {"__future__", "csv", "io", "math", "re", "dataclasses", "datetime", "pandas", "shared.roc_calendar",
               "shared.ui2_contract.target_selection", "src.data.stock.stock_latest_ohlcv"}

    def _imports(self):
        out = []
        for n in ast.walk(_tree()):
            if isinstance(n, ast.Import):
                out += [(a.name, None) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                assert n.level == 0
                out += [(n.module, a.name) for a in n.names]
        return out

    def test_imports_are_the_whitelist_and_never_private(self):
        mods = {m for m, _ in self._imports()}
        assert mods <= self.ALLOWED, mods - self.ALLOWED
        assert all(not (name or "").startswith("_") for _, name in self._imports())

    @pytest.mark.parametrize("banned", ["streamlit", "requests", "os", "time", "logging", "sys", "pathlib", "subprocess", "socket",
                                        "urllib", "http", "src.data.core", "src.data.core.finmind_client", "src.data.proxy",
                                        "src.services", "src.ui", "src.ui2", "app", "app_ui2", "src.services.stock_local_lookup_service",
                                        "shared.ui2_contract.stock_research_evidence", "src.services.stock_research_evidence_adapter",
                                        "src.data.stock.stock_local_ohlcv"])
    def test_banned_modules(self, banned):
        for mod, _ in self._imports():
            assert mod != banned and not mod.startswith(banned + "."), mod

    def test_no_fetch_functions_no_clock_no_io_names(self):
        names = {n.id for n in ast.walk(_tree()) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(_tree()) if isinstance(n, ast.Attribute)}
        imported = {name for _, name in self._imports() if name}
        assert not (names | imported) & {"fetch_stock_latest_ohlcv", "finmind_get", "print", "open", "os", "time", "logging",
                                         "environ", "parse_local_ohlcv_csv", "StockLatestOhlcv"}
        assert not attrs & {"now", "today", "utcnow", "time", "monotonic", "environ", "getenv", "read_text", "read_bytes", "write_text", "write_bytes"}
        src = MOD_PATH.read_text(encoding="utf-8")
        for bad in ("date.today(", "datetime.now(", "datetime.utcnow(", "time.time(", "os.environ", "requests.", "streamlit"):
            assert bad not in src.replace("`streamlit`", "") or bad == "streamlit", bad

    def test_module_level_has_no_side_effects_or_mutable_state(self):
        for node in _tree().body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            if isinstance(node, ast.ClassDef):
                assert node.name == "TwseDailyOhlcv"
                assert len(node.decorator_list) == 1 and ast.unparse(node.decorator_list[0]) == "dataclass(frozen=True)"
                continue
            assert isinstance(node, (ast.Assign, ast.AnnAssign)), ast.dump(node)[:80]
            allowed_calls = {"frozenset", "compile"}
            for sub in ast.walk(node):
                assert not isinstance(sub, (ast.List, ast.Dict, ast.ListComp, ast.DictComp, ast.SetComp)), ast.dump(node)[:80]
                if isinstance(sub, ast.Call):
                    f = ast.unparse(sub.func)
                    assert f in ("frozenset", "re.compile"), f

    def test_no_global_cache_or_open_write_apis(self):
        for n in ast.walk(_tree()):
            assert not isinstance(n, (ast.Global, ast.Nonlocal))
            if isinstance(n, ast.FunctionDef):
                assert not any("cache" in ast.dump(d).lower() for d in n.decorator_list)

    def test_public_signature(self):
        import inspect
        sig = inspect.signature(tw.parse_twse_daily_ohlcv_csv)
        assert list(sig.parameters) == ["file_bytes", "symbol", "today", "fetched_at"]
        assert sig.parameters["today"].kind is inspect.Parameter.KEYWORD_ONLY and sig.parameters["today"].default is inspect.Parameter.empty
        assert sig.parameters["fetched_at"].kind is inspect.Parameter.KEYWORD_ONLY and sig.parameters["fetched_at"].default is None

    def test_docstring_declares_the_nv_items(self):
        doc = tw.__doc__ or ""
        for token in ("【NV】", "CSV 實際表頭未驗", "big5", "千分位", "缺值", "全市場列數", "暫定介面"):
            assert token in doc, token


_DYNAMIC = frozenset({"importlib", "__import__", "getattr", "import_module", "eval", "exec", "globals", "locals", "vars"})
_TWSE_MODULE = "src.data.stock.twse_daily_ohlcv"
_TWSE_ALLOWED_NAMES = {"SOURCE_LABEL", "TwseDailyOhlcv"}


def check_twse_bridge_source(source: str) -> list[str]:
    """橋接檔對 TWSE 解析器的引用只能是「from … import SOURCE_LABEL／TwseDailyOhlcv」兩個符號；任何動態或旁路引入皆為違規。"""
    tree = ast.parse(source)
    doc_ids = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            f = n.body[0]
            if isinstance(f, ast.Expr) and isinstance(f.value, ast.Constant) and isinstance(f.value.value, str):
                doc_ids.add(id(f.value))
    out: list[str] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if "twse_daily_ohlcv" in a.name or a.name.split(".")[0] in _DYNAMIC:
                    out.append(f"import:{a.name}")
        elif isinstance(n, ast.ImportFrom):
            mod, names = n.module or "", [a.name for a in n.names]
            if mod == _TWSE_MODULE:
                if n.level != 0 or not set(names) <= _TWSE_ALLOWED_NAMES:
                    out.append("importfrom_names")
            elif ("twse_daily_ohlcv" in mod or "twse_daily_ohlcv" in "".join(names) or mod.split(".")[0] in _DYNAMIC
                  or any(x in _DYNAMIC or "parse_twse" in x for x in names)):
                out.append("importfrom_other")
        elif isinstance(n, ast.Name) and (n.id in _DYNAMIC or "parse_twse" in n.id or "twse_daily_ohlcv" in n.id):
            out.append(f"name:{n.id}")
        elif isinstance(n, ast.Attribute) and (n.attr in _DYNAMIC or "parse_twse" in n.attr or "twse_daily_ohlcv" in n.attr):
            out.append(f"attr:{n.attr}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc_ids and (
                "parse_twse" in n.value or "twse_daily_ohlcv" in n.value):
            out.append("string_constant")
    return out


_BRIDGE_OK = "from src.data.stock.twse_daily_ohlcv import SOURCE_LABEL as L\nfrom src.data.stock.twse_daily_ohlcv import TwseDailyOhlcv\nx = L\n"


class TestBridgeImportsAreLockedDown:
    def test_the_real_bridge_file_has_no_violation(self):
        p = ROOT / "src" / "services" / "stock_research_source_adapter.py"
        if p.exists():
            assert check_twse_bridge_source(p.read_text(encoding="utf-8")) == []

    def test_good_shape_passes(self):
        assert check_twse_bridge_source(_BRIDGE_OK) == []
        assert check_twse_bridge_source('"""doc 提到 parse_twse_daily_ohlcv_csv 與 twse_daily_ohlcv 不算引用"""\n' + _BRIDGE_OK) == []

    @pytest.mark.parametrize("label,src", [
        ("parse_function_imported", "from src.data.stock.twse_daily_ohlcv import parse_twse_daily_ohlcv_csv\n"),
        ("star_import", "from src.data.stock.twse_daily_ohlcv import *\n"),
        ("extra_constant_imported", "from src.data.stock.twse_daily_ohlcv import SOURCE_LABEL, MAX_FILE_BYTES\n"),
        ("relative_import", "from .twse_daily_ohlcv import SOURCE_LABEL\n"),
        ("module_import", "import src.data.stock.twse_daily_ohlcv as m\nm.parse_twse_daily_ohlcv_csv\n"),
        ("bare_module_import_only", "import src.data.stock.twse_daily_ohlcv\n"),
        ("bare_importlib_import_only", "import importlib\n"),
        ("relative_import_with_the_full_module_text", "from .src.data.stock.twse_daily_ohlcv import SOURCE_LABEL\n"),
        ("package_import", "from src.data.stock import twse_daily_ohlcv\n"),
        ("importlib_import_module", "import importlib\nimportlib.import_module('src.data.stock.twse_daily_ohlcv')\n"),
        ("from_importlib", "from importlib import import_module\n"),
        ("dunder_import_literal", "__import__('src.data.stock.twse_daily_ohlcv')\n"),
        ("dunder_import_obfuscated", "__import__('src.data.stock.' + 'twse_' + 'daily_ohlcv')\n"),
        ("getattr_literal", "getattr(object(), 'parse_twse_daily_ohlcv_csv')\n"),
        ("getattr_obfuscated", "getattr(object(), 'parse_' + 'twse_daily_ohlcv_csv')\n"),
        ("attribute_access_only", "x.parse_twse_daily_ohlcv_csv(b'', '0050', today=t)\n"),
        ("string_constant_names_the_parser", "S = 'parse_twse_daily_ohlcv_csv'\n"),
        ("string_constant_names_the_module", "S = 'src.data.stock.twse_daily_ohlcv'\n"),
        ("eval_exec", "eval('1')\nexec('1')\n"),
        ("globals_lookup", "globals()['x']\n"),
    ])
    def test_variants_are_flagged(self, label, src):
        assert check_twse_bridge_source(_BRIDGE_OK + src) != [], label


class TestNoProductionCaller:
    NAMES = ("twse_daily_ohlcv", "parse_twse_daily_ohlcv_csv", "TwseDailyOhlcv")
    DIRS = ("src", "shared", "scripts", "infra", "mcp_server", "tools")

    @classmethod
    def _files(cls):
        for base in cls.DIRS:
            d = ROOT / base
            if d.is_dir():
                yield from d.rglob("*.py")
        yield from (p for p in ROOT.glob("*.py*") if p.is_file())

    #: 唯一合法引用者（R23.82 橋接）：只能 import `SOURCE_LABEL`、`TwseDailyOhlcv` 兩個符號；不得引用解析函式。
    BRIDGE_REL = "src/services/stock_research_source_adapter.py"
    #: 第二個合法引用者（R23.91 平表解析器；L1→L1，委派單代號解析器逐列判定；其測試鎖定只 import 公開符號）。
    TABLE_REL = "src/data/stock/twse_daily_table.py"
    BRIDGE_ALLOWED_NAMES = {"SOURCE_LABEL", "TwseDailyOhlcv"}
    #: 第三個合法引用者（R23.122 方案 B：L3 薄入口內的表頭分流）：只可 `from … import parse_twse_daily_ohlcv_csv`（單一具名符號）；
    #: 不得 import 模組本身／結果型別 `TwseDailyOhlcv`／其他常數；其餘 production 檔一律仍禁止。
    LOOKUP_REL = "src/services/stock_local_lookup_service.py"
    LOOKUP_ALLOWED_NAMES = {"parse_twse_daily_ohlcv_csv"}

    def test_no_production_file_references_it(self):
        hits = [p.relative_to(ROOT).as_posix() for p in self._files()
                if p.resolve() != MOD_PATH
                and p.relative_to(ROOT).as_posix() not in (self.BRIDGE_REL, self.TABLE_REL, self.LOOKUP_REL)
                and any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES)]
        assert hits == []

    def test_the_lookup_service_references_only_the_parse_function_by_a_single_named_import(self):
        p = ROOT / self.LOOKUP_REL
        if not p.exists():
            pytest.skip("L3 薄入口檔不存在")
        src = p.read_text(encoding="utf-8")
        assert "TwseDailyOhlcv" not in src                           # 不用結果型別名（含 docstring／字串）
        tree = ast.parse(src)
        imported = []
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and (n.module or "").endswith("twse_daily_ohlcv"):
                assert n.level == 0 and n.module == _TWSE_MODULE
                imported += [(a.name, a.asname) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                assert "twse_daily_ohlcv" not in "".join(a.name for a in n.names)          # `from src.data.stock import twse_daily_ohlcv`
            elif isinstance(n, ast.Import):
                assert not any("twse_daily_ohlcv" in a.name for a in n.names)
        assert imported == [("parse_twse_daily_ohlcv_csv", None)]                           # 單一符號、無別名、無第二個 import 陳述
        assert {n for n, _ in imported} <= self.LOOKUP_ALLOWED_NAMES

    def test_the_only_referencer_is_the_source_adapter_and_only_for_the_two_symbols(self):
        p = ROOT / self.BRIDGE_REL
        if not p.exists():
            pytest.skip("橋接檔尚未存在")
        src = p.read_text(encoding="utf-8")
        assert "parse_twse_daily_ohlcv_csv" not in src
        tree = ast.parse(src)
        imported = []
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module == "src.data.stock.twse_daily_ohlcv":
                imported += [a.name for a in n.names]
            elif isinstance(n, ast.Import):
                assert not any("twse_daily_ohlcv" in a.name for a in n.names)
        assert imported and set(imported) <= self.BRIDGE_ALLOWED_NAMES
        assert len(imported) == len(set(imported))

    def test_workflows_and_export_script_do_not_reference_it(self):
        paths = list((ROOT / ".github" / "workflows").glob("*")) + [ROOT / "scripts" / "export_stock_db.py"]
        for p in paths:
            if p.is_file():
                text = p.read_text(encoding="utf-8", errors="replace")
                assert not any(n in text for n in self.NAMES), p.name

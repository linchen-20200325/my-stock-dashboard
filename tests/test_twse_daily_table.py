"""`src/data/stock/twse_daily_table.py`（TWSE 11549 全市場單日平表）的離線測試（R23.91／R23.92）。

全離線、合成資料：表頭沿 `twse_daily_ohlcv` 測試的中文表頭契約（**不宣稱真檔相容**）；不連網、不讀真檔、不用真時鐘（`today`／`now` 一律注入）。
涵蓋：差分（逐代號與既有單代號解析器同判定）、可驗上界、拒絕負控、無外洩、與 `TwseDailyTableCache`／`assemble_twse_source_facts` 的端到端、靜態守衛。
"""
from __future__ import annotations

import ast
import csv
import dataclasses
import io
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType

import pytest

import src.data.stock.twse_daily_ohlcv as tw
import src.data.stock.twse_daily_table as tt
import src.services.twse_daily_table_cache as tc
from src.data.stock.stock_latest_ohlcv import STATE_INVALID_DATA, STATE_INVALID_SYMBOL, STATE_NO_DATA, STATE_OK, OhlcvRow
from src.services.stock_research_source_adapter import assemble_twse_source_facts

ROOT = Path(__file__).resolve().parent.parent
MOD_PATH = ROOT / "src" / "data" / "stock" / "twse_daily_table.py"
TODAY = date(2026, 7, 1)
D = "2026-06-30"
NOW = datetime(2026, 7, 1, 2, 0, tzinfo=timezone.utc)
HEADER = ["日期", "證券代號", "證券名稱", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數"]
SECRET = "ZZSECRETMARKZZ"


def row(code, *, date_=D, name="名稱", vol="1234567", amt="160000000", o="130.5", h="131", lo="129.5", c="130", chg="0.5", n="5000"):
    return [date_, code, name, vol, amt, o, h, lo, c, chg, n]


def make_csv(rows, header=HEADER, *, bom=False, eol="\n") -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator=eol)
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    return (("﻿" if bom else "") + buf.getvalue()).encode("utf-8")


def parse(rows, **kw):
    return tt.parse_twse_daily_table_csv(make_csv(rows, **{k: v for k, v in kw.items() if k in ("header", "bom", "eol")}),
                                         today=kw.get("today", TODAY), fetched_at=kw.get("fetched_at"))


GOOD = [row("0050"), row("2330", o="900", h="910", lo="890", c="905", vol="100"), row("00631L", o="20", h="21", lo="19.5", c="20.5")]


def _view(r):
    return (r.state, r.symbol, r.data_date, r.rows, r.error_code, r.reasons, r.n_rows, r.fetched_at, r.market, r.source, r.attribution)


# ═══ 基本、型別與常數釘住 ═════════════════════════════════════════════════
class TestBasicsAndPins:
    def test_ok_table_shape_and_labels(self):
        t = parse(GOOD, fetched_at=NOW)
        assert t.state == STATE_OK and t.error_code is None and t.reasons == ()
        assert (t.market, t.source, t.attribution) == (tw.MARKET_TWSE, tw.SOURCE_LABEL, tw.ATTRIBUTION) and t.market == "TWSE"
        assert t.as_of == date(2026, 6, 30) and type(t.as_of) is date
        assert set(t.rows) == {"0050", "2330", "00631L"} and (t.n_data_rows, t.n_skipped_rows, t.n_flagged_rows) == (3, 0, 0)
        assert t.fetched_at == NOW
        assert t.rows["2330"] == (date(2026, 6, 30), 900.0, 910.0, 890.0, 905.0, 100.0, "")

    def test_rows_are_exact_flat_scalars_only(self):
        t = parse(GOOD + [row("1101", o="--", h="--", lo="--", c="--")])
        allowed = (str, int, float, bool, type(None), date, bytes)
        assert type(t.rows) is MappingProxyType
        for k, v in t.rows.items():
            assert type(k) is str and type(v) is tuple and len(v) == tt.ROW_ELEMENT_COUNT == 7
            assert all(any(type(x) is a for a in allowed) for x in v)               # 精確型別，無子類
            assert not any(isinstance(x, (list, dict, set, tuple, frozenset)) for x in v)   # 平表深度 1：列內無容器

    def test_immutable_result(self):
        t = parse(GOOD)
        with pytest.raises(dataclasses.FrozenInstanceError):
            t.as_of = TODAY                                                          # type: ignore[misc]
        with pytest.raises(TypeError):
            t.rows["0050"] = ()                                                      # type: ignore[index]

    def test_bounds_are_named_and_pinned_to_the_cache(self):
        assert tt.MAX_TABLE_DATA_ROWS <= tc.MAX_TABLE_ROWS and tt.ROW_ELEMENT_COUNT <= tc.MAX_ROW_ELEMENTS
        assert tt.MAX_TABLE_NODES == tt.MAX_TABLE_DATA_ROWS * (tt.ROW_ELEMENT_COUNT + 1)
        assert tt.ROW_FIELDS == ("date", "open", "high", "low", "close", "volume_shares", "flags")
        assert tt.MAX_TABLE_DATA_ROWS == 10_000 and tt.MAX_TABLE_DATA_ROWS < tw.MAX_DATA_ROWS      # 單代號解析器的 50,000 大於快取上限，不可用
        assert tt.MAX_FILE_BYTES == tw.MAX_FILE_BYTES == 2 * 1024 * 1024                          # 沿用，不重造

    def test_caller_errors_have_fixed_messages(self):
        for bad in (datetime(2026, 7, 1), "2026-07-01", None):
            with pytest.raises(ValueError) as ei:
                tt.parse_twse_daily_table_csv(make_csv(GOOD), today=bad)             # type: ignore[arg-type]
            assert str(ei.value) == tw.TODAY_TYPE_MESSAGE
        for bad in (datetime(2026, 7, 1), "x", 5):
            with pytest.raises(TypeError) as ei:
                tt.parse_twse_daily_table_csv(make_csv(GOOD), today=TODAY, fetched_at=bad)    # type: ignore[arg-type]
            assert str(ei.value) == tw.FETCHED_AT_TYPE_MESSAGE

    def test_column_order_and_extra_columns_do_not_matter(self):
        shuffled = list(reversed(HEADER)) + ["Date", "Code"]
        rows = [list(reversed(r)) + ["d", "c"] for r in GOOD]
        a, b = parse(GOOD), parse(rows, header=shuffled)
        assert b.state == STATE_OK and dict(a.rows) == dict(b.rows) and a.as_of == b.as_of

    def test_bom_one_is_accepted_two_is_not(self):
        assert parse(GOOD, bom=True).state == STATE_OK
        two = ("﻿" + make_csv(GOOD, bom=True).decode("utf-8")).encode("utf-8")
        t = tt.parse_twse_daily_table_csv(two, today=TODAY)
        assert t.state == STATE_INVALID_DATA and any(r.startswith("missing_column_") for r in t.reasons)

    def test_crlf_and_blank_lines_are_layout_only(self):
        raw = make_csv(GOOD, eol="\r\n").replace(b"\r\n", b"\r\n\r\n")
        assert tt.parse_twse_daily_table_csv(raw, today=TODAY).state == STATE_OK

    def test_name_column_content_is_not_stored(self):
        t = parse([row("0050", name=f'{SECRET}, "引號"\n換行')])
        assert t.state == STATE_OK and SECRET not in repr(t) and SECRET not in repr(dict(t.rows))


# ═══ 差分：逐代號與既有單代號解析器同判定 ═════════════════════════════════════
CORPUS = [
    row("1001"),                                                   # ok
    row("1002", date_="20260630"),                                 # 緊湊日期
    row("1003", date_="1150630"),                                  # 民國 7 碼
    row("1004", vol="1,234,567"),                                  # 千分位→拒
    row("1005", o="1e3"),                                          # 科學記號→拒
    row("1006", o="--", h="--", lo="--", c="--"),                  # 無成交價
    row("1007", o="", h="", lo="", c="", vol="0"),                 # 停牌（全空價＋零量）
    row("1008", c=""),                                             # 部分缺
    row("1009", date_=""),                                         # 缺資料日
    row("1010", date_="2026-02-30"),                               # 不存在的日期
    row("1011", date_="2099-01-01"),                               # 未來日
    row("1012", o="0"),                                            # 零價
    row("1013", o="-5"),                                           # 負價
    row("1014", h="100", lo="200"),                                # 高低倒置
    row("1015", o="500"),                                          # 開盤價在高低之外
    row("1016", vol="-1"),                                         # 負量
    row("1017", o="-0"),                                           # -0
    row("1018", o="１２３"),                                       # 全形數字
    row("1019", o="9" * 400),                                      # 不可有限
    row("1020", o="N/A", h="NA", lo="null", c="-"),                # 缺值標記
    row("1021", o=" 130.5 ", vol=" 99 "),                          # 空白填充
    row("1022", name='a,"b"\nc'),                                  # 名稱含逗號／引號／換行
    row("1023", date_="1911-12-31"),                               # 早於民國元年下限
    row("1024", vol="0"),                                          # 真零量（合法）
    row("00631L", o="20", h="21", lo="19.5", c="20.5"),
    row("1025", date_="0000630"),                                  # 民國 0 年
    row("1026", o="130.5.1"),                                      # 非數
    row("1027", vol="1234567.5"),                                  # 小數成交量（形狀合法）
]
CORPUS_SYMBOLS = [r[1] for r in CORPUS] + ["9999", "ABC", "", "50", "2330 "]


class TestDifferentialAgainstSingleSymbolParser:
    def test_every_symbol_gets_the_same_verdict(self):
        raw = make_csv(CORPUS)
        t = tt.parse_twse_daily_table_csv(raw, today=TODAY, fetched_at=NOW)
        assert t.state == STATE_OK and t.as_of == date(2026, 6, 30)
        rows, as_of = tt.table_fetch_result(t)
        for sym in CORPUS_SYMBOLS:
            ref = tw.parse_twse_daily_ohlcv_csv(raw, sym, today=TODAY, fetched_at=NOW)
            got = tt.lookup_twse_daily_ohlcv(rows, sym, as_of=as_of, fetched_at=NOW)
            assert _view(got) == _view(ref), sym

    def test_ok_set_and_flagged_set_are_as_expected(self):
        t = parse(CORPUS)
        ok = {k for k, v in t.rows.items() if not v[6]}
        assert {"1001", "1002", "1003", "1021", "1022", "1024", "1027", "00631L"} <= ok
        assert t.rows["1006"][6] == "no_trade_price" and t.rows["1007"][6] == "no_trade_price"
        assert t.rows["1009"][6] == "date_missing" and t.rows["1008"][6] == "close_missing"
        assert t.n_flagged_rows == len(t.rows) - len(ok)

    def test_flagged_rows_keep_no_values_and_never_zero(self):
        t = parse(CORPUS)
        for k, v in t.rows.items():
            if v[6]:
                assert v[:6] == (None,) * 6, k                     # 缺值＝None，不補 0、不留部分值
        assert t.rows["1007"][5] is None                           # 停牌的零量也不被偷偷帶出
        assert t.rows["1024"][5] == 0.0                            # 真零量（合法列）仍是 0.0，與缺值可區分

    def test_wide_table_matches_for_many_rows(self):
        rows = [row(f"{1000 + i}", c=("130", "130.5", "131")[i % 3]) for i in range(1500)]
        raw = make_csv(rows)
        t = tt.parse_twse_daily_table_csv(raw, today=TODAY)
        assert t.state == STATE_OK and len(t.rows) == 1500
        for sym in ("1000", "1499", "2499", "1750", "1234"):
            assert _view(tt.lookup_twse_daily_ohlcv(t.rows, sym, as_of=t.as_of)) == _view(tw.parse_twse_daily_ohlcv_csv(raw, sym, today=TODAY))


# ═══ 可驗上界 ═══════════════════════════════════════════════════════════
def _padded_to(raw: bytes, size: int) -> bytes:
    return raw + b"\n" * (size - len(raw))


class TestBounds:
    def test_file_bytes_boundary(self):
        base = make_csv(GOOD)
        assert tt.parse_twse_daily_table_csv(_padded_to(base, tt.MAX_FILE_BYTES), today=TODAY).state == STATE_OK
        t = tt.parse_twse_daily_table_csv(_padded_to(base, tt.MAX_FILE_BYTES + 1), today=TODAY)
        assert (t.state, t.reasons) == (STATE_INVALID_DATA, (tw.REASON_FILE_TOO_LARGE,)) and not t.rows

    def test_oversize_is_rejected_before_copy_or_parse(self):
        t = tt.parse_twse_daily_table_csv(memoryview(bytes(tt.MAX_FILE_BYTES + 1)), today=TODAY)
        assert t.reasons == (tw.REASON_FILE_TOO_LARGE,)

    def test_row_count_boundary_exactly_max_is_ok_one_more_is_rejected(self):
        junk = [row("ABC", name=str(i)) for i in range(tt.MAX_TABLE_DATA_ROWS - 1)]
        t = parse(junk + [row("0050")])
        assert t.state == STATE_OK and (t.n_data_rows, t.n_skipped_rows, len(t.rows)) == (tt.MAX_TABLE_DATA_ROWS, tt.MAX_TABLE_DATA_ROWS - 1, 1)
        t = parse(junk + [row("0050"), row("2330")])
        assert (t.state, t.error_code, t.reasons) == (STATE_INVALID_DATA, "invalid_data", (tw.REASON_TOO_MANY_ROWS,)) and not t.rows

    def test_rows_beyond_the_limit_are_never_processed(self, monkeypatch):
        calls = []
        real = tt.parse_twse_daily_ohlcv_csv
        monkeypatch.setattr(tt, "parse_twse_daily_ohlcv_csv", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
        junk = [row("ABC") for _ in range(tt.MAX_TABLE_DATA_ROWS)]
        t = parse(junk + [row("0050")] * 3)
        assert t.reasons == (tw.REASON_TOO_MANY_ROWS,) and calls == []

    def test_huge_row_count_in_a_small_file_is_rejected_quickly(self):
        raw = (",".join(HEADER) + "\n").encode() + b"x,ABC\n" * 200_000        # 約 1.2 MB、20 萬列
        t = tt.parse_twse_daily_table_csv(raw, today=TODAY)
        assert t.reasons == (tw.REASON_TOO_MANY_ROWS,)

    def test_a_table_of_max_rows_fits_the_node_bound_and_the_cache(self, monkeypatch):
        """用假的單列解析（只為速度）建出最大表，證明總節點數上界、並直接通過快取的驗證與容量上限。"""
        def fake(raw, sym, *, today, fetched_at=None):
            o = OhlcvRow(date=date(2026, 6, 30), open=10.0, high=11.0, low=9.0, close=10.0, volume_shares=1.0)
            return tw.TwseDailyOhlcv(state=STATE_OK, symbol=sym, data_date=o.date, rows=(o,), fetched_at=None, error_code=None, reasons=(), n_rows=1)
        monkeypatch.setattr(tt, "parse_twse_daily_ohlcv_csv", fake)
        rows = [row(f"{i:05d}") for i in range(tt.MAX_TABLE_DATA_ROWS)]
        t = parse(rows)
        assert t.state == STATE_OK and len(t.rows) == tt.MAX_TABLE_DATA_ROWS
        assert len(t.rows) * (tt.ROW_ELEMENT_COUNT + 1) <= tt.MAX_TABLE_NODES
        assert sum(1 + len(v) for v in t.rows.values()) == tt.MAX_TABLE_NODES
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(lambda: tt.table_fetch_result(t), NOW).status == tc.FETCH_STORED
        assert len(c.peek(NOW).table.rows) == tt.MAX_TABLE_DATA_ROWS

    def test_per_row_work_is_bounded_by_the_file_not_by_header_width(self, monkeypatch):
        sizes = []
        real = tt.parse_twse_daily_ohlcv_csv
        monkeypatch.setattr(tt, "parse_twse_daily_ohlcv_csv", lambda raw, *a, **k: (sizes.append(len(raw)), real(raw, *a, **k))[1])
        wide = HEADER + [f"x{i}" for i in range(3000)]
        t = parse([r + ["v"] * 3000 for r in GOOD], header=wide)
        assert t.state == STATE_OK and max(sizes) < 500                          # 每列只重寫 7 欄，不隨寬表頭放大

    def test_oversize_single_field_is_csv_malformed_not_a_hang(self):
        t = parse([row("0050", name="x" * 200_000)])
        assert t.reasons == (tw.REASON_CSV_MALFORMED,) and not t.rows

    def test_flags_are_short_and_in_a_closed_vocabulary(self):
        t = parse(CORPUS)
        for v in t.rows.values():
            assert len(v[6]) <= tt.MAX_FLAGS_CHARS and (v[6] == "" or all(c.isascii() and (c.islower() or c.isdigit() or c in "_|") for c in v[6]))


# ═══ 拒絕負控（整表）══════════════════════════════════════════════════════
def _rejected(t, *reasons):
    assert t.state == STATE_INVALID_DATA and t.error_code == "invalid_data" and not t.rows and t.as_of is None
    assert t.reasons == tuple(reasons), t.reasons
    assert (t.n_flagged_rows,) == (0,)


class TestRejections:
    def test_duplicate_symbol_is_rejected_not_folded(self):
        _rejected(parse(GOOD + [row("2330", c="1")]), tw.REASON_DUPLICATE_SYMBOL_ROWS)
        _rejected(parse([row("2330"), row(" 2330 ")]), tw.REASON_DUPLICATE_SYMBOL_ROWS)   # 正規化後相同
        _rejected(parse([row("0050"), row("2330"), row("0050", date_="")]), tw.REASON_DUPLICATE_SYMBOL_ROWS)

    def test_missing_date_for_every_row_rejects_and_never_borrows_today(self):
        t = parse([row("0050", date_=""), row("2330", date_="--")])
        _rejected(t, tt.REASON_AS_OF_UNAVAILABLE, tt.REASON_DATE_MISSING)

    def test_a_single_missing_date_row_is_flagged_but_does_not_borrow_the_table_date(self):
        t = parse(GOOD + [row("1101", date_="")])
        assert t.state == STATE_OK and t.rows["1101"][6] == "date_missing" and t.as_of == date(2026, 6, 30)
        r = tt.lookup_twse_daily_ohlcv(t.rows, "1101", as_of=t.as_of)
        assert r.state == STATE_INVALID_DATA and r.reasons == ("date_missing",) and r.data_date is None

    def test_inconsistent_dates_are_rejected(self):
        _rejected(parse([row("0050"), row("2330", date_="2026-06-29")]), tt.REASON_DATE_INCONSISTENT)

    def test_no_usable_row_rejects_with_as_of_unavailable(self):
        _rejected(parse([row("0050", o="--", h="--", lo="--", c="--")]), tt.REASON_AS_OF_UNAVAILABLE)
        _rejected(parse([row("0050", vol="1,2")]), tt.REASON_AS_OF_UNAVAILABLE)

    def test_future_date_rows_are_flagged_and_cannot_set_as_of(self):
        t = parse(GOOD + [row("1101", date_="2099-01-01")])
        assert t.state == STATE_OK and t.as_of == date(2026, 6, 30) and "date_in_future" in t.rows["1101"][6]
        _rejected(parse([row("0050", date_="2099-01-01")]), tt.REASON_AS_OF_UNAVAILABLE)

    def test_row_length_mismatch_for_a_valid_symbol_rejects_the_table(self):
        _rejected(parse(GOOD + [row("1101")[:-2]]), tw.REASON_ROW_LENGTH_MISMATCH)
        _rejected(parse(GOOD + [row("1101") + ["extra"]]), tw.REASON_ROW_LENGTH_MISMATCH)

    def test_malformed_rows_of_an_invalid_symbol_are_only_skipped(self):
        t = parse(GOOD + [row("ABC")[:-2], row("ABC") + ["extra"], []])
        assert t.state == STATE_OK and t.n_skipped_rows == 2 and len(t.rows) == 3

    def test_row_without_a_code_cell_is_skipped(self):
        raw = (",".join(HEADER) + "\n").encode() + b"2026-06-30\n" + make_csv(GOOD).split(b"\n", 1)[1]
        t = tt.parse_twse_daily_table_csv(raw, today=TODAY)
        assert t.state == STATE_OK and t.n_skipped_rows == 1

    def test_invalid_symbol_rows_are_counted_not_silent(self):
        t = parse(GOOD + [row("ABC"), row(""), row("權證")])
        assert t.state == STATE_OK and (t.n_data_rows, t.n_skipped_rows, len(t.rows)) == (6, 3, 3)

    def test_all_rows_skipped_is_no_data(self):
        t = parse([row("ABC"), row("")])
        assert (t.state, t.error_code, t.reasons, t.n_skipped_rows) == (STATE_NO_DATA, "no_data", (tt.REASON_NO_SYMBOL_ROWS,), 2)

    def test_header_only_and_empty_file(self):
        t = tt.parse_twse_daily_table_csv(make_csv([]), today=TODAY)
        assert (t.state, t.reasons) == (STATE_NO_DATA, (tw.REASON_NO_DATA_ROWS,))
        for raw in (b"", b"\n\n", b"\xef\xbb\xbf"):
            _rejected(tt.parse_twse_daily_table_csv(raw, today=TODAY), tw.REASON_EMPTY_FILE)

    def test_missing_columns_and_english_json_keys_are_rejected(self):
        t = parse(GOOD, header=[h for h in HEADER if h != "收盤價"])
        assert t.state == STATE_INVALID_DATA and t.reasons == ("missing_column_收盤價",)
        eng = ["Date", "Code", "Name", "TradeVolume", "TradeValue", "OpeningPrice", "HighestPrice", "LowestPrice", "ClosingPrice", "Change", "Transaction"]
        t = parse(GOOD, header=eng)
        assert t.state == STATE_INVALID_DATA and all(r.startswith("missing_column_") for r in t.reasons) and len(t.reasons) == 7

    def test_duplicate_column_names_are_rejected(self):
        _rejected(parse(GOOD, header=HEADER[:-1] + ["日期"]), tw.REASON_DUPLICATE_COLUMN)

    def test_garbage_nul_encoding_and_not_bytes(self):
        _rejected(tt.parse_twse_daily_table_csv(make_csv(GOOD) + b"\x00", today=TODAY), tw.REASON_CONTAINS_NUL)
        big5 = ("\n".join(",".join(r) for r in [HEADER] + GOOD)).encode("big5")
        _rejected(tt.parse_twse_daily_table_csv(big5, today=TODAY), tw.REASON_ENCODING_NOT_UTF8)
        _rejected(tt.parse_twse_daily_table_csv(bytes(range(1, 256)) * 50, today=TODAY), tw.REASON_ENCODING_NOT_UTF8)
        for bad in ("text", None, 5, [b"x"], {"a": 1}):
            _rejected(tt.parse_twse_daily_table_csv(bad, today=TODAY), tw.REASON_INPUT_NOT_BYTES)
        mv = memoryview(b"abc")
        mv.release()
        _rejected(tt.parse_twse_daily_table_csv(mv, today=TODAY), tw.REASON_INPUT_NOT_BYTES)

    def test_csv_dialect_error_is_malformed(self):
        raw = (",".join(HEADER) + '\n2026-06-30,"0050,x\n').encode()
        _rejected(tt.parse_twse_daily_table_csv(raw, today=TODAY), tw.REASON_CSV_MALFORMED)
        raw = (",".join(HEADER) + '\n2026-06-30,"00"50,x\n').encode()
        _rejected(tt.parse_twse_daily_table_csv(raw, today=TODAY), tw.REASON_CSV_MALFORMED)

    def test_garbled_text_that_decodes_is_a_clean_rejection(self):
        raw = ("亂碼\u0007\u001b[31m,,,\n" * 50).encode("utf-8")
        t = tt.parse_twse_daily_table_csv(raw, today=TODAY)
        assert t.state == STATE_INVALID_DATA and not t.rows

    def test_bytearray_and_memoryview_are_accepted(self):
        raw = make_csv(GOOD)
        assert tt.parse_twse_daily_table_csv(bytearray(raw), today=TODAY).state == STATE_OK
        assert tt.parse_twse_daily_table_csv(memoryview(raw), today=TODAY).state == STATE_OK

    def test_halted_stock_row_is_kept_flagged(self):
        t = parse(GOOD + [row("1101", o="--", h="--", lo="--", c="--", vol="0", n="0")])
        assert t.state == STATE_OK and t.rows["1101"] == (None, None, None, None, None, None, "no_trade_price") and t.n_flagged_rows == 1
        r = tt.lookup_twse_daily_ohlcv(t.rows, "1101", as_of=t.as_of)
        assert (r.state, r.error_code, r.reasons, r.rows) == (STATE_INVALID_DATA, "invalid_data", (tw.REASON_NO_TRADE_PRICE,), ())

    def test_no_trade_price_is_never_zero_filled(self):
        t = parse(GOOD + [row("1101", o="--", h="--", lo="--", c="--")])
        assert all(x is None for x in t.rows["1101"][:6])
        assert not any(isinstance(x, float) and x == 0.0 for x in t.rows["1101"])


# ═══ 不外洩、例外、中斷 ═════════════════════════════════════════════════════
class TestNoLeakAndExceptions:
    def test_garbage_cell_text_never_appears_in_any_output(self):
        t = parse(GOOD + [row("1101", o=SECRET + "https://x?token=abc", vol=SECRET, date_=SECRET), row(SECRET)])
        text = repr(dict(t.rows)) + repr(t.reasons) + repr(t.error_code)                 # attribution 含固定的授權網址，故只掃資料部分
        assert t.state == STATE_OK and SECRET not in repr(t) and "http" not in text and "token" not in text
        r = tt.lookup_twse_daily_ohlcv(t.rows, "1101", as_of=t.as_of)
        assert SECRET not in repr(r) and r.state == STATE_INVALID_DATA

    def test_unexpected_row_exception_is_a_fixed_code_without_original_text(self, monkeypatch):
        def boom(*a, **k):
            raise RuntimeError(SECRET + " https://x?token=abc")
        monkeypatch.setattr(tt, "parse_twse_daily_ohlcv_csv", boom)
        t = parse(GOOD)
        _rejected(t, tt.REASON_ROW_PARSE_FAILED)
        assert SECRET not in repr(t)

    def test_unexpected_table_exception_is_a_fixed_code(self, monkeypatch):
        monkeypatch.setattr(tt, "_parse", lambda *a, **k: (_ for _ in ()).throw(KeyError(SECRET)))
        t = parse(GOOD)
        _rejected(t, tt.REASON_TABLE_PARSE_FAILED)
        assert SECRET not in repr(t)

    @pytest.mark.parametrize("exc", [KeyboardInterrupt(), SystemExit(1)])
    def test_interrupts_are_not_swallowed(self, monkeypatch, exc):
        def boom(*a, **k):
            raise exc
        monkeypatch.setattr(tt, "parse_twse_daily_ohlcv_csv", boom)
        with pytest.raises(type(exc)):
            parse(GOOD)

    def test_parse_is_pure_and_idempotent(self):
        raw = make_csv(CORPUS)
        a = tt.parse_twse_daily_table_csv(raw, today=TODAY, fetched_at=NOW)
        b = tt.parse_twse_daily_table_csv(raw, today=TODAY, fetched_at=NOW)
        assert a == b and dict(a.rows) == dict(b.rows)

    def test_parse_is_thread_safe_enough(self):
        raw, out = make_csv(GOOD), []
        ths = [threading.Thread(target=lambda: out.append(tt.parse_twse_daily_table_csv(raw, today=TODAY))) for _ in range(6)]
        for t in ths:
            t.start()
        for t in ths:
            t.join(10)
        assert len(out) == 6 and all(dict(o.rows) == dict(out[0].rows) for o in out)


# ═══ 結果型別自身的不變量 ═══════════════════════════════════════════════════
def _ok_kwargs(**over):
    base = dict(state=STATE_OK, as_of=date(2026, 6, 30), rows=MappingProxyType({"0050": (date(2026, 6, 30), 1.0, 2.0, 0.5, 1.5, 3.0, "")}),
                fetched_at=None, error_code=None, reasons=(), n_data_rows=1, n_skipped_rows=0, n_flagged_rows=0)
    base.update(over)
    return base


class TestResultInvariants:
    def test_valid_construction(self):
        tt.TwseDailyTable(**_ok_kwargs())

    @pytest.mark.parametrize("over", [
        {"state": "weird"}, {"state": "weird", "as_of": None, "rows": MappingProxyType({}), "error_code": "x", "n_data_rows": 0},
        {"as_of": None}, {"as_of": datetime(2026, 6, 30)}, {"reasons": ("x",)}, {"error_code": "x"},
        {"rows": {"0050": (date(2026, 6, 30), 1.0, 2.0, 0.5, 1.5, 3.0, "")}},                      # 非唯讀視圖
        {"rows": MappingProxyType({})},
        {"rows": MappingProxyType({"0050": [date(2026, 6, 30), 1.0, 2.0, 0.5, 1.5, 3.0, ""]})},    # 非 tuple
        {"rows": MappingProxyType({"0050": (date(2026, 6, 30), 1, 2.0, 0.5, 1.5, 3.0, "")})},       # int 非 float
        {"rows": MappingProxyType({"0050": (date(2026, 6, 30), 1.0, 2.0, 0.5, 1.5, 3.0)})},         # 少一欄
        {"rows": MappingProxyType({"0050": (date(2026, 6, 29), 1.0, 2.0, 0.5, 1.5, 3.0, "")})},     # 日期 ≠ as_of
        {"rows": MappingProxyType({"0050": (date(2026, 6, 30), 0.0, 2.0, 0.5, 1.5, 3.0, "")})},     # 零價
        {"rows": MappingProxyType({"0050": (date(2026, 6, 30), float("nan"), 2.0, 0.5, 1.5, 3.0, "")})},
        {"rows": MappingProxyType({"0050": (None, 1.0, None, None, None, None, "no_trade_price")}), "n_flagged_rows": 1},   # flagged 卻帶值
        {"rows": MappingProxyType({"0050": (date(2026, 6, 30),) + (1.0,) * 4 + (None, "no_trade_price")}), "n_flagged_rows": 1},
        {"rows": MappingProxyType({"0050": (None,) * 6 + ("Bad Flag!",)}), "n_flagged_rows": 1},
        {"rows": MappingProxyType({"0050": (None,) * 6 + ("a" * 600,)}), "n_flagged_rows": 1},
        {"rows": MappingProxyType({1: (date(2026, 6, 30), 1.0, 2.0, 0.5, 1.5, 3.0, "")})},
        {"n_data_rows": 2}, {"n_flagged_rows": 1}, {"n_skipped_rows": -1}, {"n_data_rows": True},
        {"fetched_at": datetime(2026, 7, 1)},
    ])
    def test_bad_constructions_are_rejected(self, over):
        with pytest.raises((ValueError, TypeError)):
            tt.TwseDailyTable(**_ok_kwargs(**over))

    def test_node_bound_is_enforced_by_its_own_constant(self, monkeypatch):
        monkeypatch.setattr(tt, "MAX_TABLE_NODES", tt.ROW_ELEMENT_COUNT)                 # 容許 0 列的節點數 → 1 列（8 節點）即超限
        with pytest.raises(ValueError):
            tt.TwseDailyTable(**_ok_kwargs())

    def test_non_ok_must_not_carry_data(self):
        for over in ({"state": STATE_INVALID_DATA, "error_code": "invalid_data"}, {"state": STATE_NO_DATA, "error_code": "no_data"}):
            with pytest.raises(ValueError):
                tt.TwseDailyTable(**_ok_kwargs(**over))                                     # 帶資料
            tt.TwseDailyTable(**_ok_kwargs(**over, **{}) | {}) if False else None
        tt.TwseDailyTable(**_ok_kwargs(state=STATE_INVALID_DATA, error_code="invalid_data", as_of=None, rows=MappingProxyType({}),
                                       n_data_rows=0))
        with pytest.raises(ValueError):
            tt.TwseDailyTable(**_ok_kwargs(state=STATE_INVALID_DATA, error_code=None, as_of=None, rows=MappingProxyType({}), n_data_rows=0))

    def test_table_fetch_result_requires_an_ok_table(self):
        for bad in (parse([]), parse([row("0050", date_="")]), None, "x"):
            with pytest.raises(ValueError) as ei:
                tt.table_fetch_result(bad)                                                   # type: ignore[arg-type]
            assert str(ei.value) == tt.MSG_TABLE_NOT_OK

    def test_table_fetch_result_is_an_exact_tuple_of_exact_dict_and_date(self):
        t = parse(GOOD)
        res = tt.table_fetch_result(t)
        assert type(res) is tuple and len(res) == 2 and type(res[0]) is dict and type(res[1]) is date
        res[0]["EVIL"] = ()
        assert "EVIL" not in t.rows                                                          # 新副本，不影響表本身


# ═══ lookup ═══════════════════════════════════════════════════════════════
class TestLookup:
    def setup_method(self):
        self.t = parse(GOOD + [row("1101", o="--", h="--", lo="--", c="--")], fetched_at=NOW)
        self.rows, self.as_of = tt.table_fetch_result(self.t)

    def test_ok(self):
        r = tt.lookup_twse_daily_ohlcv(self.rows, "2330", as_of=self.as_of, fetched_at=NOW)
        assert r.state == STATE_OK and r.symbol == "2330" and r.data_date == self.as_of and r.n_rows == 1 and r.fetched_at == NOW
        assert r.rows == (OhlcvRow(date=self.as_of, open=900.0, high=910.0, low=890.0, close=905.0, volume_shares=100.0),)
        assert (r.market, r.source) == ("TWSE", tw.SOURCE_LABEL)

    def test_same_table_serves_any_symbol(self):
        for sym, close in (("0050", 130.0), ("2330", 905.0), ("00631L", 20.5)):
            assert tt.lookup_twse_daily_ohlcv(self.rows, sym, as_of=self.as_of).rows[0].close == close

    def test_not_in_file_is_no_data_with_the_existing_code(self):
        r = tt.lookup_twse_daily_ohlcv(self.rows, "9999", as_of=self.as_of)
        assert (r.state, r.error_code, r.reasons, r.rows, r.data_date) == (STATE_NO_DATA, "no_data", (tw.REASON_SYMBOL_NOT_IN_FILE,), (), None)

    def test_invalid_symbol_does_not_look_at_the_table(self):
        for bad in ("ABC", "", None, 2330, "50", object()):
            r = tt.lookup_twse_daily_ohlcv(self.rows, bad, as_of=self.as_of)
            assert (r.state, r.symbol, r.error_code) == (STATE_INVALID_SYMBOL, None, "invalid_symbol")

    def test_no_trade_row_is_invalid_data_not_missing_and_not_zero(self):
        r = tt.lookup_twse_daily_ohlcv(self.rows, "1101", as_of=self.as_of)
        assert (r.state, r.reasons, r.rows) == (STATE_INVALID_DATA, (tw.REASON_NO_TRADE_PRICE,), ())

    def test_mismatched_or_malformed_rows_fail_closed(self):
        bad_date = dict(self.rows, **{"0050": (date(2026, 6, 29),) + self.rows["0050"][1:]})
        assert tt.lookup_twse_daily_ohlcv(bad_date, "0050", as_of=self.as_of).reasons == (tt.REASON_ROW_DATE_MISMATCH,)
        for broken in ([1, 2], (1,) * 7, (date(2026, 6, 30), -1.0, 2.0, 1.0, 1.5, 3.0, ""), "xx", None.__class__):
            r = tt.lookup_twse_daily_ohlcv(dict(self.rows, **{"0050": broken}), "0050", as_of=self.as_of)
            assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tt.REASON_TABLE_ROW_INVALID,))

    def test_flagged_row_that_carries_values_is_a_malformed_row(self):
        bad = dict(self.rows, **{"1101": (None, 1.0, None, None, None, None, "no_trade_price")})
        r = tt.lookup_twse_daily_ohlcv(bad, "1101", as_of=self.as_of)
        assert (r.state, r.reasons) == (STATE_INVALID_DATA, (tt.REASON_TABLE_ROW_INVALID,))
        for flags in ("Bad Flag!", "x" * (tt.MAX_FLAGS_CHARS + 1), "a||b"):
            r = tt.lookup_twse_daily_ohlcv(dict(self.rows, **{"1101": (None,) * 6 + (flags,)}), "1101", as_of=self.as_of)
            assert r.reasons == (tt.REASON_TABLE_ROW_INVALID,)

    def test_caller_errors_are_fixed_messages(self):
        class MySub(dict):
            pass
        for bad in (MySub(self.rows), list(self.rows.items()), None):
            with pytest.raises(TypeError) as ei:
                tt.lookup_twse_daily_ohlcv(bad, "0050", as_of=self.as_of)
            assert str(ei.value) == tt.MSG_ROWS_TYPE
        class DSub(date):
            pass
        for bad in (datetime(2026, 6, 30), DSub(2026, 6, 30), "2026-06-30", None):
            with pytest.raises(ValueError) as ei:
                tt.lookup_twse_daily_ohlcv(self.rows, "0050", as_of=bad)                     # type: ignore[arg-type]
            assert str(ei.value) == tt.MSG_AS_OF_TYPE
        with pytest.raises(TypeError):
            tt.lookup_twse_daily_ohlcv(self.rows, "0050", as_of=self.as_of, fetched_at=datetime(2026, 7, 1))

    def test_accepts_a_read_only_view(self):
        assert tt.lookup_twse_daily_ohlcv(self.t.rows, "0050", as_of=self.as_of).state == STATE_OK


# ═══ 端到端：表 → 快取 → 查股 → 既有 facts 路徑 ═══════════════════════════════
def _fetch_of(raw):
    return lambda: tt.table_fetch_result(tt.parse_twse_daily_table_csv(raw, today=TODAY))


def _cache_valid(res) -> bool:
    return tc._validate_table(res, tc.MAX_TABLE_ROWS)[2] is None


class TestEndToEndWithCacheAndFacts:
    def test_full_path(self):
        raw = make_csv(GOOD)
        c = tc.TwseDailyTableCache()
        assert c.peek(NOW).status == tc.PEEK_EMPTY
        calls = []
        fetch = _fetch_of(raw)
        assert c.fetch_and_store(lambda: (calls.append(1), fetch())[1], NOW).status == tc.FETCH_STORED
        hit = c.peek(NOW + timedelta(seconds=10))
        assert hit.status == tc.PEEK_HIT and hit.table.as_of == date(2026, 6, 30) and hit.table.fetched_at == NOW
        for _ in range(20):
            c.peek(NOW + timedelta(seconds=10))
        assert calls == [1]                                                                   # peek 零網路／零重解析
        for sym in ("2330", "0050"):
            r = tt.lookup_twse_daily_ohlcv(hit.table.rows, sym, as_of=hit.table.as_of, fetched_at=hit.table.fetched_at)
            assert r.state == STATE_OK and r.symbol == sym and r.fetched_at == NOW
            a = assemble_twse_source_facts(r, today=TODAY)
            assert a is not None and a.symbol == sym and a.as_of == date(2026, 6, 30) and a.source == tw.SOURCE_LABEL
            assert a.facts.price_basis_verified is False and a.facts.bar_count == 1                # 單日、不宣稱已驗證、不複製成歷史
        assert a.facts.close == 130.0

    def test_symbol_not_in_table_and_no_trade_do_not_reach_facts(self):
        raw = make_csv(GOOD + [row("1101", o="--", h="--", lo="--", c="--")])
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(_fetch_of(raw), NOW).status == tc.FETCH_STORED
        t = c.peek(NOW).table
        for sym in ("9999", "1101"):
            r = tt.lookup_twse_daily_ohlcv(t.rows, sym, as_of=t.as_of)
            assert r.state != STATE_OK and assemble_twse_source_facts(r, today=TODAY) is None

    @pytest.mark.parametrize("raw", [make_csv(GOOD), make_csv(CORPUS), make_csv(GOOD + [row("1101", o="--", h="--", lo="--", c="--")])],
                             ids=["good", "corpus", "halted"])
    def test_table_passes_the_cache_validation_directly(self, raw):
        res = tt.table_fetch_result(tt.parse_twse_daily_table_csv(raw, today=TODAY))
        assert _cache_valid(res)
        rows, as_of = res
        assert type(rows) is dict and type(as_of) is date
        for k, v in rows.items():
            assert type(k) is str and type(v) is tuple and len(v) <= tc.MAX_ROW_ELEMENTS
            assert all(any(type(x) is s for s in (str, int, float, bool, type(None), date, bytes)) for x in v)   # 無子類／可變物件

    def test_a_failing_parse_is_fetch_failed_and_keeps_the_old_slot(self):
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(_fetch_of(make_csv(GOOD)), NOW).status == tc.FETCH_STORED
        bad = make_csv(GOOD + [row("2330")])                                                   # 重複代號
        t1 = NOW + timedelta(seconds=tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(_fetch_of(bad), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_FETCH_FAILED)                  # table_fetch_result 對非 OK 表 raise
        t = c.peek(t1 + timedelta(seconds=1)).table
        assert t is not None and t.fetched_at == NOW and "2330" in t.rows                     # 舊槽與 fetched_at 不變

    @pytest.mark.parametrize("name,rows", [
        ("duplicate", GOOD + [row("0050")]), ("missing_date", [row("0050", date_="")]), ("empty", []),
        ("bad_inconsistent", [row("0050"), row("2330", date_="2026-06-29")]), ("garbled", [["亂碼"] * 3]),
    ])
    def test_negative_controls_never_get_stored_and_do_not_hang(self, name, rows):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(_fetch_of(make_csv(rows)), NOW)
        assert o.status == tc.FETCH_FAILED and c.peek(NOW).status == tc.PEEK_EMPTY
        assert c._in_flight is False and SECRET not in repr(o)

    def test_oversize_and_bom_through_the_cache(self):
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(_fetch_of(_padded_to(make_csv(GOOD), tt.MAX_FILE_BYTES + 1)), NOW).status == tc.FETCH_FAILED
        c2 = tc.TwseDailyTableCache()
        assert c2.fetch_and_store(_fetch_of(make_csv(GOOD, bom=True)), NOW).status == tc.FETCH_STORED

    def test_the_cache_cap_and_the_table_cap_agree(self):
        """表層上限＝快取上限：最大表可存；快取容量減一的小快取會拒絕同一張表（證明兩邊是同一條界線的兩端）。"""
        t = parse([row(f"{1000 + i}") for i in range(30)])
        res = tt.table_fetch_result(t)
        assert tc.TwseDailyTableCache(max_rows=30).fetch_and_store(lambda: res, NOW).status == tc.FETCH_STORED
        o = tc.TwseDailyTableCache(max_rows=29).fetch_and_store(lambda: res, NOW)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TOO_MANY_ROWS)


# ═══ 靜態守衛 ═══════════════════════════════════════════════════════════
def _tree() -> ast.Module:
    return ast.parse(MOD_PATH.read_text(encoding="utf-8"))


class TestStaticGuards:
    ALLOWED = {"__future__", "csv", "io", "math", "re", "collections.abc", "dataclasses", "datetime", "types",
               "shared.ui2_contract.target_selection", "src.data.stock.stock_latest_ohlcv", "src.data.stock.twse_daily_ohlcv"}

    def _imports(self):
        out = []
        for n in ast.walk(_tree()):
            if isinstance(n, ast.Import):
                out += [(a.name, None) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                assert n.level == 0
                out += [(n.module, a.name) for a in n.names]
        return out

    def test_imports_are_the_whitelist_and_no_private_symbols(self):
        assert {m for m, _ in self._imports()} <= self.ALLOWED
        assert all(not (name or "").startswith("_") for _, name in self._imports())          # 不 import 他檔的底線私有符號

    @pytest.mark.parametrize("banned", ["streamlit", "requests", "os", "time", "logging", "sys", "pathlib", "socket", "urllib", "http", "random",
                                        "subprocess", "src.services", "src.ui", "src.ui2", "app", "app_ui2", "functools", "threading", "pandas"])
    def test_banned_modules(self, banned):
        for mod, _ in self._imports():
            assert mod != banned and not mod.startswith(banned + "."), mod

    def test_no_clock_io_or_global_state(self):
        names = {n.id for n in ast.walk(_tree()) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(_tree()) if isinstance(n, ast.Attribute)}
        assert not names & {"print", "open", "os", "time", "logging", "session_state", "st", "eval", "exec", "compile", "__import__"}
        assert not attrs & {"now", "today", "utcnow", "monotonic", "time", "session_state", "environ", "getenv", "read_text", "write_text", "cache_data"}
        assert not any(isinstance(n, (ast.Global, ast.Nonlocal)) for n in ast.walk(_tree()))
        for node in _tree().body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            assert isinstance(node, (ast.Assign, ast.AnnAssign)), ast.dump(node)[:80]
            for sub in ast.walk(node):
                assert not isinstance(sub, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)), ast.dump(node)[:80]
                if isinstance(sub, ast.Call):
                    assert ast.unparse(sub.func) in ("len", "re.compile"), ast.dump(sub)[:80]

    def test_no_zero_fill_literals_in_the_row_builders(self):
        src = MOD_PATH.read_text(encoding="utf-8")
        for bad in ("fillna", "or 0.0", "or 0)", "= 0.0", "ffill", "bfill"):
            assert bad not in src, bad


class TestNoProductionCaller:
    NAMES = ("twse_daily_table\b",)

    def test_no_other_file_references_the_module(self):
        import re
        pat = re.compile(r"\btwse_daily_table\b(?!_cache)")
        hits = []
        for base in ("src", "shared", "scripts", "infra", "tools", "mcp_server"):
            d = ROOT / base
            if d.is_dir():
                hits += [p.relative_to(ROOT).as_posix() for p in d.rglob("*.py")
                         if p.resolve() != MOD_PATH and pat.search(p.read_text(encoding="utf-8", errors="replace"))]
        hits += [p.name for p in ROOT.glob("*.py") if pat.search(p.read_text(encoding="utf-8", errors="replace"))]
        for p in list((ROOT / ".github" / "workflows").glob("*")):
            if p.is_file() and pat.search(p.read_text(encoding="utf-8", errors="replace")):
                hits.append(p.name)
        assert hits == []

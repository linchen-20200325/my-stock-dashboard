"""tests/test_official_pmi_csv.py — 6100 PMI CSV 嚴格解析器（L1 純函式）的行為與突變測試。

⚠️ 測試資料全為假造（遠期合成月份／合成數值）；零網路。
三個最容易讓這支解析器出錯的輸入（§6）：
1. PMI 欄缺值（空／`-`）或帶單位（`62.5%`）——必須整份 invalid，**不得補 0、不得略過該列**；
2. 值域錯（0、1000、負值、NaN／inf）——不得被當成有效 PMI；
3. 日期異常（月份 13、重複月、倒退）——不得靜默排序或去重。
"""
from __future__ import annotations

import ast
import dataclasses
import math

import pytest

import src.data.macro.official_pmi_csv as parser
from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN
from src.data.macro.official_pmi_csv import PmiCsvResult, parse_pmi_csv
from tests._official_pmi_testkit import (  # noqa: F401  (autouse fixtures: block_network, isolate_default_dirs)
    DEFAULT_BODY, block_network, csv_body, drop_mutant, isolate_default_dirs, load_mutant,
)

PARSER_REL = "src/data/macro/official_pmi_csv.py"


class TestValid:
    def test_default_body(self):
        r = parse_pmi_csv(DEFAULT_BODY)
        assert r.ok and r.error_code is None
        assert r.n_rows == 2 and r.latest_pmi == 52.4
        assert r.as_of.isoformat() == "2030-02-01"
        assert [(x.month.isoformat(), x.pmi, x.nmi) for x in r.rows] == [("2030-01-01", 51.2, None), ("2030-02-01", 52.4, 48.1)]

    def test_bom_is_tolerated(self):
        assert parse_pmi_csv(csv_body(bom=True)).ok

    def test_crlf_and_missing_trailing_newline_and_blank_tail(self):
        assert parse_pmi_csv(csv_body(eol="\r\n")).ok
        assert parse_pmi_csv(csv_body(trailing=False)).ok
        assert parse_pmi_csv(DEFAULT_BODY + b"\n\n").ok

    @pytest.mark.parametrize("nmi", ["-", ""])
    def test_nmi_missing_marker_is_none_not_zero(self, nmi):
        r = parse_pmi_csv(csv_body((("203001", "51.0", nmi),)))
        assert r.ok and r.rows[0].nmi is None

    def test_nmi_number(self):
        r = parse_pmi_csv(csv_body((("203001", "51.0", "49.5"),)))
        assert r.rows[0].nmi == 49.5

    @pytest.mark.parametrize("pmi", ["30", "30.0", "70", "70.0", "50"])
    def test_pmi_range_boundaries_are_inclusive(self, pmi):
        assert parse_pmi_csv(csv_body((("203001", pmi, "-"),))).ok

    def test_bytearray_is_accepted(self):
        assert parse_pmi_csv(bytearray(DEFAULT_BODY)).ok

    def test_range_comes_from_the_ssot_constants(self):
        assert (PMI_VALID_MIN, PMI_VALID_MAX) == (30.0, 70.0)
        assert parser.PMI_VALID_MIN is PMI_VALID_MIN and parser.PMI_VALID_MAX is PMI_VALID_MAX

    def test_unsorted_input_is_not_sorted_for_us(self):
        assert parse_pmi_csv(csv_body((("203002", "52.0", "-"), ("203001", "51.0", "-")))).error_code == parser.ERR_NON_MONOTONIC


class TestInvalid:
    @pytest.mark.parametrize("body,code", [
        (b"", parser.ERR_EMPTY),
        (b"   \n\n  ", parser.ERR_EMPTY),
        (b"\xef\xbb\xbf", parser.ERR_EMPTY),
        (b"Date,PMI,NMI\n", parser.ERR_NO_ROWS),
        (b"Date,PMI,NMI", parser.ERR_NO_ROWS),
        (b"\xff\xfeD\x00a\x00", parser.ERR_BAD_ENCODING),
        (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", parser.ERR_BAD_ENCODING),
        (b"Date,PMI,NMI\n203001,51.0,-\x00\n", parser.ERR_BAD_ENCODING),
        (b"\xef\xbb\xbf\xef\xbb\xbfDate,PMI,NMI\n203001,51.0,-\n", parser.ERR_BAD_ENCODING),
        (b"x" * (parser.MAX_BODY_BYTES + 1), parser.ERR_TOO_LARGE),
    ])
    def test_unusable_files(self, body, code):
        r = parse_pmi_csv(body)
        assert not r.ok and r.error_code == code and r.rows == () and r.latest_pmi is None and r.as_of is None

    @pytest.mark.parametrize("header", [
        "Date,PMI", "date,pmi,nmi", "Date, PMI,NMI", "Date,PMI,NMI,Extra", "PMI,Date,NMI", "年月,PMI,NMI", "Date;PMI;NMI", "",
    ])
    def test_bad_header(self, header):
        assert parse_pmi_csv(csv_body(header=header)).error_code == parser.ERR_BAD_HEADER

    @pytest.mark.parametrize("row", [("203001", "51.0"), ("203001", "51.0", "-", "x")])
    def test_wrong_field_count(self, row):
        assert parse_pmi_csv(csv_body((row,))).error_code == parser.ERR_BAD_ROW

    def test_blank_row_in_the_middle(self):
        assert parse_pmi_csv(b"Date,PMI,NMI\n203001,51.0,-\n\n203002,52.0,-\n").error_code == parser.ERR_BAD_ROW

    @pytest.mark.parametrize("raw", ["", "-", "abc", "62.5%", "nan", "NaN", "inf", "-inf", "Infinity", "1e2", '"62,5"', " 62.5", "62.5 ", "+62.5",
                                     "62.", ".5", "６２.５", "5 0"])
    def test_pmi_not_a_plain_finite_number(self, raw):
        r = parse_pmi_csv(csv_body((("203001", raw, "-"),)))
        assert r.error_code == parser.ERR_BAD_PMI and r.rows == ()

    @pytest.mark.parametrize("raw", ["0", "0.0", "-0", "-5", "29.9", "29.999", "70.01", "100", "1000", "62500"])
    def test_pmi_out_of_range(self, raw):
        assert parse_pmi_csv(csv_body((("203001", raw, "-"),))).error_code == parser.ERR_PMI_OUT_OF_RANGE

    def test_a_missing_pmi_row_is_never_skipped_or_zero_filled(self):
        r = parse_pmi_csv(csv_body((("203001", "51.0", "-"), ("203002", "-", "-"), ("203003", "53.0", "-"))))
        assert not r.ok and r.rows == ()

    @pytest.mark.parametrize("raw", ["20300", "2030001", "203013", "203000", "2030-01", "2030/01", "abcdef", "", "２０３００１", "203001 ", " 203001",
                                     "099901", "210101", "000101", "-30001"])
    def test_bad_date(self, raw):
        assert parse_pmi_csv(csv_body(((raw, "51.0", "-"),))).error_code == parser.ERR_BAD_DATE

    def test_mixed_date_formats_in_one_file(self):
        assert parse_pmi_csv(csv_body((("203001", "51.0", "-"), ("2030-02", "52.0", "-")))).error_code == parser.ERR_BAD_DATE

    def test_duplicate_month_adjacent_and_not_adjacent(self):
        assert parse_pmi_csv(csv_body((("203001", "51.0", "-"), ("203001", "51.0", "-")))).error_code == parser.ERR_DUPLICATE_MONTH
        assert parse_pmi_csv(csv_body((("203001", "51.0", "-"), ("203002", "52.0", "-"), ("203001", "51.0", "-")))).error_code == parser.ERR_DUPLICATE_MONTH

    def test_non_monotonic(self):
        assert parse_pmi_csv(csv_body((("203003", "51.0", "-"), ("203002", "52.0", "-")))).error_code == parser.ERR_NON_MONOTONIC
        assert parse_pmi_csv(csv_body((("203001", "51.0", "-"), ("202912", "52.0", "-")))).error_code == parser.ERR_NON_MONOTONIC

    @pytest.mark.parametrize("raw", ["N/A", "nan", "inf", "abc", "1e2", "49.5%", " 49.5", "+1"])
    def test_bad_nmi(self, raw):
        assert parse_pmi_csv(csv_body((("203001", "51.0", raw),))).error_code == parser.ERR_BAD_NMI

    @pytest.mark.parametrize("body", [
        b"Date,PMI,NMI\n202601,5\xff1.0,-\n",              # 單獨 0xFF（UTF-8 不可能出現）夾在數字中；若以 errors="ignore" 解碼會變成 51.0
        b"Date,PMI,NMI\n202601,5\xe91.0,-\n",              # 單獨 0xE9（Latin-1 的 é；UTF-8 前導位元組後面接 ASCII＝不合法）
        b"Date,PMI,NMI\n202601,51.0,4\xff9.5\n",            # 壞位元組出現在 NMI 欄
        b"Date,PMI,NMI\n\xff202601,51.0,-\n",              # 壞位元組出現在 Date 欄
    ])
    def test_pure_non_utf8_without_nul_is_bad_encoding_never_silently_repaired(self, body):
        """純非 UTF-8（無 NUL、無 BOM）＝整份 invalid(`bad_encoding`)：不得有任何 rows、不得有 PMI 數值（不得「忽略壞位元組後照解」）。"""
        assert b"\x00" not in body
        r = parse_pmi_csv(body)
        assert not r.ok and r.error_code == parser.ERR_BAD_ENCODING
        assert r.rows == () and r.latest_pmi is None and r.as_of is None and r.n_rows == 0

    @pytest.mark.parametrize("digits", [400, 1000])
    def test_nmi_huge_digit_string_overflows_to_inf_and_is_bad_nmi(self, digits):
        """`float("9"*400)` ＝ inf；NMI 必須是**有限**數字，否則 `bad_nmi`（不得收下 inf、不得當缺值）。"""
        assert math.isinf(float("9" * digits))
        r = parse_pmi_csv(csv_body((("203001", "51.0", "9" * digits),)))
        assert not r.ok and r.error_code == parser.ERR_BAD_NMI and r.rows == () and r.latest_pmi is None

    def test_pmi_huge_digit_string_is_bad_pmi_not_out_of_range(self):
        """PMI 欄超長數字串＝inf＝`bad_pmi`（不是 `pmi_out_of_range`；兩者語意不同：前者不是有限數字）。"""
        r = parse_pmi_csv(csv_body((("203001", "9" * 400, "-"),)))
        assert r.error_code == parser.ERR_BAD_PMI and r.rows == ()

    def test_nmi_finite_but_large_is_still_accepted_because_nmi_has_no_range_ssot(self):
        """對照組：NMI 值域本檔不檢查（NV）；只要有限就收。證明上面的紅是因為「非有限」而不是「太大」。"""
        r = parse_pmi_csv(csv_body((("203001", "51.0", "9" * 30),)))
        assert r.ok and math.isfinite(r.rows[0].nmi)

    def test_too_many_rows(self, monkeypatch):
        monkeypatch.setattr(parser, "MAX_ROWS", 1)
        assert parse_pmi_csv(DEFAULT_BODY).error_code == parser.ERR_TOO_MANY_ROWS

    @pytest.mark.parametrize("bad", ["text", None, 5, ["a"]])
    def test_non_bytes_is_a_contract_violation(self, bad):
        with pytest.raises(ValueError):
            parse_pmi_csv(bad)  # type: ignore[arg-type]

    def test_the_error_code_is_fixed_and_contains_no_content(self):
        r = parse_pmi_csv(b"Date,PMI,NMI\n203001,SECRET-VALUE,-\n")
        assert r.error_code == parser.ERR_BAD_PMI and "SECRET" not in repr(r)


class TestResultObject:
    def test_is_immutable(self):
        r = parse_pmi_csv(DEFAULT_BODY)
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.latest_pmi = 1.0  # type: ignore[misc]
        assert isinstance(r.rows, tuple)

    def test_inconsistent_construction_is_refused(self):
        with pytest.raises(ValueError):
            PmiCsvResult(error_code=None)
        with pytest.raises(ValueError):
            PmiCsvResult(error_code="x", n_rows=3)

    def test_all_values_are_finite(self):
        for x in parse_pmi_csv(DEFAULT_BODY).rows:
            assert math.isfinite(x.pmi) and (x.nmi is None or math.isfinite(x.nmi))


class TestPurity:
    def test_module_has_no_io_or_network_or_ui_imports(self):
        with open(parser.__file__, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        names: set[str] = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                names.add((n.module or "").split(".")[0])
        assert names <= {"__future__", "csv", "io", "math", "re", "dataclasses", "datetime", "shared"}, names


class TestMutation:
    """拿掉防線，對應測試必須轉紅（真檔不動）。"""

    def test_dropping_the_range_check_turns_the_range_guard_red(self):
        mod = load_mutant(PARSER_REL, "if not (PMI_VALID_MIN <= pmi <= PMI_VALID_MAX):", "if False:")
        try:
            assert mod.parse_pmi_csv(csv_body((("203001", "1000", "-"),))).ok           # 突變後 1000 被當成有效 PMI
            assert parse_pmi_csv(csv_body((("203001", "1000", "-"),))).error_code == parser.ERR_PMI_OUT_OF_RANGE   # 真檔擋住
        finally:
            drop_mutant()

    def test_dropping_the_duplicate_check_turns_the_duplicate_guard_red(self):
        mod = load_mutant(PARSER_REL, "if month in seen:", "if False:")
        try:
            body = csv_body((("203001", "51.0", "-"), ("203001", "51.0", "-")))
            assert mod.parse_pmi_csv(body).error_code != parser.ERR_DUPLICATE_MONTH
            assert parse_pmi_csv(body).error_code == parser.ERR_DUPLICATE_MONTH
        finally:
            drop_mutant()

    def test_turning_pmi_regex_permissive_lets_a_plus_sign_through(self):
        mod = load_mutant(PARSER_REL, 'if _NUMBER_RE.fullmatch(raw) is None:', 'if False:')
        try:
            assert mod.parse_pmi_csv(csv_body((("203001", "+50", "-"),))).ok            # 突變後帶正號的寫法被收下
            assert parse_pmi_csv(csv_body((("203001", "+50", "-"),))).error_code == parser.ERR_BAD_PMI
        finally:
            drop_mutant()

    def test_decoding_with_errors_ignore_turns_the_bad_encoding_guard_red(self):
        """突變：嚴格 UTF-8 → `errors="ignore"`；`5\xff1.0` 會被「修復」成 51.0 而收下（這正是 fail-loud 要擋的）。"""
        mod = load_mutant(PARSER_REL, 'text = body.decode("utf-8")', 'text = body.decode("utf-8", errors="ignore")')
        try:
            body = b"Date,PMI,NMI\n202601,5\xff1.0,-\n"
            mutated = mod.parse_pmi_csv(body)
            assert mutated.ok and mutated.latest_pmi == 51.0                            # 突變後：壞位元組被吞掉、憑空得到 51.0
            assert parse_pmi_csv(body).error_code == parser.ERR_BAD_ENCODING             # 真檔擋住
        finally:
            drop_mutant()

    def test_dropping_the_finite_check_turns_the_nmi_overflow_guard_red(self):
        """突變：拿掉 `math.isfinite`；`"9"*400`＝inf 會被當成有限的 NMI 收下。"""
        mod = load_mutant(PARSER_REL, "return value if math.isfinite(value) else None", "return value")
        try:
            body = csv_body((("203001", "51.0", "9" * 400),))
            mutated = mod.parse_pmi_csv(body)
            assert mutated.ok and math.isinf(mutated.rows[0].nmi)                       # 突變後：inf 被當成 NMI
            assert parse_pmi_csv(body).error_code == parser.ERR_BAD_NMI                  # 真檔擋住
        finally:
            drop_mutant()

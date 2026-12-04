"""tests/test_official_market_day_contract.py — `shared/ui2_contract/official_market_day.py`（R23.162 O-1a 的 L0 契約）。

⚠️ 數值與日期全部是**合成**（不是官方回應）。純離線、不讀時鐘。
鎖定：四態（缺值不帶數字、不補 0）／逾期態／單日（VM 沒有成交量、成交金額、筆數欄位）／漲跌點數／收盤數值格式（千分位＋補零到至少 2 位小數、不四捨五入不截斷、含指數或有效位數過多＝fail closed、保留負號與零的符號、不補猜「+」、不自算）／
來源顯名（G 精確建議 c7361867957；資料日由列填入；無年份／版本號／工程端點代號）／字串逐字出自 P 線框 c7351458224 第四節或既有常數／請求回應不變量。
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pytest

from shared.ui2_contract import official_market_day as MD
from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.quote_view import CHIP_TEXT, QuoteViewState

ROOT = Path(__file__).resolve().parent.parent
PROOF = LocalProof(bind_address="127.0.0.1", headers_present=True, request_host="127.0.0.1", proxy_header_names=())
AS_OF = "2026-12-01"
FETCHED = "抓取時間 2026-12-02 21:56（台北時間）"


def ok_vm(**kw):
    base = dict(state=FieldState.OK, close_text="21,000.50", change_text="-123.45", as_of=AS_OF, fetched_at_text=FETCHED,
                source_text=MD.source_credit(AS_OF))
    base.update(kw)
    return MD.OfficialMarketDayVM(**base)


# ═════════════════════ 逐字（獨立重寫，不引用 L0 常數；改字即紅燈）═════════════════════
class TestVerbatimCopy:
    def test_p_wireframe_strings(self):
        assert MD.TEXT_BLOCK_TITLE == "大盤當日資料（證交所開放資料，僅本機單次讀取）"
        assert MD.TEXT_BUTTON_LABEL == "讀取一次大盤資料"
        assert MD.TEXT_UNAVAILABLE == "功能目前無法使用"
        assert MD.TEXT_CLOSE_LABEL == "收盤指數" and MD.TEXT_CHANGE_LABEL == "漲跌點數"
        assert MD.TEXT_POINTS_UNIT == "點" and MD.TEXT_CHANGE_SUFFIX == "（官方原值）"
        assert MD.TEXT_AS_OF_FMT.format(as_of=AS_OF) == "資料日 2026-12-01"
        assert not hasattr(MD, "TEXT_SOURCE_LABEL")                          # 「來源：」已在顯名字串內；不再另有標籤常數
        # r21（c7400341588）：範圍說明「僅開高低收，不含成交量金額」＋既有排除事項保留——既有句子（原 P 線框第四節）一字未動、置於其後。
        assert MD.TEXT_SCOPE_NOTE == "僅開高低收，不含成交量金額。" + "僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。"
        assert MD.TEXT_SCOPE_NOTE.endswith("僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。")
        assert MD.TEXT_OHLC_LABEL == "開盤｜最高｜最低" and MD.TEXT_OHLC_VALUES_FMT == "開盤 {open}｜最高 {high}｜最低 {low}"

    #: G（c7361867957）精確建議的獨立重寫（不引用 L0 常數；改字即紅燈）。資料日由列填入。
    CREDIT_2026_12_01 = ("來源：金融監督管理委員會證券期貨局 集中市場每日市場成交資訊（臺灣證券交易所）"
                         "｜資料集 11672（https://data.gov.tw/dataset/11672）"
                         "｜資料日 2026-12-01｜OGDL 第1版（https://data.gov.tw/license）")

    def test_source_credit_is_exactly_the_g_string_with_the_row_date(self):
        assert MD.source_credit(AS_OF) == self.CREDIT_2026_12_01
        assert MD.SOURCE_CREDIT_FMT.format(as_of=AS_OF) == self.CREDIT_2026_12_01

    @pytest.mark.parametrize("component", [
        "金融監督管理委員會證券期貨局", "臺灣證券交易所", "集中市場每日市場成交資訊", "資料集 11672", "https://data.gov.tw/dataset/11672",
        "資料日 2026-12-01", "OGDL 第1版", "https://data.gov.tw/license"])
    def test_every_credit_component_is_present(self, component):
        assert component in MD.source_credit(AS_OF)

    def test_link_constants_are_exactly_the_two_approved_urls_and_appear_once_each(self):
        assert MD.URL_DATASET == "https://data.gov.tw/dataset/11672" and MD.URL_LICENSE == "https://data.gov.tw/license"
        text = MD.source_credit(AS_OF)
        assert text.count(MD.URL_DATASET) == 1 and text.count(MD.URL_LICENSE) == 1
        assert re.findall(r"https?://[^\s）（｜]+", text) == [MD.URL_DATASET, MD.URL_LICENSE]

    def test_source_credit_has_no_invented_year_version_engineering_id_or_placeholder_text(self):
        text = MD.SOURCE_CREDIT_FMT
        assert "依 G" not in text and "G 結論" not in text and "待" not in text and "NV" not in text
        assert re.findall(r"20[0-9]{2}", text) == []                       # 格式字串本身不含任何年份（資料日由列填入）
        for bad in ("年版", "版本", "v1", "V1", "修訂", "即時", "最新", "更新", "FMTQIK", "OpenAPI", "取得時間", "抓取時間"):
            assert bad not in text, bad
        assert text.count("第1版") == 1 and "OGDL 第1版" in text           # 「第1版」只出現在授權名稱（OGDL）旁；沒有其他版本字樣
        assert "未載" not in text                                          # 「官方資料集頁未載釋出年份與版本號」不上卡面

    @pytest.mark.parametrize("bad_as_of", ["2026/12/01", "20261201", "", None, "2026-12-01 ", "２０２６-12-01"])
    def test_credit_rejects_a_malformed_data_date(self, bad_as_of):
        with pytest.raises(ValueError):
            MD.source_credit(bad_as_of)
        with pytest.raises(ValueError):
            MD.source_credit_ohlc(bad_as_of)

    # ── O-1b：11755 顯名（**候選字樣；11755 最終授權顯名尚未獲客戶核准**，r21 c7400341588）。獨立重寫、不引用 L0 常數；改字即紅燈 ──
    CREDIT_OHLC_2026_12_01 = ("來源：金融監督管理委員會證券期貨局 發行量加權股價指數歷史資料（臺灣證券交易所）"
                              "｜資料集 11755（https://data.gov.tw/dataset/11755）"
                              "｜資料日 2026-12-01｜OGDL 第1版（https://data.gov.tw/license）")

    def test_the_11755_candidate_credit_is_exactly_the_agreed_string_with_the_row_date(self):
        assert MD.source_credit_ohlc(AS_OF) == self.CREDIT_OHLC_2026_12_01
        assert MD.SOURCE_CREDIT_OHLC_FMT.format(as_of=AS_OF) == self.CREDIT_OHLC_2026_12_01

    @pytest.mark.parametrize("component", [
        "金融監督管理委員會證券期貨局", "臺灣證券交易所", "發行量加權股價指數歷史資料", "資料集 11755", "https://data.gov.tw/dataset/11755",
        "資料日 2026-12-01", "OGDL 第1版", "https://data.gov.tw/license"])
    def test_every_11755_credit_component_is_present(self, component):
        assert component in MD.source_credit_ohlc(AS_OF)

    def test_11755_links_are_exactly_the_two_candidate_urls_and_appear_once_each(self):
        assert MD.URL_DATASET_OHLC == "https://data.gov.tw/dataset/11755"
        text = MD.source_credit_ohlc(AS_OF)
        assert text.count(MD.URL_DATASET_OHLC) == 1 and text.count(MD.URL_LICENSE) == 1
        assert re.findall(r"https?://[^\s）（｜]+", text) == [MD.URL_DATASET_OHLC, MD.URL_LICENSE]

    def test_11755_credit_has_no_year_version_engineering_id_or_realtime_wording(self):
        text = MD.SOURCE_CREDIT_OHLC_FMT
        assert re.findall(r"20[0-9]{2}", text) == []                       # 格式字串本身不含任何年份（資料日由列填入；上架日 2017／詮釋更新日 2024 都不寫）
        for bad in ("年版", "版本", "v1", "V1", "修訂", "即時", "最新", "更新", "FMTQIK", "MI_5MINS", "OpenAPI", "取得時間", "抓取時間", "11672"):
            assert bad not in text, bad
        assert text.count("第1版") == 1 and "OGDL 第1版" in text

    def test_the_two_credits_are_separate_constants_and_11672_is_untouched(self):
        assert MD.SOURCE_CREDIT_FMT != MD.SOURCE_CREDIT_OHLC_FMT
        assert MD.source_credit(AS_OF) == self.CREDIT_2026_12_01 and "11755" not in MD.source_credit(AS_OF)
        assert "11672" not in MD.source_credit_ohlc(AS_OF)
        assert MD.URL_DATASET == "https://data.gov.tw/dataset/11672"

    def test_state_texts_reuse_existing_constants(self):
        assert MD.TEXT_STATE_MISSING == "⬜ 資料未備"
        assert MD.TEXT_STATE_FAILED == "讀取失敗" == CHIP_TEXT[QuoteViewState.FETCH_FAILED]
        assert MD.TEXT_STATE_UNDETERMINABLE == "⬜ 無法判定"

    def test_flag_name_contains_neither_existing_local_lookup_flag(self):
        assert MD.ENV_FLAG_OFFICIAL_MARKET_DAY == "UI2_OFFICIAL_MARKET_DAY"
        for banned in ("UI2_LOCAL_OHLCV_DIR", "UI2_LOCAL_FINMIND", "run_local_lookup", "stock_local_lookup_service"):
            assert banned not in MD.ENV_FLAG_OFFICIAL_MARKET_DAY
            assert banned not in (ROOT / "shared/ui2_contract/official_market_day.py").read_text(encoding="utf-8")

    def test_no_forbidden_word_in_any_visible_constant(self):
        texts = [v for k, v in vars(MD).items() if k.startswith("TEXT_") and isinstance(v, str)] + [MD.SOURCE_CREDIT_FMT, MD.SOURCE_CREDIT_OHLC_FMT]
        for t in texts:
            for bad in ("即時", "最新", "已更新", "正常", "建議", "買", "賣", "漲幅", "跌幅", "前日", "走勢圖"):
                assert bad not in t, (t, bad)
        assert "更新" not in MD.TEXT_BUTTON_LABEL
        # 成交量／成交金額字樣：只允許出現在**客戶核准的那一句**（P 線框「僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。」）
        for t in texts:
            rest = t.replace(MD.TEXT_SCOPE_NOTE, "")
            for bad in ("成交量", "成交金額", "成交股數", "成交筆數"):
                assert bad not in rest, (t, bad)

    def test_change_label_has_no_up_or_down_word_beyond_the_approved_label(self):
        assert MD.TEXT_CHANGE_LABEL == "漲跌點數"                                        # 唯一含「漲」「跌」的核准標籤（官方欄位中文名）
        for t in (MD.TEXT_CHANGE_SUFFIX, MD.TEXT_CLOSE_LABEL, MD.TEXT_BLOCK_TITLE, MD.TEXT_UNAVAILABLE, MD.TEXT_BUTTON_LABEL, MD.TEXT_SCOPE_NOTE):
            assert "漲" not in t and "跌" not in t


# ═════════════════════ 數值格式 ═════════════════════
class TestPointsFormat:
    """`format_points`（R23.168 裁示）：千分位＋補零到至少 2 位小數；**不四捨五入、不截斷**；含指數或有效位數 >15＝fail closed；符號照給、不補猜「+」。"""

    @pytest.mark.parametrize("value,text", [
        (21000.5, "21,000.50"), (0.0, "0.00"), (-123.45, "-123.45"), (123.45, "123.45"), (5, "5.00"), (-5, "-5.00"), (0, "0.00"),
        (1234567.891, "1,234,567.891"),                                   # 3 位小數：完整顯示，不得截成 .89
        (21000.125, "21,000.125"), (-0.004, "-0.004"), (0.001, "0.001"), (0.0001, "0.0001"),     # 極小值：不得被四捨五入成 0.00
        (-0.0001, "-0.0001"), (123456789012.345, "123,456,789,012.345"), (999.995, "999.995"), (0.5, "0.50"), (100, "100.00"),
        (1000, "1,000.00"), (-1234567.5, "-1,234,567.50"), (123456789012345, "123,456,789,012,345.00"),          # 恰 15 位有效數字：允許
        (12345678901234.5, "12,345,678,901,234.50"),
    ])
    def test_values(self, value, text):
        assert MD.format_points(value) == text

    def test_negative_zero_keeps_its_sign_and_positive_zero_has_none(self):
        assert MD.format_points(-0.0) == "-0.00"                            # 不改符號（官方若寫「-0.00」，L1 解析成 -0.0；不得靜默改成 0.00）
        assert MD.format_points(0.0) == "0.00" and MD.format_points(0) == "0.00"

    @pytest.mark.parametrize("value", [1e-7, -1e-7, 1e-05, 5e-324, 1e16, -2.5e15 * 10, 1.5e300, 1e22])
    def test_exponent_notation_fails_closed(self, value):
        with pytest.raises(ValueError):
            MD.format_points(value)

    @pytest.mark.parametrize("value", [0.30000000000000004, 1 / 3, 3.141592653589793, 123456789012345.5, 21000.123456789012, 2 ** 53 + 1,
                                       10 ** 20, -(10 ** 16), 1234567890.123456789, 0.1 + 0.7])
    def test_more_than_15_significant_digits_fails_closed(self, value):
        with pytest.raises(ValueError):
            MD.format_points(value)

    def test_exactly_15_significant_digits_is_the_boundary(self):
        assert MD.format_points(123456789.123456) == "123,456,789.123456"        # 15 位：可顯示
        with pytest.raises(ValueError):
            MD.format_points(1234567890.123456)                                    # 16 位：fail closed

    @pytest.mark.parametrize("value", [21000.5, 21000.125, 1234567.891, 0.001, 0.0001, -0.004, 999.995, 12345.678901, 123456789.123456, -987654.321,
                                       0.1, 0.2, 21000.0, 1.0, 123456789012345])
    def test_the_displayed_digits_round_trip_to_the_same_number(self, value):
        """顯示字串去掉千分位後轉回數值＝輸入值（沒有任何位數被改掉）；至少 2 位小數。"""
        out = MD.format_points(value)
        assert float(out.replace(",", "")) == value
        assert len(out.rsplit(".", 1)[1]) >= 2

    def test_never_rounds_to_two_decimals(self):
        for v, kept in ((21000.126, "21,000.126"), (21000.124, "21,000.124"), (0.005, "0.005"), (0.015, "0.015"), (-0.999, "-0.999"),
                        (20999.999, "20,999.999"), (-123.456, "-123.456")):
            assert MD.format_points(v) == kept

    def test_thousands_grouping_is_exact(self):
        for v, want in ((999.0, "999.00"), (1000.0, "1,000.00"), (12345.6, "12,345.60"), (1234567.0, "1,234,567.00"), (-1234567.5, "-1,234,567.50")):
            assert MD.format_points(v) == want

    def test_no_plus_sign_is_ever_invented(self):
        for v in (1.5, 55.12, 0.01, 1000.0):
            assert not MD.format_points(v).startswith("+") and "+" not in MD.format_points(v)

    def test_negative_sign_is_kept_and_positive_gets_no_plus_or_arrow_or_color_word(self):
        assert MD.format_points(-1.5).startswith("-")
        for v in (1.5, -1.5):
            out = MD.format_points(v)
            assert "+" not in out and "▲" not in out and "▼" not in out and "漲" not in out and "跌" not in out

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), True, False, None, "1.0", b"1", [1]])
    def test_rejects_non_numbers_never_zero(self, bad):
        with pytest.raises(ValueError):
            MD.format_points(bad)

    @pytest.mark.parametrize("value,expected", [(21000.5, True), (MD.CLOSE_DISPLAY_MIN, True), (MD.CLOSE_DISPLAY_MAX, True),
                                                (MD.CLOSE_DISPLAY_MIN / 2, False), (MD.CLOSE_DISPLAY_MAX + 1, False), (0, False), (-1, False),
                                                (float("nan"), False), (float("inf"), False), (True, False), (None, False), ("21000", False)])
    def test_close_display_range(self, value, expected):
        assert MD.close_in_display_range(value) is expected


class TestPointsFormatWithRawText:
    """R23.172 N-B6：有字串值（`raw_text`）時，顯示以 `Decimal(raw_text)` 為準，能證明沒有丟位數；O 的反例必須 fail closed。
    ⚠️ 官方帶前導「+」時顯示去掉「+」（不補猜、不聲稱保留官方字元）。"""

    @pytest.mark.parametrize("raw,value,text", [
        ("21000.50", 21000.5, "21,000.50"), ("21000.500", 21000.5, "21,000.500"), ("0", 0.0, "0.00"), ("-0.0", -0.0, "-0.00"),
        ("+270.5", 270.5, "270.50"), ("-10", -10.0, "-10.00"), ("123456789012.345", 123456789012.345, "123,456,789,012.345"),
        ("007.5", 7.5, "7.50"), ("5", 5, "5.00"),
    ])
    def test_values_follow_the_string(self, raw, value, text):
        assert MD.format_points(value, raw_text=raw) == text

    @pytest.mark.parametrize("raw", ["21000.5000000000000001", "12.0000000000000004", "1234567890123.456", "0.1234567890123456"])
    def test_o_counterexamples_and_sixteen_digits_fail_closed(self, raw):
        with pytest.raises(ValueError):
            MD.format_points(float(raw), raw_text=raw)

    @pytest.mark.parametrize("raw", ["", " 1", "1 ", "1e3", "1E3", "１２", "1,000.5", ".5", "5.", "+", "-", "++1", "1.2.3", "NaN", "inf", "0x10", None.__class__])
    def test_malformed_strings_fail_closed(self, raw):
        with pytest.raises(ValueError):
            MD.format_points(1.0, raw_text=raw)

    @pytest.mark.parametrize("value,raw", [(1000.0, "1e3"), (1000.0, "1E3"), (1000.0, "1E+3"), (1500.0, "1.5e3"), (1500.0, "1.5E3"),
                                           (0.00015, "1.5e-4"), (21000.5, "2.10005e4")])
    def test_exponent_strings_fail_closed_even_when_they_agree_with_the_number(self, value, raw):
        """QA M14：字串值與數值**一致**的指數寫法也必須拒絕（一致性檢查救不了它；只有格式檢查擋得住）——『raw 正則允許指數』的突變必須轉紅。"""
        from decimal import Decimal
        assert float(Decimal(raw)) == value                    # 前提：確實一致（否則本測試退化成一致性檢查的測試）
        with pytest.raises(ValueError):
            MD.format_points(value, raw_text=raw)

    def test_string_and_number_that_disagree_fail_closed(self):
        with pytest.raises(ValueError):
            MD.format_points(21001.5, raw_text="21000.5")
        with pytest.raises(ValueError):
            MD.format_points(-5.0, raw_text="5")                            # 符號不一致

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, None, "1"])
    def test_a_bad_numeric_value_still_fails_closed(self, bad):
        with pytest.raises(ValueError):
            MD.format_points(bad, raw_text="1")

    def test_no_plus_is_invented_and_the_plus_of_the_string_is_not_kept(self):
        assert MD.format_points(270.5, raw_text="+270.5") == MD.format_points(270.5, raw_text="270.5") == "270.50"

    def test_the_float_only_path_is_unchanged_and_documented_as_unable_to_prove(self):
        assert MD.format_points(21000.5) == "21,000.50"
        doc = MD.format_points.__doc__
        assert "只能證明" in doc and "不能" in doc and "官方字串" in doc
        assert ("值可證" + "未被改動") not in doc and ("逐字" + "原字串") not in doc            # 過強說法不得回來（片段相接，避免本檔自己命中）



# ═════════════════════ VM 不變量 ═════════════════════
class TestVmInvariants:
    def test_ok(self):
        vm = ok_vm()
        assert vm.has_value and vm.status_text is None and vm.stale_days is None

    def test_stale_shows_values_plus_existing_stale_text(self):
        vm = ok_vm(state=FieldState.STALE, stale_days=9)
        assert vm.has_value and vm.status_text == "⚠ 過期 9 天"

    @pytest.mark.parametrize("state,text", [(FieldState.MISSING, "⬜ 資料未備"), (FieldState.UNAVAILABLE, "讀取失敗"),
                                            (JudgementState.UNDETERMINABLE, "⬜ 無法判定")])
    def test_value_less_states_carry_no_number_and_fixed_text(self, state, text):
        vm = MD.OfficialMarketDayVM(state=state)
        assert not vm.has_value and vm.status_text == text
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text, vm.source_text, vm.stale_days) == (None,) * 6

    @pytest.mark.parametrize("state", [FieldState.MISSING, FieldState.UNAVAILABLE, JudgementState.UNDETERMINABLE])
    @pytest.mark.parametrize("field", ["close_text", "change_text", "as_of", "fetched_at_text", "source_text"])
    def test_value_less_state_with_any_value_is_rejected(self, state, field):
        with pytest.raises(ValueError):
            MD.OfficialMarketDayVM(state=state, **{field: "0"})
        with pytest.raises(ValueError):
            MD.OfficialMarketDayVM(state=state, stale_days=3)

    @pytest.mark.parametrize("field", ["close_text", "change_text", "as_of", "fetched_at_text", "source_text"])
    @pytest.mark.parametrize("bad", [None, ""])
    def test_value_state_missing_any_field_is_rejected_never_zero_filled(self, field, bad):
        with pytest.raises(ValueError):
            ok_vm(**{field: bad})

    def test_bad_formats_rejected(self):
        for kw in ({"as_of": "2026/12/01"}, {"as_of": "20261201"}, {"fetched_at_text": "2026-12-02 21:56"},
                   {"fetched_at_text": "發布時間 2026-12-02 21:56（台北時間）"}, {"source_text": "證交所"},
                   {"source_text": MD.source_credit("2026-11-30")}):                  # 顯名的資料日必須等於 as_of
            with pytest.raises(ValueError):
                ok_vm(**kw)

    def test_stale_requires_nonnegative_int_and_ok_forbids_it(self):
        for bad in (None, -1, 2.5, True, "9"):
            with pytest.raises(ValueError):
                ok_vm(state=FieldState.STALE, stale_days=bad)
        with pytest.raises(ValueError):
            ok_vm(stale_days=3)

    @pytest.mark.parametrize("state", [FieldState.NOT_EVALUATED, "ok", None, 1])
    def test_unknown_state_rejected(self, state):
        with pytest.raises((ValueError, TypeError)):
            MD.OfficialMarketDayVM(state=state)

    def test_vm_has_no_volume_value_or_transaction_field_and_is_frozen(self):
        names = {f.name for f in dataclasses.fields(MD.OfficialMarketDayVM)}
        # O-1b（r19 c7396754377）：新增獨立的開高低收欄位組（精確集合；仍**沒有**任何成交量／成交金額／筆數／漲跌幅／前日欄位）
        assert names == {"state", "close_text", "change_text", "as_of", "fetched_at_text", "source_text", "stale_days",
                         "ohlc_state", "open_text", "high_text", "low_text", "ohlc_source_text"}
        for n in names:
            assert not any(w in n for w in ("volume", "value", "trade", "transaction", "amount", "qty", "shares", "pct", "ratio", "prev", "turnover"))
        with pytest.raises(dataclasses.FrozenInstanceError):
            ok_vm().close_text = "1"                                                  # type: ignore[misc]


def ohlc_vm(**kw):
    base = dict(ohlc_state=FieldState.OK, open_text="20,900.10", high_text="21,100.00", low_text="20,800.00",
                ohlc_source_text=MD.source_credit_ohlc(AS_OF))
    base.update(kw)
    return ok_vm(**base)


class TestOhlcSubStateInvariants:
    """O-1b：開高低收是**獨立欄位組**——預設 fail closed（UNDETERMINABLE、四欄 None）；對帳失敗不破壞收盤欄；有值必須四欄齊備且顯名資料日一致；缺值不補 0。"""

    def test_default_is_undeterminable_with_no_numbers_and_leaves_the_close_columns_intact(self):
        vm = ok_vm()
        assert vm.ohlc_state is JudgementState.UNDETERMINABLE
        assert (vm.open_text, vm.high_text, vm.low_text, vm.ohlc_source_text) == (None,) * 4
        assert vm.has_value and vm.close_text == "21,000.50" and vm.change_text == "-123.45" and vm.source_text == MD.source_credit(AS_OF)

    def test_ok_ohlc_carries_all_four_fields_and_the_close_columns_are_unchanged(self):
        vm = ohlc_vm()
        assert vm.ohlc_state is FieldState.OK and (vm.open_text, vm.high_text, vm.low_text) == ("20,900.10", "21,100.00", "20,800.00")
        assert vm.close_text == ok_vm().close_text and vm.source_text == ok_vm().source_text and vm.status_text is None

    def test_ohlc_works_with_a_stale_close_too(self):
        vm = ohlc_vm(state=FieldState.STALE, stale_days=9)
        assert vm.ohlc_state is FieldState.OK and vm.status_text == "⚠ 過期 9 天"

    @pytest.mark.parametrize("field", ["open_text", "high_text", "low_text", "ohlc_source_text"])
    @pytest.mark.parametrize("bad", [None, ""])
    def test_ok_ohlc_missing_any_field_is_rejected_never_zero_filled(self, field, bad):
        with pytest.raises(ValueError):
            ohlc_vm(**{field: bad})

    @pytest.mark.parametrize("field,val", [("open_text", "0"), ("high_text", "0.00"), ("low_text", "1"), ("ohlc_source_text", "x")])
    def test_undeterminable_ohlc_with_any_value_is_rejected(self, field, val):
        with pytest.raises(ValueError):
            ok_vm(**{field: val})                                                            # ohlc_state 預設 UNDETERMINABLE

    def test_ohlc_credit_must_be_the_candidate_credit_of_the_same_data_date(self):
        for bad in (MD.source_credit(AS_OF), MD.source_credit_ohlc("2026-11-30"), "證交所", MD.source_credit_ohlc(AS_OF) + "x"):
            with pytest.raises(ValueError):
                ohlc_vm(ohlc_source_text=bad)

    @pytest.mark.parametrize("state", [FieldState.MISSING, FieldState.UNAVAILABLE, JudgementState.UNDETERMINABLE])
    def test_a_close_without_value_can_never_carry_ohlc(self, state):
        with pytest.raises(ValueError):
            MD.OfficialMarketDayVM(state=state, ohlc_state=FieldState.OK, open_text="1", high_text="2", low_text="0.5",
                                   ohlc_source_text=MD.source_credit_ohlc(AS_OF))
        vm = MD.OfficialMarketDayVM(state=state)
        assert vm.ohlc_state is JudgementState.UNDETERMINABLE and vm.open_text is None

    @pytest.mark.parametrize("bad", [FieldState.MISSING, FieldState.UNAVAILABLE, FieldState.STALE, FieldState.NOT_EVALUATED, "ok", None, 1])
    def test_ohlc_state_only_ok_or_undeterminable(self, bad):
        with pytest.raises((ValueError, TypeError)):
            ok_vm(ohlc_state=bad)

    def test_an_undeterminable_ohlc_does_not_change_status_text_of_the_close(self):
        assert ok_vm().status_text is None and ok_vm(state=FieldState.STALE, stale_days=2).status_text == "⚠ 過期 2 天"


# ═════════════════════ 請求／回應 ═════════════════════
class TestRequestResponse:
    def test_request(self):
        for op in MD.OPS:
            assert MD.MarketDayRequest(op=op, proof=PROOF).op == op
        for bad in ("list", "query", "", None, "READ"):
            with pytest.raises(ValueError):
                MD.MarketDayRequest(op=bad, proof=PROOF)
        with pytest.raises(TypeError):
            MD.MarketDayRequest(op="read", proof={"bind_address": "127.0.0.1"})        # type: ignore[arg-type]

    def test_probe_ok_has_no_vm_and_read_ok_requires_vm(self):
        assert MD.MarketDayResponse(op="probe", ok=True).vm is None
        with pytest.raises(ValueError):
            MD.MarketDayResponse(op="probe", ok=True, vm=ok_vm())                       # probe 尚未取數
        with pytest.raises(ValueError):
            MD.MarketDayResponse(op="read", ok=True)
        assert MD.MarketDayResponse(op="read", ok=True, vm=ok_vm()).vm.has_value

    @pytest.mark.parametrize("op", MD.OPS)
    def test_failure_needs_an_approved_gate_code_and_no_vm(self, op):
        for code in MD.GATE_REASON_CODES:
            assert MD.MarketDayResponse(op=op, ok=False, reason_code=code).vm is None
        for bad in (None, "", "fetch_failed", "file_invalid"):
            with pytest.raises(ValueError):
                MD.MarketDayResponse(op=op, ok=False, reason_code=bad)
        with pytest.raises(ValueError):
            MD.MarketDayResponse(op=op, ok=False, reason_code=MD.REASON_NOT_ENABLED, vm=MD.OfficialMarketDayVM(state=FieldState.MISSING))
        with pytest.raises(ValueError):
            MD.MarketDayResponse(op=op, ok=True, reason_code=MD.REASON_NOT_ENABLED)

    def test_ok_must_be_a_real_bool(self):
        with pytest.raises(TypeError):
            MD.MarketDayResponse(op="probe", ok=1)                                       # type: ignore[arg-type]


class TestPurityOfTheContractFile:
    def test_file_is_utf8_and_has_no_io_clock_or_streamlit(self):
        text = (ROOT / "shared/ui2_contract/official_market_day.py").read_text(encoding="utf-8")
        for bad in ("import streamlit", "import requests", "import os", "import time", "import datetime", "open(", ".now(", ".today("):
            assert bad not in text, bad

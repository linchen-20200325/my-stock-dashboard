"""tests/test_market_day_html.py — `src/ui2/components/html.py::market_day_html`（O-1a「大盤當日資料」L5 純呈現）。

⚠️ 所有數字皆為**合成、非官方真資料**。純字串測試：無 streamlit、無 I/O、無網路。
重點：逐字文案、只重用既有常駐 CSS class（不新增 class／inline style／色／圖示／chip／按鈕）、無禁字、無成交量／金額、缺值／失敗固定句不補 0。
"""
from __future__ import annotations

import ast
import dataclasses
import re
from html import unescape
from pathlib import Path

import pytest

from shared.ui2_contract import market_day as md
from src.ui2.components import html as H
from src.ui2.components.html import market_day_html
from src.ui2.shell import css as shell_css

ROOT = Path(__file__).resolve().parent.parent
FETCHED = "抓取時間 2026-12-01 14:30（台北時間）"


def ok(**kw):
    base = dict(close_points=20123.45, change_points=-30.25, as_of="2026-12-01", fetched_at_text=FETCHED)
    base.update(kw)
    return md.build_ok_vm(**base)


ALL_VMS = [("ok", ok()), ("ok_pos", ok(change_points=50.25)), ("ok_zero", ok(change_points=0)), ("ok_memo", ok(from_memo=True)),
           ("not_read", md.build_not_read_vm())] + [(r, md.build_non_ok_vm(r)) for r in md.ALL_REASONS] + [
    (f"{r}_cooldown", md.build_non_ok_vm(r, cooldown=True)) for r in md.COOLDOWN_TABLE]


def visible(h: str) -> str:
    return unescape(re.sub(r"<[^>]+>", "\n", h))


def lines(h: str) -> list[str]:
    return [x.strip() for x in visible(h).splitlines() if x.strip()]


class TestExactCopyAndLayout:
    def test_ok_block_text_in_wireframe_order(self):
        assert lines(market_day_html(ok())) == [
            "大盤當日資料（證交所開放資料，僅本機單次讀取）",
            "收盤指數", "20,123.45 點", "漲跌點數", "-30.25 點", "（官方原值）",
            "資料日 2026-12-01", "抓取時間 2026-12-01 14:30（台北時間）",
            "來源：臺灣證券交易所開放資料（FMTQIK）｜OGDL 第1版",
            "僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。"]

    def test_positive_change_keeps_plus_and_zero_has_no_sign(self):
        assert "+50.25 點" in lines(market_day_html(ok(change_points=50.25)))
        assert "0.00 點" in lines(market_day_html(ok(change_points=0)))

    def test_memo_block_adds_the_memo_note_and_keeps_the_original_fetch_time(self):
        out = lines(market_day_html(ok(from_memo=True)))
        assert md.MEMO_NOTE in out and FETCHED in out
        assert out.index(md.MEMO_NOTE) > out.index(md.MARKET_DAY_SOURCE_TEXT)
        assert 'data-ui2-market-day-memo="1"' in market_day_html(ok(from_memo=True))
        assert 'data-ui2-market-day-memo="0"' in market_day_html(ok())

    def test_not_read_shows_title_notice_and_scope_only(self):
        assert lines(market_day_html(md.build_not_read_vm())) == [md.MARKET_DAY_TITLE, "尚未讀取", md.MARKET_DAY_SCOPE_TEXT]

    @pytest.mark.parametrize("reason", list(md.ALL_REASONS))
    def test_non_ok_states_show_title_fixed_sentence_and_scope_only(self, reason):
        assert lines(market_day_html(md.build_non_ok_vm(reason))) == [md.MARKET_DAY_TITLE, md.REASON_TABLE[reason][1], md.MARKET_DAY_SCOPE_TEXT]

    def test_missing_and_failed_sentences_are_the_approved_ones(self):
        assert "⬜ 資料未備" in lines(market_day_html(md.build_non_ok_vm("no_data")))
        assert "讀取失敗" in lines(market_day_html(md.build_non_ok_vm("fetch_error")))

    def test_state_is_exposed_as_a_data_attribute_not_as_color(self):
        for _n, vm in ALL_VMS:
            assert f'data-ui2-market-day-state="{vm.state.value}"' in market_day_html(vm)

    def test_button_is_not_part_of_the_html_only_its_label_constant_exists(self):
        for _n, vm in ALL_VMS:
            h = market_day_html(vm)
            assert vm.button_label == "讀取一次大盤資料" and vm.button_label not in visible(h)
            assert not re.search(r"<(button|input|form|a|select|textarea)\b", h)


class TestOnlyExistingClassesNoStyleNoDecoration:
    def _always_on_css_classes(self) -> set[str]:
        return set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", shell_css.CSS))

    def test_classes_are_a_subset_of_the_always_on_css(self):
        known = self._always_on_css_classes()
        used: set[str] = set()
        for _n, vm in ALL_VMS:
            for m in re.findall(r'class="([^"]*)"', market_day_html(vm)):
                used |= set(m.split())
        assert used == {"ui2-card", "ui2-row__detail", "ui2-row__body", "ui2-row__label", "ui2-row__value"}
        assert used <= known, used - known

    def test_does_not_depend_on_the_opt_in_local_lookup_style(self):
        opt_in_only = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", H.LOCAL_LOOKUP_RESULT_CSS)) - self._always_on_css_classes()
        for _n, vm in ALL_VMS:
            used = set(c for m in re.findall(r'class="([^"]*)"', market_day_html(vm)) for c in m.split())
            assert not used & opt_in_only

    @pytest.mark.parametrize("name,vm", ALL_VMS)
    def test_no_inline_style_color_icon_chip_or_media(self, name, vm):
        h = market_day_html(vm)
        for bad in ("style=", "<style", "<svg", "<img", "<canvas", "<script", "<iframe", "<link", "chip", "ui2-chip", "background", "color:", "#"):
            assert bad not in h, bad
        assert not re.search(r"[\U0001F300-\U0001FAFF☀-➿]", visible(h).replace("⬜", ""))   # 無 emoji／圖示（⬜ 是既有字樣前綴）

    def test_single_line_output(self):
        for _n, vm in ALL_VMS:
            assert "\n" not in market_day_html(vm)

    def test_html_is_escaped(self):
        vm = ok()
        object.__setattr__(vm, "close_text", "<script>alert(1)</script>")
        object.__setattr__(vm, "notice", '"><img src=x onerror=1>')
        h = market_day_html(vm)
        assert "<script>" not in h and "<img" not in h and "&lt;script&gt;" in h and "&quot;" in h


class TestForbiddenWordingAndNoVolume:
    @pytest.mark.parametrize("name,vm", ALL_VMS)
    def test_no_realtime_latest_updated_normal_or_direction_words(self, name, vm):
        text = visible(market_day_html(vm)).replace(md.LABEL_CHANGE, "")          # 「漲跌點數」是核准欄名，唯一例外
        for w in ("即時", "最新", "更新", "已更新", "正常", "剛取得", "漲", "跌", "上漲", "下跌", "實時", "盤中", "連線正常"):
            assert w not in text, (name, w)

    @pytest.mark.parametrize("name,vm", ALL_VMS)
    def test_no_engineering_vocabulary(self, name, vm):
        from tests.test_ui2_p1_human_text import hits_in
        assert hits_in(visible(market_day_html(vm))) == [], name

    @pytest.mark.parametrize("name,vm", ALL_VMS)
    def test_no_volume_or_amount_wording_except_the_one_scope_sentence(self, name, vm):
        text = visible(market_day_html(vm)).replace(md.MARKET_DAY_SCOPE_TEXT, "")
        for w in ("成交量", "成交金額", "成交筆數", "股", "億", "元", "筆", "volume", "Volume"):
            assert w not in text, (name, w)

    def test_no_second_number_beyond_the_two_official_values(self):
        h = visible(market_day_html(ok()))
        nums = re.findall(r"[+-]?\d[\d,]*\.\d+", h)
        assert nums == ["20,123.45", "-30.25"], nums

    @pytest.mark.parametrize("name,vm", [(n, v) for n, v in ALL_VMS if v.state is not md.MarketDayState.OK])
    def test_non_ok_states_show_no_digit_at_all(self, name, vm):
        assert not re.search(r"\d", visible(market_day_html(vm))), name

    def test_missing_is_never_rendered_as_zero(self):
        for r in ("no_data", "invalid_data", "fetch_error"):
            text = visible(market_day_html(md.build_non_ok_vm(r)))
            assert "0.00" not in text and "0 點" not in text


class TestSourceOfTruthAndPurity:
    def test_function_source_has_no_style_no_new_class_and_only_takes_the_vm(self):
        src = (ROOT / "src/ui2/components/html.py").read_text(encoding="utf-8")
        fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "market_day_html")
        body = ast.unparse(fn)
        for bad in ("style=", "<style", "<button", "<svg", "chip_html", "neutral_chip_html", "status_chip_html", "tone", "ChipTone"):
            assert bad not in body, bad
        classes = set(re.findall(r"ui2-[a-z0-9_-]+", re.sub(r"data-ui2-[a-z0-9_-]+", "", body)))   # 去掉 data-ui2-* 屬性名，只留 class
        assert classes == {"ui2-card", "ui2-row__detail", "ui2-row__body", "ui2-row__label", "ui2-row__value"}, classes
        assert [a.arg for a in fn.args.args] == ["vm"] and not fn.args.kwonlyargs

    def test_html_module_imports_only_the_l0_contract_for_this_block(self):
        src = (ROOT / "src/ui2/components/html.py").read_text(encoding="utf-8")
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.ImportFrom) and "market_day" in (n.module or ""):
                assert n.module == "shared.ui2_contract.market_day" and n.level == 0

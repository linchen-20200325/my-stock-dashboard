"""本機查詢結果卡「研究證據」區（L5 渲染；R23.95 U1 第二段）的離線測試。

`src/ui2/components/html.py::local_lookup_result_html` 在 `vm.research_evidence` 非 None 時多畫一個證據區；為 None 時輸出與加入前**逐位元相同**
（以加入前版本的 sha256 釘住）。L5 只吃 VM 的顯示字串與 tone：不 import adapter／證據模組／L3、不讀 session、不存任何東西。
合成資料；VM 與證據由 `tests/test_local_lookup_evidence_vm.world`（與 L3 `_assemble` 同流程）組出。
"""
from __future__ import annotations

import ast
import hashlib
import html as pyhtml
import pathlib
import re

import pytest

from shared.ui2_contract import stock_research_evidence as E
from shared.ui2_contract.local_lookup_result import (
    LocalLookupEvidenceSection, TEXT_EVID_SESSION_ONLY_UI, TEXT_MISSING, with_research_evidence,
)
from shared.ui2_contract.quote_view import TEXT_FETCHED_AT_UNKNOWN
from shared.ui2_contract.tones import ChipTone
from src.ui2.components import html as H
from tests.test_local_lookup_evidence_vm import world
from tests.test_ui2_guards import check_capability_marker_scope
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB, hits_in

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML_SRC = pathlib.Path(H.__file__)
NEEDLE = "SECRET_NEEDLE_9X /home/u/x.csv"

#: 加入證據區「之前」的 `local_lookup_result_html` 輸出（無證據 VM）的 sha256；由加入前的 html.py 在同一組合成輸入上產生。
BASELINE_SHA256 = {
    (30, 1): "4774a7fd2ae3d3ac7f3dab3381940565135e0c0c9db77eb38fa4e734c965f536",
    (30, None): "4a8714bfc3135ef6f117a60975c4791a84b5f7df195d61b5639068334afd0162",
    (30, 20): "4a8714bfc3135ef6f117a60975c4791a84b5f7df195d61b5639068334afd0162",
    (5, 1): "b763104775760484bbfb42f3ec351a0aea585d0b4746c959ffd8ae8072aec381",
}


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def card(n=30, days=1, **kw):
    v, ev, _ = world(n, days=days, **kw)
    return v, ev, with_research_evidence(v, ev)


def render(n=30, days=1, **kw) -> str:
    return H.local_lookup_result_html(card(n, days, **kw)[2])


def evid_block(h: str) -> str:
    i = h.index('data-ll-block="evidence"')
    j = h.index('<div class="ui2-ll__research"')
    return h[i:j]


def visible(h: str) -> str:
    return pyhtml.unescape(re.sub(r"<[^>]*>", " ", h))


def section(**over) -> LocalLookupEvidenceSection:
    base = dict(title="研究證據", source_text="來源 本機匯入（使用者聲明）", as_of_text="資料日 2026-06-30", fetched_at_text=TEXT_FETCHED_AT_UNKNOWN,
                freshness_label="新鮮度", freshness_text="資料日在規則內", freshness_tone=ChipTone.NEUTRAL_INFO,
                limitations_label="限制", limitations=("限制一",), session_text="僅供本次查詢使用。")
    base.update(over)
    return LocalLookupEvidenceSection(**base)


# ════════════════════════════════════════════════════════════════════
# 1. 無證據＝輸出逐位元不變
# ════════════════════════════════════════════════════════════════════
class TestNoEvidenceBytesIdentical:
    @pytest.mark.parametrize("key", list(BASELINE_SHA256))
    def test_output_matches_the_pre_change_bytes(self, key):
        n, days = key
        v, _, _ = world(n, days=days)
        assert v.research_evidence is None
        assert sha(H.local_lookup_result_html(v)) == BASELINE_SHA256[key]

    @pytest.mark.parametrize("key", list(BASELINE_SHA256))
    def test_passing_none_through_the_helper_does_not_change_bytes(self, key):
        n, days = key
        v, _, _ = world(n, days=days)
        assert sha(H.local_lookup_result_html(with_research_evidence(v, None))) == BASELINE_SHA256[key]

    def test_no_evidence_marker_or_title_appears_without_evidence(self):
        v, _, _ = world()
        h = H.local_lookup_result_html(v)
        for needle in ("data-ll-block=\"evidence\"", "ui2-ll__evid", "data-ll-evid", "研究證據", "新鮮度", "限制"):
            assert needle not in h, needle

    def test_hand_built_section_renders_as_a_single_line_block(self):
        # L5 對手工塞入的區塊照畫（不替 VM 做第二次判斷）；只確認不崩潰且為單行
        import dataclasses
        v, _, _ = world()
        h = H.local_lookup_result_html(dataclasses.replace(v, research_evidence=section()))
        assert "\n" not in h and 'data-ll-block="evidence"' in h


# ════════════════════════════════════════════════════════════════════
# 2. 有證據：內容與位置
# ════════════════════════════════════════════════════════════════════
class TestEvidenceBlockContent:
    def test_block_exists_once_with_title_source_asof_fetched_at(self):
        h = render()
        assert h.count('data-ll-block="evidence"') == 1
        b = evid_block(h)
        for field in ("title", "source", "as_of", "fetched_at", "freshness", "limitations_label", "query_only"):
            assert f'data-ll-evid-field="{field}"' in b, field
        assert "研究證據" in b and TEXT_FETCHED_AT_UNKNOWN in b and "資料日 2026-06-30" in b and "來源 本機匯入" in b
        assert "\n" not in h

    def test_evidence_is_before_the_research_explanation_in_dom_order(self):
        h = render()
        assert h.index('data-ll-block="evidence"') < h.index('data-ll-field="research"')
        assert h.index('data-ll-block="indicators"') < h.index('data-ll-block="evidence"')           # 欄位區之後
        assert "尚未啟用" in h[h.index('data-ll-field="research"'):]
        assert "尚未啟用" not in evid_block(h)                                                        # 證據區不含「研究解釋：尚未啟用」

    def test_evidence_block_is_a_separate_element_not_inside_the_research_div(self):
        h = render()
        b_end = h.index('data-ll-field="research"')
        assert h[:b_end].count("<div") > 0
        assert 'data-ll-field="research"' not in evid_block(h)

    def test_no_rsi_overheat_counter_evidence_or_rule_rows_are_added(self):
        h = render()
        for needle in ("反證", "正式規則", "評分", "建議", "買進", "賣出"):
            assert needle not in evid_block(h), needle

    def test_existing_card_regions_are_still_present_and_in_the_original_order(self):
        h = render()
        order = [h.index(f'data-ll-block="{k}"') for k in ("price", "ohlcv", "source", "indicators", "evidence")]
        assert order == sorted(order)

    def test_classes_are_reused_and_no_new_inline_style_or_css_hook(self):
        b = evid_block(render())
        assert "style=" not in b
        classes = set(re.findall(r'class="([^"]+)"', b))
        assert classes <= {"ui2-ll__secondary", "ui2-ll__note", "ui2-ll__block ui2-ll__evid"}, classes


# ════════════════════════════════════════════════════════════════════
# 3. 新鮮度三態
# ════════════════════════════════════════════════════════════════════
class TestFreshnessBranches:
    def test_fresh_within_rule(self):
        b = evid_block(render(30, 1))
        assert "新鮮度：資料日在規則內" in visible(b) and 'data-ll-tone="neutral_info"' in b
        assert "過期" not in visible(b)

    def test_stale_shows_days_with_warning_tone_and_text(self):
        b = evid_block(render(30, 20))
        assert "新鮮度：⚠ 過期 20 天" in visible(b) and 'data-ll-tone="warning"' in b

    def test_undeterminable_is_neither_normal_nor_stale(self):
        h = render(30, None)
        assert "新鮮度：⬜ 無法判定" in visible(evid_block(h))
        for w in ("資料正常", "資料過期", "資料日在規則內", "過期"):
            assert w not in visible(h), w

    @pytest.mark.parametrize("days", [None, -1])
    def test_undeterminable_cases_keep_prices_and_show_the_missing_fetched_at(self, days):
        v, _, w = card(30, days)
        h = H.local_lookup_result_html(w)
        assert v.close_text in h and TEXT_FETCHED_AT_UNKNOWN in evid_block(h)

    def test_the_three_branches_render_three_different_freshness_rows(self):
        rows = {re.search(r'data-ll-evid-field="freshness"[^>]*>([^<]*)<', evid_block(render(30, d))).group(1) for d in (1, 20, None)}
        assert len(rows) == 3


# ════════════════════════════════════════════════════════════════════
# 4. 缺值與原因、限制句、session 句
# ════════════════════════════════════════════════════════════════════
class TestMissingAndLimitations:
    def test_missing_cell_shows_plain_not_prepared_with_the_reason_in_the_limitations_and_never_zero(self):
        h = render(1, 1)
        for key in ("ma20", "ma240", "bias20", "vol_ratio5", "support", "resistance"):
            m = re.search(rf'data-ll-key="{key}" data-ll-missing="1"><span class="ui2-ll__k">[^<]*</span><span class="ui2-ll__v">([^<]*)</span>', h)
            assert m, key
            assert m.group(1) == TEXT_MISSING == "⬜ 資料未備", (key, m.group(1))                     # R23.102：格內無尾綴（與 main 原樣）
        assert "下列指標根數不足而無法計算：" in visible(evid_block(h))                                # 原因改列限制列，不得遺失
        assert not re.search(r'data-ll-missing="1"><span class="ui2-ll__k">[^<]*</span><span class="ui2-ll__v">0(\.0+)?%?<', h)

    def test_missing_cells_carry_no_inline_reason_and_the_reason_is_in_the_limitations(self):
        h = render(30, 1)
        assert "（根數不足）" not in h and "（原因未知）" not in h
        assert "下列指標根數不足而無法計算：MA60、MA120、MA240。" in visible(evid_block(h))
        ma20 = re.search(r'data-ll-key="ma20" data-ll-missing="(\d)"', h)
        assert ma20 and ma20.group(1) == "0"                                                         # 30 根日K：MA20 有值，不加原因

    def test_limitations_are_verbatim_and_each_appears_once(self):
        v, ev, w = card(30, 1)
        b = evid_block(H.local_lookup_result_html(w))
        shown = w.research_evidence.limitations
        notes = [pyhtml.unescape(x) for x in re.findall(r'data-ll-evid-note="1">([^<]*)<', b)]
        assert shown and notes == list(shown)                                                        # 順序與內容逐字同 VM
        txt = visible(b)
        for s in shown:
            assert txt.count(s) == 1, s
        for s in ev.limitations:
            if s != E.LIMITATION_SESSION_ONLY:
                assert s in txt

    def test_duplicate_limitations_in_the_section_are_rendered_as_given_not_re_deduped_in_l5(self):
        import dataclasses
        v, _, _ = world()
        sec = section(limitations=("甲", "甲"))
        b = evid_block(H.local_lookup_result_html(dataclasses.replace(v, research_evidence=sec)))
        assert b.count('data-ll-evid-note="1"') == 2

    def test_empty_limitations_hide_the_label_row(self):
        import dataclasses
        v, _, _ = world()
        b = evid_block(H.local_lookup_result_html(dataclasses.replace(v, research_evidence=section(limitations=()))))
        assert 'data-ll-evid-field="limitations_label"' not in b and 'data-ll-evid-note="1"' not in b

    def test_session_sentence_is_the_ui_candidate_and_canonical_english_one_is_absent(self):
        h = render()
        b = evid_block(h)
        assert TEXT_EVID_SESSION_ONLY_UI in b and E.LIMITATION_SESSION_ONLY not in h
        assert "session" not in h.lower()

    def test_visible_text_passes_the_engineering_vocabulary_guard(self):
        for n, d in ((1, 1), (5, 1), (30, 1), (30, 20), (30, None), (260, 1)):
            t = visible(render(n, d))
            assert hits_in(t) == [] and [w for w in ENGINEERING_VOCAB if w in t] == [], (n, d)


# ════════════════════════════════════════════════════════════════════
# 5. 跳脫與不外洩
# ════════════════════════════════════════════════════════════════════
class TestEscapingAndLeakage:
    NASTY = '<script>alert("x")</script> & \'q\' "dq"'

    @pytest.mark.parametrize("field", ["title", "source_text", "as_of_text", "fetched_at_text", "freshness_label", "freshness_text",
                                       "limitations_label", "session_text"])
    def test_every_string_field_is_html_escaped(self, field):
        import dataclasses
        v, _, _ = world()
        h = H.local_lookup_result_html(dataclasses.replace(v, research_evidence=section(**{field: self.NASTY})))
        assert "<script>" not in h and "alert(\"x\")" not in h
        assert pyhtml.escape(self.NASTY) in h

    def test_limitation_items_are_html_escaped(self):
        import dataclasses
        v, _, _ = world()
        h = H.local_lookup_result_html(dataclasses.replace(v, research_evidence=section(limitations=(self.NASTY,))))
        assert "<script>" not in h and pyhtml.escape(self.NASTY) in h

    def test_tone_value_cannot_break_out_of_the_attribute(self):
        import dataclasses

        class FakeTone:
            value = '"><script>x</script>'
        v, _, _ = world()
        h = H.local_lookup_result_html(dataclasses.replace(v, research_evidence=section(freshness_tone=FakeTone())))
        assert "<script>" not in h

    def test_needle_strings_not_in_vm_are_not_in_the_output(self):
        h = render()
        assert NEEDLE not in h and "SECRET_NEEDLE" not in h and "/home/" not in h

    def test_output_has_no_path_or_filename_like_text(self):
        t = visible(render())
        assert not re.search(r"\.csv|\.xlsx|/home/|[A-Za-z]:\\\\", t)


# ════════════════════════════════════════════════════════════════════
# 6. 結構守衛（L5 邊界）
# ════════════════════════════════════════════════════════════════════
class TestL5Boundary:
    def _imports(self):
        tree = ast.parse(HTML_SRC.read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module:
                mods.add(n.module)
                mods.update(f"{n.module}.{a.name}" for a in n.names)
            elif isinstance(n, ast.Import):
                mods.update(a.name for a in n.names)
        return mods

    def test_html_does_not_import_adapter_evidence_contract_or_l3(self):
        mods = self._imports()
        bad = [m for m in mods if "stock_research_evidence" in m or "stock_research_source_adapter" in m or m.startswith("src.services")
               or m.startswith("src.data") or m.startswith("src.compute")]
        assert bad == [], bad
        text = HTML_SRC.read_text(encoding="utf-8")
        assert "stock_research_evidence" not in text

    def test_html_reads_no_session_and_stores_nothing(self):
        text = HTML_SRC.read_text(encoding="utf-8")
        for needle in ("session_state", "st.cache", "open(", "write_text", "pickle", "requests"):
            assert needle not in text, needle
        assert not [m for m in self._imports() if m.split(".")[0] in {"streamlit", "requests", "os", "pathlib", "pickle", "time", "datetime"}]

    def test_the_only_new_import_is_the_section_type_from_the_l0_vm_module(self):
        mods = self._imports()
        assert "shared.ui2_contract.local_lookup_result.LocalLookupEvidenceSection" in mods

    def test_capability_marker_scope_guard_passes_on_html(self):
        src = HTML_SRC.read_text(encoding="utf-8")
        assert check_capability_marker_scope(src, "src/ui2/components/html.py") == []

    def test_no_css_change_is_needed_for_the_new_block(self):
        css = H.LOCAL_LOOKUP_RESULT_CSS
        assert "ui2-ll__evid" not in css and "data-ll-evid" not in css

    def test_html_module_has_no_new_chip_color_or_font_size_for_the_block(self):
        text = HTML_SRC.read_text(encoding="utf-8")
        i = text.index("def _ll_evidence_html")
        j = text.index("def local_lookup_result_html")
        fn = text[i:j]
        assert "style=" not in fn and "font-size" not in fn and "chip_html" not in fn and "color" not in fn.replace("tone", "")

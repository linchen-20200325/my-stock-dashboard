"""tests/test_market_day_vm_contract.py — `shared/ui2_contract/market_day.py`（O-1a「大盤當日資料」L0 契約）。

⚠️ 所有數字皆為**合成、非官方真資料**。純函式測試，無 I/O、無網路。
"""
from __future__ import annotations

import dataclasses
import math
import re
from pathlib import Path

import pytest

from shared.ui2_contract import market_day as md
from shared.ui2_contract.text import TEXT_MISSING_NOT_READY

ROOT = Path(__file__).resolve().parent.parent
FETCHED = "抓取時間 2026-12-01 14:30（台北時間）"


def ok_vm(**kw):
    base = dict(close_points=20123.45, change_points=-30.25, as_of="2026-12-01", fetched_at_text=FETCHED)
    base.update(kw)
    return md.build_ok_vm(**base)


# ═════════════════════ 固定文案（逐字）═════════════════════
class TestVerbatimCopy:
    def test_customer_approved_literals(self):
        assert md.MARKET_DAY_TITLE == "大盤當日資料（證交所開放資料，僅本機單次讀取）"
        assert md.MARKET_DAY_BUTTON_LABEL == "讀取一次大盤資料"
        assert (md.LABEL_CLOSE, md.LABEL_CHANGE, md.LABEL_AS_OF, md.UNIT_POINTS) == ("收盤指數", "漲跌點數", "資料日", "點")
        assert md.NOTE_OFFICIAL_RAW == "（官方原值）"
        assert md.MARKET_DAY_SCOPE_TEXT == "僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。"
        assert md.NOTICE_MISSING == TEXT_MISSING_NOT_READY == "⬜ 資料未備"
        assert md.NOTICE_FAILED == "讀取失敗"

    def test_source_text_is_one_constant_and_not_duplicated_elsewhere(self):
        assert md.MARKET_DAY_SOURCE_TEXT == "來源：臺灣證券交易所開放資料（FMTQIK）｜OGDL 第1版"
        assert "〔" not in md.MARKET_DAY_SOURCE_TEXT and "待 G" not in md.MARKET_DAY_SOURCE_TEXT   # 待辦註記不得進畫面文案
        doc = (ROOT / "shared/ui2_contract/market_day.py").read_text(encoding="utf-8")
        assert "待 G 精確定案" in doc                                                                    # 待辦在 docstring，使 G 定案後只改一處
        hits = []
        for base in ("src", "shared", "app_ui2.py", "app.py"):
            root = ROOT / base
            paths = [root] if root.is_file() else list(root.rglob("*.py"))
            for p in paths:
                if md.MARKET_DAY_SOURCE_TEXT in p.read_text(encoding="utf-8", errors="replace") or "臺灣證券交易所開放資料（FMTQIK）" in p.read_text(encoding="utf-8", errors="replace"):
                    hits.append(p.relative_to(ROOT).as_posix())
        assert hits == ["shared/ui2_contract/market_day.py"], hits

    def test_no_text_constant_contains_forbidden_wording(self):
        forbidden = ("即時", "最新", "更新", "正常", "剛取得", "已讀", "上漲", "下跌")
        texts = [getattr(md, n) for n in dir(md) if n.isupper() and isinstance(getattr(md, n), str)]
        texts += [n for _s, n in md.REASON_TABLE.values()] + [md.MEMO_NOTE, md.NOTICE_NOT_READ]
        assert len(texts) > 20
        for t in texts:
            for w in forbidden:
                assert w not in t, (w, t)
            assert "漲" not in t.replace(md.LABEL_CHANGE, "") and "跌" not in t.replace(md.LABEL_CHANGE, ""), t

    def test_no_engineering_vocabulary_in_any_user_visible_text(self):
        from tests.test_ui2_p1_human_text import hits_in
        texts = [md.MARKET_DAY_TITLE, md.MARKET_DAY_BUTTON_LABEL, md.MARKET_DAY_SCOPE_TEXT, md.MARKET_DAY_SOURCE_TEXT, md.MEMO_NOTE,
                 md.NOTICE_NOT_READ, md.LABEL_CLOSE, md.LABEL_CHANGE, md.LABEL_AS_OF, md.NOTE_OFFICIAL_RAW]
        texts += [n for _s, n in md.REASON_TABLE.values()]
        for t in texts:
            assert hits_in(t) == [], (t, hits_in(t))

    def test_notices_are_distinct_where_the_meaning_differs(self):
        notices = {r: n for r, (_s, n) in md.REASON_TABLE.items()}
        assert len(set(notices.values())) == len(notices)                      # 十個原因，十句不同的固定句
        assert notices[md.REASON_NO_DATA] == md.NOTICE_MISSING
        assert notices[md.REASON_REJECTED] != notices[md.REASON_REFUSED] != notices[md.REASON_TRANSIENT]
        for r in (md.REASON_REJECTED, md.REASON_REFUSED, md.REASON_TRANSIENT, md.REASON_FETCH_ERROR, md.REASON_BAD_REQUEST):
            assert notices[r].startswith(md.NOTICE_FAILED)
        for r in (md.REASON_REJECTED, md.REASON_REFUSED):
            assert "未啟用" not in notices[r]


# ═════════════════════ 格式化 ═════════════════════
class TestFormatting:
    @pytest.mark.parametrize("v,want", [(20123.45, "20,123.45"), (1.0, "1.00"), (999.99, "999.99"), (1000, "1,000.00"), (100000.5, "100,000.50"),
                                        (1234567.89, "1,234,567.89"), (19950.75, "19,950.75")])
    def test_close_grouping_and_two_decimals(self, v, want):
        assert md.format_close(v) == want

    @pytest.mark.parametrize("v", [0, 0.0, -1, -20123.45, 0.5, 0.99, True, False, None, "20123.45", float("nan"), float("inf"), float("-inf"),
                                   20123.455, 20123.456, 1e400 if False else 10**400, [1], (1,), {}])
    def test_close_rejects_non_positive_non_finite_non_number_and_more_than_two_decimals(self, v):
        with pytest.raises(ValueError):
            md.format_close(v)

    @pytest.mark.parametrize("v,want", [(-30.25, "-30.25"), (50.25, "+50.25"), (0, "0.00"), (0.0, "0.00"), (-0.0, "0.00"), (7, "+7.00"),
                                        (-7, "-7.00"), (1234.5, "+1,234.50"), (-1234.5, "-1,234.50"), (0.01, "+0.01"), (-0.01, "-0.01")])
    def test_change_keeps_the_sign_without_direction_words(self, v, want):
        assert md.format_change(v) == want

    @pytest.mark.parametrize("v", [True, False, None, "1.0", float("nan"), float("inf"), 0.004 + 0.001, 1.005, 12.345, [0], 10**400])
    def test_change_rejects_non_numbers_non_finite_and_more_than_two_decimals(self, v):
        with pytest.raises(ValueError):
            md.format_change(v)

    def test_values_are_never_silently_rounded(self):
        for v in (20123.455, 20123.4549, 99.999):
            with pytest.raises(ValueError):
                md.format_close(v)

    def test_float_noise_below_tolerance_is_accepted(self):
        assert md.format_close(0.1 + 0.2 + 20000) == "20,000.30"               # 20000.300000000003（合成；2 位小數的浮點雜訊）


# ═════════════════════ VM 不變量 ═════════════════════
class TestVmInvariants:
    def test_ok_vm_shape(self):
        vm = ok_vm()
        assert vm.state is md.MarketDayState.OK
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text) == ("20,123.45", "-30.25", "2026-12-01", FETCHED)
        assert vm.source_text == md.MARKET_DAY_SOURCE_TEXT and vm.notice is None and vm.from_memo is False
        assert vm.title_text == md.MARKET_DAY_TITLE and vm.button_label == md.MARKET_DAY_BUTTON_LABEL and vm.scope_text == md.MARKET_DAY_SCOPE_TEXT

    def test_memo_vm_requires_and_carries_the_memo_note(self):
        vm = ok_vm(from_memo=True)
        assert vm.from_memo and vm.notice == md.MEMO_NOTE
        with pytest.raises(ValueError):
            dataclasses.replace(vm, notice=None)
        with pytest.raises(ValueError):
            dataclasses.replace(ok_vm(), notice=md.MEMO_NOTE)               # 非 memo 不得帶 memo 說明
        with pytest.raises(ValueError):
            dataclasses.replace(ok_vm(), from_memo=True)

    @pytest.mark.parametrize("field", ["close_text", "change_text", "as_of", "fetched_at_text", "source_text"])
    def test_ok_requires_every_value(self, field):
        with pytest.raises(ValueError):
            dataclasses.replace(ok_vm(), **{field: None})

    @pytest.mark.parametrize("kw", [
        dict(close_text="0.00"), dict(close_text="20123.45"), dict(close_text="20,123.4"), dict(close_text="-20,123.45"), dict(close_text="NaN"),
        dict(change_text="30.25"), dict(change_text="+30.2"), dict(change_text="漲 30.25"), dict(change_text="-0.00"), dict(change_text="+0.00"),
        dict(as_of="2026-02-30"), dict(as_of="20261201"), dict(as_of="2026/12/01"),
        dict(fetched_at_text="抓取時間 2026-13-45 99:99（台北時間）"), dict(fetched_at_text="抓取時間 2026-02-30 10:00（台北時間）"),
        dict(fetched_at_text="抓取時間 2026-12-01 24:00（台北時間）"), dict(fetched_at_text="抓取時間 2026-12-01 23:60（台北時間）"),
        dict(fetched_at_text="抓取時間 0000-12-01 10:00（台北時間）"), dict(fetched_at_text="抓取時間 2026-12-01 14:30:00"), dict(fetched_at_text="剛剛"), dict(fetched_at_text="抓取時間未知"),
        dict(source_text="來源：別處"), dict(source_text=md.MARKET_DAY_SOURCE_TEXT + " "),
    ])
    def test_ok_rejects_malformed_values(self, kw):
        with pytest.raises(ValueError):
            dataclasses.replace(ok_vm(), **kw)

    @pytest.mark.parametrize("state", [s for s in md.MarketDayState if s is not md.MarketDayState.OK])
    @pytest.mark.parametrize("field,val", [("close_text", "20,123.45"), ("change_text", "+1.00"), ("as_of", "2026-12-01"),
                                           ("fetched_at_text", FETCHED), ("source_text", md.MARKET_DAY_SOURCE_TEXT)])
    def test_non_ok_states_cannot_carry_any_number_or_date_or_source(self, state, field, val):
        notice = md.NOTICE_NOT_READ if state is md.MarketDayState.NOT_READ else next(n for s, n in md.REASON_TABLE.values() if s is state)
        with pytest.raises(ValueError):
            md.MarketDayVM(state=state, notice=notice, **{field: val})

    @pytest.mark.parametrize("state", [s for s in md.MarketDayState if s is not md.MarketDayState.OK])
    def test_non_ok_states_cannot_be_from_memo_or_carry_a_foreign_notice(self, state):
        notice = md.NOTICE_NOT_READ if state is md.MarketDayState.NOT_READ else next(n for s, n in md.REASON_TABLE.values() if s is state)
        with pytest.raises(ValueError):
            md.MarketDayVM(state=state, notice=notice, from_memo=True)
        with pytest.raises(ValueError):
            md.MarketDayVM(state=state, notice="自訂句子")
        with pytest.raises(ValueError):
            md.MarketDayVM(state=state, notice=None)

    def test_a_notice_must_match_its_own_state(self):
        with pytest.raises(ValueError):
            md.MarketDayVM(state=md.MarketDayState.NOT_ENABLED, notice=md.NOTICE_REJECTED)       # 把真失敗說成「未啟用」的方向
        with pytest.raises(ValueError):
            md.MarketDayVM(state=md.MarketDayState.FAILED, notice=md.NOTICE_DISABLED)            # 反方向
        with pytest.raises(ValueError):
            md.MarketDayVM(state=md.MarketDayState.MISSING, notice=md.NOTICE_TRANSIENT)          # 缺值句不得給「請稍後再試」

    def test_fixed_copy_fields_cannot_be_rewritten(self):
        for kw in (dict(title_text="x"), dict(button_label="更新"), dict(scope_text="含成交量")):
            with pytest.raises(ValueError):
                dataclasses.replace(md.build_not_read_vm(), **kw)

    def test_type_checks(self):
        with pytest.raises(TypeError):
            md.MarketDayVM(state="market_day_ok")
        with pytest.raises(TypeError):
            md.MarketDayVM(state=md.MarketDayState.NOT_READ, notice=md.NOTICE_NOT_READ, from_memo=1)

    def test_vm_is_frozen_and_has_no_volume_or_amount_field(self):
        vm = ok_vm()
        with pytest.raises(dataclasses.FrozenInstanceError):
            vm.close_text = "1.00"
        names = {f.name for f in dataclasses.fields(md.MarketDayVM)}
        assert names == {"state", "close_text", "change_text", "as_of", "fetched_at_text", "source_text", "notice", "from_memo",
                         "title_text", "button_label", "scope_text"}
        assert not [n for n in names if any(w in n for w in ("volume", "value", "amount", "transaction", "turnover", "pct", "percent", "ratio"))]

    def test_state_set_is_exactly_five_and_does_not_extend_the_data_semantic_five(self):
        assert [s.name for s in md.MarketDayState] == ["NOT_READ", "OK", "MISSING", "FAILED", "NOT_ENABLED"]
        from shared.ui2_contract.models import DATA_SEMANTIC_STATES
        assert len(DATA_SEMANTIC_STATES) == 5                                                    # 本檔沒有動「正式資料語意五態」


class TestReasonTable:
    def test_table_is_total_and_states_are_as_designed(self):
        want = {"disabled": "NOT_ENABLED", "proof_failed": "NOT_ENABLED", "hosted": "NOT_ENABLED", "no_data": "MISSING", "invalid_data": "MISSING",
                "rejected": "FAILED", "refused": "FAILED", "transient": "FAILED", "fetch_error": "FAILED", "bad_request": "FAILED"}
        assert {r: s.name for r, (s, _n) in md.REASON_TABLE.items()} == want
        assert md.ALL_REASONS == tuple(want)

    @pytest.mark.parametrize("reason", list(md.ALL_REASONS))
    def test_every_reason_builds_a_number_free_vm(self, reason):
        vm = md.build_non_ok_vm(reason)
        assert vm.state is md.REASON_TABLE[reason][0] and vm.notice == md.REASON_TABLE[reason][1]
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text, vm.source_text) == (None,) * 5

    @pytest.mark.parametrize("bad", ["", "ok", "memo_hit", "OK", "unknown", None, 1, b"disabled", " disabled"])
    def test_unknown_reason_raises_instead_of_defaulting(self, bad):
        with pytest.raises(ValueError):
            md.build_non_ok_vm(bad)

    def test_invalid_data_never_suggests_retry(self):
        assert "再試" not in md.build_non_ok_vm(md.REASON_INVALID_DATA).notice
        assert "再試" in md.build_non_ok_vm(md.REASON_TRANSIENT).notice

    def test_not_read_vm(self):
        vm = md.build_not_read_vm()
        assert vm.state is md.MarketDayState.NOT_READ and vm.notice == md.NOTICE_NOT_READ


class TestOkBuilderRejectsBadInputs:
    @pytest.mark.parametrize("kw", [
        dict(close_points=None), dict(close_points=0), dict(close_points=-1.0), dict(close_points=math.nan), dict(close_points=True),
        dict(change_points=None), dict(change_points=math.inf), dict(change_points="1.0"), dict(change_points=1.005),
        dict(as_of="not-a-date"), dict(as_of=None), dict(fetched_at_text="x"), dict(fetched_at_text=None),
    ])
    def test_raises(self, kw):
        with pytest.raises((ValueError, TypeError)):
            ok_vm(**kw)

    def test_no_default_value_exists_for_numbers(self):
        with pytest.raises(TypeError):
            md.build_ok_vm(as_of="2026-12-01", fetched_at_text=FETCHED)                         # 缺數字 → 呼叫就失敗，沒有預設 0


class TestL0Purity:
    def test_module_has_no_io_clock_or_ui_imports(self):
        import ast
        tree = ast.parse((ROOT / "shared/ui2_contract/market_day.py").read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add((n.module or "").split(".")[0])
        assert mods <= {"__future__", "math", "re", "dataclasses", "enum", "shared"}, mods
        code = "\n".join(l for l in (ROOT / "shared/ui2_contract/market_day.py").read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        for w in ("streamlit", "requests", "session_state", "datetime.now", "time.time", "open("):
            assert w not in code.split('"""')[-1], w                                   # 去掉 docstring 後的程式碼不含這些


class TestFetchedAtValidity:
    @pytest.mark.parametrize("text", ["抓取時間 2026-12-01 00:00（台北時間）", "抓取時間 2026-12-01 23:59（台北時間）", "抓取時間 2024-02-29 12:30（台北時間）"])
    def test_valid_datetimes_are_accepted(self, text):
        assert ok_vm(fetched_at_text=text).fetched_at_text == text

    @pytest.mark.parametrize("text", ["抓取時間 2026-13-45 99:99（台北時間）", "抓取時間 2026-12-32 10:00（台北時間）", "抓取時間 2025-02-29 10:00（台北時間）",
                                      "抓取時間 2026-12-01 24:00（台北時間）", "抓取時間 2026-12-01 12:60（台北時間）", "抓取時間 2026-00-10 10:00（台北時間）"])
    def test_invalid_datetimes_are_rejected_by_the_builder_and_by_replace(self, text):
        with pytest.raises(ValueError):
            ok_vm(fetched_at_text=text)
        with pytest.raises(ValueError):
            dataclasses.replace(ok_vm(), fetched_at_text=text)


class TestCooldownCopy:
    def test_table_only_covers_the_two_missing_reasons_with_the_missing_state(self):
        assert set(md.COOLDOWN_TABLE) == {md.REASON_NO_DATA, md.REASON_INVALID_DATA}
        for r, (state, notice) in md.COOLDOWN_TABLE.items():
            assert state is md.MarketDayState.MISSING and notice.startswith(md.NOTICE_MISSING) and md.NOTICE_COOLDOWN_SUFFIX in notice
            assert "再試" not in notice and notice != md.REASON_TABLE[r][1]
            vm = md.build_non_ok_vm(r, cooldown=True)
            assert vm.notice == notice and vm.close_text is None

    @pytest.mark.parametrize("reason", [r for r in md.ALL_REASONS if r not in ("no_data", "invalid_data")])
    def test_other_reasons_have_no_cooldown_variant(self, reason):
        with pytest.raises(ValueError):
            md.build_non_ok_vm(reason, cooldown=True)

    def test_cooldown_sentences_obey_the_wording_and_engineering_vocabulary_rules(self):
        from tests.test_ui2_p1_human_text import hits_in
        for _s, n in md.COOLDOWN_TABLE.values():
            assert hits_in(n) == []
            for w in ("即時", "最新", "更新", "正常", "剛取得", "漲", "跌"):
                assert w not in n

    def test_a_cooldown_sentence_cannot_be_attached_to_the_wrong_state(self):
        with pytest.raises(ValueError):
            md.MarketDayVM(state=md.MarketDayState.FAILED, notice=md.NOTICE_NO_DATA_COOLDOWN)

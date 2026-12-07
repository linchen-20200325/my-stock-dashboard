# -*- coding: utf-8 -*-
"""tests/test_ui2_m7_cross_page_consistency.py — A-M7-XPAGE-S1：New UI2 五頁跨頁「狀態語」一致性（只新增測試）。

與 `tests/test_ui2_crosspage_consistency_m7.py`（#1380，Real 的 台股×位階 snapshot）**互補不重複**：本檔橫跨
**FAKE 夾具 6 情境（含 👤 三種帳戶）＋Real 全部 snapshot**，驗「同一資料語意在五頁用同一種狀態字」。
範圍：只加本檔；不動 src／既有守衛／DEC-137。純 VM、離線、無時鐘。全部不變式皆為『現況已成立』的性質（以實測全情境確認）；
不新增產品語意。若日後有人破壞，會在此轉紅（每條不變式皆附負控突變，證明檢查器有牙）。

不變式：
- Y1 狀態語家族一致：同一資料語意（缺漏／未評估／過期／不可用／無法判定／尚未提供／OK）在任何頁、任何情境，狀態字都落在同一家族前綴
  （顏色不是唯一資訊：每個非 OK 態都有文字）。
- Y2 缺漏≠0：不能帶值的態（缺漏／不可用／未評估／無法判定）不帶 value_text，狀態字不含任何阿拉伯數字（不把缺漏數字化成 0）。
- Y3 過期語：STALE 的狀態字含「過期」且不含「最新／正常／新鮮」；非 STALE 的狀態字不含「過期」；OK 無狀態字。
- Y4 不得宣稱整體可靠：頁面存在非 OK 關鍵欄位時，首屏／主要風險的宣稱欄位不得出現「可靠／正常／安全／穩定／無虞／良好」等正向總結詞
  （「未評估不等於安全」這類否定句除外）。
- Y5 恢復（FAKE）：任意壞→好→壞序列後，好的情境各頁 VM 與單獨建構逐位相同（無殘留）。
"""
from __future__ import annotations

import itertools
import re
from functools import lru_cache

import pytest

from shared.ui2_contract.models import CapabilityState, FieldState, FieldVM, JudgementState
from shared.ui2_contract.pages import P4_ME, PAGE_IDS
from src.services.ui2.real_canonical import get_real_page_vm
from tests import test_ui2_data_freshness_overview as OV
from tests.fixtures.ui2_fake_contract import ACCOUNT_IDS
from tests.fixtures.ui2_preview_feed import get_preview_page_vm
from tests.fixtures.ui2_scenarios import SCENARIO_IDS

def _all_fields(vm):
    """PageVM 內全部 FieldVM（首屏、主要風險、卡片、區塊、🎯 查詢區）；本檔自備，不 import 其他守衛測試檔。"""
    fs = vm.context.first_screen
    for f in (fs.current_state, fs.action_needed, fs.next_step, fs.conclusion, vm.context.main_risk, vm.context.delta):
        if f is not None:
            yield "first/*", f
    for i, f in enumerate(fs.context_rows):
        yield f"first/context_rows/{i}", f
    for c in vm.context.cards:
        yield f"cards/{c.card_id}", c.field
    for s in vm.context.sections:
        for i, f in enumerate(s.fields):
            yield f"sections/{s.section_id}/{i}", f
    t = vm.context.target
    if t is not None:
        for s in t.lookup.sections:
            for i, f in enumerate(s.fields):
                yield f"lookup/sections/{s.section_id}/{i}", f
        for i, f in enumerate(t.lookup.snapshot):
            yield f"lookup/snapshot/{i}", f


_DIGIT = re.compile(r"\d")

# 狀態 → (狀態字必須的前綴, 必含字樣, 禁含字樣)。以全情境實測的現況為準（FAKE＋Real 皆落在這些家族）。
_FAMILY: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "missing": ("⬜ 資料未", "", ()),
    "not_evaluated": ("⬜ 尚未", "", ()),
    "undeterminable": ("⬜ ", "", ()),
    "unavailable": ("🔴 來源目前不可用", "", ()),
    "stale": ("⚠ ", "過期", ("最新", "正常", "新鮮")),
}
_NO_VALUE_STATES = {"missing", "unavailable", "not_evaluated", "undeterminable"}


def _state_key(f: FieldVM) -> str | None:
    if f.capability is CapabilityState.NOT_PROVIDED:
        return "not_provided"
    s = f.state
    return s.value if isinstance(s, (FieldState, JudgementState)) else None


def field_problems(f: FieldVM) -> list[str]:
    """單一欄位的跨頁狀態語問題（Y1／Y2／Y3）。"""
    k = _state_key(f)
    st = f.status_text
    bad: list[str] = []
    if k == "ok":
        if st is not None:
            bad.append(f"OK 欄位不應有狀態字：{st!r}")
        return bad
    if k == "not_provided":
        if not (st or "").startswith("⬜ 尚未提供"):
            bad.append(f"尚未提供 家族前綴不符：{st!r}")
        return bad
    if k not in _FAMILY:
        return bad                      # 未知態不在本檔不變式範圍
    prefix, must, banned = _FAMILY[k]
    if not st:
        return [f"{k} 缺狀態字（顏色不得是唯一資訊）"]
    if not st.startswith(prefix):
        bad.append(f"{k} 狀態字前綴不屬 {prefix!r}：{st!r}")
    if must and must not in st:
        bad.append(f"{k} 狀態字缺 {must!r}：{st!r}")
    bad += [f"{k} 狀態字含禁字 {w!r}：{st!r}" for w in banned if w in st]
    if k != "stale" and "過期" in st:
        bad.append(f"非 STALE 的狀態字含「過期」：{st!r}")
    if k in _NO_VALUE_STATES:
        if f.value_text is not None:
            bad.append(f"{k} 帶了 value_text={f.value_text!r}（缺漏≠值）")
        if _DIGIT.search(st):
            bad.append(f"{k} 狀態字含數字（缺漏被數字化）：{st!r}")
    return bad


_POS = re.compile(r"可靠|正常|安全|穩定|無虞|良好")
_NEG = re.compile(r"(不等於|不代表|不是|並非|不可視為|不得視為)[^，。；、\n]*")


def claim_problems(vm) -> list[str]:
    """Y4：存在非 OK 關鍵欄位時，宣稱欄位（首屏四欄＋主要風險）不得有正向總結詞（否定句除外）。"""
    non_ok = [f for _, f in _all_fields(vm)
              if f.capability is CapabilityState.PROVIDED and _state_key(f) not in (None, "ok")]
    if not non_ok:
        return []
    fs = vm.context.first_screen
    out: list[str] = []
    for f in (fs.current_state, fs.action_needed, fs.next_step, fs.conclusion, vm.context.main_risk):
        if f is None:
            continue
        txt = " ".join(str(x) for x in (f.label, f.value_text, f.status_text, f.detail) if x)
        m = _POS.search(_NEG.sub("", txt))
        if m:
            out.append(f"{f.label!r} 含正向總結詞 {m.group(0)!r}：{txt[:60]!r}")
    return out


@lru_cache(maxsize=1)
def _cases() -> tuple:
    """(來源, 鍵, 頁, vm)：FAKE 6 情境×五頁（👤 三帳戶）＋Real 全部 snapshot×五頁。"""
    out = []
    for sc in SCENARIO_IDS:
        for p in PAGE_IDS:
            for a in (ACCOUNT_IDS if p == P4_ME else (None,)):
                out.append(("fake", f"{sc}/{a}", p, get_preview_page_vm(p, sc, account=a)))
    for k, s in sorted(OV.ALL_SNAPS.items()):
        for p in PAGE_IDS:
            out.append(("real", k, p, get_real_page_vm(p, s)))
    return tuple(out)


# ── 覆蓋護欄：確認真的掃到各態（避免空轉）────────────────────────────────────────────
def test_coverage_every_state_family_is_actually_scanned_in_both_sources():
    seen = {(src, _state_key(f)) for src, _, _, vm in _cases() for _, f in _all_fields(vm)}
    for src in ("fake", "real"):
        for k in ("ok", "stale", "missing", "unavailable", "not_evaluated", "undeterminable", "not_provided"):
            assert (src, k) in seen, (src, k)
    assert {p for _, _, p, _ in _cases()} == set(PAGE_IDS)


# ── Y1／Y2／Y3 ───────────────────────────────────────────────────────────────
def test_y1_y2_y3_every_field_on_every_page_uses_the_same_state_wording_family():
    bad = [(src, key, page, where, p) for src, key, page, vm in _cases()
           for where, f in _all_fields(vm) for p in field_problems(f)]
    assert bad == [], bad[:5]


def _fv(state, **kw) -> FieldVM:
    return FieldVM(label="測試", state=state, **kw)


_BAD_WORDING = [
    ("缺漏帶數字狀態字", FieldState.MISSING, dict(status_text="⬜ 資料未備 0")),
    ("缺漏用錯家族", FieldState.MISSING, dict(status_text="🔴 來源目前不可用")),
    ("缺漏沒有文字", FieldState.MISSING, {}),
    ("過期說成最新", FieldState.STALE, dict(value_text="1", status_text="⚠ 最新（過期）")),
    ("過期沒有過期字", FieldState.STALE, dict(value_text="1", status_text="⚠ 舊")),
    ("過期前綴錯", FieldState.STALE, dict(value_text="1", status_text="🔴 過期 3 天")),
    ("不可用說成過期", FieldState.UNAVAILABLE, dict(status_text="🔴 來源目前不可用（過期）")),
    ("未評估用錯家族", FieldState.NOT_EVALUATED, dict(status_text="🔴 來源目前不可用")),
    ("OK 帶狀態字", FieldState.OK, dict(value_text="1", status_text="⚠ 可能已過期")),
]


def test_y1_y2_y3_negative_controls_turn_red_in_one_of_two_layers():
    """壞狀態語必須被擋：先由 `FieldVM` 建構期驗證（ValueError）擋下；建得出來的才輪到本檔的跨頁檢查器（必須回報問題）。
    兩層合計 9 個突變全數被擋，且至少有一個是由本檔檢查器擋下（證明本檔檢查器自身有牙，不是只靠建構期驗證）。"""
    by_ctor, by_checker = 0, 0
    for label, st, kw in _BAD_WORDING:
        try:
            f = _fv(st, **kw)
        except (ValueError, TypeError):
            by_ctor += 1
            continue
        assert field_problems(f), label
        by_checker += 1
    assert by_ctor + by_checker == len(_BAD_WORDING) and by_checker >= 1


def test_y1_y2_y3_checker_is_green_on_known_good_wording():
    for f in (_fv(FieldState.OK, value_text="1"), _fv(FieldState.MISSING, status_text="⬜ 資料未備"),
              _fv(FieldState.STALE, value_text="1", status_text="⚠ 過期 3 天"),
              _fv(FieldState.UNAVAILABLE, status_text="🔴 來源目前不可用"),
              _fv(FieldState.NOT_EVALUATED, status_text="⬜ 尚未評估"),
              _fv(JudgementState.UNDETERMINABLE, status_text="⬜ 無法判定")):
        assert field_problems(f) == [], f


# ── Y4 ───────────────────────────────────────────────────────────────────────
def test_y4_no_page_claims_overall_reliability_while_a_key_field_is_not_ok():
    bad = [(src, key, page, p) for src, key, page, vm in _cases() for p in claim_problems(vm)]
    assert bad == [], bad[:5]


def test_y4_negative_controls_turn_red_and_negation_is_allowed():
    import dataclasses
    # 取一個含非 OK 欄位的真實頁，把宣稱欄位改成正向總結
    src, key, page, vm = next(c for c in _cases() if c[0] == "real" and claim_problems(c[3]) == [] and
                              any(_state_key(f) not in (None, "ok", "not_provided") for _, f in _all_fields(c[3])))
    fs = vm.context.first_screen
    base = fs.conclusion if fs.conclusion is not None else fs.current_state
    assert base is not None, (src, key, page)
    bad_f = dataclasses.replace(base, detail="整體資料可靠")
    slot = "conclusion" if fs.conclusion is not None else "current_state"
    bad_vm = dataclasses.replace(vm, context=dataclasses.replace(
        vm.context, first_screen=dataclasses.replace(fs, **{slot: bad_f})))
    assert claim_problems(bad_vm)
    ok_f = dataclasses.replace(base, detail="未評估不等於安全")
    ok_vm = dataclasses.replace(vm, context=dataclasses.replace(
        vm.context, first_screen=dataclasses.replace(fs, **{slot: ok_f})))
    assert claim_problems(ok_vm) == []
    # 所有欄位皆 OK 時不套用本規則（沒有需要被擋的「整體可靠」誤導）
    all_ok = [c for c in _cases() if all(_state_key(f) in (None, "ok", "not_provided") for _, f in _all_fields(c[3]))]
    assert all_ok and all(claim_problems(c[3]) == [] for c in all_ok)


def _raw(state, **kw) -> FieldVM:
    """繞過 FieldVM 建構期驗證，直接造出『壞欄位』——讓本檔檢查器的每一條規則都能被單獨驗牙。"""
    f = object.__new__(FieldVM)
    vals = dict(label="測試", state=state, value_text=None, status_text=None, detail=None,
                freshness=FieldVM.__dataclass_fields__["freshness"].default, capability=CapabilityState.PROVIDED)
    vals.update(kw)
    for k, v in vals.items():
        object.__setattr__(f, k, v)
    return f


# (規則名, 壞欄位, 該規則專屬的訊息片段)：每條規則各自有一個『只踩該規則』的案例；任何一條被放寬 → 該案例轉綠 → 此測試轉紅。
_RULE_CASES = [
    ("OK 不得有狀態字", _raw(FieldState.OK, value_text="1", status_text="⚠ x"), "OK 欄位不應有狀態字"),
    ("尚未提供 家族前綴", _raw(None, capability=CapabilityState.NOT_PROVIDED, status_text="⬜ 資料未備"), "尚未提供 家族前綴不符"),
    ("非 OK 必有狀態字", _raw(FieldState.MISSING, status_text=None), "缺狀態字"),
    ("狀態字前綴家族", _raw(FieldState.MISSING, status_text="🔴 來源目前不可用"), "前綴不屬"),
    ("STALE 必含過期", _raw(FieldState.STALE, value_text="1", status_text="⚠ 舊資料"), "缺 '過期'"),
    ("STALE 禁字：最新", _raw(FieldState.STALE, value_text="1", status_text="⚠ 過期但最新"), "禁字 '最新'"),
    ("STALE 禁字：正常", _raw(FieldState.STALE, value_text="1", status_text="⚠ 過期但正常"), "禁字 '正常'"),
    ("STALE 禁字：新鮮", _raw(FieldState.STALE, value_text="1", status_text="⚠ 過期但新鮮"), "禁字 '新鮮'"),
    ("非 STALE 不得說過期", _raw(FieldState.UNAVAILABLE, status_text="🔴 來源目前不可用（過期）"), "含「過期」"),
    ("缺漏類不帶 value_text", _raw(FieldState.MISSING, value_text="x", status_text="⬜ 資料未備"), "帶了 value_text"),
    ("缺漏類狀態字不含數字", _raw(FieldState.MISSING, status_text="⬜ 資料未備 0"), "含數字"),
]


@pytest.mark.parametrize("name,f,frag", _RULE_CASES, ids=[c[0] for c in _RULE_CASES])
def test_y1_y2_y3_every_single_rule_has_its_own_teeth(name, f, frag):
    """逐規則負控：該壞欄位必須被檢查器抓到，且訊息指向『該條規則』（放寬任一條規則都會使本案轉紅）。"""
    assert any(frag in m for m in field_problems(f)), (name, field_problems(f))


@pytest.mark.parametrize("state", ["missing", "unavailable", "not_evaluated", "undeterminable"])  # 寫死，不從被測集合推導
def test_y2_each_no_value_state_is_individually_guarded(state):
    """四個不能帶值的態各自被守（不得只守其中一個）。"""
    st = {"missing": "⬜ 資料未備", "unavailable": "🔴 來源目前不可用", "not_evaluated": "⬜ 尚未評估",
          "undeterminable": "⬜ 無法判定"}[state]
    en = JudgementState.UNDETERMINABLE if state == "undeterminable" else FieldState(state)
    assert any("value_text" in m for m in field_problems(_raw(en, value_text="1", status_text=st)))
    assert any("數字" in m for m in field_problems(_raw(en, status_text=st + " 0")))


@pytest.mark.parametrize("word", ["可靠", "正常", "安全", "穩定", "無虞", "良好"])
def test_y4_each_positive_word_is_individually_detected(word):
    import dataclasses
    vm = next(c[3] for c in _cases() if c[0] == "real" and claim_problems(c[3]) == [] and
              any(_state_key(f) not in (None, "ok", "not_provided") for _, f in _all_fields(c[3]))
              and (c[3].context.first_screen.conclusion or c[3].context.first_screen.current_state))
    fs = vm.context.first_screen
    slot = "conclusion" if fs.conclusion is not None else "current_state"
    base = getattr(fs, slot)
    mk = lambda d: dataclasses.replace(vm, context=dataclasses.replace(vm.context, first_screen=dataclasses.replace(
        fs, **{slot: dataclasses.replace(base, detail=d)})))
    assert claim_problems(mk(f"整體資料{word}"))
    for neg in ("不等於", "不代表", "不是", "並非", "不可視為", "不得視為"):
        assert claim_problems(mk(f"{neg}{word}")) == [], neg          # 否定句各前綴皆放行
    assert claim_problems(mk(f"不等於安全，但整體{word}"))             # 否定範圍止於標點，不可吞掉後句


def test_y4_rule_is_gated_on_a_non_ok_field_existing():
    """全 OK 的頁面不適用 Y4（正向詞不被擋）；有非 OK 欄位才適用——兩側都要有牙。"""
    import dataclasses
    c = next(c for c in _cases() if all(_state_key(f) in (None, "ok", "not_provided") for _, f in _all_fields(c[3]))
             and (c[3].context.first_screen.conclusion or c[3].context.first_screen.current_state))
    vm = c[3]
    fs = vm.context.first_screen
    slot = "conclusion" if fs.conclusion is not None else "current_state"
    base = getattr(fs, slot)
    vm2 = dataclasses.replace(vm, context=dataclasses.replace(vm.context, first_screen=dataclasses.replace(
        fs, **{slot: dataclasses.replace(base, detail="整體資料可靠")})))
    assert claim_problems(vm2) == []


# ── Y5 恢復（FAKE）──────────────────────────────────────────────────────────────
def _fake_all(sc):
    return {(p, a): get_preview_page_vm(p, sc, account=a) for p in PAGE_IDS for a in (ACCOUNT_IDS if p == P4_ME else (None,))}


@pytest.mark.parametrize("good", ["loaded"])
def test_y5_fake_recovery_leaves_no_residue_on_any_page(good):
    bads = [s for s in SCENARIO_IDS if s != good]
    alone = _fake_all(good)
    for a, b in itertools.permutations(bads, 2):
        for s in (a, good, b, good):
            _fake_all(s)
        assert _fake_all(good) == alone, (a, b)
    # 負控：不同情境的 VM 確實不同（比對有牙）
    assert any(_fake_all(s) != alone for s in bads)

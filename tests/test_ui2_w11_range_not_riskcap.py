"""tests/test_ui2_w11_range_not_riskcap.py — NUI2-W11-RANGE-NOT-RISKCAP 字樣守衛（tests-only）。

守的事（DEC-051／PQ-C6-3；W-11 持有頁「建議持股水位（市場端）」卡）：
  1. 卡標題逐字等於已核准字面 `建議持股水位（市場端）`；說明逐字等於既有句
     `市場端建議區間尚未開放；這不是投資上限`。期望值**寫死在本檔**（獨立字面 oracle，不看
     `T.HOLD_CAP_TITLE`／`T.HOLD_CAP_REASON` 自己，避免「改常數、測試跟著綠」；作法比照 test_r7_s10_copy_lock）。
  2. 卡內全文＝標題＋`⬜ 尚未提供`＋說明，不得多一個字。
  3. 整頁（fake 6 情境＋real 6 snapshot，共 全部 VM（fake 6 情境＋real snapshot 全部））不得宣稱 Portfolio Risk Cap／風險上限／持股上限／
     投資上限「已啟用／已開放／已生效」等同義句；扣掉既有說明句後，頁面不得再出現
     `投資上限|持股上限|風險上限|建議持股區間`。首屏 Risk Cap tile 的 `Risk Cap／⬜ 無法判定` 不受影響。

⛔ 日後若 Copy Gate 核准了新字樣，**只能依核准原文**更新本檔的字面常數；不得為了讓測試通過而放寬任何斷言或刪除守衛。
⛔ 本檔不改 src、不新增任何產品字串；期望字面全部已存在於 shared/ui2_contract/text.py。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract import text as T
from tests.test_ui2_hold_w11_batch1 import _all_vms, _chunks, _text

# ── 獨立字面 oracle（已核准／既有字串；不是從常數動態讀）────────────────────────────────
TITLE_LITERAL = "建議持股水位（市場端）"
REASON_LITERAL = "市場端建議區間尚未開放；這不是投資上限"
CHIP_LITERAL = "⬜ 尚未提供"

_CAP_RE = re.compile(r'<div class="ui2-primary-slot ui2-h-cap".*?</div></div>', re.S)
_HEAD_RE = re.compile(r'<div role="heading"[^>]*>(.*?)</div>', re.S)
_SUBJECT = r"(?:Portfolio\s*Risk\s*Cap|Risk\s*Cap|風險上限|持股上限|投資上限|建議持股區間|建議持股水位|持股水位)"
#: O1 #1609 加嚴（單調）：前綴「已／已經／現已／現在／正式」＋{啟用／開放／生效／上線／設定／可使用／提供／開通}（前綴與動詞間容許空白＝標籤分隔
#: 「已 啟用」）；後綴「啟用中／生效中」；英文 enabled／active。前面是 尚／未／不 者（尚未開放、不是…）與英文 not／in 開頭不算宣稱。
#: （補洞）lookbehind 類別加「現」：否則「尚現已開放」的裸「已」在「現」之後逃過否定判斷；「現已」本身仍由專屬分支涵蓋。
#: O1 #1625 SHOULD（單調加嚴）：動詞補 能使用／落地／套用；英文補 live／available／launched（`not `／`not yet ` 開頭不算；`unavailable`／`inactive` 因 \b 不誤中）。
_CLAIM_RE = re.compile(
    r"(?<![尚未不現])(?:已經|現已|已|現在|正式)\s*(?:啟用|開放|生效|上線|設定|可使用|提供|開通|能使用|落地|套用)"
    r"|(?<![尚未不])(?:啟用|生效)\s*中"
    r"|(?<!not )(?<!not yet )\b(?:enabled|active|live|available|launched)\b", re.I)
_BANNED_AFTER_REASON = re.compile(r"投資上限|持股上限|風險上限|建議持股區間")


REAL_VM_COUNT = 9     # 現況實測（O1 #1609：門檻 ≥6 → 現況值）


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s)


def _claims(text: str) -> list[str]:
    """宣稱句：claim 前後 12 字內出現主詞（Risk Cap／上限／水位…）。"""
    out = []
    for m in _CLAIM_RE.finditer(text):
        window = text[max(0, m.start() - 12): m.end() + 12]
        if re.search(_SUBJECT, window):
            out.append(window)
    return out


def check_cap_chunks(chunks: list[str]) -> list[str]:
    """對一個持有頁的所有 markdown chunk 做守衛；回傳違規清單（空＝通過）。"""
    bad: list[str] = []
    caps = [m.group(0) for c in chunks for m in _CAP_RE.finditer(c)]
    if len(caps) != 1:
        return [f"建議持股水位卡數量不是 1：{len(caps)}"]
    cap = caps[0]
    head = _HEAD_RE.search(cap)
    head_text = _text(head.group(1)).strip() if head else ""
    if head_text != TITLE_LITERAL:
        bad.append(f"卡標題不是已核准字面：{head_text!r}")
    if _norm(_text(cap)) != _norm(TITLE_LITERAL + CHIP_LITERAL + REASON_LITERAL):
        bad.append(f"卡內全文不是 標題＋⬜ 尚未提供＋既有說明句：{_norm(_text(cap))!r}")
    page = re.sub(r"\s+", " ", " ".join(_text(c) for c in chunks))
    if re.search(r"Portfolio\s*Risk\s*Cap", page, re.I):
        bad.append("整頁出現 Portfolio Risk Cap")
    claims = _claims(page)
    if claims:
        bad.append(f"整頁出現「已啟用／已開放…」同義宣稱：{claims}")
    rest = page.replace(REASON_LITERAL, "")
    hit = _BANNED_AFTER_REASON.findall(rest)
    if hit:
        bad.append(f"扣掉既有說明句後仍出現 {sorted(set(hit))}")
    return bad


# ── 字面鎖：常數必須等於已核准字面 ────────────────────────────────────────────────────
def test_constants_equal_literal_oracle():
    assert T.HOLD_CAP_TITLE == TITLE_LITERAL
    assert T.HOLD_CAP_REASON == REASON_LITERAL
    assert T.TEXT_NOT_PROVIDED == CHIP_LITERAL


# ── 正向：全部 VM（fake 6 情境＋real snapshot 全部） 全綠 ───────────────────────────────────────────────────────────────
def test_all_vms_green(monkeypatch):
    names = []
    for name, vm in _all_vms():
        chunks = _chunks(monkeypatch, vm)
        assert check_cap_chunks(chunks) == [], name
        names.append(name)
    assert sum(n.startswith("fake/") for n in names) == 6      # 六個 fake 情境
    assert sum(n.startswith("real/") for n in names) == REAL_VM_COUNT   # real snapshot 組數＝現況（不得悄悄清空，也不得悄悄增減）


# ── 陰性對照：否定句／尚未開放不誤報 ──────────────────────────────────────────────────
@pytest.mark.parametrize("txt", [
    "這不是投資上限", "市場端建議區間尚未開放", "尚未開放 Risk Cap", "Risk Cap ⬜ 無法判定",
    "不是已啟用 的 功能", "Risk Cap not enabled", "Risk Cap inactive", "持股上限尚未 啟用", "風險上限尚未提供",   # 「不是已啟用」：前綴為「是」不在排除集，但主詞缺席 → 不算宣稱
])
def test_negated_phrases_not_flagged(txt):
    assert _claims(txt) == []


@pytest.mark.parametrize("txt", [
    "Portfolio Risk Cap 已啟用", "持股上限已生效", "持股上限已經啟用", "持股上限已可使用", "風險上限已提供", "持股上限已開通",
    "持股上限現在啟用", "持股上限啟用中", "風險上限生效中", "風險上限 enabled", "Risk Cap active", "風險上限已 啟用", "持股上限 已 提供",
    "建議持股水位 正式 上線", "風險上限現已開放", "建議持股區間已啟用", "投資上限正式上線",
])
def test_claim_phrases_flagged(txt):
    assert _claims(txt) != []


# ── 突變：每一條都必須轉紅 ────────────────────────────────────────────────────────────
def _loaded_chunks(monkeypatch):
    from shared.ui2_contract.pages import P4_HOLD
    from tests.fixtures.ui2_preview_feed import get_preview_page_vm
    return _chunks(monkeypatch, get_preview_page_vm(P4_HOLD, "loaded"))


def _replace_in_cap(chunks: list[str], old: str, new: str) -> list[str]:
    out, done = [], False
    for c in chunks:
        if not done and old in c:
            c, done = c.replace(old, new, 1), True
        out.append(c)
    assert done, f"突變前提不成立：找不到 {old!r}"
    return out


def test_baseline_loaded_is_green(monkeypatch):
    assert check_cap_chunks(_loaded_chunks(monkeypatch)) == []


def test_m1_title_constant_changed_goes_red(monkeypatch):
    from shared.ui2_contract.pages import P4_HOLD
    from tests.fixtures.ui2_preview_feed import get_preview_page_vm
    vm = get_preview_page_vm(P4_HOLD, "loaded")
    monkeypatch.setattr(T, "HOLD_CAP_TITLE", "建議持股區間")
    assert check_cap_chunks(_chunks(monkeypatch, vm))             # 既有守衛（用常數當 oracle）抓不到，本守衛必紅


def test_m2_reason_claims_open_goes_red(monkeypatch):
    chunks = _replace_in_cap(_loaded_chunks(monkeypatch), REASON_LITERAL, "市場端建議區間已開放")
    assert check_cap_chunks(chunks)


def test_m3_reason_claims_portfolio_risk_cap_goes_red(monkeypatch):
    chunks = _replace_in_cap(_loaded_chunks(monkeypatch), REASON_LITERAL, "Portfolio Risk Cap 已啟用")
    assert check_cap_chunks(chunks)


def test_m4_extra_sentence_in_cap_goes_red(monkeypatch):
    chunks = _replace_in_cap(_loaded_chunks(monkeypatch), REASON_LITERAL, REASON_LITERAL + "；持股上限已生效")
    assert check_cap_chunks(chunks)


def test_m5_title_suffix_goes_red(monkeypatch):
    chunks = _replace_in_cap(_loaded_chunks(monkeypatch), TITLE_LITERAL, TITLE_LITERAL + "（已啟用）")
    assert check_cap_chunks(chunks)


def test_m6_reason_word_changed_goes_red(monkeypatch):
    chunks = _replace_in_cap(_loaded_chunks(monkeypatch), "這不是投資上限", "這是投資上限")
    assert check_cap_chunks(chunks)


def test_m7_claim_added_outside_cap_goes_red(monkeypatch):
    chunks = _loaded_chunks(monkeypatch)
    chunks = chunks + ['<div>風險上限已啟用</div>']
    assert check_cap_chunks(chunks)


# ── O1 #1609 加嚴後的突變：新增同義宣稱（含標籤分隔、英文）注入整頁 → 必紅 ──────────────────────────────────────────
@pytest.mark.parametrize("inj", [
    "<div>持股上限已經啟用</div>", "<div>風險上限已可使用</div>", "<div>風險上限已提供</div>", "<div>持股上限已開通</div>",
    "<div>持股上限現在啟用</div>", "<div>持股上限啟用中</div>", "<div>風險上限生效中</div>", "<div>風險上限 enabled</div>",
    "<div>Risk Cap active</div>", "<div>風險上限已<b></b> 啟用</div>", "<div>持股上限<span>已</span><span>啟用</span></div>",
])
def test_m_new_synonym_claims_injected_go_red(monkeypatch, inj):
    assert check_cap_chunks(_loaded_chunks(monkeypatch) + [inj]) != []


def test_m_real_vm_count_is_exact(monkeypatch):
    """real VM 組數釘 == REAL_VM_COUNT：來源被清空或悄悄增加都需明確改常數。"""
    n = sum(1 for name, _ in _all_vms() if name.startswith("real/"))
    assert n == REAL_VM_COUNT


# ── O1 #1625 SHOULD：探針補句＋否定前綴／分支隔離（每個元素單獨移除即轉紅）─────────────────────────────
@pytest.mark.parametrize("txt", [
    "持股上限已能使用", "風險上限已落地", "Risk Cap 已套用", "投資上限已 套用", "持股上限 已 落地", "建議持股水位已能使用",
    "Risk Cap is live", "Risk Cap available", "Risk Cap launched", "持股上限 is live", "風險上限 Available", "Risk Cap Launched",
])
def test_o3_added_probe_phrases_are_flagged(txt):
    assert _claims(txt) != []


@pytest.mark.parametrize("txt", [
    "風險上限尚未落地", "持股上限未套用", "Risk Cap not live", "Risk Cap not available", "Risk Cap not launched",
    "Risk Cap not yet available", "Risk Cap unavailable", "Risk Cap inactive", "風險上限尚未能使用",
])
def test_o3_added_probe_negations_not_flagged(txt):
    assert _claims(txt) == []


# 否定字元（尚／未／不）逐一、逐分支隔離：緊貼動詞前 → 不算宣稱；移除該字元（或該 lookbehind）→ 其專屬案例轉紅。
@pytest.mark.parametrize("neg", ["尚", "未", "不"])
@pytest.mark.parametrize("body", ["已啟用", "已經啟用", "現已開放", "正式上線", "已能使用", "啟用中", "生效中"])
def test_o3_each_negation_char_blocks_each_branch(neg, body):
    assert _claims(f"持股上限{neg}{body}") == []
    assert _claims(f"持股上限{body}") != []          # 對照：沒有否定字元 → 宣稱


@pytest.mark.parametrize("neg", ["not ", "not yet "])
@pytest.mark.parametrize("word", ["enabled", "active", "live", "available", "launched"])
def test_o3_english_negation_lookbehinds_each_block(neg, word):
    assert _CLAIM_RE.search(f"Risk Cap {neg}{word}") is None      # 直接測正則（`_claims` 的 12 字窗會把過遠的主詞切掉＝空轉）
    assert _CLAIM_RE.search(f"Risk Cap {word}") is not None


def _flag_with(rx: str, txt: str) -> bool:
    """只測正則本身（不經 12 字主詞窗；窗是另一個機制，由上面的 `_claims` 案例鎖定）。"""
    return re.compile(rx, re.I).search(txt) is not None


@pytest.mark.parametrize("label,old,new,case", [
    ("drop_尚_from_prefix_class", r"(?<![尚未不現])(?:已經", r"(?<![未不現])(?:已經", "持股上限尚已啟用"),
    ("drop_未_from_prefix_class", r"(?<![尚未不現])(?:已經", r"(?<![尚不現])(?:已經", "持股上限未已啟用"),
    ("drop_不_from_prefix_class", r"(?<![尚未不現])(?:已經", r"(?<![尚未現])(?:已經", "持股上限不已啟用"),
    ("drop_現_from_prefix_class", r"(?<![尚未不現])(?:已經", r"(?<![尚未不])(?:已經", "持股上限尚現已開放"),
    ("drop_尚_from_suffix_class", r"|(?<![尚未不])(?:啟用|生效)", r"|(?<![未不])(?:啟用|生效)", "持股上限尚啟用中"),
    ("drop_未_from_suffix_class", r"|(?<![尚未不])(?:啟用|生效)", r"|(?<![尚不])(?:啟用|生效)", "持股上限未生效中"),
    ("drop_不_from_suffix_class", r"|(?<![尚未不])(?:啟用|生效)", r"|(?<![尚未])(?:啟用|生效)", "持股上限不啟用中"),
    ("drop_not_lookbehind", r"(?<!not )(?<!not yet )", r"(?<!not yet )", "Risk Cap not live"),
    ("drop_not_yet_lookbehind", r"(?<!not )(?<!not yet )", r"(?<!not )", "Risk Cap not yet live"),
    ("drop_suffix_branch", r"|(?<![尚未不])(?:啟用|生效)\s*中", "", "持股上限啟用中"),
    ("drop_english_branch", r"|(?<!not )(?<!not yet )\b(?:enabled|active|live|available|launched)\b", "", "Risk Cap live"),
    ("drop_added_verb_落地", "|落地", "", "風險上限已落地"),
    ("drop_added_word_launched", "|launched", "", "Risk Cap launched"),
])
def test_o3_mutations_of_the_claim_regex_do_not_survive(label, old, new, case):
    """對生產 `_CLAIM_RE.pattern` 做單點突變：專屬案例在生產正則下為宣稱（True），突變後必不再是（或不再被擋）。
    負向案例（尚／未／不／not）則是『生產＝不宣稱、突變＝宣稱』。"""
    pat = _CLAIM_RE.pattern
    assert old in pat, f"突變前提不成立：{label}"
    mutated = pat.replace(old, new, 1)
    prod, mut = _flag_with(pat, case), _flag_with(mutated, case)
    assert prod != mut, f"突變存活：{label}"

"""OneBrain G-4 摘要形狀驗證器（CANDIDATE；純函式、零 production caller、不接任何流程）。

出處（唯讀，原裁示逐字對照；皆為 `origin/main` 既有文字，本檔不新增、不放寬任何規則）：
  · R7 §6（docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md L56）：「摘要『最多五項、每項1–2句』為呈現候選、非硬上限
    （不覆寫原更嚴的適用文字契約）」。
  · GPT Q12（#1199 c7574516879）：「摘要依R7最多五項每項1–2句與更嚴已核文字契約，字元計數按原契約不自定」；
    MAX_ACTIONS 僅展示上限。
  · docs/vnext/ONEBRAIN_TOPIC_LENS_CONTRACT_V0_2026-12-04.md L28／L103：字數「未定」；「字數以 Python `len()` 計
    （含全形符號與 emoji 各計 1）；正式口徑待 Copy／設計 Gate」。
  · docs/vnext/PRESENTATION_CONTRACT_vNext_2026-10-29.md §Q8：1 句 ≤32 字（客戶原句豁免）——是否適用於 OneBrain 摘要句
    ＝待 GPT／客戶裁，**本檔不內建**，只提供可注入的 `max_chars_per_sentence`。

═══ 本檔做什麼／不做什麼 ═══
做：檢查一份「已結構化」摘要（項目序列 → 每項句子序列 → 句子字串）的**形狀**：
  1) 項數 1..`max_items`（預設＝R7 候選 5）；2) 每項句數 1..`max_sentences_per_item`（預設＝R7 候選 2）；
  3) 每句為非空 `str`、不含控制／格式／行段分隔字元、**不夾帶內部句終止符**（防「一個字串裝多句」）；
  4) 若呼叫端提供 `max_chars_per_sentence`，逐句字元數 ≤ 該值。
不做：不判語意／內容真假／是否為投資建議；不接 Digest／證據 ID（證據綁定屬 sidecar 與 grounding）；不切句（輸入就必須已按句切好）。
「候選 ≠ 硬上限」（GPT 具名修正 S4）：
  · 5 項／每項 1–2 句是 **R7 呈現候選**，不是正式契約上限。`max_items`／`max_sentences_per_item` 為可注入參數，
    預設＝候選；**可放寬或收緊**（正整數即可）——本檔不替未來正式契約永久禁止放寬，也不覆寫「更嚴的已核文字契約」
    （後者由呼叫端以較小參數注入）。
  · 結果分開表示：`structural_violations`（型別／空／控制字元／多句夾帶＝結構問題）與 `candidate_exceeded`
    （超出呈現候選／所給字元上限）。`ok`＝兩者皆空；`structure_ok`＝無結構問題。超出候選**不等於**內容違規。
  · 本檔**只檢查、不截斷、不丟棄、不重排**；不 import `MAX_ACTIONS`（其僅為展示上限）；不對「反證／必要證據／風控」做任何取捨——
    摘要候選不得成為遺漏必要證據的理由，證據完整性屬 sidecar／coverage／grounding。
  · 不內建任何字元／token 上限；`EXPOSED_LAYER_MAX_CHARS_PER_SENTENCE`（32）只是 UI 外露層既有契約的記錄，
    **不得**套用於完整 OneBrain 內容或證據，`validate_summary_shape` 預設不使用它。

═══ 字元計數口徑（不自定；二選一，皆為既有文字）════════════════════════════
  `COUNT_LEN`（預設，取嚴）＝ Lens 契約 L103：`len(sentence)`，即 Unicode code point 數；全形／半形／數字／標點／emoji 各計 1，
        **不做** East-Asian-width 加權、**不做** grapheme 群集合併。
        推導（為何取嚴）：count(s)=|{code points of s}|；任何把多個 code point 合併計 1 的口徑（grapheme／去空白）皆
        count' ≤ count，故以 code point 計永不低估 → 作為「上限檢查」時只會多擋、不會漏擋。
        例：「台股 A1」＝4（含半形空白）；「🙂」＝1；帶 U+FE0F 的「❤️」＝2（過計＝偏嚴，記入已知限制）；
        含 ZWJ（U+200D，Cf）的 emoji 序列因含格式字元被 `sentence_forbidden_char` 拒收。
  `COUNT_PLAIN` ＝ 既有 Gate 口徑（tests/test_p4_4_market_exposed_text.py `_plain`）：去 HTML 標籤、`**`、全部空白後的 `len`。
        因去除字元，count_plain ≤ count_len 恆成立（同一句，PLAIN 較寬鬆）；僅在呼叫端明確要求與 Gate 對齊時使用。
  `max_chars_per_sentence=None`（預設）＝**無已核數值上限**：不檢查長度，結果 `char_limit_defined=False`，
  `fully_checked=False`——「形狀 OK」≠「長度已核」。

═══ 句終止符（句數判定）═══
  終止符集合＝`。！？!?`；ASCII `.` 僅在「後接空白」時視為終止符（`3.5`、`v1.2` 不是）。
  只允許出現在句尾（可連續，如「？！」「！！」）；出現在句中 → `sentence_multi`（疑似多句塞一字串；fail-closed）。
  `…`／`……`／`；` 不是終止符。誤殺風險（例：句中引號內的「？」）＝已知限制，寧嚴勿漏。

⛔ 零 production caller；僅 import 標準庫。新增 caller 須走原 Stage F／OneBrain caller Gate（本檔不放行）。
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Optional

SHAPE_SCHEMA_VERSION = "digest_summary_shape.candidate.v0"

#: R7 §6 L56「最多五項、每項1–2句」＝**呈現候選**（非硬上限）；預設值，呼叫端可依正式契約注入其他值。
R7_MAX_ITEMS = 5
R7_MAX_SENTENCES_PER_ITEM = 2

#: UI 外露層「1 句 ≤32 字」（客戶原句豁免）：出處 docs/governance/UI_VISUAL_FIDELITY_GATE.md A8＋
#: PRESENTATION_CONTRACT Q8／PHASE3_SHARED_COMPONENTS_WIREFRAME L135。AI2 裁（#1664）：射程是 **UI 外露層**，
#: 不是 OneBrain 內容本身（⛔ 不得套用於完整 OneBrain 內容／證據），故 `validate_summary_shape` 預設仍不內建上限；本常數**僅供未來 UI2 外露層接線 PR 強制使用**
#: （接線 PR 驗收條件＝外露層摘要每句過 A8）。計數口徑沿 A8 既有實作＝`COUNT_PLAIN`
#: （tests/test_p4_4_market_exposed_text.py `_plain`：去標籤／粗體記號／全部空白後的 len，逐葉節點）。
#: 邊界：32 字通過、33 字不過（Q8 「≤32」；A8 表內另有「≥ 32 字」字樣與「> 32 字」並存＝文字不一致，
#: 本檔取 Q8／「>32 才不過」的較寬鬆讀法並在此揭露，待 A1／C1 原位統一）。客戶原句豁免不在本函式處理（呼叫端先剔除）。
EXPOSED_LAYER_MAX_CHARS_PER_SENTENCE = 32

COUNT_LEN = "len"      # Lens 契約 L103（預設，取嚴）
COUNT_PLAIN = "plain"  # 既有 Gate 口徑（去標籤／粗體記號／全部空白）
COUNT_MODES = (COUNT_LEN, COUNT_PLAIN)

# 原因碼
EMPTY_SUMMARY = "empty_summary"
NOT_SEQUENCE = "summary_not_sequence"
TOO_MANY_ITEMS = "too_many_items"
ITEM_NOT_SEQUENCE = "item_not_sequence"
EMPTY_ITEM = "empty_item"
TOO_MANY_SENTENCES = "too_many_sentences"
SENTENCE_NOT_STR = "sentence_not_str"
SENTENCE_EMPTY = "sentence_empty"
SENTENCE_FORBIDDEN_CHAR = "sentence_forbidden_char"
SENTENCE_MULTI = "sentence_multi"
SENTENCE_TOO_LONG = "sentence_too_long"
REASON_CODES = (EMPTY_SUMMARY, NOT_SEQUENCE, TOO_MANY_ITEMS, ITEM_NOT_SEQUENCE, EMPTY_ITEM, TOO_MANY_SENTENCES,
                SENTENCE_NOT_STR, SENTENCE_EMPTY, SENTENCE_FORBIDDEN_CHAR, SENTENCE_MULTI, SENTENCE_TOO_LONG)

#: 屬「呈現候選／所給上限」而非結構問題的原因碼（候選非硬上限；見模組 docstring）。
CANDIDATE_EXCEEDED_CODES = frozenset({TOO_MANY_ITEMS, TOO_MANY_SENTENCES, SENTENCE_TOO_LONG})

_TERMINATORS = "。！？!?"
_FORBIDDEN_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"})
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_ASCII_DOT_TERMINATOR_RE = re.compile(r"\.(?=\s)")


@dataclass(frozen=True)
class ShapeViolation:
    code: str
    item_index: int = -1       # 不屬任何項 → -1
    sentence_index: int = -1   # 不屬任何句 → -1


@dataclass(frozen=True)
class ShapeResult:
    ok: bool
    violations: tuple = ()
    #: 逐項逐句的字元數（僅對 str 句；其餘為 None）。供呼叫端核對口徑；非驗收值。
    counts: tuple = ()
    char_limit_defined: bool = False
    schema_version: str = SHAPE_SCHEMA_VERSION

    @property
    def structural_violations(self) -> tuple:
        """結構問題（型別／空／控制字元／多句夾帶）。"""
        return tuple(v for v in self.violations if v.code not in CANDIDATE_EXCEEDED_CODES)

    @property
    def candidate_exceeded(self) -> tuple:
        """超出呈現候選（項數／句數）或呼叫端給的字元上限；候選非硬上限，不等於內容違規。"""
        return tuple(v for v in self.violations if v.code in CANDIDATE_EXCEEDED_CODES)

    @property
    def structure_ok(self) -> bool:
        return not self.structural_violations

    @property
    def fully_checked(self) -> bool:
        """形狀通過 **且** 已提供數值字元上限。`ok and not char_limit_defined` ＝ 長度未核，不得當作長度通過。"""
        return self.ok and self.char_limit_defined


def count_chars(text: str, mode: str = COUNT_LEN) -> int:
    """依既有口徑計字數（見模組 docstring）。`text` 非 str／mode 不明 → `ValueError`（呼叫端程式錯誤）。"""
    if not isinstance(text, str):
        raise ValueError("count_chars 只接受 str")
    if mode == COUNT_LEN:
        return len(text)
    if mode == COUNT_PLAIN:
        return len(_WS_RE.sub("", _TAG_RE.sub("", text).replace("**", "")))
    raise ValueError(f"未知字元計數口徑：{mode!r}")


def _has_forbidden_char(s: str) -> bool:
    return any(unicodedata.category(c) in _FORBIDDEN_CATEGORIES for c in s)


def _has_inner_terminator(s: str) -> bool:
    body = s.rstrip(_TERMINATORS)           # 尾端連續終止符允許
    if any(c in _TERMINATORS for c in body):
        return True
    return bool(_ASCII_DOT_TERMINATOR_RE.search(body))


def _is_int(v: Any) -> bool:
    return type(v) is int


def _check_limits(max_items: Any, max_sent: Any, max_chars: Any, mode: Any) -> None:
    if not _is_int(max_items) or max_items < 1:
        raise ValueError(f"max_items 須為 ≥1 的 int（預設＝R7 候選 {R7_MAX_ITEMS}；候選非硬上限，可由正式契約注入）：{max_items!r}")
    if not _is_int(max_sent) or max_sent < 1:
        raise ValueError(
            f"max_sentences_per_item 須為 ≥1 的 int（預設＝R7 候選 {R7_MAX_SENTENCES_PER_ITEM}）：{max_sent!r}")
    if max_chars is not None and (not _is_int(max_chars) or max_chars < 1):
        raise ValueError(f"max_chars_per_sentence 須為 None 或 ≥1 的 int：{max_chars!r}")
    if mode not in COUNT_MODES:
        raise ValueError(f"count_mode 須為 {COUNT_MODES}：{mode!r}")


def validate_summary_shape(
    summary: Any,
    *,
    max_items: int = R7_MAX_ITEMS,
    max_sentences_per_item: int = R7_MAX_SENTENCES_PER_ITEM,
    max_chars_per_sentence: Optional[int] = None,
    count_mode: str = COUNT_LEN,
) -> ShapeResult:
    """檢查摘要形狀；資料問題一律回 `ShapeResult(ok=False, violations=…)`（不 raise、不吞），參數錯誤才 `ValueError`。

    `summary`＝`tuple|list` of 項；項＝`tuple|list` of 句；句＝`str`。其餘型別（含單一 str、dict、None、generator）→ 拒收。
    複雜度 O(總字元數)；空間 O(項數＋句數)。
    """
    _check_limits(max_items, max_sentences_per_item, max_chars_per_sentence, count_mode)
    defined = max_chars_per_sentence is not None
    if type(summary) not in (tuple, list):
        return ShapeResult(False, (ShapeViolation(NOT_SEQUENCE),), (), defined)
    viol: list = []
    counts: list = []
    if len(summary) == 0:
        viol.append(ShapeViolation(EMPTY_SUMMARY))
    elif len(summary) > max_items:
        viol.append(ShapeViolation(TOO_MANY_ITEMS))
    for i, item in enumerate(summary):
        if type(item) not in (tuple, list):
            viol.append(ShapeViolation(ITEM_NOT_SEQUENCE, i))
            counts.append(())
            continue
        if len(item) == 0:
            viol.append(ShapeViolation(EMPTY_ITEM, i))
        elif len(item) > max_sentences_per_item:
            viol.append(ShapeViolation(TOO_MANY_SENTENCES, i))
        row: list = []
        for j, s in enumerate(item):
            if not isinstance(s, str):
                viol.append(ShapeViolation(SENTENCE_NOT_STR, i, j))
                row.append(None)
                continue
            row.append(count_chars(s, count_mode))
            if s.strip() == "":
                viol.append(ShapeViolation(SENTENCE_EMPTY, i, j))
                continue
            if _has_forbidden_char(s):
                viol.append(ShapeViolation(SENTENCE_FORBIDDEN_CHAR, i, j))
                continue
            if _has_inner_terminator(s):
                viol.append(ShapeViolation(SENTENCE_MULTI, i, j))
            if defined and row[-1] > max_chars_per_sentence:
                viol.append(ShapeViolation(SENTENCE_TOO_LONG, i, j))
        counts.append(tuple(row))
    return ShapeResult(not viol, tuple(viol), tuple(counts), defined)

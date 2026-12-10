"""OneBrain 行動截斷追溯＋接續游標（P1；GPT Q12 c7574516879「MAX_ACTIONS 僅展示上限，必要分析全集不得截斷；
保留被截 ID／可回查／接續游標」「sidecar 須證明不是第二個 Digest：同一身份／版本／完整性／失效聯動」）。

純函式、離線：無 I/O／時鐘／網路／LLM／session。**零 production caller**（只供日後 producer 接線；本檔不接任何 UI／推播）。
單向由 `DecisionDigest`＋`ActionSelectionPlan` 衍生，**不是第二個 Digest**：只存 (HoldingKey, branch_code)／序位／
綁定雜湊，不複製 Fact、不含文案、不含任何判定；不改 Digest v1／coverage v1／builder 輸出。

- 全集＝`plan.ordered`（builder 既有 Q4 序；parity 測試已守 `chosen == ordered[:MAX_ACTIONS]`）。
- `omitted`＝`ordered[len(chosen):]`，逐筆保留可回查。
- `digest_id`＝`sha256(canonical JSON of digest.to_dict())`（同一身份＋完整性；Digest 任一位元改變 → 失效）。
- `cursor`＝`"<digest_id前16碼>:<next_index>"`（確定性；綁定 digest，換版即拒收）。
- `plan.evaluated=False` → `None`（未知≠空全集，⛔ 造「沒有被截」）。
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from shared.decision_digest import DecisionDigest, HoldingKey
from src.services.decision_digest_builder import ActionSelectionPlan

_CURSOR_PREFIX_LEN = 16


@dataclass(frozen=True)
class OmittedAction:
    """被截的一項候選行動（只有身份，無文案）。`index`＝在完整序 `plan.ordered` 中的 0 起序位。"""
    index: int
    key: HoldingKey
    branch_code: str


@dataclass(frozen=True)
class TruncationTrace:
    digest_id: str            # sha256 hex（同一身份／完整性）
    total: int                # len(plan.ordered)
    shown: int                # len(plan.chosen)
    omitted: tuple            # tuple[OmittedAction, ...]
    cursor: str | None        # 還有未展示 → 接續游標；沒有被截 → None


def digest_identity(digest: DecisionDigest) -> str:
    """Digest 的身份／完整性指紋：canonical JSON（排序鍵、無空白、ensure_ascii=False）的 sha256。
    ⚠️ `to_dict()` 會先 `assert_valid`——不合法 Digest 直接拋錯（Fail Loud，不替壞資料簽名）。"""
    if type(digest) is not DecisionDigest:
        raise TypeError(f"digest 必須是 DecisionDigest：{type(digest).__name__}")
    blob = json.dumps(digest.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _make_cursor(digest_id: str, next_index: int) -> str:
    return f"{digest_id[:_CURSOR_PREFIX_LEN]}:{next_index}"


def _plan_matches_digest(plan: ActionSelectionPlan, digest: DecisionDigest) -> bool:
    """plan 必須就是產出該 Digest 行動段的那一份：件數與逐項文字、順序皆相同（否則＝別的輸入算出的 plan）。"""
    items = digest.actions.items
    if len(items) != len(plan.chosen):
        return False
    return all(getattr(it, "text", None) == ch[2] for it, ch in zip(items, plan.chosen))


def build_truncation_trace(plan: ActionSelectionPlan, digest: DecisionDigest) -> TruncationTrace | None:
    """回傳被截追溯；`plan.evaluated=False` → None。plan 與 digest 不吻合 → ValueError（不猜、不拼接）。"""
    if type(plan) is not ActionSelectionPlan:
        raise TypeError(f"plan 必須是 ActionSelectionPlan：{type(plan).__name__}")
    did = digest_identity(digest)
    if not plan.evaluated:
        return None
    if not _plan_matches_digest(plan, digest):
        raise ValueError("plan 與 digest 的行動段不吻合（plan 非產出此 Digest 的同一份選取）")
    shown = len(plan.chosen)
    omitted = tuple(OmittedAction(index=i, key=k, branch_code=c)
                    for i, (k, c, _t) in enumerate(plan.ordered) if i >= shown)
    return TruncationTrace(digest_id=did, total=len(plan.ordered), shown=shown, omitted=omitted,
                           cursor=_make_cursor(did, shown) if omitted else None)


def verify_binding(trace: TruncationTrace, digest: DecisionDigest) -> bool:
    """trace 是否仍綁定這份 Digest（失效聯動）：Digest 被改／換版 → False。"""
    if type(trace) is not TruncationTrace:
        raise TypeError(f"trace 必須是 TruncationTrace：{type(trace).__name__}")
    return trace.digest_id == digest_identity(digest)


def next_omitted(trace: TruncationTrace, digest: DecisionDigest, cursor: Any, size: int) -> tuple:
    """自游標起取下一批被截項（至多 size 筆）；回 `(items, next_cursor_or_None)`。
    游標格式錯／綁定不符（換版）／序位越界 → ValueError；size 非正整數 → ValueError。"""
    if type(size) is not int or size < 1:
        raise ValueError(f"size 必須是正整數：{size!r}")
    if not verify_binding(trace, digest):
        raise ValueError("trace 與 digest 不再綁定（Digest 已變更）")
    if type(cursor) is not str or cursor.count(":") != 1:
        raise ValueError(f"游標格式錯誤：{cursor!r}")
    prefix, _, idx_s = cursor.partition(":")
    if prefix != trace.digest_id[:_CURSOR_PREFIX_LEN]:
        raise ValueError("游標不屬於此 Digest")
    if not idx_s.isascii() or not idx_s.isdigit():
        raise ValueError(f"游標序位錯誤：{cursor!r}")
    idx = int(idx_s)
    if idx < trace.shown or idx > trace.total:
        raise ValueError(f"游標序位越界：{idx}（允許 {trace.shown}..{trace.total}）")
    batch = tuple(o for o in trace.omitted if idx <= o.index < idx + size)
    nxt = idx + len(batch)
    return batch, (_make_cursor(trace.digest_id, nxt) if nxt < trace.total else None)


__all__ = ["OmittedAction", "TruncationTrace", "digest_identity", "build_truncation_trace",
           "verify_binding", "next_omitted"]

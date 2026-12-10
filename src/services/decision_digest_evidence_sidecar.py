"""OneBrain 證據限制側車（CANDIDATE；P1；GPT Q12 c7574516879「受控證據擴充候選：sidecar 須證明不是第二個
Digest／台帳，同一身份／版本／完整性／失效聯動」；AI2 切片核可 R7-S10-ONEBRAIN-EVIDENCE G-1）。

⚠️ **候選（非凍結）**：欄位名、`SIDECAR_SCHEMA_VERSION` 與失效規則皆為候選，凍結前須送 GPT。

純函式、離線：無 I/O／時鐘／網路／LLM／session。**零 production caller**（日後 producer 接線才用）。
**不是第二個 Digest**：無文案、無 Fact、無任何判定、無分數／信心；只攜帶「每一筆證據」的
反證／限制／權利三態、資料版本、Required/Optional/Excluded 標記與讀取狀態（含未讀原因），並以 `digest_id`
（`decision_digest_continuation.digest_identity`）綁定單一 Digest：Digest 任一位元改變 → `verify_binding`
回 False（失效聯動）。不改 Digest v1／coverage v1／截斷追溯。

設計鐵則（寫死）：
1. **空 ≠ 無**：反證／限制／權利各為三態 `NOT_EVALUATED`／`EVALUATED_NONE`／`EVALUATED_ITEMS`。
   只有 `EVALUATED_NONE` 才表示「已評估且沒有」；`NOT_EVALUATED` 表示沒評估，不得被讀成「沒有」。
2. `EVALUATED_ITEMS` 必須有 ≥1 個不重複的非空代碼字串；另兩態必須 items 為空（互斥，否則違規）。
3. **R/O/E 只是列舉值，本檔不附任何母集表**（母集成員屬 G-5，由 B1／P1／C1／AI2 另定）；預設 `UNCLASSIFIED`
   （＝未分類，不是 Optional）。
4. `data_version=None`＝**版本未知（缺口，使 `is_fully_evaluated` 為 False）**；「是否已讀」是**顯式狀態**
   `read_state`：預設 `NOT_EVALUATED`（＝未知，漏填即不完整），`READ`（已讀，須明示）、`UNREAD`（未讀，
   須附非空 `unread_reason`）；`unread_reason` 僅 `UNREAD` 時可有值。空字串皆不合法（不得用 "" 冒充有值）。
5. **完整性判定 `is_fully_evaluated` fail-closed**：任一筆有 NOT_EVALUATED（含三態面向未評估）、UNCLASSIFIED、
   `read_state != READ`（UNREAD，或讀取狀態未知＝漏填）、缺資料版本（含 EXCLUDED 項：其 data_version 語意待接線批定義、
   凍結前送 GPT〔含 read_state 三態與 data_version 規則〕，現況一律要求有版本），或側車本身不合法 → False。
   它只回答「有沒有未評估／未讀／讀取狀態未知的東西」，**不是**信心、也**不是**「可以放心」。
6. 不得含 confidence／score／safe／neutral 語意或欄位。
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any

from shared.decision_digest import DecisionDigest
from src.services.decision_digest_continuation import digest_identity

#: 候選版本（非凍結；與 Digest／coverage／截斷追溯版本互相獨立）。
SIDECAR_SCHEMA_VERSION: str = "digest_evidence_sidecar.candidate.v0"

# ── 三態（反證／限制／權利）─────────────────────────────────────────
NOT_EVALUATED: str = "NOT_EVALUATED"
EVALUATED_NONE: str = "EVALUATED_NONE"
EVALUATED_ITEMS: str = "EVALUATED_ITEMS"
EVAL_STATES: tuple = (NOT_EVALUATED, EVALUATED_NONE, EVALUATED_ITEMS)

# ── 讀取狀態（顯式；預設＝未知，不是「已讀」）──────────────────────────
READ_STATE_READ: str = "READ"
READ_STATE_UNREAD: str = "UNREAD"
READ_STATES: tuple = (NOT_EVALUATED, READ_STATE_READ, READ_STATE_UNREAD)

# ── Required／Optional／Excluded 標記（只有列舉值，無母集表）────────────────
SCOPE_REQUIRED: str = "REQUIRED"
SCOPE_OPTIONAL: str = "OPTIONAL"
SCOPE_EXCLUDED: str = "EXCLUDED"
SCOPE_UNCLASSIFIED: str = "UNCLASSIFIED"
SCOPES: tuple = (SCOPE_REQUIRED, SCOPE_OPTIONAL, SCOPE_EXCLUDED, SCOPE_UNCLASSIFIED)


@dataclass(frozen=True)
class EvalBlock:
    """一個面向（反證／限制／權利）的三態。`items`＝代碼（證據 id／限制碼／權利碼），**不是文案**。"""
    state: str = NOT_EVALUATED
    items: tuple = ()


@dataclass(frozen=True)
class EvidenceNote:
    """單一筆證據的限制揭露。`evidence_id` 為呼叫端既有的證據／事實識別碼（本檔不產生、不解析）。"""
    evidence_id: str
    scope: str = SCOPE_UNCLASSIFIED
    data_version: str | None = None
    counter_evidence: EvalBlock = field(default_factory=EvalBlock)
    limitations: EvalBlock = field(default_factory=EvalBlock)
    rights: EvalBlock = field(default_factory=EvalBlock)
    read_state: str = NOT_EVALUATED          # NOT_EVALUATED（預設，未知）／READ（已讀，須明示）／UNREAD
    unread_reason: str | None = None         # 僅 UNREAD 時必填（非空）；其餘必為 None


@dataclass(frozen=True)
class EvidenceSidecar:
    digest_id: str            # 綁定的 Digest 身份（sha256 hex）
    notes: tuple              # tuple[EvidenceNote, ...]
    schema_version: str = SIDECAR_SCHEMA_VERSION


def _opt_str(name: str, v: Any, out: list) -> None:
    if v is not None and (type(v) is not str or not v.strip()):
        out.append(f"{name}: 須為 None 或非空字串，實得 {v!r}")


def _check_block(name: str, b: Any, out: list) -> None:
    if type(b) is not EvalBlock:
        out.append(f"{name}: 須為 EvalBlock，實得 {type(b).__name__}")
        return
    if b.state not in EVAL_STATES:
        out.append(f"{name}.state: 不在 {EVAL_STATES}：{b.state!r}")
        return
    if type(b.items) is not tuple:
        out.append(f"{name}.items: 須為 tuple，實得 {type(b.items).__name__}")
        return
    if b.state == EVALUATED_ITEMS:
        if not b.items:
            out.append(f"{name}: EVALUATED_ITEMS 須有 ≥1 個代碼（空 ≠ 無）")
        if any(type(i) is not str or not i.strip() for i in b.items):
            out.append(f"{name}.items: 代碼須為非空字串")
        elif len(set(b.items)) != len(b.items):
            out.append(f"{name}.items: 代碼不得重複")
    elif b.items:
        out.append(f"{name}: 狀態 {b.state} 不得帶 items")


def validate_sidecar(s: Any) -> tuple:
    """回傳違規訊息 tuple（空＝合法）。不拋例外（輸入不合法也只回違規）。"""
    out: list = []
    if type(s) is not EvidenceSidecar:
        return (f"sidecar 須為 EvidenceSidecar，實得 {type(s).__name__}",)
    if s.schema_version != SIDECAR_SCHEMA_VERSION:
        out.append(f"schema_version: 期望 {SIDECAR_SCHEMA_VERSION!r}，實得 {s.schema_version!r}")
    if type(s.digest_id) is not str or len(s.digest_id) != 64 or any(c not in "0123456789abcdef" for c in s.digest_id):
        out.append(f"digest_id: 須為 sha256 hex（64 碼小寫），實得 {s.digest_id!r}")
    if type(s.notes) is not tuple:
        out.append(f"notes: 須為 tuple，實得 {type(s.notes).__name__}")
        return tuple(out)
    seen: set = set()
    for i, n in enumerate(s.notes):
        p = f"notes[{i}]"
        if type(n) is not EvidenceNote:
            out.append(f"{p}: 須為 EvidenceNote，實得 {type(n).__name__}")
            continue
        if type(n.evidence_id) is not str or not n.evidence_id.strip():
            out.append(f"{p}.evidence_id: 須為非空字串")
        elif n.evidence_id in seen:
            out.append(f"{p}.evidence_id: 重複 {n.evidence_id!r}")
        else:
            seen.add(n.evidence_id)
        if n.scope not in SCOPES:
            out.append(f"{p}.scope: 不在 {SCOPES}：{n.scope!r}")
        _opt_str(f"{p}.data_version", n.data_version, out)
        _opt_str(f"{p}.unread_reason", n.unread_reason, out)
        if n.read_state not in READ_STATES:
            out.append(f"{p}.read_state: 不在 {READ_STATES}：{n.read_state!r}")
        elif n.read_state == READ_STATE_UNREAD and n.unread_reason is None:
            out.append(f"{p}: UNREAD 須附 unread_reason")
        elif n.read_state != READ_STATE_UNREAD and n.unread_reason is not None:
            out.append(f"{p}: 狀態 {n.read_state} 不得帶 unread_reason")
        _check_block(f"{p}.counter_evidence", n.counter_evidence, out)
        _check_block(f"{p}.limitations", n.limitations, out)
        _check_block(f"{p}.rights", n.rights, out)
    return tuple(out)


def assert_sidecar_valid(s: Any) -> None:
    v = validate_sidecar(s)
    if v:
        raise ValueError("EvidenceSidecar 不合法：" + "；".join(v))


def build_sidecar(digest: DecisionDigest, notes: Any) -> EvidenceSidecar:
    """以 Digest 身份綁定一組證據限制揭露。Digest 不合法 → 拋錯（沿 `digest_identity`，不替壞資料簽名）；
    notes 不合法 → ValueError。"""
    try:
        _notes = tuple(notes)
    except TypeError as e:
        raise ValueError(f"notes 須為可迭代的 EvidenceNote 序列，實得 {type(notes).__name__}") from e
    s = EvidenceSidecar(digest_id=digest_identity(digest), notes=_notes)
    assert_sidecar_valid(s)
    return s


def verify_binding(sidecar: Any, digest: Any) -> bool:
    """側車是否仍綁定此 Digest（身份一致且側車合法）。任何例外／不合法 → False（fail-closed，不拋）。"""
    try:
        return not validate_sidecar(sidecar) and sidecar.digest_id == digest_identity(digest)
    except Exception:  # noqa: BLE001 — 失效聯動：驗證過程出錯＝不可信
        return False


def sidecar_identity(sidecar: EvidenceSidecar) -> str:
    """側車自身的完整性指紋（canonical JSON 的 sha256）；不合法 → ValueError。"""
    assert_sidecar_valid(sidecar)
    blob = json.dumps(asdict(sidecar), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def is_fully_evaluated(sidecar: Any) -> bool:
    """fail-closed 完整性：無任何未評估／未分類／未讀（含讀取狀態未知）／缺版本項，且至少一筆、側車合法。
    ⚠️ 不是信心、不是「可以放心」；空 notes → False（沒有任何證據可言完整）。
    ⚠️ **本函式不含 Digest 綁定**：呼叫端須另以 `verify_binding(sidecar, digest)` 確認側車仍屬此 Digest；
    `evidence_id` 是否對得上 Digest／證據母集屬 G-5（本檔不核）；`notes` 的**順序**屬身分指紋的一部分。"""
    if validate_sidecar(sidecar) or not sidecar.notes:
        return False
    for n in sidecar.notes:
        if (n.scope == SCOPE_UNCLASSIFIED or n.data_version is None or n.read_state != READ_STATE_READ
                or NOT_EVALUATED in (n.counter_evidence.state, n.limitations.state, n.rights.state)):
            return False
    return True


__all__ = [
    "SIDECAR_SCHEMA_VERSION", "NOT_EVALUATED", "EVALUATED_NONE", "EVALUATED_ITEMS", "EVAL_STATES",
    "SCOPE_REQUIRED", "SCOPE_OPTIONAL", "SCOPE_EXCLUDED", "SCOPE_UNCLASSIFIED", "SCOPES",
    "READ_STATE_READ", "READ_STATE_UNREAD", "READ_STATES",
    "EvalBlock", "EvidenceNote", "EvidenceSidecar", "validate_sidecar", "assert_sidecar_valid",
    "build_sidecar", "verify_binding", "sidecar_identity", "is_fully_evaluated",
]

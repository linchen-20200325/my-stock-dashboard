"""shared/c17_quarantine.py — AUD-C17 離線隔離名單的純函式（Q13；L0，無 consumer）。

目的：`_find_col` 子字串誤配（已於 #1591 修正）使既有季快照中少數「已證可見」的 (股號, 季別) 值未核。
本模組只做**離線契約**：載入並驗證 manifest、對候選集合套用隔離，回傳可稽核結果物。
⛔ 不接 cron／workflow／UI／LINE；不讀寫私人 Sheet；不改既有 cohort；結果的 `note` 僅供 log／PR 證據，不得渲染到任何 UI。

規則（GPT Q13 a–e）：
  * 候選含 manifest 配對 → **只擋該檔**；**不遞補**、保序；揭露 requested_n／actual_n／排除原因。
  * 空集合（無候選或全被擋）→ actual_n=0 且 `ok=False`（不造「成功」假象、不偽造績效）。
  * manifest 空 ＝ no-op（候選原樣通過）。
  * 排序母體有效性無法證明 → 下一 cohort 凍結不可判；本名單僅已知可見子集（見 manifest `_comment`；`note` 必含此聲明）。
  * 配對鍵＝(stock_id, season)；`season` 為 "{民國年}Q{季}" 字串（與 data_cache/fundamentals/{market}_{roc}Q{season}.parquet 同格式，如 "115Q2"）。
    候選以 `seasons`（該檔排序所依賴的季別集合）帶入；任一季別與同檔 manifest 季別相符即擋。
  * 候選形狀 fail-closed（manifest 為空時亦驗）：缺 stock_id／stock_id 空白或含 "."（不在此自行正規化，日後由接入批走
    normalize_ticker SSOT）、`seasons` 缺鍵或非 list／tuple／set／frozenset（含 str／None）、元素不合 "115Q2" 格式、或 `seasons` 為空集合（至少 1 元素；≥2 留接入批）→ ValueError。
  * ⚠ 契約（caller 責任，接入批強制）：`seasons` 須含**本期＋去年同季**（YoY 依賴 prev 季）。只帶本期時，只在去年同季
    (如 114Q2) 有名單列的檔**不會**被擋——本模組不推測 caller 沒帶的季別，亦不加 required_seasons 參數。
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence, Tuple

MANIFEST_PATH = Path(__file__).resolve().parent / "c17_quarantine_manifest.json"
REQUIRED_ENTRY_KEYS = ("stock_id", "season", "reason", "data_version", "release_condition")
_SEASON_RE = re.compile(r"^[0-9]{3}Q[1-4]$")
#: Q34（GPT c7581270667 01:20Z／AI2 定案 02:01Z）manifest schema_version=2：只接受 2；缺或未知＝拒收（fail-closed）。
MANIFEST_SCHEMA_VERSION = 2
#: manifest_version 下限（程式常數；⛔ 不放 manifest 檔）。每次更新 manifest 的同一 PR 必須同步 bump 本常數（只防事後回退／衝突合併回舊檔）。
C17_MIN_MANIFEST_VERSION = 1
_MANIFEST_V2_KEYS = {"_comment", "version", "entries", "schema_version", "manifest_version",
                     "effective_quarters", "covered_quarters", "generated_at", "basis", "reviewed_by",
                     "snapshot_source", "snapshot_updated_at"}
_GENERATED_AT_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2})?(Z|\+00:00)$")   # 拒：緊湊式／微秒／空白分隔／-00:00
_BASIS_RE = re.compile(r"^(PR#[1-9][0-9]*|[0-9a-f]{7,40})$")   # PR# 必須 ≥1（拒 PR#0／前導 0）；[0-9] 避免 \d 吃全形數字
_ROLE_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")
POPULATION_CAVEAT = "排序母體有效性無法證明（同號錯值離線不可偵）→ 下一 cohort 凍結不可判；本名單僅已知可見子集"


class ManifestError(ValueError):
    """manifest 缺欄／格式錯誤——載入即 raise，不吞。"""


@dataclass(frozen=True)
class Exclusion:
    stock_id: str
    season: str
    reason: str


@dataclass(frozen=True)
class QuarantineResult:
    kept: Tuple[Mapping, ...]
    excluded: Tuple[Exclusion, ...]
    requested_n: int
    actual_n: int
    ok: bool
    note: str


def validate_manifest(data: object) -> Tuple[Mapping, ...]:
    if not isinstance(data, Mapping):
        raise ManifestError("manifest root must be an object")
    extra = set(data) - {"_comment", "version", "entries"}
    if extra:
        raise ManifestError(f"unexpected manifest keys: {sorted(extra)}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ManifestError("manifest.entries must be a list")
    seen = set()
    for i, e in enumerate(entries):
        if not isinstance(e, Mapping):
            raise ManifestError(f"entries[{i}] must be an object")
        unknown = set(e) - set(REQUIRED_ENTRY_KEYS)
        if unknown:
            raise ManifestError(f"entries[{i}] unexpected keys: {sorted(unknown)}")
        for k in REQUIRED_ENTRY_KEYS:
            v = e.get(k)
            if not isinstance(v, str) or not v.strip():
                raise ManifestError(f"entries[{i}].{k} missing or empty")
        if not _SEASON_RE.match(e["season"]):
            raise ManifestError(f"entries[{i}].season must look like '115Q2', got {e['season']!r}")
        key = (e["stock_id"].strip(), e["season"])
        if key in seen:
            raise ManifestError(f"duplicate (stock_id, season): {key}")
        seen.add(key)
    return tuple(entries)


def load_manifest(path: Path | str = MANIFEST_PATH) -> Tuple[Mapping, ...]:
    """讀並驗證 manifest；缺欄即 raise。"""
    return validate_manifest(json.loads(Path(path).read_text(encoding="utf-8")))


_SEASONS_TYPES = (list, tuple, set, frozenset)


def _validate_candidate(i: int, c: object) -> Tuple[str, Tuple[str, ...]]:
    if not isinstance(c, Mapping):
        raise ValueError(f"candidates[{i}] must be a mapping")
    if "stock_id" not in c or c["stock_id"] is None:
        raise ValueError(f"candidates[{i}] missing stock_id")
    sid = str(c["stock_id"]).strip()
    if not sid:
        raise ValueError(f"candidates[{i}].stock_id is empty")
    if "." in sid:
        raise ValueError(f"candidates[{i}].stock_id {sid!r} has a '.' suffix; normalize upstream (not done here)")
    if "seasons" not in c or not isinstance(c["seasons"], _SEASONS_TYPES):
        raise ValueError(f"candidates[{i}].seasons must be a list/tuple/set/frozenset of 'NNNQn' strings")
    seasons = tuple(c["seasons"])
    if not seasons:
        raise ValueError(f"candidates[{i}].seasons is empty (need at least 1 element; >=2 is enforced by the integration batch)")
    for s in seasons:
        if not isinstance(s, str) or not _SEASON_RE.match(s):
            raise ValueError(f"candidates[{i}].seasons has invalid element {s!r}")
    return sid, seasons


def apply_quarantine(
    candidates: Sequence[Mapping],
    manifest: Iterable[Mapping],
    *,
    requested_n: int,
) -> QuarantineResult:
    """純函式：保序、不遞補、只擋 (stock_id, season) 命中者。`manifest` 為 `load_manifest`／`validate_manifest` 的輸出。"""
    pairs = {}
    for e in manifest:
        pairs[(str(e["stock_id"]).strip(), e["season"])] = e["reason"]
    validated = [_validate_candidate(i, c) for i, c in enumerate(candidates)]   # manifest 空時也驗形狀
    kept, excluded = [], []
    for c, (sid, seasons) in zip(candidates, validated):
        hit = None
        for s in seasons:
            if (sid, s) in pairs:
                hit = s
                break
        if hit is None:
            kept.append(c)
        else:
            excluded.append(Exclusion(sid, hit, pairs[(sid, hit)]))
    n = len(kept)
    note = (f"requested_n={requested_n} actual_n={n} excluded={len(excluded)}"
            + ("".join(f"；{x.stock_id}@{x.season}：{x.reason}" for x in excluded))
            + f"｜{POPULATION_CAVEAT}")
    if n == 0:
        note += "｜無樣本（不構成成功）"
    return QuarantineResult(tuple(kept), tuple(excluded), int(requested_n), n, n > 0, note)


# ── Q34：manifest schema_version=2（版本／生效當期／證據欄；人工逐季宣告，不由程式導出）──────────────────────────
@dataclass(frozen=True)
class ManifestMeta:
    """v2 manifest 的已驗證後設資料。`reviewed_by` 只是角色碼＝人工宣告（attestation），**不是身分驗證**；不得出現在任何公開 log。"""
    schema_version: int
    manifest_version: int
    effective_quarters: Tuple[str, ...]
    generated_at: str
    basis: str
    reviewed_by: str
    covered_quarters: Tuple[str, ...] = ()
    snapshot_source: str = ""
    snapshot_updated_at: str = ""


_SNAPSHOT_UPDATED_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}(T[0-9]{2}:[0-9]{2}(:[0-9]{2})?(Z|\+00:00))?$")


def _quarter_start_utc(q: str) -> "_dt.datetime":
    """'115Q2' → 2026-04-01T00:00Z（民國年＋1911；Q1=1 月、Q2=4 月、Q3=7 月、Q4=10 月）。格式已由呼叫端驗過。"""
    return _dt.datetime(int(q[:3]) + 1911, (int(q[4]) - 1) * 3 + 1, 1, tzinfo=_dt.timezone.utc)


def _prev_year_same_quarter(q: str) -> str:
    return f"{int(q[:3]) - 1:03d}{q[3:]}" if int(q[:3]) > 1 else q


def _parse_utc_aware(v: object) -> "_dt.datetime":
    """ISO 8601；必須 UTC aware（utcoffset()==0；`Z`／`+00:00`）。+08:00 等非 UTC、naive、非 ISO 一律拒收（不正規化）。"""
    if not (isinstance(v, str) and v.strip()):
        raise ManifestError("manifest.generated_at missing or empty")
    raw = v.strip()
    if not _GENERATED_AT_RE.match(raw):
        raise ManifestError("manifest.generated_at must be ISO 8601 extended form (YYYY-MM-DDTHH:MM[:SS]Z)")
    try:
        d = _dt.datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError as e:
        raise ManifestError("manifest.generated_at is not ISO 8601") from e
    if d.tzinfo is None or d.utcoffset() != _dt.timedelta(0):
        raise ManifestError("manifest.generated_at must be timezone-aware UTC (offset 0)")
    return d


def validate_manifest_v2(data: object, *, now: "_dt.datetime | None" = None) -> Tuple[Tuple[Mapping, ...], ManifestMeta]:
    """Q34：嚴格驗證 v2 manifest → (entries, meta)。⛔ v1（無 schema_version）或未知版本一律拒收；舊鍵 `version` 可並存、不作判定。
    effective_quarters 只能恰含一季＝人工宣告的當期（S-1）；covered_quarters＝人工宣告「本名單已逐季核對過」的全部依賴季別（唯一、非空、含當期與去年同季）；
    entries.season ⊆ covered_quarters（載入期不變量）。snapshot_source／snapshot_updated_at＝**檔級**來源證據（只記錄，不參與比對；非真 vintage，修訂不可溯）。
    generated_at 須 UTC aware 且 ≤ 執行當下（S-2）；manifest_version 須 type is int 且 ≥ C17_MIN_MANIFEST_VERSION（S-3）。"""
    if not isinstance(data, Mapping):
        raise ManifestError("manifest root must be an object")
    extra = set(data) - _MANIFEST_V2_KEYS
    if extra:
        raise ManifestError(f"unexpected manifest keys: {sorted(extra)}")
    sv = data.get("schema_version")
    if type(sv) is not int or sv != MANIFEST_SCHEMA_VERSION:
        raise ManifestError("manifest.schema_version must be int 2 (legacy/unknown manifest rejected; human update required)")
    mv = data.get("manifest_version")
    if type(mv) is not int:
        raise ManifestError("manifest.manifest_version must be int")
    if mv < C17_MIN_MANIFEST_VERSION:
        raise ManifestError("manifest.manifest_version below required floor")
    eq = data.get("effective_quarters")
    if not isinstance(eq, list) or len(eq) != 1 or not isinstance(eq[0], str) or not _SEASON_RE.match(eq[0]):
        raise ManifestError("manifest.effective_quarters must be a list of exactly one 'NNNQn' string (the declared current quarter)")
    gen = _parse_utc_aware(data.get("generated_at"))
    _now = now if now is not None else _dt.datetime.now(_dt.timezone.utc)
    if gen > _now:
        raise ManifestError("manifest.generated_at is in the future")
    basis = data.get("basis")
    if not isinstance(basis, str) or not _BASIS_RE.match(basis):
        raise ManifestError("manifest.basis must be 'PR#NNNN' or a 7-40 hex commit id")
    rb = data.get("reviewed_by")
    if not isinstance(rb, str) or not _ROLE_RE.match(rb):
        raise ManifestError("manifest.reviewed_by must be a role code (attestation, not identity)")
    entries = validate_manifest({"entries": data.get("entries")})        # 逐列檢查沿用 v1 驗證（不放寬）
    cq = data.get("covered_quarters")
    if (not isinstance(cq, list) or not cq or len(set(cq)) != len(cq)
            or any(not (isinstance(x, str) and _SEASON_RE.match(x)) for x in cq)):
        raise ManifestError("manifest.covered_quarters must be a non-empty list of unique 'NNNQn' strings "
                            "(every quarter the ranking depends on that this manifest was reviewed against)")
    src_ = data.get("snapshot_source")
    if not isinstance(src_, str) or not src_.strip() or src_ != src_.strip() or len(src_) > 200:
        raise ManifestError("manifest.snapshot_source must be a non-empty trimmed string (file-level source evidence)")
    upd = data.get("snapshot_updated_at")
    if not isinstance(upd, str) or not _SNAPSHOT_UPDATED_RE.match(upd):
        raise ManifestError("manifest.snapshot_updated_at must be 'YYYY-MM-DD' or ISO 8601 extended datetime (file-level evidence)")
    _q_start = _quarter_start_utc(eq[0])
    if gen < _q_start:
        raise ManifestError("manifest.generated_at is earlier than the declared current quarter start (stale manifest)")
    need = {eq[0], _prev_year_same_quarter(eq[0])}
    if need - set(cq):
        raise ManifestError(f"manifest.covered_quarters must include the current and prior-year same quarter: {sorted(need - set(cq))}")
    bad = sorted({str(e["season"]) for e in entries} - set(cq))
    if bad:
        raise ManifestError(f"manifest.entries season outside covered_quarters: {bad}")
    return entries, ManifestMeta(sv, mv, (eq[0],), gen.isoformat(), basis, rb, tuple(sorted(cq)), src_, upd)


def load_manifest_v2(path: Path | str = MANIFEST_PATH, *, now: "_dt.datetime | None" = None) -> Tuple[Tuple[Mapping, ...], ManifestMeta]:
    """讀並嚴格驗證 v2 manifest（旗標開啟路徑專用）。v1 檔→ManifestError（呼叫端 fail-closed，exit 1）。"""
    return validate_manifest_v2(json.loads(Path(path).read_text(encoding="utf-8")), now=now)

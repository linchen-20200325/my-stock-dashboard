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

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence, Tuple

MANIFEST_PATH = Path(__file__).resolve().parent / "c17_quarantine_manifest.json"
REQUIRED_ENTRY_KEYS = ("stock_id", "season", "reason", "data_version", "release_condition")
_SEASON_RE = re.compile(r"^\d{3}Q[1-4]$")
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

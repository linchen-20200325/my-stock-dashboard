"""src/data/stock/official_cache_store.py — 官方資料「本地快取檔」與「嘗試帳本」的讀寫（L1；**只碰檔案**）。

範圍（P1 第一切片 S1；客戶 r47 條件式批准下的隔離工程）
======================================================
- **不連網、不取時鐘、不解析官方資料、不 import streamlit／網路套件／client／parser**：本檔只負責把「呼叫端給的 dict」安全地寫進
  `data_cache/official/` 並原樣讀回；內容的意義（官方原文是否可用、sha 是否相符）由 L3 讀取層重驗，**本檔不背書內容**。
- 兩種檔：
  1. **快取檔**（`read_cache`／`write_cache_atomic`）：呼叫端給的 JSON 物件，原子寫入（同目錄 tmp → fsync → `os.replace` → 目錄 fsync）。
     中途失敗不留半檔、不動既有檔。
  2. **嘗試帳本**（`read_ledger`／`append_ledger`）：跨行程防重用。每筆 `{taipei_day, attempted_at, outcome}`，最多保留
     `LEDGER_MAX_ENTRIES` 筆（只留最新）；寫入同樣原子。

§1 Fail Loud
============
- 讀取只回三態：`ok`／`missing`（檔案不存在＝正常的第一次）／`corrupt`（讀不到、不是合法 JSON、結構不符；**一律不補值、不猜**）。
  帳本 `corrupt` 時呼叫端必須 fail closed（不得當成空帳本繼續取數）。
- 寫入失敗一律 raise（`OSError`／`ValueError`），不吞例外、不回傳「假成功」。

檔案格式常數（SSOT；L3 producer 與 reader 共用，故放在這一層）
============================================================
`SCHEMA_*`／`DATASET_FMTQIK`／檔名。快取檔的欄位（schema／endpoint_id／source／dataset／url／fetched_at／as_of／n_rows／body_sha256／body_text）
由 producer 寫、reader 驗；本檔只負責「是個 JSON 物件」。
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: 預設快取目錄（repo 根下 `data_cache/official/`）；皆可由呼叫端注入（測試用 tmp_path）。
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[3] / "data_cache" / "official"

#: 檔名（相對快取目錄）。
CACHE_FILENAME_FMTQIK = "twse_fmtqik.json"
LEDGER_FILENAME_FMTQIK = "twse_fmtqik.attempts.json"

#: 格式版本字串（格式不相容時改版；reader 遇到不認得的版本一律判 invalid）。
SCHEMA_FMTQIK_CACHE = "official-twse-fmtqik-cache/1"
SCHEMA_ATTEMPT_LEDGER = "official-attempt-ledger/1"

#: 政府資料開放平臺資料集識別（顯名／溯源用，不改值）。
DATASET_FMTQIK = "data.gov.tw:dataset:11672"
#: 快取檔 `url` 欄的**紀錄字串**（溯源用）。實際取數 URL 的 SSOT 在 L1 client 的固定允許清單；兩者相等由測試釘住（本檔不 import client）。
URL_FMTQIK_RECORDED = "https://openapi.twse.com.tw/v1/exchangeReport/FMTQIK"

#: 帳本最多保留的筆數（只留最新的 N 筆）。
LEDGER_MAX_ENTRIES = 30

# ── 讀取三態 ──────────────────────────────────────────────────────────
READ_OK = "ok"
READ_MISSING = "missing"
READ_CORRUPT = "corrupt"

# ── 固定原因碼（不含檔案內容、不含例外原文）──────────────────────────────
REASON_UNREADABLE = "unreadable"
REASON_NOT_UTF8 = "not_utf8"
REASON_NOT_JSON = "not_json"
REASON_NOT_OBJECT = "not_object"
REASON_BAD_SCHEMA = "bad_schema"
REASON_BAD_ENTRY = "bad_entry"

_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.json")
_DAY_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_OUTCOME_RE = re.compile(r"[a-z][a-z_]{0,31}")
_ENTRY_KEYS = frozenset({"taipei_day", "attempted_at", "outcome"})
_FILE_MODE = 0o644


@dataclass(frozen=True)
class CacheRead:
    """`read_cache` 的結果。`data` 只在 `state == READ_OK` 時非 None（呼叫端給的 JSON 物件，未驗內容）。"""
    state: str
    data: dict | None
    reason: str | None


@dataclass(frozen=True)
class LedgerEntry:
    """一次嘗試（取數）的紀錄。`taipei_day`＝台北日曆日 ISO；`attempted_at`＝UTC ISO；`outcome`＝呼叫端定義的固定短碼。"""
    taipei_day: str
    attempted_at: str
    outcome: str

    def __post_init__(self) -> None:
        if not (isinstance(self.taipei_day, str) and _DAY_RE.fullmatch(self.taipei_day)):
            raise ValueError("taipei_day must be an ISO date string")
        if not (isinstance(self.attempted_at, str) and self.attempted_at and len(self.attempted_at) <= 64
                and self.attempted_at.isascii()):
            raise ValueError("attempted_at must be a short ASCII string")
        if not (isinstance(self.outcome, str) and _OUTCOME_RE.fullmatch(self.outcome)):
            raise ValueError("outcome must be a short snake_case code")


@dataclass(frozen=True)
class LedgerRead:
    """`read_ledger` 的結果。`entries` 依檔內順序（舊→新）；只在 `ok` 才可能非空。`missing`＝尚無帳本（等同空帳本）。`corrupt`＝呼叫端必須 fail closed。"""
    state: str
    entries: tuple[LedgerEntry, ...]
    reason: str | None


# ── 內部 ──────────────────────────────────────────────────────────────
def _dir(cache_dir: Any) -> Path:
    return DEFAULT_CACHE_DIR if cache_dir is None else Path(cache_dir)


def _checked_name(filename: Any) -> str:
    if not isinstance(filename, str) or _FILENAME_RE.fullmatch(filename) is None:
        raise ValueError("filename must be a plain *.json file name")
    return filename


def _reject_constant(_name: str) -> Any:
    raise ValueError("NaN／Infinity not allowed")


def _no_duplicate_keys(pairs: list) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def _read_json_object(path: Path) -> tuple[str, dict | None, str | None]:
    """→ (state, 物件, 原因碼)。檔案不存在＝missing；其餘任何讀不到／解不開／不是物件＝corrupt。"""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return READ_MISSING, None, None
    except OSError:
        return READ_CORRUPT, None, REASON_UNREADABLE
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return READ_CORRUPT, None, REASON_NOT_UTF8
    try:
        obj = json.loads(text, object_pairs_hook=_no_duplicate_keys, parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        return READ_CORRUPT, None, REASON_NOT_JSON
    if not isinstance(obj, dict):
        return READ_CORRUPT, None, REASON_NOT_OBJECT
    return READ_OK, obj, None


def _fsync_dir(directory: Path) -> None:
    """盡力把目錄項目落盤（POSIX）；平台不支援時回傳——資料檔本身已 fsync，目錄 fsync 只是額外的耐久性。"""
    try:
        fd = os.open(str(directory), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        return
    finally:
        os.close(fd)


def _discard(path: str) -> None:
    """盡力刪除 tmp 檔；刪不掉就留著，**原例外優先**（呼叫端的 `raise` 照常往上拋，不被這裡的失敗蓋掉）。"""
    try:
        os.unlink(path)
    except OSError:
        return


def _write_json_atomic(directory: Path, filename: str, payload: dict) -> Path:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    data = text.encode("utf-8")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    fd, tmp_name = tempfile.mkstemp(dir=str(directory), prefix=f".{filename}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_name, _FILE_MODE)
        os.replace(tmp_name, target)
    except BaseException:
        _discard(tmp_name)
        raise
    _fsync_dir(directory)
    return target


# ── 快取檔 ────────────────────────────────────────────────────────────
def read_cache(filename: str = CACHE_FILENAME_FMTQIK, *, cache_dir: Any = None) -> CacheRead:
    """讀快取檔 → `CacheRead`。不驗內容（只保證是 JSON 物件）；缺檔＝`missing`，其餘問題＝`corrupt`（不補值）。"""
    state, obj, reason = _read_json_object(_dir(cache_dir) / _checked_name(filename))
    return CacheRead(state=state, data=obj, reason=reason)


def write_cache_atomic(payload: dict, filename: str = CACHE_FILENAME_FMTQIK, *, cache_dir: Any = None) -> Path:
    """原子寫入快取檔（同目錄 tmp → fsync → `os.replace`）。失敗 raise，且不留 tmp、不動既有檔。回傳寫入的路徑。"""
    return _write_json_atomic(_dir(cache_dir), _checked_name(filename), payload)


# ── 嘗試帳本 ──────────────────────────────────────────────────────────
def _parse_entries(obj: dict) -> tuple[tuple[LedgerEntry, ...], str | None]:
    if set(obj.keys()) != {"schema", "entries"} or obj.get("schema") != SCHEMA_ATTEMPT_LEDGER:
        return (), REASON_BAD_SCHEMA
    raw_entries = obj["entries"]
    if not isinstance(raw_entries, list) or len(raw_entries) > LEDGER_MAX_ENTRIES:
        return (), REASON_BAD_ENTRY
    out: list[LedgerEntry] = []
    for item in raw_entries:
        if not isinstance(item, dict) or set(item.keys()) != _ENTRY_KEYS:
            return (), REASON_BAD_ENTRY
        try:
            out.append(LedgerEntry(taipei_day=item["taipei_day"], attempted_at=item["attempted_at"], outcome=item["outcome"]))
        except ValueError:
            return (), REASON_BAD_ENTRY
    return tuple(out), None


def read_ledger(filename: str = LEDGER_FILENAME_FMTQIK, *, cache_dir: Any = None) -> LedgerRead:
    """讀嘗試帳本。缺檔＝`missing`（空）；讀不到／損壞／結構不符＝`corrupt`（呼叫端必須 fail closed，不得當空帳本）。"""
    state, obj, reason = _read_json_object(_dir(cache_dir) / _checked_name(filename))
    if state != READ_OK:
        return LedgerRead(state=state, entries=(), reason=reason)
    assert obj is not None
    entries, bad = _parse_entries(obj)
    if bad is not None:
        return LedgerRead(state=READ_CORRUPT, entries=(), reason=bad)
    return LedgerRead(state=READ_OK, entries=entries, reason=None)


def append_ledger(entry: LedgerEntry, filename: str = LEDGER_FILENAME_FMTQIK, *, cache_dir: Any = None) -> tuple[LedgerEntry, ...]:
    """把一筆嘗試附加到帳本尾端（只留最新 `LEDGER_MAX_ENTRIES` 筆），原子寫入。回傳寫入後的全部 entries。

    既有帳本 `corrupt` → raise `ValueError`（不覆寫壞檔、不重建；呼叫端應已 fail closed）。寫入失敗 raise `OSError`。"""
    if not isinstance(entry, LedgerEntry):
        raise ValueError("entry must be a LedgerEntry")
    name = _checked_name(filename)
    current = read_ledger(name, cache_dir=cache_dir)
    if current.state == READ_CORRUPT:
        raise ValueError("ledger is corrupt; refusing to overwrite")
    kept = (current.entries + (entry,))[-LEDGER_MAX_ENTRIES:]
    payload = {
        "schema": SCHEMA_ATTEMPT_LEDGER,
        "entries": [{"taipei_day": e.taipei_day, "attempted_at": e.attempted_at, "outcome": e.outcome} for e in kept],
    }
    _write_json_atomic(_dir(cache_dir), name, payload)
    return kept

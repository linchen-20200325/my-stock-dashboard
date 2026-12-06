"""src/data/stock/official_cache_store.py — 官方資料「本地快取檔」與「嘗試帳本」的讀寫（L1；**只碰檔案**）。

範圍（P1 第一切片 S1；客戶 r47 條件式批准下的隔離工程）
======================================================
- **不連網、不取時鐘、不解析官方資料、不 import streamlit／網路套件／client／parser**：本檔只負責把「呼叫端給的 dict」安全地寫進
  `data_cache/official/` 並原樣讀回；內容的意義（官方原文是否可用、sha 是否相符）由 L3 讀取層重驗，**本檔不背書內容**。
- 兩種檔：
  1. **快取檔**（`read_cache`／`write_cache_atomic`）：呼叫端給的 JSON 物件（**中繼檔**：只放中繼資料與摘要，不放官方原文），原子寫入
     （同目錄 tmp → fsync → `os.replace` → 目錄 fsync）。中途失敗不留半檔、不動既有檔。
  1b. **原文檔**（`read_bytes_file`／`write_bytes_atomic`／`restore_bytes_atomic`）：收到的官方回應**原樣位元組**，一個 bit 不改（不重新序列化、不轉碼、不補換行），
     同樣原子寫入。⚠️ 與中繼檔是**兩個檔**，兩次原子寫入之間不是單一交易：寫入順序由呼叫端（producer）決定＝先原文、後中繼（中繼檔是「已就緒」的指標）；
     任何不一致（原文新而中繼舊、反之、崩潰在兩次寫入之間）由讀取層以 sha256 比對判 invalid（見 fact service），**本檔不背書兩檔一致**。
  2. **嘗試帳本**（`read_ledger`／`append_ledger`）：跨行程防重用。每筆 `{taipei_day, attempted_at, outcome}`，最多保留
     `LEDGER_MAX_ENTRIES` 筆（只留最新）；寫入同樣原子。
  3. **同台北日 claim**（`claim_taipei_day`／`release_taipei_day_claim`）：帳本「讀→判定→寫」之間沒有鎖，兩個行程／執行緒同時通過判定會各打一次 GET；
     claim 以 `O_CREAT|O_EXCL` 建一個以「快取目錄絕對路徑 sha256 前綴＋台北日」命名的空檔，**建立成功者才有資格取數**（原子，核心由 OS 保證）。
     ⚠️ claim 檔**刻意放在系統暫存目錄、不放 `data_cache/official/`**：發布 helper（`scripts/publish_data_pr.py`，`--paths data_cache/official/`、
     `git status -uall`）會把該目錄下任何未追蹤檔偵測為新增並提交；claim 是執行期鎖、不是資料，不得進 PR。檔名含日期，非當日的舊 claim 自然失效（不會被讀）。
     鎖範圍＝**同一台機器／同一暫存目錄**；跨 runner 不在此保證（見 producer 檔頭 NV）。
     claim 另有「端點範圍」參數（`endpoint`，預設 `fmtqik`＝舊行為、檔名逐字不變）：另一個端點用自己的範圍，同日兩端點的 claim 互不相擋。
  4. **日快照 write-once**（`write_bytes_once`）：把原樣位元組寫成「不存在才建立」的檔（`os.link` 原子拒絕既有檔）；既有日檔絕不覆寫（PIT）。
  5. **顯名檔唯讀**（`read_notice_text`）：讀同目錄的 `NOTICE.md` 全文（缺檔／讀不到／非 UTF-8＝`None`）；不解析、不背書內容，供呼叫端核對「顯名條目是否就位」。

§1 Fail Loud
============
- 讀取只回三態：`ok`／`missing`（檔案不存在＝正常的第一次）／`corrupt`（讀不到、不是合法 JSON、結構不符；**一律不補值、不猜**）。
  帳本 `corrupt` 時呼叫端必須 fail closed（不得當成空帳本繼續取數）。
- 寫入失敗一律 raise（`OSError`／`ValueError`），不吞例外、不回傳「假成功」。

檔案格式常數（SSOT；L3 producer 與 reader 共用，故放在這一層）
============================================================
`SCHEMA_*`／`DATASET_FMTQIK`／檔名。快取檔的欄位
由 producer 寫、reader 驗；本檔只負責「是個 JSON 物件」。中繼檔欄位（/2）：schema／endpoint_id／source／dataset／url／fetched_at／as_of／n_rows／
body_sha256／body_bytes／body_file；原文在 `BODY_FILENAME_FMTQIK`。
"""
from __future__ import annotations

import hashlib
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
#: 官方原文檔（收到的原樣位元組；與中繼檔分開存放）。中繼檔的 `body_file` 欄必須等於此名（讀取層驗；絕不信任檔內給的檔名去開檔）。
BODY_FILENAME_FMTQIK = "twse_fmtqik.body.json"
LEDGER_FILENAME_FMTQIK = "twse_fmtqik.attempts.json"

#: 格式版本字串（格式不相容時改版；reader 遇到不認得的版本一律判 invalid）。
#: 中繼檔格式版本（/2＝原文另存 `BODY_FILENAME_FMTQIK`、中繼檔不含 `body_text`；/1 是原文內嵌的舊格式，欄位集合不同，讀取層判 invalid）。
SCHEMA_FMTQIK_CACHE = "official-twse-fmtqik-cache/2"
SCHEMA_ATTEMPT_LEDGER = "official-attempt-ledger/1"

#: 政府資料開放平臺資料集識別（顯名／溯源用，不改值）。
DATASET_FMTQIK = "data.gov.tw:dataset:11672"
#: 快取檔 `url` 欄的**紀錄字串**（溯源用）。實際取數 URL 的 SSOT 在 L1 client 的固定允許清單；兩者相等由測試釘住（本檔不 import client）。
URL_FMTQIK_RECORDED = "https://openapi.twse.com.tw/v1/exchangeReport/FMTQIK"

#: 帳本最多保留的筆數（只留最新的 N 筆）。
LEDGER_MAX_ENTRIES = 30

#: claim 檔所在目錄。None＝系統暫存目錄（`tempfile.gettempdir()`）；測試注入拋棄式目錄，避免跨次測試殘留的 claim 檔造成誤判。
CLAIM_DIR: Any = None
_CLAIM_FILE_MODE = 0o600
_CLAIM_KEY_HEX_CHARS = 16
#: claim 的「端點範圍」（STK-TWSE-OPENAPI-AUTO PR1 G10）。**預設值＝舊行為**（`fmtqik`）：既有呼叫端不傳此參數，claim 檔名與先前逐字相同
#: （`.official_twse_fmtqik_claim_{key}_{day}`）；另一個端點用自己的範圍，同日兩端點的 claim 互不相擋。
CLAIM_ENDPOINT_DEFAULT = "fmtqik"
_CLAIM_ENDPOINT_RE = re.compile(r"[a-z0-9]{1,32}")
#: 顯名檔檔名（與快取檔同目錄；**只讀、不是資料**；生產端只用來核對「顯名條目是否已就位」）。
NOTICE_FILENAME = "NOTICE.md"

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
class BytesRead:
    """`read_bytes_file` 的結果。`data` 只在 `state == READ_OK` 時非 None（檔案的原樣位元組，未驗內容）。"""
    state: str
    data: bytes | None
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


def _write_bytes_atomic_to(directory: Path, filename: str, data: bytes) -> Path:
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


def _write_json_atomic(directory: Path, filename: str, payload: dict) -> Path:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    return _write_bytes_atomic_to(directory, filename, text.encode("utf-8"))


# ── 快取檔 ────────────────────────────────────────────────────────────
def read_cache(filename: str = CACHE_FILENAME_FMTQIK, *, cache_dir: Any = None) -> CacheRead:
    """讀快取檔 → `CacheRead`。不驗內容（只保證是 JSON 物件）；缺檔＝`missing`，其餘問題＝`corrupt`（不補值）。"""
    state, obj, reason = _read_json_object(_dir(cache_dir) / _checked_name(filename))
    return CacheRead(state=state, data=obj, reason=reason)


def write_cache_atomic(payload: dict, filename: str = CACHE_FILENAME_FMTQIK, *, cache_dir: Any = None) -> Path:
    """原子寫入快取檔（同目錄 tmp → fsync → `os.replace`）。失敗 raise，且不留 tmp、不動既有檔。回傳寫入的路徑。"""
    return _write_json_atomic(_dir(cache_dir), _checked_name(filename), payload)


# ── 原文檔（原樣位元組）─────────────────────────────────────────────────
def read_bytes_file(filename: str = BODY_FILENAME_FMTQIK, *, cache_dir: Any = None) -> BytesRead:
    """讀原文檔的原樣位元組。缺檔＝`missing`；讀不到（權限、是目錄等）＝`corrupt`（`unreadable`）。不解碼、不驗內容。"""
    path = _dir(cache_dir) / _checked_name(filename)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return BytesRead(state=READ_MISSING, data=None, reason=None)
    except OSError:
        return BytesRead(state=READ_CORRUPT, data=None, reason=REASON_UNREADABLE)
    return BytesRead(state=READ_OK, data=raw, reason=None)


def write_bytes_atomic(data: bytes, filename: str = BODY_FILENAME_FMTQIK, *, cache_dir: Any = None) -> Path:
    """原子寫入**原樣位元組**（同目錄 tmp → fsync → `os.replace`；不改任何 byte）。失敗 raise，且不留 tmp、不動既有檔。"""
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError("data must be bytes")
    return _write_bytes_atomic_to(_dir(cache_dir), _checked_name(filename), bytes(data))


def restore_bytes_atomic(previous: bytes | None, filename: str = BODY_FILENAME_FMTQIK, *, cache_dir: Any = None) -> None:
    """把檔案還原成「寫入前」的狀態：`previous` 是位元組＝原子寫回；`None`＝寫入前沒有這個檔＝刪除（不存在也不 raise）。失敗 raise `OSError`。"""
    name = _checked_name(filename)
    if previous is None:
        try:
            os.unlink(str(_dir(cache_dir) / name))
        except FileNotFoundError:
            return
        return
    write_bytes_atomic(previous, name, cache_dir=cache_dir)


# ── 日快照（append-only；write-once）──────────────────────────────────────
def write_bytes_once(data: bytes, filename: str, *, cache_dir: Any = None) -> bool:
    """**不覆寫**地寫入原樣位元組：目標檔不存在 → 原子建立並回 `True`；目標檔已存在 → **不動它**並回 `False`（不比較內容、不改寫、不 raise）。

    作法：同目錄 tmp（fsync）→ `os.link(tmp, target)`（目標已存在時由作業系統原子拒絕 `FileExistsError`）→ 刪 tmp → 目錄 fsync。
    因此任何時刻目標檔不是「不存在」就是「完整內容」，且既有日檔絕不會被換掉（PIT：日快照一旦寫下就不再變動）。
    其他 OS 錯誤（不可寫、檔案系統不支援 hard link 等）raise `OSError`（呼叫端須如實回報，不得當成成功）。"""
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError("data must be bytes")
    name = _checked_name(filename)
    directory = _dir(cache_dir)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / name
    fd, tmp_name = tempfile.mkstemp(dir=str(directory), prefix=f".{name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(bytes(data))
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_name, _FILE_MODE)
        try:
            os.link(tmp_name, str(target))
        except FileExistsError:
            return False
    finally:
        _discard(tmp_name)
    _fsync_dir(directory)
    return True


# ── 顯名檔（只讀）────────────────────────────────────────────────────────
def read_notice_text(*, cache_dir: Any = None) -> str | None:
    """讀快取目錄內的 `NOTICE.md` 全文。缺檔／讀不到／非 UTF-8 → `None`（呼叫端須 fail closed，不得當成「已顯名」）。不解析、不背書內容。"""
    try:
        raw = (_dir(cache_dir) / NOTICE_FILENAME).read_bytes()
        return raw.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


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


# ── 同台北日 claim（原子；見模組 docstring 第 3 項）─────────────────────
def _claim_path(taipei_day: Any, cache_dir: Any, endpoint: Any = CLAIM_ENDPOINT_DEFAULT) -> Path:
    if not (isinstance(taipei_day, str) and _DAY_RE.fullmatch(taipei_day)):
        raise ValueError("taipei_day must be an ISO date string")
    if not (isinstance(endpoint, str) and _CLAIM_ENDPOINT_RE.fullmatch(endpoint)):
        raise ValueError("endpoint must be a short lowercase alphanumeric scope")
    key = hashlib.sha256(str(_dir(cache_dir).resolve()).encode("utf-8")).hexdigest()[:_CLAIM_KEY_HEX_CHARS]
    root = Path(tempfile.gettempdir()) if CLAIM_DIR is None else Path(CLAIM_DIR)
    return root / f".official_twse_{endpoint}_claim_{key}_{taipei_day}"


def claim_taipei_day(taipei_day: str, *, cache_dir: Any = None, endpoint: str = CLAIM_ENDPOINT_DEFAULT) -> bool:
    """嘗試「認領」這個台北日（對這個快取目錄）。**成功＝True（只有第一個呼叫者）；已被認領＝False**。

    以 `os.open(..., O_CREAT|O_EXCL)` 建檔，建立動作對所有行程／執行緒原子。其他 OS 錯誤（暫存目錄不可寫等）一律 raise `OSError`
    （呼叫端須 fail closed，不得當成「認領成功」）。成功認領後**不自動釋放**（由日期命名自然失效）；唯一的釋放時機是呼叫端確定
    「尚未發出任何 GET」時（`release_taipei_day_claim`）。
    """
    path = _claim_path(taipei_day, cache_dir, endpoint)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, _CLAIM_FILE_MODE)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def release_taipei_day_claim(taipei_day: str, *, cache_dir: Any = None, endpoint: str = CLAIM_ENDPOINT_DEFAULT) -> None:
    """盡力釋放 claim（只限呼叫端確定**沒有發出 GET** 時，例如寫不進帳本）。刪不掉＝這一日維持被認領（保守方向），不 raise。"""
    try:
        os.unlink(str(_claim_path(taipei_day, cache_dir, endpoint)))
    except OSError:
        return

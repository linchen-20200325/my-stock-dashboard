"""src/data/macro/official_pmi_store.py — 6100 PMI「本地快取檔」「原文檔」「嘗試帳本」「當日 claim」的檔案層（L1；**只碰檔案**）。

資料目錄預設 `data_cache/official_pmi/`（與 `data_cache/official/` 並列的**兄弟目錄**，不混放：兩個資料集各有各的發布範圍與帳本）。
本檔不連網、不取時鐘、不解析內容、不 import streamlit／網路套件；內容的意義（sha256 是否相符、CSV 是否可用）由 L3 reader 重驗，**本檔不背書內容**。

重用（只 import、不修改）`src.data.stock.official_cache_store` 的通用函式：中繼檔 JSON 原子讀寫（`read_cache`／`write_cache_atomic`）、帳本（`read_ledger`／`append_ledger`／`LedgerEntry`）。
**不重用**的兩件事，本檔自行實作：
1. **原文檔原子寫入**：該 store 的檔名規則只收 `*.json`；6100 原文是 CSV 位元組，檔名取 `tw_pmi_6100.body.txt`
   （⚠️ 不用 `.csv`：repo `.gitignore` 的 `*.csv` 會讓原文檔不被追蹤、發布 helper 看不到；`.txt` 實測不被忽略）。
   寫法同樣是 mkstemp → fsync → `os.replace` → 目錄 fsync，**原樣位元組、不重新序列化、不轉碼、不補換行**。
2. **當日 claim**：既有 `claim_taipei_day` 的 key 只含「快取目錄＋台北日」、不含資料集，同一個目錄下兩個資料集會互撞。
   本檔另寫一個**檔名含資料集前綴**的 claim（`.official_pmi6100_claim_<sha16>_<台北日>`，`O_CREAT|O_EXCL`，放系統暫存目錄、不放資料目錄，
   以免發布 helper 把它當資料提交）。鎖範圍＝同機同暫存目錄；跨 runner 不在此保證（NV）。

§1 Fail Loud：讀取只回三態 `ok`／`missing`／`corrupt`（不補值）；寫入失敗一律 raise `OSError`／`ValueError`，不回傳假成功。

據實限制（NV）
==============
- 取得權利 NV（STK-6100-ACQ-NV）：`ws.ndc.gov.tw` 的程式化取得權利尚未確證；**本層沒有任何 HTTP 取得**，也不得被用來執行真取得。
- 下載連結參數 `u` 是否會輪替：NV（未驗證）。因此 `source` 描述**只收登錄用的短識別**（見 `validate_source_description`），不收帶查詢參數的完整 URL。
"""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from src.data.stock.official_cache_store import (
    READ_CORRUPT, READ_MISSING, READ_OK, BytesRead, CacheRead, LedgerEntry, LedgerRead, append_ledger, read_cache, read_ledger,
    write_cache_atomic,
)

#: 預設資料目錄（repo 根下 `data_cache/official_pmi/`）；皆可由呼叫端注入（測試用 tmp_path）。
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[3] / "data_cache" / "official_pmi"

#: 檔名（相對資料目錄）。原文檔副檔名 `.txt`：避開 `.gitignore` 的 `*.csv`（見模組 docstring）。
CACHE_FILENAME = "tw_pmi_6100.json"
BODY_FILENAME = "tw_pmi_6100.body.txt"
LEDGER_FILENAME = "tw_pmi_6100.attempts.json"

#: 中繼檔格式版本（不相容時改版；reader 遇到不認得的版本一律判 invalid）。
SCHEMA_PMI_CACHE = "official-tw-pmi-6100-cache/1"
#: 政府資料開放平臺資料集識別（溯源用，不改值）。
DATASET_PMI_6100 = "data.gov.tw:dataset:6100"

# ── 帳本 outcome（固定短碼；須符合 `LedgerEntry` 的 `[a-z][a-z_]{0,31}`）──────────
#: 以 `fetch_` 開頭＝「經 transport 的取得嘗試」（受每台北日 1 次限制）；以 `manual_` 開頭＝人工提供位元組（不受日限制，但每次都記帳）。
OUTCOME_FETCH_PREFIX = "fetch_"
OUTCOME_MANUAL_PREFIX = "manual_"

#: 來源描述（`source`）的格式：登錄用短識別。只收 ASCII 字母數字與 `._:/-`，首字必為字母數字，長度上限 `SOURCE_MAX_LEN`。
#: 刻意**不收** `@`（URL 內嵌帳密）、`?`／`=`／`&`／`#`（查詢參數可能帶憑證或輪替值）、空白與控制字元。
SOURCE_MAX_LEN = 128
_SOURCE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,%d}" % (SOURCE_MAX_LEN - 1))

#: claim 檔所在目錄。None＝系統暫存目錄；測試注入拋棄式目錄。
CLAIM_DIR: Any = None
_CLAIM_FILE_MODE = 0o600
_CLAIM_KEY_HEX_CHARS = 16
_CLAIM_PREFIX = ".official_pmi6100_claim_"
_DAY_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_FILE_MODE = 0o644


def validate_source_description(value: Any) -> str:
    """驗證來源描述；通過回傳原字串，否則 raise `ValueError`（訊息不含輸入內容）。"""
    if not isinstance(value, str) or _SOURCE_RE.fullmatch(value) is None:
        raise ValueError("invalid source description")
    return value


def _dir(cache_dir: Any) -> Path:
    return DEFAULT_CACHE_DIR if cache_dir is None else Path(cache_dir)


# ── 中繼檔（JSON）與帳本：薄包裝既有通用函式 ───────────────────────────────
def read_meta(*, cache_dir: Any = None) -> CacheRead:
    """讀中繼檔 → `CacheRead`（缺檔＝`missing`；其餘問題＝`corrupt`；不驗內容）。"""
    return read_cache(CACHE_FILENAME, cache_dir=cache_dir)


def write_meta(payload: dict, *, cache_dir: Any = None) -> Path:
    """原子寫入中繼檔。失敗 raise，且不留 tmp、不動既有檔。"""
    return write_cache_atomic(payload, CACHE_FILENAME, cache_dir=cache_dir)


def read_attempts(*, cache_dir: Any = None) -> LedgerRead:
    """讀嘗試帳本（損壞＝`corrupt`，呼叫端必須 fail closed）。"""
    return read_ledger(LEDGER_FILENAME, cache_dir=cache_dir)


def append_attempt(entry: LedgerEntry, *, cache_dir: Any = None) -> tuple[LedgerEntry, ...]:
    """附加一筆嘗試（只留最新 30 筆）。既有帳本損壞 raise `ValueError`；寫入失敗 raise `OSError`。"""
    return append_ledger(entry, LEDGER_FILENAME, cache_dir=cache_dir)


# ── 原文檔（原樣位元組；自行實作原子寫入）──────────────────────────────────
def _fsync_dir(directory: Path) -> None:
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
    try:
        os.unlink(path)
    except OSError:
        return


def read_body(*, cache_dir: Any = None) -> BytesRead:
    """讀原文檔的原樣位元組。缺檔＝`missing`；讀不到（權限、是目錄等）＝`corrupt`。不解碼、不驗內容。"""
    path = _dir(cache_dir) / BODY_FILENAME
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return BytesRead(state=READ_MISSING, data=None, reason=None)
    except OSError:
        return BytesRead(state=READ_CORRUPT, data=None, reason="unreadable")
    return BytesRead(state=READ_OK, data=raw, reason=None)


def write_body_atomic(data: bytes, *, cache_dir: Any = None) -> Path:
    """原子寫入**原樣位元組**（同目錄 tmp → fsync → `os.replace` → 目錄 fsync；不改任何 byte）。失敗 raise，且不留 tmp、不動既有檔。"""
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError("data must be bytes")
    directory = _dir(cache_dir)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / BODY_FILENAME
    fd, tmp_name = tempfile.mkstemp(dir=str(directory), prefix=f".{BODY_FILENAME}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(bytes(data))
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_name, _FILE_MODE)
        os.replace(tmp_name, target)
    except BaseException:
        _discard(tmp_name)
        raise
    _fsync_dir(directory)
    return target


def restore_body(previous: bytes | None, *, cache_dir: Any = None) -> None:
    """把原文檔還原成「寫入前」的狀態：`previous` 是位元組＝原子寫回；`None`＝寫入前沒有這個檔＝刪除（不存在也不 raise）。失敗 raise `OSError`。"""
    if previous is None:
        try:
            os.unlink(str(_dir(cache_dir) / BODY_FILENAME))
        except FileNotFoundError:
            return
        return
    write_body_atomic(previous, cache_dir=cache_dir)


# ── 當日 claim（資料集專屬；原子）──────────────────────────────────────────
def _claim_path(taipei_day: Any, cache_dir: Any) -> Path:
    if not (isinstance(taipei_day, str) and _DAY_RE.fullmatch(taipei_day)):
        raise ValueError("taipei_day must be an ISO date string")
    key = hashlib.sha256(str(_dir(cache_dir).resolve()).encode("utf-8")).hexdigest()[:_CLAIM_KEY_HEX_CHARS]
    root = Path(tempfile.gettempdir()) if CLAIM_DIR is None else Path(CLAIM_DIR)
    return root / f"{_CLAIM_PREFIX}{key}_{taipei_day}"


def claim_day(taipei_day: str, *, cache_dir: Any = None) -> bool:
    """嘗試「認領」這個台北日（對這個資料目錄、**本資料集專屬**）。成功＝True（只有第一個呼叫者）；已被認領＝False。

    `O_CREAT|O_EXCL` 建檔，建立動作對所有行程／執行緒原子。其他 OS 錯誤一律 raise `OSError`（呼叫端須 fail closed）。
    成功後不自動釋放（由日期命名自然失效）；唯一的釋放時機是呼叫端確定「尚未呼叫 transport」時（`release_day`）。
    """
    path = _claim_path(taipei_day, cache_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, _CLAIM_FILE_MODE)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def release_day(taipei_day: str, *, cache_dir: Any = None) -> None:
    """盡力釋放 claim（只限確定尚未呼叫 transport 時）。刪不掉＝這一日維持被認領（保守方向），不 raise。"""
    try:
        os.unlink(str(_claim_path(taipei_day, cache_dir)))
    except OSError:
        return

"""R7-RETURN-FILTER：跨頁返回「保留原篩選條件」的 session 鍵名與值驗證（L0；純函式、無 Streamlit、無 I/O）。

客戶核准（#1199 c7480537551 ②）**只有下列四個具名 session 鍵**；⛔ 不得前綴白名單、⛔ 不得再加第五把鍵。
只保留：來源頁 ID／已核市場期間／標的模式／**已提交且驗證通過**的查詢文字。同身分同 session；刷新回預設；
⛔ 不保留查詢結果、⛔ 不保留未提交文字、⛔ 不入網址／持久化／log／外送／共享快取、⛔ 跳轉不帶持有代號、⛔ 不自動取數／AI。

每個 `valid_*` 都 fail closed：不合法＝回 None（呼叫端改用預設），⛔ 不修正、⛔ 不猜。
"""
from __future__ import annotations

from collections.abc import Iterable

from shared.ui2_contract.pages import PAGE_IDS
from shared.ui2_contract.target_selection import parse_ticker_input

KEEP_RET_ORIGIN = "ui2_ret_origin"                 # 來源頁 id（本輪**尚無寫入點**：跳轉／返回鈕屬 D-R3，未核准）
KEEP_KBAR_DAYS = "ui2_keep_kbar_days"              # 已核市場期間（int；KBAR_DAY_OPTIONS 之一）
KEEP_TARGET_MODE = "ui2_keep_target_mode"          # 標的模式 id（str；目前頁提供的模式之一）
KEEP_LOOKUP_TEXT = "ui2_keep_lookup_text"          # 已提交且驗證通過的查詢文字（str；等於其正規化代號）

#: 客戶核准的精確鍵集合（逐鍵、非前綴）。登出／撤權／身份切換須全部清除。
KEEP_KEYS: tuple[str, ...] = (KEEP_RET_ORIGIN, KEEP_KBAR_DAYS, KEEP_TARGET_MODE, KEEP_LOOKUP_TEXT)


def valid_origin(value: object) -> str | None:
    return value if isinstance(value, str) and value in PAGE_IDS else None


def valid_kbar_days(value: object, options: Iterable[int]) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value in tuple(options) else None


def valid_mode(value: object, mode_ids: Iterable[str]) -> str | None:
    return value if isinstance(value, str) and value in tuple(mode_ids) else None


def valid_lookup_text(value: object) -> str | None:
    """只收「本身就是合法正規化代號」的字串（長度、字元集、控制字元、HTML 皆由代號格式 4~6 碼 [0-9A-Z] 一併擋下）。"""
    if not isinstance(value, str):
        return None
    sel = parse_ticker_input(value)
    return value if sel.symbol is not None and sel.symbol == value else None


def validate_keep_value(key: str, value: object, *, kbar_options: Iterable[int], mode_ids: Iterable[str]) -> bool:
    """寫入守衛用：該鍵的值是否通過各自白名單（鍵不在核准集合＝False）。"""
    if key == KEEP_RET_ORIGIN:
        return valid_origin(value) is not None
    if key == KEEP_KBAR_DAYS:
        return valid_kbar_days(value, kbar_options) is not None
    if key == KEEP_TARGET_MODE:
        return valid_mode(value, mode_ids) is not None
    if key == KEEP_LOOKUP_TEXT:
        return valid_lookup_text(value) is not None
    return False

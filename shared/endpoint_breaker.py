"""shared/endpoint_breaker.py — 行程內「端點失效」斷路器（L0，純標準庫；L1 fetcher 可直接 import，不放 src/data/proxy 套件內以免新增套件實體屬性觸發 PEP562 汙染鎖）。

為何需要：確定性失效的外部端點（改版／退役 → 404、帳號等級不足 → 400）在同一個 cron run 內
會被「每檔 × 每個 URL × 重試」重複打（SITCA 失敗後逐檔打元大官網、data.gov.tw 候選泛掃…），
等於無效外連。本斷路器只做一件事：**同一行程內，對同一個端點 key 連續失敗達門檻後，後續呼叫直接略過**，
並單行 log 原因；TTL 到期自動半開（再放行一次探測），任一次成功即重置。

設計取捨（刻意）：
- 只存在記憶體（行程內），不落檔、不跨 run：cron 每次是新行程，端點若已恢復下次自動探測；
  不引入持久狀態與清理問題。
- 不刪任何 fallback 程式碼：端點恢復時行為自動回到原樣（斷路器只是「暫停打」）。
- 失敗原因由 caller 傳入（`reason`），單行 log 寫明；`permanent=True`（如 HTTP 400「等級不足」這類
  確定性失敗）→ 單次即開（threshold 不適用），不等第二次。
- 時鐘可注入（測試用），預設 `time.monotonic`。
"""
from __future__ import annotations

import threading
import time
from typing import Callable

#: 已知會確定性失效的外部端點 key（各 caller 共用同一字串，避免 key 漂移）
KEY_FINMIND_TBI = 'finmind/TaiwanBusinessIndicator'      # HTTP 400「Your level is register」＝帳號等級不足
KEY_DGTW_CATALOG = 'data.gov.tw/api-catalog'             # data.gov.tw metadata：整輪探測全失敗／連線錯誤／5xx 才計（單一 ID 404 不計）
KEY_DGTW_SEARCH = 'data.gov.tw/api-search'               # search 端點獨立計數（退役不連帶跳過 metadata 候選）
KEY_YUANTA = 'yuantaetfs.com'

DEFAULT_THRESHOLD = 2        # 連續失敗幾次後斷開
DEFAULT_TTL_SEC = 1800.0     # 斷開後多久自動半開（一般 cron run 遠短於此，等同整個 run 不再打）


class EndpointBreaker:
    """以字串 key（建議 `網域` 或 `網域/路徑樣板`）為單位的斷路器；thread-safe。"""

    def __init__(self, threshold: int = DEFAULT_THRESHOLD, ttl_sec: float = DEFAULT_TTL_SEC,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if not isinstance(threshold, int) or isinstance(threshold, bool) or threshold < 1:
            raise ValueError(f"threshold 必須是 ≥1 的整數：{threshold!r}")
        if not isinstance(ttl_sec, (int, float)) or isinstance(ttl_sec, bool) or not ttl_sec > 0:
            raise ValueError(f"ttl_sec 必須 > 0：{ttl_sec!r}")
        self._threshold = threshold
        self._ttl = float(ttl_sec)
        self._clock = clock
        self._lock = threading.Lock()
        self._fails: dict[str, int] = {}
        self._open_until: dict[str, float] = {}
        self._reason: dict[str, str] = {}

    def is_open(self, key: str) -> bool:
        """True＝斷開中（caller 應略過該端點）。TTL 到期 → 自動半開（回 False，失敗計數保留 threshold-1，
        使探測再失敗一次就立即重新斷開）。"""
        with self._lock:
            _until = self._open_until.get(key)
            if _until is None:
                return False
            if self._clock() >= _until:
                del self._open_until[key]
                self._fails[key] = max(self._threshold - 1, 0)
                return False
            return True

    def reason(self, key: str) -> str | None:
        with self._lock:
            return self._reason.get(key)

    def record_failure(self, key: str, reason: str = "", *, permanent: bool = False) -> bool:
        """登記一次失敗；回傳 True＝本次呼叫使斷路器「由閉轉開」（caller 可據此印單行 log）。"""
        with self._lock:
            if key in self._open_until:
                return False
            _n = self._fails.get(key, 0) + 1
            self._fails[key] = _n
            if permanent or _n >= self._threshold:
                self._open_until[key] = self._clock() + self._ttl
                self._reason[key] = str(reason)[:200]
                return True
            return False

    def record_success(self, key: str) -> None:
        """任一次成功 → 重置該 key（含斷開狀態）。"""
        with self._lock:
            self._fails.pop(key, None)
            self._open_until.pop(key, None)
            self._reason.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._fails.clear()
            self._open_until.clear()
            self._reason.clear()


#: 行程內共用實例（各 caller 以不同 key 區分端點；測試用 `.reset()` 或自建實例）
BREAKER = EndpointBreaker()

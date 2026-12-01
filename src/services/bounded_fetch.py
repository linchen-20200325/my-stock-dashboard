"""src/services/bounded_fetch.py — 真取數的「呼叫端有限等待」包裝（L3；純 stdlib `threading`；R23.89／R23.90；P-M3a c7279389746）。

⛔ 本檔**不取數**、不接真 caller／網路／cache／UI／session；不 import streamlit／requests／time／os／logging／cache 檔；無全域可變狀態
（狀態只在呼叫端持有的單一 `WorkerGate` 實例內）。**純函式式的等待上界**：把注入 cache 的 fetch 包成 `lambda: bounded_call(real_fetch, gate, T)`，
cache 對本檔三種例外皆走既有 `except Exception → fetch_failed`＋`finally` 釋放單飛——**cache 一個字不用改**。

═══ 公開文字（據實，不宣稱做不到的事）═══
- `join`／`Event.wait` **不能取消 DNS 或 HTTP**，也**不保證嚴格實時 deadline**；它只保證**呼叫端等待有上界**（≈T＋排程抖動）。
- **被放棄的請求仍可能在背景完成並耗上游一次額度**；被放棄的工作緒無法強殺，只能等它自己退出（名額在它實際退出前不釋放）。
- Streamlit 腳本執行緒＋額外守護緒在 Cloud 的生命週期行為＝**NV（未驗）**。
- T 與上限來自 `shared/fetch_wait_limits`（T＝30 秒、存活上限＝2；T < 冷卻 180 秒 < TTL 1800 秒）。

═══ 契約 ═══
1. **名額原子預留**：在 `Thread.start()` **之前**於鎖內預留；存活數（進行中＋已放棄未退出）≥ 上限 → 立即 `FetchUnavailable`（不開新緒）。
2. **名額只由工作緒（完成工作、即將退出時；`finally` 保險）釋放，且只釋放一次**（每次呼叫一個 released 旗標，鎖內判定）；逾時放棄**不**釋放；`start()` 失敗 → 回收該次預留並丟
   `FetchUnavailable`。
3. **結果只歸屬一次**：每次呼叫一個私有結果盒＋鎖。逾時／呼叫端被中斷時在鎖內標記 `abandoned`；工作緒完成時鎖內若已 abandoned → **丟棄**結果與例外
   （不保留參考、不呼叫任何回呼、不寫入任何存放）。逾時與完成同時發生時，鎖內以「結果盒是否已有結果」為準：有則歸呼叫端（只一次）。
4. **工作緒內的例外一律不誤報成功**：任何 `BaseException`（含 KeyboardInterrupt／SystemExit，由 `fn` 丟出）於工作緒內被收斂、釋放名額，呼叫端拿到固定
   `FetchError`；訊息不含原文，且 `__cause__`／`__context__` 為 None（固定例外在 `except` 區塊**之外**才拋出，`from None` 單獨不足以清除 `__context__`）。
   呼叫端執行緒自己收到的 `BaseException`（例如 Ctrl-C 於等待中）**原樣傳播**，並先將該次標記為 abandoned（晚到結果丟棄）。
5. `fn` **不收到任何 cache／UI／session／gate 參考**（呼叫端自行確保其閉包不持有它們）；本檔也不把結果交給任何回呼。
6. `timeout_s` 必須是正的有限數且不得大於 `FETCH_WAIT_TIMEOUT_S`；`fn` 須可呼叫；`gate` 須是 `WorkerGate`；違反＝固定訊息 TypeError／ValueError。

失敗碼（內部；僅 class 名／固定字串，不新增使用者文案）：`FetchTimeout`→`fetch_timeout`、`FetchUnavailable`→`fetch_unavailable`、`FetchError`→`fetch_failed`
（見 `internal_failure_code`）。使用者面不區分三者（Copy Gate；避免洩漏基礎設施狀態）。
"""
from __future__ import annotations

import math
import threading
from collections.abc import Callable
from typing import Any

from shared.fetch_wait_limits import FETCH_WAIT_TIMEOUT_S, MAX_LIVE_WORKERS

__all__ = ["WorkerGate", "bounded_call", "internal_failure_code", "FetchTimeout", "FetchUnavailable", "FetchError",
           "FetchWorkerError", "CODE_FETCH_TIMEOUT", "CODE_FETCH_UNAVAILABLE", "CODE_FETCH_FAILED"]

CODE_FETCH_TIMEOUT = "fetch_timeout"
CODE_FETCH_UNAVAILABLE = "fetch_unavailable"
CODE_FETCH_FAILED = "fetch_failed"

MSG_TIMEOUT = "fetch wait timed out"
MSG_UNAVAILABLE = "fetch unavailable"
MSG_WORKER_ERROR = "fetch worker failed"
MSG_FN_TYPE = "fn must be callable"
MSG_GATE_TYPE = "gate must be a WorkerGate"
MSG_TIMEOUT_TYPE = "timeout_s must be a positive finite number"
MSG_TIMEOUT_RANGE = "timeout_s must not exceed the configured maximum wait"
MSG_MAX_LIVE = "max_live must be a positive int"


class FetchTimeout(Exception):
    """等待逾時（工作緒已被放棄，仍佔名額直到它實際退出）。固定訊息，不含 fn 原文。"""


class FetchUnavailable(Exception):
    """存活工作緒已達上限，或無法啟動工作緒（fail closed）。固定訊息。"""


class FetchError(Exception):
    """`fn` 在工作緒內失敗（任何 BaseException）。固定訊息，`__cause__`／`__context__` 皆為 None。"""


FetchWorkerError = FetchError                           # 別名（R23.90 文字用此名；P-M3a 用 FetchError）


class WorkerGate:
    """存活工作緒的原子計數器（進行中＋已放棄未退出）。**呼叫端持有單一實例，不得每請求重建**（否則上限形同虛設）。"""

    def __init__(self, max_live: int = MAX_LIVE_WORKERS) -> None:
        if type(max_live) is not int or max_live < 1:
            raise ValueError(MSG_MAX_LIVE)
        self._max = max_live
        self._lock = threading.Lock()
        self._live = 0

    @property
    def max_live(self) -> int:
        return self._max

    @property
    def live_count(self) -> int:
        with self._lock:
            return self._live

    def _try_reserve(self) -> bool:
        with self._lock:
            if self._live >= self._max:
                return False
            self._live += 1
            return True

    def _release(self, call: "_Call") -> None:
        with self._lock:
            if call.released:                           # 每次呼叫只釋放一次
                return
            call.released = True
            self._live -= 1


class _Call:
    """一次呼叫的私有結果盒（世代權杖）：只由 `bounded_call` 與其工作緒觸碰。"""
    __slots__ = ("lock", "done", "abandoned", "has_outcome", "ok", "value", "released")

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.done = threading.Event()
        self.abandoned = False
        self.has_outcome = False
        self.ok = False
        self.value: Any = None
        self.released = False


def _worker(fn: Callable[[], Any], call: _Call, gate: WorkerGate) -> None:
    try:
        ok, value = False, None
        try:
            value = fn()
            ok = True
        except BaseException:                           # noqa: BLE001 — 工作緒內任何失敗都收斂為「失敗」；原文不保留
            ok, value = False, None
        with call.lock:
            if not call.abandoned:                      # 已放棄：晚到結果／例外一律丟棄（不保留參考）
                call.has_outcome, call.ok, call.value = True, ok, value
        value = None
        gate._release(call)                             # 名額在工作緒完成工作（即將退出）時釋放；先於 done.set()，使呼叫端返回時計數已一致
        call.done.set()
    finally:
        gate._release(call)                             # 保險：任何非預期離開路徑也釋放（每次呼叫只生效一次）


def _check_timeout(timeout_s: object) -> float:
    if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)):
        raise TypeError(MSG_TIMEOUT_TYPE)
    t = float(timeout_s)
    if not math.isfinite(t) or t <= 0:
        raise ValueError(MSG_TIMEOUT_TYPE)
    if t > FETCH_WAIT_TIMEOUT_S:
        raise ValueError(MSG_TIMEOUT_RANGE)
    return t


def bounded_call(fn: Callable[[], Any], gate: WorkerGate, timeout_s: float = FETCH_WAIT_TIMEOUT_S) -> Any:
    """在守護工作緒執行 `fn()`，呼叫端最多等 `timeout_s`。成功回傳 `fn` 的值；否則丟 `FetchTimeout`／`FetchUnavailable`／`FetchError`。契約見模組 docstring。"""
    if not callable(fn):
        raise TypeError(MSG_FN_TYPE)
    if not isinstance(gate, WorkerGate):
        raise TypeError(MSG_GATE_TYPE)
    t = _check_timeout(timeout_s)
    if not gate._try_reserve():                         # ① 名額在 start() 前於鎖內原子預留；達上限＝fail closed、不開新緒
        raise FetchUnavailable(MSG_UNAVAILABLE)
    call = _Call()
    started = False
    try:
        th = threading.Thread(target=_worker, args=(fn, call, gate), name="bounded-fetch", daemon=True)
        th.start()
        started = True
    except BaseException as exc:                        # noqa: BLE001 — start 失敗：回收名額；Exception→固定 FetchUnavailable，中斷原樣傳播
        gate._release(call)
        failure = isinstance(exc, Exception)
        if not failure:
            raise
    if not started:
        raise FetchUnavailable(MSG_UNAVAILABLE)          # 在 except 區塊之外拋出：__context__ 為 None
    try:
        call.done.wait(t)
    except BaseException:                               # 呼叫端被中斷：標記放棄（晚到結果丟棄）後原樣傳播
        with call.lock:
            call.abandoned = True
        raise
    with call.lock:
        if call.has_outcome:                            # 競態：逾時同時完成→結果只歸屬一次（歸呼叫端）
            ok, value = call.ok, call.value
            call.value = None
        else:
            call.abandoned = True
            ok, value = None, None
    if ok is None:
        raise FetchTimeout(MSG_TIMEOUT)
    if not ok:
        raise FetchError(MSG_WORKER_ERROR)
    return value


def internal_failure_code(exc: BaseException) -> str | None:
    """內部（log／metrics）固定碼；非本檔的例外回 None。使用者面文案另屬 Copy Gate（不在此新增）。"""
    if isinstance(exc, FetchTimeout):
        return CODE_FETCH_TIMEOUT
    if isinstance(exc, FetchUnavailable):
        return CODE_FETCH_UNAVAILABLE
    if isinstance(exc, FetchError):
        return CODE_FETCH_FAILED
    return None

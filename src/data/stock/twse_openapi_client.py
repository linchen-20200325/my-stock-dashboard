"""src/data/stock/twse_openapi_client.py — TWSE 官方 OpenAPI 最小安全轉接（L1；單次 GET、零 production caller）。

用途與邊界
==========
客戶指定官方 OpenAPI `https://openapi.twse.com.tw/` 為優先來源；核准的是「官方 API 取得方向及**單次**合法真資料讀取」。
**永久排程／常駐 producer／公開／持久保存／歷史用途／正式 caller 均未批准＝HOLD。** 因此本檔：
- **零 production caller**：不接 UI／L3、不入 `src/data/stock/__init__.py` barrel、不掛 `@monitored`、不落盤、不寫 `data_cache`；
  `tests/test_twse_openapi_no_production_caller.py` 鎖死此事。
- 只回「原始 bytes＋固定短碼」；解析與驗證在純函式模組 `twse_market_day`（本檔只借它的端點 ID 常數）。
- **L1 不快取成功結果**（CLAUDE.md §1.A-3：只快取成功結果屬呼叫端／L3 的決定）；本檔只實作「失敗不入快取＋退避」。

嚴格取數（本專案先例：`finmind_client._finmind_get_strict`；此處**不**使用 `proxy_helper.fetch_url`）
==================================================================================================
- **固定 URL 允許清單**：恰兩個端點、整串全等、不帶 query／fragment；任何其他 endpoint_id → `refused`，**不建 Session、不發請求**。
- 獨立 `requests.Session`：`trust_env=False`（不讀環境 proxy／NETRC／CA 覆寫）、`proxies={}`、`verify=True`、`allow_redirects=False`
  （**任何 3xx 即拒絕**，不跟轉址）。每次呼叫新建、用完即關（不留 cookie／連線池）。
- **非 200 回應：`requests` 不再讀取主體**（O Gate Y2）：`requests` 2.x 即使 `allow_redirects=False`，`Session.send` 在回傳前仍會呼叫
  `resolve_redirects(..., yield_requests=True)`，其中 `resp.content` 會把整個 3xx 主體讀完（無上限、`_attempt` 攔不到）。
  因此 `_default_transport` 以 `hooks={"response": _reject_non_ok_response}` 在那一步**之前**（`dispatch_hook` 先於 `resolve_redirects`）
  檢查狀態碼：只要 ≠ 200 就先 `close()` 該回應（關連線、不 drain），再丟固定短碼的內部例外；Session 由 `_default_transport` 關閉。
  ⚠️ 據實：**不是**「一個位元組都不讀」。讀狀態行／標頭時 `http.client` 的緩衝讀取（`BufferedReader`，預設 8 KiB）可能已順帶把
  緊接在標頭後的主體開頭讀進緩衝區——上限約一個緩衝區（QA 實測客戶端讀入 8,192 B）；保證的是**之後**不再讀任何主體（不 drain、不讀到上限）。
  `_attempt` 既有的狀態碼判斷保留為第二道防線（注入的 transport 不經 hook）。
- **單次嘗試、不 sleep、不重試**。**403／429 一律不重試、不降級直連、不走 NAS 中繼**（`proxy_helper.fetch_url` 的 403 降級＝繞過對方的拒絕，
  且有 proxy 時 `verify=False`，故不可用）。
- `stream=True`＋**回應大小上限**（先檢 `Content-Length`，再限讀取量；解壓後位元組也計入）＋**總時限**；`Content-Type` 須為 JSON 類。

總時限的實際範圍（O Gate Y1；據實，**不是**「完整總時限」）
-------------------------------------------------------------
`requests` 的讀取 timeout 是「每次等待資料（每次 recv）」的上限；舊作法 `iter_content(8192)` 底層一次 `read(8192)` 可在多次 recv 中阻塞，
每次 recv 各有 `READ_TIMEOUT_SECONDS`，所以對方每 19 秒滴 1 byte 就能讓一個 chunk 讀很久，總時限只在 chunk 之間檢查（涓滴攻擊）。現行：
- **主體階段（200 回應的 body）**：真網路回應（`resp.raw` 為 urllib3 回應）改為迴圈 `resp.raw.read1(STREAM_CHUNK_BYTES, decode_content=True)`
  （維持解壓後計量）；並在讀主體前把回應底層 `socket.SocketIO` 持有的 socket 換成 `_DeadlineSocket`：**每一次** recv 前把 socket timeout 設為
  `max(MIN_RECV_TIMEOUT_SECONDS, min(READ_TIMEOUT_SECONDS, deadline − now))`，剩餘時間 ≤ 0 直接以逾時失敗。因此不論是一般主體、
  chunked（chunk 長度行）、壓縮（解碼器要更多輸入）造成的多次 recv，**每一次**都受剩餘時間約束——主體階段的上界＝
  `TOTAL_DEADLINE_SECONDS`＋至多一個 `MIN_RECV_TIMEOUT_SECONDS`＋本機處理時間。⚠️ 測試（`tests/test_twse_openapi_client_local_socket.py`）只涵蓋**明文 HTTP**；
  TLS 時一次 recv 由 `SSLSocket` 讀一個 TLS 記錄，是否同樣以該 timeout 為整次期限是依 CPython 實作的**推論、未實測**。
  每次 `read1` 之後另再檢查一次總時限（雙重保險）。
  取不到底層 socket（urllib3／http.client 內部結構與預期不符）→ **fail closed 為 `transient`**，不退回無總時限的讀法。
- **注入的 transport**（測試用回應物件，`raw` 不是 urllib3 回應或沒有 `raw`）：維持 `iter_content` 路徑（只在 chunk 之間檢查總時限），
  既有測試的語意不變；production 預設 transport 一律走上一條。
- ⚠️ **不在本修正範圍：標頭階段的涓滴**。`session.get()` 回傳前（狀態行＋標頭）由 `http.client` 逐行讀取，每次 recv 仍只有
  `READ_TIMEOUT_SECONDS`（20 秒）上限、沒有總時限；上界約為「`http.client` 允許的標頭量可拆成的 recv 次數 × 每次 recv 的 read timeout」——
  理論上極長，**本檔不宣稱**標頭階段有總時限。連線階段另受 `CONNECT_TIMEOUT_SECONDS`。標頭量的組成：
  - 最終回應：狀態行＋最多 `_MAXHEADERS`（100）個標頭行、每行最多 `_MAXLINE`（65,536）位元組。
  - **加上 `100 Continue` 中間回應**（`HTTPResponse.begin` 會跳過它們、再讀下一個狀態行；每個中間回應各自也可帶最多 100 個標頭行）：
    中間回應的**個數上限依 Python patch 版而定**——有 `http.client._MAXINTERIMRESPONSES`（100）的版本才有上限，沒有的版本是 `while True`（**無界**）。
    本機實測（O Gate Y-1 修正回合）：3.13.18、3.11.18 有（＝100）；**3.12.3 沒有**。production runtime 為 3.12，其 patch 版是否有此上限＝**NOT VERIFIED**；
    若沒有，則**標頭階段無界**（QA 實測：連續送 `100 Continue` 12 秒，不受總時限約束）。其他 1xx（如 103）不會被跳過，而是被當成最終狀態 → 非 200 → `rejected`。
- 一般性 `User-Agent`（不含專案／使用者／email 等識別資訊）；不帶任何憑證／cookie／自訂識別標頭。

失敗與退避（CLAUDE.md §1.A-3）
==============================
失敗只回固定短碼（**不含**遠端文字、URL、例外原文，不 print、不 log 遠端內容）：
- `refused`：送出前就拒絕（endpoint_id 不在允許清單／`requests` 缺）。**不進冷卻**（沒有打上游）。
- `transient`：5xx／逾時／連線例外／讀取中斷／總時限逾時（稍後可能成功）。
- `rejected`：對方拒絕本次請求（**403、429**）或回應不可用（其他 4xx／3xx／非 JSON Content-Type／超大／Content-Length 不合法…）；
  重試無益或本專案政策不重試。**429 自 R23.170 起歸本碼**（原歸 `transient`）：R23.170 明定 403／429 都要「當日停止」、不能用冷卻代替；
  唯一核准的 L3 caller 對 `rejected` 已套當日停止，故改碼即納入（L3 判斷邏輯不變）。
  ⚠️ 據實：改碼後本檔的回傳**無法再區分** 403 與 429（同一短碼；本檔不回顯 HTTP 狀態碼）——固定短碼原則不變、未新增短碼。
**失敗不入快取，但進冷卻**（`shared.fail_cooldown.FailCooldown`，以 endpoint_id 為鍵）：冷卻期內不重打上游，回**同一份失敗複本**
（`from_cooldown=True`）；冷卻遞增（連續失敗加倍，上限 `COOLDOWN_MAX_SECONDS`）；任一次成功即解除。
冷卻狀態只存在行程記憶體（不落盤）。

可注入（測試用）：`transport`（取代真網路）、`now_utc`（`fetched_at`）、`cooldown`（隔離狀態）。**本檔 import 時不連網。**
"""
from __future__ import annotations

import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Callable

from shared.fail_cooldown import FAIL_COOLDOWN_SEC, NO_HIT, FailCooldown
from src.data.stock.twse_market_day import ALL_ENDPOINTS, ENDPOINT_FMTQIK, ENDPOINT_MI_5MINS_HIST

try:
    import requests
except ImportError:  # 純 .py 環境護欄：無 requests → refused（不炸）
    requests = None  # type: ignore

# ── 固定 URL 允許清單（整串全等）────────────────────────────────────────────
URL_FMTQIK = "https://openapi.twse.com.tw/v1/exchangeReport/FMTQIK"
URL_MI_5MINS_HIST = "https://openapi.twse.com.tw/v1/indicesReport/MI_5MINS_HIST"
ALLOWED_URLS = {ENDPOINT_FMTQIK: URL_FMTQIK, ENDPOINT_MI_5MINS_HIST: URL_MI_5MINS_HIST}

# ── 取數參數（具名常數）──────────────────────────────────────────────────────
#: 連線／讀取 timeout（秒；與 Work 單次實測相同）。requests 的讀取 timeout 是「每次等待資料」，故另設總時限。
CONNECT_TIMEOUT_SECONDS = 8.0
READ_TIMEOUT_SECONDS = 20.0
#: 總時限（秒；自 `_attempt` 開始計時）；防止對方以極慢速度滴灌。**只在主體階段強制**（每次 recv）；標頭階段不在範圍（見檔頭「總時限的實際範圍」）。
TOTAL_DEADLINE_SECONDS = 30.0
#: 回應主體上限（位元組，解壓後計）。Work 單次實測兩端點各 1 列（2026/12/01）；窗口長度未驗、不得假設；1 MiB 僅為保守上限。
MAX_RESPONSE_BYTES = 1024 * 1024
STREAM_CHUNK_BYTES = 8192
#: 主體階段每次 recv 的最小 timeout（秒）：剩餘時間極小時仍給一個正數（socket timeout 不可為 0＝非阻塞）；也是總時限的最大超出量。
MIN_RECV_TIMEOUT_SECONDS = 0.05
#: 一般性 User-Agent（不含任何專案／使用者識別）。
USER_AGENT = "Mozilla/5.0 (compatible; generic-http-client)"
ACCEPT_HEADER = "application/json"

# ── 失敗短碼 ────────────────────────────────────────────────────────────────
ERR_REFUSED = "refused"
ERR_REJECTED = "rejected"
ERR_TRANSIENT = "transient"
ALL_ERROR_CODES = (ERR_REFUSED, ERR_REJECTED, ERR_TRANSIENT)

#: 冷卻秒數（沿用共用元件預設）與遞增上限。冷卻遠短於任何 TTL，只擋連續重打。
COOLDOWN_SECONDS = FAIL_COOLDOWN_SEC
COOLDOWN_MAX_SECONDS = 1800.0

#: 行程內預設冷卻狀態（只在記憶體；不落盤）。測試請注入自己的 `FailCooldown`。
_DEFAULT_COOLDOWN = FailCooldown(seconds=COOLDOWN_SECONDS, max_seconds=COOLDOWN_MAX_SECONDS)

_HTTP_OK = 200
_HTTP_TOO_MANY_REQUESTS = 429          # R23.170：與 403 同歸 rejected（當日停止由 L3 依 rejected 執行）
_HTTP_SERVER_ERROR_MIN = 500
_HTTP_SERVER_ERROR_MAX = 599


@dataclass(frozen=True)
class OpenApiFetch:
    """一次取數的結果（不可變）。成功只帶原始 bytes；失敗只帶固定短碼。

    - `endpoint_id`：None 只出現在「endpoint_id 不在允許清單」的 refused（不回顯呼叫端傳入的值）。
    - `fetched_at`：UTC aware；失敗時是「嘗試結束」的時間（冷卻複本則保留原失敗時間）。
    - `from_cooldown`：True＝這是冷卻期內回的**前一次失敗的複本**，本次**沒有**打上游。
    """
    endpoint_id: str | None
    ok: bool
    body: bytes | None
    fetched_at: datetime
    error_code: str | None
    from_cooldown: bool = False

    def __post_init__(self) -> None:
        if self.endpoint_id is None:
            if self.ok or self.error_code != ERR_REFUSED:
                raise ValueError("endpoint_id may be None only for a refused failure")
        elif self.endpoint_id not in ALL_ENDPOINTS:
            raise ValueError("unknown endpoint_id")
        if (not isinstance(self.fetched_at, datetime) or self.fetched_at.tzinfo is None
                or self.fetched_at.utcoffset() != timezone.utc.utcoffset(None)):
            raise ValueError("fetched_at must be UTC-aware")
        if self.ok:
            if not isinstance(self.body, bytes) or self.error_code is not None or self.from_cooldown:
                raise ValueError("inconsistent ok fetch")
        elif self.body is not None or self.error_code not in ALL_ERROR_CODES:
            raise ValueError("inconsistent failed fetch")


class _Fail(Exception):
    """內部用（帶固定短碼，不外洩）。"""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _new_session():
    """嚴格模式專用的獨立 Session：不讀環境(proxy／NETRC／CA 覆寫)、不走代理、驗憑證。"""
    s = requests.Session()
    s.trust_env = False
    s.proxies = {}
    s.verify = True
    s.auth = None
    return s


def _status_failure_code(status: Any) -> str:
    """非 200 狀態碼 → 固定短碼（hook 與 `_attempt` 共用同一份判定）。5xx → transient；429（R23.170）與其餘（3xx／403／其他 4xx／非 int）→ rejected。"""
    if isinstance(status, int) and not isinstance(status, bool) and status != _HTTP_TOO_MANY_REQUESTS and (
            _HTTP_SERVER_ERROR_MIN <= status <= _HTTP_SERVER_ERROR_MAX):
        return ERR_TRANSIENT
    return ERR_REJECTED


def _reject_non_ok_response(resp: Any, *args: Any, **kwargs: Any) -> Any:
    """`requests` response hook（O Gate Y2）：狀態碼 ≠ 200 → 先 `close()`（不再讀主體、不 drain；`http.client` 讀標頭時緩衝可能已順帶讀入約 8 KiB），再丟固定短碼。

    `Session.send` 的順序是 `adapter.send` → **`dispatch_hook("response")`** → `resolve_redirects`（內含 `resp.content` 讀整個 3xx 主體），
    本 hook 在第二步就丟例外，所以第三步永遠不會執行；200 回應原樣放行。"""
    status = getattr(resp, "status_code", None)
    if isinstance(status, int) and not isinstance(status, bool) and status == _HTTP_OK:
        return resp
    try:
        resp.close()
    finally:
        raise _Fail(_status_failure_code(status))


def _default_transport(url: str, *, headers: dict, timeout: tuple):
    """真網路 transport：回傳 `requests` 串流回應（呼叫端負責 close）。傳入 session 設定見 `_new_session`。
    非 200 回應由 response hook 在 `requests` 讀取主體之前關閉並丟 `_Fail`（見 `_reject_non_ok_response`；`http.client` 標頭緩衝可能已順帶讀入約 8 KiB）；
    任何例外都先關 Session 再往上拋。"""
    session = _new_session()
    try:
        resp = session.get(url, headers=headers, timeout=timeout, stream=True,
                           allow_redirects=False, verify=True, proxies={},
                           hooks={"response": _reject_non_ok_response})
    except BaseException:
        session.close()
        raise
    _orig_close = resp.close

    def _close_both():
        try:
            _orig_close()
        finally:
            session.close()
    resp.close = _close_both            # 關回應時一併關 Session（不留連線池／cookie）
    return resp


def _is_json_content_type(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    media = value.split(";", 1)[0].strip().lower()
    return media in ("application/json", "text/json") or (media.startswith("application/") and media.endswith("+json"))


def _declared_length(headers: Any) -> int | None:
    """Content-Length → int；缺 → None；不合法（非純數字／負）→ raise rejected。"""
    raw = headers.get("Content-Length") if headers is not None else None
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.isascii() or not raw.isdigit():
        raise _Fail(ERR_REJECTED)
    return int(raw)


class _DeadlineSocket:
    """包住 `http.client` 回應讀取用的底層 socket（O Gate Y1）：**每一次** recv 前把 timeout 設為剩餘時間（上限 `READ_TIMEOUT_SECONDS`，
    下限 `MIN_RECV_TIMEOUT_SECONDS`）；剩餘 ≤ 0 → 直接丟 `TimeoutError`（urllib3 轉為讀取逾時 → `_attempt` 歸 `transient`）。
    其餘屬性一律轉給原 socket（`fileno`／`_decref_socketios` 等）。只在本次回應的主體階段使用；回應與 Session 用完即關、不重用。"""

    def __init__(self, sock: Any, deadline: float) -> None:
        self._dl_sock = sock
        self._dl_deadline = deadline

    def _arm(self) -> None:
        remaining = self._dl_deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError()
        self._dl_sock.settimeout(max(MIN_RECV_TIMEOUT_SECONDS, min(READ_TIMEOUT_SECONDS, remaining)))

    def recv_into(self, buffer: Any, nbytes: int = 0, flags: int = 0) -> int:
        self._arm()
        return self._dl_sock.recv_into(buffer, nbytes, flags)

    def recv(self, bufsize: int, flags: int = 0) -> bytes:
        self._arm()
        return self._dl_sock.recv(bufsize, flags)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._dl_sock, name)


def _is_urllib3_response(raw: Any) -> bool:
    return raw is not None and type(raw).__module__.split(".", 1)[0] == "urllib3"


def _install_body_deadline(raw: Any, deadline: float) -> None:
    """把 urllib3 回應 → `http.client.HTTPResponse` → `BufferedReader` → `socket.SocketIO` 持有的 socket 換成 `_DeadlineSocket`。
    任何一層取不到（內部結構與預期不符）→ raise `_Fail(transient)`（fail closed；不退回無總時限的讀法）。"""
    fp = getattr(getattr(raw, "_fp", None), "fp", None)
    sio = getattr(fp, "raw", None)
    sock = getattr(sio, "_sock", None)
    if sock is None or type(sio).__name__ != "SocketIO" or not callable(getattr(sock, "settimeout", None)):
        raise _Fail(ERR_TRANSIENT)
    if not isinstance(sock, _DeadlineSocket):
        sio._sock = _DeadlineSocket(sock, deadline)


def _read_raw_limited(raw: Any, deadline: float) -> bytes:
    """真網路路徑：`read1` 迴圈（每次至多 `STREAM_CHUNK_BYTES` 解壓後位元組）；每次 recv 受剩餘時間約束（`_DeadlineSocket`），每次 read1 後再檢查總時限。"""
    _install_body_deadline(raw, deadline)
    chunks: list[bytes] = []
    total = 0
    while True:
        if time.monotonic() > deadline:
            raise _Fail(ERR_TRANSIENT)
        chunk = raw.read1(STREAM_CHUNK_BYTES, decode_content=True)
        if time.monotonic() > deadline:
            raise _Fail(ERR_TRANSIENT)
        if chunk is None:                                # 非阻塞語意不應出現；fail closed（避免空轉）
            raise _Fail(ERR_TRANSIENT)
        if not chunk:
            return b"".join(chunks)
        total += len(chunk)
        if total > MAX_RESPONSE_BYTES:
            raise _Fail(ERR_REJECTED)
        chunks.append(bytes(chunk))


def _read_limited(resp: Any, deadline: float) -> bytes:
    """限量讀取串流；超過上限或總時限 → raise。真網路回應（`raw` 為 urllib3）走 `_read_raw_limited`；注入的測試回應物件維持 `iter_content`。"""
    raw = getattr(resp, "raw", None)
    if _is_urllib3_response(raw):
        return _read_raw_limited(raw, deadline)
    chunks: list[bytes] = []
    total = 0
    for chunk in resp.iter_content(chunk_size=STREAM_CHUNK_BYTES):
        if time.monotonic() > deadline:
            raise _Fail(ERR_TRANSIENT)
        if not chunk:
            continue
        total += len(chunk)
        if total > MAX_RESPONSE_BYTES:
            raise _Fail(ERR_REJECTED)
        chunks.append(bytes(chunk))
    return b"".join(chunks)


def _attempt(url: str, transport: Callable) -> bytes:
    """單次嘗試；成功回 bytes，否則 raise `_Fail`（固定短碼）。永不 print。"""
    headers = {"User-Agent": USER_AGENT, "Accept": ACCEPT_HEADER}
    deadline = time.monotonic() + TOTAL_DEADLINE_SECONDS
    resp = None
    try:
        resp = transport(url, headers=headers, timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS))
        status = getattr(resp, "status_code", None)
        if isinstance(status, bool) or not isinstance(status, int):
            raise _Fail(ERR_REJECTED)
        if status != _HTTP_OK:                           # 第二道防線（真網路已由 hook 擋下）：HTTP 狀態先於一切判讀（含所有 3xx、403）；不重試、不降級
            raise _Fail(_status_failure_code(status))
        hdrs = getattr(resp, "headers", None)
        if not _is_json_content_type(hdrs.get("Content-Type") if hdrs is not None else None):
            raise _Fail(ERR_REJECTED)
        declared = _declared_length(hdrs)
        if declared is not None and declared > MAX_RESPONSE_BYTES:
            raise _Fail(ERR_REJECTED)
        return _read_limited(resp, deadline)
    except _Fail:
        raise
    except Exception:                                    # noqa: BLE001 — 逾時／連線／TLS／讀取中斷：固定短碼，不帶原文
        raise _Fail(ERR_TRANSIENT) from None
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:                            # noqa: BLE001
                pass


def _utc_now(now_utc: datetime | None) -> datetime:
    if now_utc is None:
        return datetime.now(timezone.utc)
    if not isinstance(now_utc, datetime) or now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise ValueError("now_utc must be a timezone-aware datetime")
    return now_utc.astimezone(timezone.utc)


def fetch_endpoint(endpoint_id: str, *, transport: Callable | None = None, now_utc: datetime | None = None,
                   cooldown: FailCooldown | None = None) -> OpenApiFetch:
    """單次 GET 官方 OpenAPI 的一個端點，回原始 bytes（不解析、不快取成功結果）。永不 print；除呼叫端錯誤的 `now_utc` 外永不 raise。

    Args:
        endpoint_id: `ENDPOINT_FMTQIK` 或 `ENDPOINT_MI_5MINS_HIST`；其他 → `refused`（`endpoint_id=None`，不發請求、不進冷卻）。
        transport:   測試注入：`transport(url, *, headers, timeout) -> 回應物件`
                     （需有 `status_code`、`headers`、`iter_content(chunk_size=)`、`close()`）；預設為真網路 `_default_transport`。
        now_utc:     測試注入的「現在」（須 tz-aware；轉 UTC）；預設 `datetime.now(UTC)`。
        cooldown:    測試注入的失敗冷卻狀態；預設行程內 `_DEFAULT_COOLDOWN`。
    """
    injected_now = _utc_now(now_utc) if now_utc is not None else None    # 先驗參數（錯誤的 now_utc 是呼叫端 bug）

    def _stamp() -> datetime:
        return injected_now if injected_now is not None else datetime.now(timezone.utc)

    url = ALLOWED_URLS.get(endpoint_id) if isinstance(endpoint_id, str) else None
    if url is None or (transport is None and requests is None):
        return OpenApiFetch(endpoint_id=endpoint_id if url is not None else None, ok=False, body=None,
                            fetched_at=_stamp(), error_code=ERR_REFUSED)
    cd = _DEFAULT_COOLDOWN if cooldown is None else cooldown
    prev, gen = cd.begin(endpoint_id)
    if prev is not NO_HIT:
        return replace(prev, from_cooldown=True)            # 冷卻期內：不打上游，回前次失敗的複本

    try:
        body = _attempt(url, transport if transport is not None else _default_transport)
    except _Fail as e:
        failure = OpenApiFetch(endpoint_id=endpoint_id, ok=False, body=None, fetched_at=_stamp(), error_code=e.code)
        cd.fail(endpoint_id, gen, failure)                   # 失敗不入快取、但進冷卻
        return failure
    cd.success(endpoint_id)                                  # 成功：解除冷卻（L1 不快取成功結果）
    return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=body, fetched_at=_stamp(), error_code=None)

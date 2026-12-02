"""src/services/official_market_day_service.py — 「大盤當日資料」單日官方事實的 L3 薄服務（R23.162 客戶核准 O-1a；**正式 caller 恰此一檔**）。

核准範圍（c7352046385 逐字）：「核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外、線框與Copy及DG-PIT單日原值用途，依原Gate交B施工。」
==========================================================================================================================================
- **唯一**呼叫 #1306 的 L1 `twse_openapi_client.fetch_endpoint('fmtqik')` 的 production 檔（AST 形狀鎖：`tests/test_twse_openapi_no_production_caller.py`）；
  只取 FMTQIK 一個端點；⛔ 開高低收（OHLC）端點與兩端點對帳（O-1b 另批）；⛔ 客戶 CSV 路徑。
- 只由 `app_ui2.py`（L6）在**隔離本機旗標＋loopback＋非託管**成立時注入、只由使用者在畫面上按下明示按鈕那一輪呼叫；
  ⛔ 排程／常駐／自動重讀／公開 Cloud／落盤／本地快取檔／session 持久／`real_feed` 接線（rerun 隱式取數）。
- 只輸出**單日**官方原值（收盤指數、官方漲跌點數、資料日、抓取時間）；⛔ 成交量／成交金額（單位官方未載；VM 連欄位都沒有）、
  ⛔ 自算漲跌幅／前日比、⛔ 與任何既有卡（Yahoo／parquet）算差值、⛔ 假 OHLC／20／60 日 K。

═══ 判定順序（固定；先失敗者勝；每次呼叫都重驗，無快取）═══
 0. 型別：`request` 非 `MarketDayRequest` → TypeError；`proof` 非 `LocalProof`、`environ` 非 Mapping、`cwd`／`repo_root` 非 str／PathLike、
    `now` 非 aware datetime → `bad_request`（任何網路之前）。
 1. 平台：`os.name` 非 `"posix"` → `not_enabled`（先於旗標；與既有本機查詢服務同理由：非 POSIX 尚無隔離驗證，unknown≠safe）。
 2. 旗標：`UI2_OFFICIAL_MARKET_DAY` 必須**精確**等於 `"1"`（預設關）→ 否則 `not_enabled`（此前此後皆未取數、未連網）。
 3. cwd 可取（否則 `hosted_runtime`＝無法排除託管 → fail closed）。
 4. 本機證明（`LocalProof`，L5 取得）：bind 位址 ∈ loopback → host 標頭存在 → request host ∈ loopback → 無任何 proxy 類標頭。
 5. 託管負向證據（cwd／resolve 後 cwd／resolve 後 repo_root 以 `/mount/src` 開頭，或 `STREAMLIT_SHARING_MODE`／`STREAMLIT_RUNTIME_ENV` 任一非空）→ `hosted_runtime`。
 6. `op=probe` → 到此為止（**不連網、不取數、不碰 memo**）；`op=read` → 下一節。
 閘門（2、4、5）是**本檔自帶的一份**；⛔ 不 import 既有本機查詢服務的私有閘門。`tests/test_official_market_day_service.py` 以 parity 測試釘住
 兩者的常數與逐案判定相同（將來任一邊改動，另一邊不跟著改＝測試紅）。

═══ 取數與限頻（客戶 R23.162＋G c7347720820 的設計）═══
鍵＝（端點、**台北日期**；`today` 由本檔以台北時區 `now` 推得，⛔ UTC 日期）。
- **成功**（解析 OK、通過本檔顯示範圍檢查）→ 存**行程內 memo**（記憶體；不落盤；不是 session 資料）：同鍵之後的任何呼叫（連按、**其他 session**、其他執行緒）
  直接回同一份、**不再打上游**；台北日期換日後舊鍵清除（新日期新鍵）。
- **單飛**：整個「查 memo → 查冷卻 → 取數 → 寫 memo」在同一把鎖內；多執行緒／多 session 同時按，上游呼叫次數＝1，其餘等待後沿用結果。
- **失敗**（抓取失敗）：走 #1306 L1 既有 `FailCooldown`（冷卻期內不重打、回同一份失敗；403／429 不重試、不降級、TLS 驗證開——L1 已保證）。
- **取到但內容不可用**（`no_data` 空陣列／`invalid_data`／顯示範圍外）：不入 memo（避免把「尚未發布」凍成一整天的答案）；改走本檔的**同一個** `FailCooldown` 元件，
  冷卻期內回同一份結果、不重打上游。
- ⚠️ **據實限制（不宣稱全域每營業日一次）**：memo、冷卻與鎖都只存在**本行程記憶體**。行程重啟（Streamlit 重新部署／crash／手動重開）即重置；多個行程各自獨立。
  跨行程重啟的限頻**無法在不落盤的前提下證明**，本檔**不**為此落盤、不寫任何快取檔；它是客戶 R23.162 明列的「不得落盤」與「不得宣稱未證的全域限頻」之間的誠實邊界。
  上游使用量因此的上界＝「每個行程、每台北日一次成功讀取＋失敗冷卻內的有限重試」，不是「每營業日一次」。

═══ 輸出 ═══
`MarketDayResponse`（L0 `shared.ui2_contract.official_market_day`）。讀取結果的四態：OK（或逾期＝STALE，值照顯）／MISSING（`no_data`）／UNAVAILABLE（抓取失敗）／
UNDETERMINABLE（`invalid_data` 或收盤超出顯示範圍）。**缺值不補 0**；`fetched_at` 轉台北時間、標示為「抓取時間」，**不是發布時間**。
資料日取 `rows[-1]`（L1 已驗證嚴格遞增；本檔不排序、不取「最近日」）；只顯示這一列。
"""
from __future__ import annotations

import os
import threading
from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from shared.fail_cooldown import FAIL_COOLDOWN_SEC, NO_HIT, FailCooldown
from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.local_lookup_result import format_taipei_fetched_at_text
from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.official_market_day import (
    ENV_FLAG_OFFICIAL_MARKET_DAY, FLAG_ENABLED_VALUE, OP_PROBE, OP_READ, REASON_BAD_REQUEST, REASON_BIND_NOT_LOOPBACK,
    REASON_HOST_NOT_LOOPBACK, REASON_HOSTED_RUNTIME, REASON_NO_REQUEST_CONTEXT, REASON_NOT_ENABLED,
    REASON_PROXY_HEADERS_PRESENT, MarketDayRequest, MarketDayResponse, OfficialMarketDayVM, close_in_display_range,
    format_points, source_credit,
)
from src.data.stock.twse_market_day import (
    ENDPOINT_FMTQIK, STATE_FETCH_FAILED, STATE_NO_DATA, STATE_OK, TwseMarketDayResult, result_from_fetch,
)
from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, fetch_endpoint

# ── 具名常數（閘門；與既有本機查詢服務各自一份，parity 測試釘相等）──────────────
#: 視為「本機」的位址／Host（精確比對；`::1:8501` 這類未括號 IPv6 不在其中）。
LOOPBACK_ADDRESSES: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
#: 託管負向證據（NV：推測的最小集，未對真實託管環境驗證；只能多拒，不能單獨當隔離）。
HOSTED_CWD_PREFIXES: tuple[str, ...] = ("/mount/src",)
HOSTED_ENV_MARKERS: tuple[str, ...] = ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV")
#: 唯一視為「已有隔離驗證」的平台。
SUPPORTED_OS_NAME = "posix"
TAIPEI_UTC_OFFSET_HOURS = 8
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))
_PROOF_FIELDS = ("bind_address", "headers_present", "request_host", "proxy_header_names")
_OK = None


class MarketDayState:
    """行程內狀態（**只在記憶體**）：成功 memo、單飛鎖、「取到但內容不可用」的冷卻。測試請注入自己的實例以隔離。

    - `memo`：鍵＝（端點, 台北日期 ISO）→ `OfficialMarketDayVM`（成功結果；不可變）。
    - `fetch_cooldown`：傳給 L1 `fetch_endpoint(cooldown=)`；`None`＝L1 的行程內預設冷卻。
    - `content_cooldown`：本檔的冷卻（`no_data`／`invalid_data`／顯示範圍外），沿用同一個共用元件與遞增上限。
    """

    def __init__(self, *, fetch_cooldown: FailCooldown | None = None, content_cooldown: FailCooldown | None = None) -> None:
        self.lock = threading.Lock()
        self.memo: dict[tuple[str, str], OfficialMarketDayVM] = {}
        self.fetch_cooldown = fetch_cooldown
        self.content_cooldown = (content_cooldown if content_cooldown is not None
                                 else FailCooldown(seconds=FAIL_COOLDOWN_SEC, max_seconds=COOLDOWN_MAX_SECONDS))


_DEFAULT_STATE = MarketDayState()


def _fail(op: str, code: str) -> MarketDayResponse:
    return MarketDayResponse(op=op, ok=False, reason_code=code)


# ── 閘門 ────────────────────────────────────────────────────────────────
def _is_loopback(value: object) -> bool:
    return type(value) is str and value in LOOPBACK_ADDRESSES      # 型別嚴格：非 str（含 list、str 子類別）一律不是本機


def _check_proof(proof: LocalProof) -> str | None:
    if not _is_loopback(proof.bind_address):
        return REASON_BIND_NOT_LOOPBACK
    if proof.headers_present is not True:
        return REASON_NO_REQUEST_CONTEXT
    if not _is_loopback(proof.request_host):
        return REASON_HOST_NOT_LOOPBACK
    if proof.proxy_header_names:
        return REASON_PROXY_HEADERS_PRESENT
    return _OK


def _resolve_roots(repo_root: object, cwd: object) -> tuple[Path, Path] | None:
    try:
        return Path(repo_root).resolve(), Path(cwd).resolve()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


def _hosted(environ: Mapping[str, str], cwd: object, roots: tuple[Path, Path] | None) -> bool:
    candidates = [os.fspath(cwd)]
    if roots is not None:
        candidates += [str(roots[0]), str(roots[1])]                # repo_root／cwd resolve 後
    if any(c.startswith(p) for c in candidates for p in HOSTED_CWD_PREFIXES):
        return True
    for key in HOSTED_ENV_MARKERS:
        v = environ.get(key)
        if v is not None and v != "":
            return True
    return False


def _fspath_str(value: object) -> str | None:
    """`os.fspath(value)` 且結果必須是 str；bytes／拋例外／非 PathLike → None。"""
    try:
        out = os.fspath(value)                                # type: ignore[arg-type]
    except Exception:                                         # noqa: BLE001 — 任何 __fspath__ 例外都視為型別不符
        return None
    return out if isinstance(out, str) else None


def _is_aware(now: object) -> bool:
    return isinstance(now, datetime) and now.tzinfo is not None and now.utcoffset() is not None


def taipei_today(now: datetime) -> date:
    """台北日曆日（⛔ UTC 日期）。`now` 必須是 aware datetime。"""
    return now.astimezone(_TAIPEI_TZ).date()


# ── 結果 → VM ───────────────────────────────────────────────────────────
def _empty_vm(state: FieldState | JudgementState) -> OfficialMarketDayVM:
    return OfficialMarketDayVM(state=state)


def _vm_from_result(result: TwseMarketDayResult, today: date) -> OfficialMarketDayVM:
    """L1 解析結果 → 呈現 VM。非 OK → 對應的無值態；OK → 取 `rows[-1]`（單日）。任何無法安全顯示的情形 → 無法判定（⛔ 補 0、⛔ 猜）。"""
    if result.state == STATE_NO_DATA:
        return _empty_vm(FieldState.MISSING)
    if result.state == STATE_FETCH_FAILED:
        return _empty_vm(FieldState.UNAVAILABLE)
    if result.state != STATE_OK:                                  # invalid_data 與任何未知狀態：無法判定（fail closed）
        return _empty_vm(JudgementState.UNDETERMINABLE)
    row = result.rows[-1]
    if not close_in_display_range(row.taiex_close_points):
        return _empty_vm(JudgementState.UNDETERMINABLE)
    try:
        close_text = format_points(row.taiex_close_points)
        change_text = format_points(row.change_points)
    except ValueError:
        return _empty_vm(JudgementState.UNDETERMINABLE)
    days = staleness_days(result.as_of, today=today)
    if days is None:                                               # 新鮮度無法判定：不顯示有值卡（⛔ 默默當作新鮮）
        return _empty_vm(JudgementState.UNDETERMINABLE)
    as_of_iso = result.as_of.isoformat()
    stale = days > STALE_DAYS_DAILY
    return OfficialMarketDayVM(
        state=FieldState.STALE if stale else FieldState.OK,
        close_text=close_text, change_text=change_text, as_of=as_of_iso,
        fetched_at_text=format_taipei_fetched_at_text(result.fetched_at.astimezone(_TAIPEI_TZ)),
        source_text=source_credit(as_of_iso), stale_days=days if stale else None)


# ── 讀取（單飛＋memo＋冷卻）────────────────────────────────────────────────
def _read(state: MarketDayState, now: datetime, injected_now: datetime | None, transport) -> OfficialMarketDayVM:
    today = taipei_today(now)
    key = (ENDPOINT_FMTQIK, today.isoformat())
    with state.lock:                                               # 單飛：同一把鎖罩住 memo 查詢→取數→寫入
        hit = state.memo.get(key)
        if hit is not None:
            return hit                                             # 成功 memo：不再打上游
        prev, gen = state.content_cooldown.begin(key)
        if prev is not NO_HIT:
            return prev                                            # 取到但內容不可用的冷卻：回同一份、不重打
        fetch = fetch_endpoint(ENDPOINT_FMTQIK, transport=transport, now_utc=injected_now, cooldown=state.fetch_cooldown)
        try:
            result = result_from_fetch(fetch, today=today)
        except ValueError:                                         # L1 契約被破壞（不應發生）：視為讀取失敗，不假成功
            return _empty_vm(FieldState.UNAVAILABLE)
        vm = _vm_from_result(result, today)
        if vm.has_value:
            for old in [k for k in state.memo if k[1] != key[1]]:  # 換日：舊台北日期的 memo 清除
                del state.memo[old]
            state.memo[key] = vm
            state.content_cooldown.success(key)
        elif result.state != STATE_FETCH_FAILED:                   # 抓取失敗由 L1 冷卻負責；其餘（空／無效／範圍外）走本檔冷卻
            state.content_cooldown.fail(key, gen, vm)
        return vm


def run_official_market_day(request: MarketDayRequest, *, environ: Mapping[str, str] | None = None, now: datetime | None = None,
                            repo_root: object = None, cwd: object = None, os_name: str | None = None,
                            transport=None, state: MarketDayState | None = None) -> MarketDayResponse:
    """見模組 docstring。全部參數皆可注入（測試用）；預設取 `os.environ`／當下 UTC／本檔推導的 repo 根／`os.getcwd()`／`os.name`／L1 真 transport／行程內預設狀態。

    `request` 非 `MarketDayRequest` 才 raise TypeError；其餘注入型別不符一律回 `bad_request`。**每次呼叫都重驗閘門**（無快取）。
    """
    if not isinstance(request, MarketDayRequest):
        raise TypeError("request 必須是 MarketDayRequest")
    op = request.op
    proof = request.proof
    env = os.environ if environ is None else environ
    cwd_given = None if cwd is None else _fspath_str(cwd)
    repo_given = None if repo_root is None else _fspath_str(repo_root)
    if (not isinstance(proof, LocalProof) or not all(hasattr(proof, f) for f in _PROOF_FIELDS)
            or not isinstance(env, Mapping)
            or (now is not None and not _is_aware(now))
            or (state is not None and not isinstance(state, MarketDayState))
            or (cwd is not None and cwd_given is None)
            or (repo_root is not None and repo_given is None)):
        return _fail(op, REASON_BAD_REQUEST)
    platform = os.name if os_name is None else os_name
    if type(platform) is not str or platform != SUPPORTED_OS_NAME:
        return _fail(op, REASON_NOT_ENABLED)
    if env.get(ENV_FLAG_OFFICIAL_MARKET_DAY) != FLAG_ENABLED_VALUE:     # 預設關閉；先於 cwd、先於任何網路
        return _fail(op, REASON_NOT_ENABLED)
    try:
        cwd_value = os.getcwd() if cwd_given is None else cwd_given
    except OSError:
        return _fail(op, REASON_HOSTED_RUNTIME)                          # cwd 不可取＝無法排除託管 → fail closed
    reason = _check_proof(proof)
    if reason is not None:
        return _fail(op, reason)
    repo = Path(__file__).resolve().parents[2] if repo_given is None else repo_given
    if _hosted(env, cwd_value, _resolve_roots(repo, cwd_value)):
        return _fail(op, REASON_HOSTED_RUNTIME)
    if op == OP_PROBE:
        return MarketDayResponse(op=OP_PROBE, ok=True)                  # 閘門通過；不連網、不取數、不碰 memo
    if op != OP_READ:                                                    # 縱深防禦（L0 已限制 op）
        return _fail(op, REASON_BAD_REQUEST)
    now_aware = datetime.now(timezone.utc) if now is None else now
    vm = _read(_DEFAULT_STATE if state is None else state, now_aware, now, transport)
    return MarketDayResponse(op=OP_READ, ok=True, vm=vm)

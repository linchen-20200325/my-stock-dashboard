"""src/services/stock_finmind_local_lookup_service.py — 「本機免費 FinMind 帳號查一檔」編排（L3；R23.135 授權 A）。

⛔ 本批**無 production caller**（不接線）：`app_ui2.py`／`src/ui2/**` 零引用（由測試的 AST 守衛釘住）；接線是 B 之後的事。

═══ 職責 ═══
單一標的、**手動按需**、本人本機（Linux／loopback）、本人免費 FinMind 帳號、**預設關閉**：
`TaiwanStockPrice`（L1 `fetch_stock_latest_ohlcv(strict=True)`）→ `rows_to_bars_frame` → L2 `build_stock_research_facts`
（口徑 `basis_verified=False`＋`basis_source='unverified'`）→ 結果卡 VM（L0）＋研究證據（L3 既有 `build_stock_research_evidence`）
→ 既有 `LocalLookupResponse`。
不 fallback 到 Yahoo／Proxy／其他來源；不落盤、不快取、不 logging、不 print、無新執行緒、無全域可變狀態。

═══ 公開函式 ═══
`run_finmind_local_lookup(symbol, proof, *, environ=None, now=None, repo_root=None, cwd=None, os_name=None, fetch=None)`
- 回既有 `LocalLookupResponse`（`op="query"`）；**不改 L0 請求契約**：`LocalLookupRequest` 的 query 必須帶 `filename`，
  本路徑沒有檔案，故不使用它，改以 `(symbol, proof)` 兩個參數收；`LocalProof` 是 L5 取得的**原始證據**（與檔案路徑同一份契約），
  L3 在此**自行重驗**（不信任呼叫端布林）。研究證據以既有 `with_research_evidence` 掛在 `vm.research_evidence`。
- 唯一會 raise 的情形：無（型別不符一律 `bad_request`）。

═══ 判定順序（固定；先失敗者勝；每次呼叫都重驗，無快取）═══
 0. 型別：`symbol` 非 str、`proof` 非 `LocalProof`（含缺欄位）、`environ` 非 Mapping、`now` 非 aware datetime、
    `cwd`／`repo_root` 非 str／PathLike → `bad_request`（無任何 I/O）
 1. 平台：`os.name`（可注入 `os_name`）≠ `posix` → `not_enabled`
 2. 啟用旗標：`environ[UI2_LOCAL_FINMIND]` 必須**精確**等於 `"1"`，否則 `not_enabled`（**先於**讀 token、先於任何網路）
 3. loopback 證明（`bind_not_loopback`／`no_request_context`／`host_not_loopback`／`proxy_headers_present`；語意同本機檔案路徑）
 4. 託管負向證據 → `hosted_runtime`
 5. 代號：L0 `parse_ticker_input`（SSOT）；非法 → `bad_request`，**不呼叫 fetch**
 6. token：只讀 `environ[FINMIND_TOKEN]`（注入的環境）；缺／空白 → `not_enabled`（不另造原因碼）。**不讀** `st.secrets`／檔案
 7. 取數：`fetch(symbol, token=…, lookback_days=…, today=…, now=…, timeout=…, strict=True)`（預設 `fetch_stock_latest_ohlcv`）

═══ L1 結果 → 回應對映（只用既有 reason code；不新增 L0 字樣）═══
| L1 結果 | `reason_code` | `vm` | 顯示意義 |
|---|---|---|---|
| OK | None（ok） | 有值 VM＋研究證據 | 價量 |
| NO_DATA（HTTP 200、JSON 200、data 為空 list） | `parse_failed` | MISSING 態（灰色「資料未備」） | 無資料；不稱查無此股／下市、不補 0 |
| FETCH_FAILED（暫時性：402／429／5xx／逾時／連線例外）、INVALID_DATA、未知狀態 | `parse_failed` | FETCH_FAILED 態（「讀取失敗，請稍後再試」） | 讀取失敗 |
| FETCH_FAILED（`fetch_rejected`：401／403／422／3xx／schema 不符；`fetch_refused`：送出前拒絕） | `not_enabled` | None | 功能目前無法使用（**不給「請稍後再試」**：重試無益；不洩漏對方文字） |
| INVALID_SYMBOL | `bad_request` | None | — |
⚠️ 據實限制：既有 `REASON_CODES` 沒有「被對方拒絕」的專屬碼，故以 `not_enabled` 表達「以目前設定無法使用」；
暫時性失敗與 INVALID_DATA 在回應層共用 FETCH_FAILED 態。若 B 要把兩者分開顯示，需要 L0 新增 reason code 與字樣（本批未動 L0）。

═══ 口徑與來源（據實）═══
`price_basis_verified=False`、`basis_source='unverified'`；VM 與證據的 `source_user_declared` 一致為 False（核准組合
`(SOURCE_LABEL_FINMIND_STOCK_PRICE, False, False, unverified)`）。VM 的口徑句「由使用者聲明」對本來源不成立 → 在 VM 內精確換成
既有未驗字樣 `LIMITATION_BASIS_UNVERIFIED`（同 11549 分支的作法）。不宣稱官方、已驗、即時、已調整。
`fetched_at`＝L1 結果的抓取時間（UTC），原樣傳到 VM 與證據。新鮮度沿用 `staleness_days`／`STALE_DAYS_DAILY`。

═══ 隔離 helper 的取捨 ═══
既有「本機日K檔」服務的 `_hosted`／`_check_proof` 是 `_` 開頭私有函式，且該服務有「零 production 引用」守衛（連模組名稱字串都禁止）。
故本檔**重述**這兩個小函式與四個常數（`LOOPBACK_ADDRESSES`／`HOSTED_*`／`SUPPORTED_OS_NAME`），**不 import 該服務**；
測試以對拍（原函式 vs 重述函式，同一組輸入矩陣；常數值逐一相等）釘住兩者不漂移，並以 AST 守衛禁止本檔 import 任何 `_` 開頭符號。

═══ NV（未驗證）═══
真實 FinMind 回應形狀／欄位單位（`Trading_Volume`）、無成交日的 0 值列、免費帳號額度、Linux 以外平台、託管標記清單。
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract.local_lookup_request import (
    OP_QUERY,
    REASON_BAD_REQUEST,
    REASON_BIND_NOT_LOOPBACK,
    REASON_HOSTED_RUNTIME,
    REASON_HOST_NOT_LOOPBACK,
    REASON_NOT_ENABLED,
    REASON_NO_REQUEST_CONTEXT,
    REASON_PARSE_FAILED,
    REASON_PROXY_HEADERS_PRESENT,
    LocalLookupResponse,
    LocalProof,
)
from shared.ui2_contract.local_lookup_result import (
    TEXT_LIMIT_UNADJUSTED,
    build_local_lookup_result,
    with_research_evidence,
)
from shared.ui2_contract.quote_view import VALUE_BEARING, build_quote_view
from shared.ui2_contract.stock_research_evidence import SOURCE_LABEL_FINMIND_STOCK_PRICE
from shared.ui2_contract.target_selection import SelectionStatus, parse_ticker_input
from src.compute.strategy.stock_research_facts import (
    BASIS_SOURCE_UNVERIFIED,
    LIMITATION_BASIS_UNVERIFIED,
    build_stock_research_facts,
)
from src.data.stock.stock_latest_ohlcv import (
    DEFAULT_LOOKBACK_DAYS,
    ERR_FETCH_REFUSED,
    ERR_FETCH_REJECTED,
    STATE_FETCH_FAILED,
    STATE_INVALID_SYMBOL,
    STATE_NO_DATA,
    STATE_OK,
    TAIPEI_UTC_OFFSET_HOURS,
    StockLatestOhlcv,
    fetch_stock_latest_ohlcv,
    rows_to_bars_frame,
)
from src.services.stock_research_evidence_adapter import build_stock_research_evidence

# ── 具名常數 ────────────────────────────────────────────────────────────
#: 啟用旗標（值必須精確為 "1"）。預設關閉。
ENV_LOCAL_FINMIND = "UI2_LOCAL_FINMIND"
ENABLED_VALUE = "1"
#: 本人本機環境憑證的環境變數名（只引用名稱；值只在函式內傳給 fetch，不進任何回傳物件）。
ENV_FINMIND_TOKEN = "FINMIND_TOKEN"
#: 視為「本機」的位址／Host（精確比對）。與既有本機日K檔服務同值（測試對拍）。
LOOPBACK_ADDRESSES: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
#: 託管負向證據（NV：推測的最小集；只能多拒，不能單獨當隔離）。與既有本機日K檔服務同值（測試對拍）。
HOSTED_CWD_PREFIXES: tuple[str, ...] = ("/mount/src",)
HOSTED_ENV_MARKERS: tuple[str, ...] = ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV")
#: 唯一視為「已有路徑安全測試」的平台。
SUPPORTED_OS_NAME = "posix"
#: 取數視窗（日曆日）：沿用 L1 預設（約 13 個月，足夠 240 日均線）。
LOOKUP_LOOKBACK_DAYS = DEFAULT_LOOKBACK_DAYS
#: 單次請求逾時秒數（L1 嚴格模式另有上限 30 秒）。
LOOKUP_TIMEOUT_SECONDS = 15
#: `build_quote_view(fetch_error=…)` 的固定哨兵（只用於「是否有錯」，不會被回顯）。
_FETCH_ERROR_SENTINEL = "fetch_failed"
_PROOF_FIELDS = ("bind_address", "headers_present", "request_host", "proxy_header_names")
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))


def _fail(code: str, vm=None) -> LocalLookupResponse:
    return LocalLookupResponse(op=OP_QUERY, ok=False, reason_code=code, vm=vm)


# ── 隔離 helper（重述；與既有本機日K檔服務的私有版由測試對拍）──────────────
def _hosted(environ: Mapping[str, str], cwd: object, roots: tuple[Path, Path] | None) -> bool:
    candidates = [os.fspath(cwd)]
    if roots is not None:
        candidates += [str(roots[0]), str(roots[1])]
    if any(c.startswith(p) for c in candidates for p in HOSTED_CWD_PREFIXES):
        return True
    for key in HOSTED_ENV_MARKERS:
        v = environ.get(key)
        if v is not None and v != "":
            return True
    return False


def _is_loopback(value: object) -> bool:
    return type(value) is str and value in LOOPBACK_ADDRESSES


def _check_proof(proof: LocalProof) -> str | None:
    if not _is_loopback(proof.bind_address):
        return REASON_BIND_NOT_LOOPBACK
    if proof.headers_present is not True:
        return REASON_NO_REQUEST_CONTEXT
    if not _is_loopback(proof.request_host):
        return REASON_HOST_NOT_LOOPBACK
    if proof.proxy_header_names:
        return REASON_PROXY_HEADERS_PRESENT
    return None


def _resolve_roots(repo_root: object, cwd: object) -> tuple[Path, Path] | None:
    try:
        return Path(repo_root).resolve(), Path(cwd).resolve()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


def _fspath_str(value: object) -> str | None:
    try:
        out = os.fspath(value)                                # type: ignore[arg-type]
    except Exception:                                         # noqa: BLE001 — 任何 __fspath__ 例外都視為型別不符
        return None
    return out if isinstance(out, str) else None


def _is_aware(now: object) -> bool:
    return isinstance(now, datetime) and now.tzinfo is not None and now.utcoffset() is not None


# ── VM 組裝 ─────────────────────────────────────────────────────────────
def _empty_result(quote):
    return build_local_lookup_result(
        quote, open_=None, high=None, low=None, close=None, volume=None, as_of=None, ma20=None, ma240=None,
        bias20_pct=None, vol_ratio5=None, support=None, resistance=None, support_resistance_bars=None,
        source_user_declared=False)


def _missing_vm(symbol: str):
    """無資料／組裝失敗：MISSING 態（灰色「資料未備」）；`close=None`、不補 0、不稱「查無此股」。"""
    quote = build_quote_view(parse_ticker_input(symbol), loaded=True, fetch_error=None, close=None, trade_date=None,
                             fetched_at=None, source=SOURCE_LABEL_FINMIND_STOCK_PRICE, is_stale=False)
    return _empty_result(quote)


def _fetch_failed_vm(symbol: str):
    """讀取失敗：FETCH_FAILED 態（既有「讀取失敗，請稍後再試」）；不帶任何遠端文字。"""
    quote = build_quote_view(parse_ticker_input(symbol), loaded=True, fetch_error=_FETCH_ERROR_SENTINEL, close=None,
                             trade_date=None, fetched_at=None, source=SOURCE_LABEL_FINMIND_STOCK_PRICE, is_stale=False)
    return _empty_result(quote)


def _assemble_ok(result: StockLatestOhlcv, symbol: str, today: date) -> LocalLookupResponse:
    facts = days = None
    try:
        latest = result.latest
        if latest is None or result.as_of is None or not result.rows:
            return _fail(REASON_PARSE_FAILED, vm=_missing_vm(symbol))
        bars = rows_to_bars_frame(result.rows)
        # 口徑：FinMind 欄位單位與還原口徑未驗、也沒有人聲明 → 明傳 basis_verified=False、basis_source='unverified'。
        facts = build_stock_research_facts(bars, as_of=result.as_of, basis_verified=False,
                                           basis_source=BASIS_SOURCE_UNVERIFIED)
        days = staleness_days(result.as_of, today=today)
        is_stale = days is None or days > STALE_DAYS_DAILY          # 無法判定新鮮度 → 視為過期（不假裝新鮮）
        quote = build_quote_view(
            parse_ticker_input(symbol), loaded=True, fetch_error=None, close=latest.close,
            trade_date=result.as_of.isoformat(), fetched_at=result.fetched_at.isoformat(),
            source=result.source, is_stale=is_stale)
        if quote.state not in VALUE_BEARING:                       # 例如收盤超出顯示範圍：不以 ok 呈現
            return _fail(REASON_PARSE_FAILED, vm=_empty_result(quote))
        vm = build_local_lookup_result(
            quote, open_=latest.open, high=latest.high, low=latest.low, close=latest.close,
            volume=latest.volume_shares, as_of=result.as_of.isoformat(),
            ma20=facts.ma.get(20), ma240=facts.ma.get(240), bias20_pct=facts.bias20_pct,
            vol_ratio5=facts.volume_ratio5, support=facts.support_20d, resistance=facts.resistance_20d,
            support_resistance_bars=facts.support_resistance_bars, source_user_declared=False)
        # L0 內建口徑句「由使用者聲明為…」對本來源不成立（沒有人聲明口徑）→ 精確換成既有未驗字樣（同 11549 分支）。
        vm = replace(vm, notes=tuple(LIMITATION_BASIS_UNVERIFIED if n == TEXT_LIMIT_UNADJUSTED else n
                                     for n in vm.notes))
    except (ValueError, TypeError, ArithmeticError):
        return _fail(REASON_PARSE_FAILED, vm=_missing_vm(symbol))
    response = LocalLookupResponse(op=OP_QUERY, ok=True, vm=vm)
    try:                                                           # 證據是選用旁路：失敗只讓證據缺席，價量照給
        evidence = build_stock_research_evidence(
            facts, symbol=symbol, source_label=SOURCE_LABEL_FINMIND_STOCK_PRICE, staleness_days=days,
            fetched_at=result.fetched_at, source_user_declared=False)
        return replace(response, vm=with_research_evidence(vm, evidence))
    except Exception:                                              # noqa: BLE001 — 不帶原文；BaseException 照常傳播
        return response


def _from_result(result: object, symbol: str, today: date) -> LocalLookupResponse:
    if not isinstance(result, StockLatestOhlcv) or (
            result.state == STATE_OK and (result.symbol != symbol or result.source != SOURCE_LABEL_FINMIND_STOCK_PRICE)):
        return _fail(REASON_PARSE_FAILED, vm=_fetch_failed_vm(symbol))
    state = result.state
    if state == STATE_OK:
        return _assemble_ok(result, symbol, today)
    if state == STATE_NO_DATA:
        return _fail(REASON_PARSE_FAILED, vm=_missing_vm(symbol))
    if state == STATE_INVALID_SYMBOL:
        return _fail(REASON_BAD_REQUEST)
    if state == STATE_FETCH_FAILED and result.error_code in (ERR_FETCH_REJECTED, ERR_FETCH_REFUSED):
        return _fail(REASON_NOT_ENABLED)                           # 重試無益、不給「請稍後再試」、不洩漏對方文字
    # STATE_FETCH_FAILED（暫時性／例外）、STATE_INVALID_DATA、任何未知狀態：一律「讀取失敗」（fail closed）
    return _fail(REASON_PARSE_FAILED, vm=_fetch_failed_vm(symbol))


# ── 公開 API ────────────────────────────────────────────────────────────
def run_finmind_local_lookup(symbol: object, proof: object, *, environ: Mapping[str, str] | None = None,
                             now: datetime | None = None, repo_root: object = None, cwd: object = None,
                             os_name: str | None = None, fetch=None) -> LocalLookupResponse:
    """見模組 docstring「判定順序」。全部參數皆可注入（測試用）；`fetch` 預設 `fetch_stock_latest_ohlcv`。永不 raise（除 BaseException）。"""
    env = os.environ if environ is None else environ
    cwd_given = None if cwd is None else _fspath_str(cwd)
    repo_given = None if repo_root is None else _fspath_str(repo_root)
    if (not isinstance(symbol, str) or not isinstance(proof, LocalProof)
            or not all(hasattr(proof, f) for f in _PROOF_FIELDS) or not isinstance(env, Mapping)
            or (now is not None and not _is_aware(now))
            or (cwd is not None and cwd_given is None) or (repo_root is not None and repo_given is None)):
        return _fail(REASON_BAD_REQUEST)
    platform = os.name if os_name is None else os_name
    if type(platform) is not str or platform != SUPPORTED_OS_NAME:
        return _fail(REASON_NOT_ENABLED)
    if env.get(ENV_LOCAL_FINMIND) != ENABLED_VALUE:                # 預設關閉；先於讀 token、先於任何網路
        return _fail(REASON_NOT_ENABLED)
    try:
        cwd_value = os.getcwd() if cwd_given is None else cwd_given
    except OSError:
        return _fail(REASON_HOSTED_RUNTIME)                        # cwd 不可取＝無法排除託管 → fail closed
    reason = _check_proof(proof)
    if reason is not None:
        return _fail(reason)
    repo = Path(__file__).resolve().parents[2] if repo_given is None else repo_given
    if _hosted(env, cwd_value, _resolve_roots(repo, cwd_value)):
        return _fail(REASON_HOSTED_RUNTIME)
    selection = parse_ticker_input(symbol)
    if selection.status is not SelectionStatus.SELECTED or selection.symbol is None:
        return _fail(REASON_BAD_REQUEST)                           # 非法代號：不呼叫 fetch
    sym = selection.symbol
    raw_token = env.get(ENV_FINMIND_TOKEN)
    token = raw_token.strip() if isinstance(raw_token, str) else ""
    if not token:
        return _fail(REASON_NOT_ENABLED)                           # 缺 token：先於任何網路
    now_aware = datetime.now(timezone.utc) if now is None else now
    today = now_aware.astimezone(_TAIPEI_TZ).date()
    fetcher = fetch_stock_latest_ohlcv if fetch is None else fetch
    try:
        result = fetcher(sym, token=token, lookback_days=LOOKUP_LOOKBACK_DAYS, today=today, now=now_aware,
                         timeout=LOOKUP_TIMEOUT_SECONDS, strict=True)
    except Exception:                                              # noqa: BLE001 — 不帶例外原文
        return _fail(REASON_PARSE_FAILED, vm=_fetch_failed_vm(sym))
    return _from_result(result, sym, today)

"""src/services/market_day_local_service.py — 「大盤當日資料」單次本機讀取編排（L3；O-1a；GitHub #1306 之 L1 的**唯一**正式 caller）。

⛔ 本批**無 production 接線**（不被 UI／feed 引用）；接線由另一位整合者負責。本檔只提供「L3→L1 薄入口」。

═══ 職責 ═══
客戶核准的範圍（O-1a）：僅 FMTQIK 一端點、**單次明示動作**（呼叫端只在使用者按下按鈕時呼叫）、僅顯示官方收盤指數與官方 `Change` 點數原值、
資料日、抓取時間、來源；**僅單日、不含走勢**；不顯示成交量／成交金額（單位官方未載＝NV）；不落盤、不公開、不排程。
本檔在 L3 內**自行重驗**「隔離四條件」（旗標、POSIX、loopback 證據、非託管），通過後呼叫 L1 **至多一次**，把結果組成 L0 `MarketDayVM`。
任何失敗只回固定結果碼＋固定句 VM，**不 raise、不洩漏遠端文字／路徑／例外原文**（**永不 raise**——型別不符一律 `bad_request`）。

═══ 層級（CLAUDE.md §8.2）═══
L3。可 import L0（`shared.*`）、L1（`src.data.stock.*`）。⛔ 不 import streamlit／requests／src.ui*／src.ui2／logging；不 print；不落盤；
**網路只經 L1**（`fetch_endpoint`；本檔不建 Session、不直接連線）。模組層**唯一可變狀態**＝行程內 memo（`_PROCESS_MEMO`），所有讀寫都在 `_LOCK` 內；
無 cache decorator、無其他執行緒。

═══ 判定順序（固定；先失敗者勝；每次呼叫都重驗，旗標／證據不快取）═══
 0. 型別：`proof` 非 `LocalProof`（含 `object.__new__` 缺欄位）、`environ` 非 Mapping、`now` 非 aware datetime、`cwd`／`repo_root` 非 str／PathLike、
    `fetch` 非 callable、`memo` 非 `MarketDayMemo` → `bad_request`（無任何 I/O）
 1. 平台：`os.name`（可注入 `os_name`）不是 `"posix"` → `disabled`（unknown≠safe；與既有本機服務同一理由）
 2. 旗標：環境變數 `UI2_LOCAL_MARKET_DAY` 的值**精確**為 `"1"` 才啟用（缺／空／其他值 → `disabled`；預設關閉）。**本檔只讀這一個環境變數**（無 token——本端點公開）
    （託管負向證據另讀 `HOSTED_ENV_MARKERS` 兩個名稱；只判「是否非空」，不取值入任何輸出）
 3. 取 cwd（失敗 → 無法排除託管 → fail closed 為 `hosted`）；`proof` 的 loopback 證據不合 → `proof_failed`
 4. 託管負向證據（cwd／cwd resolve 後／repo_root resolve 後任一以 `/mount/src` 開頭，或 `STREAMLIT_SHARING_MODE`／`STREAMLIT_RUNTIME_ENV` 任一非空）→ `hosted`
 5. 行程內 memo 命中（鍵＝(端點, 台北日期)）→ `memo_hit`（**不發請求**；保留原抓取時間，標明來自本程序先前的同日讀取）
 6. 否則呼叫 L1 一次（`fetch`；預設＝`fetch_endpoint`＋`result_from_fetch`）：成功且 rows 非空 → 取 `rows[-1]`（最新資料日）→ `ok`＋寫 memo；
    其餘依 L1 結果碼 → `no_data`／`invalid_data`／`rejected`／`refused`／`transient`；`fetch` 丟例外或回傳型別不對 → `fetch_error`。**失敗不入 memo。**

═══ 結果碼 ↔ VM 態（固定；L0 `REASON_TABLE`）═══
ok／memo_hit → OK；no_data／invalid_data → MISSING；rejected／refused／transient／fetch_error／bad_request → FAILED；disabled／proof_failed／hosted → NOT_ENABLED。
`rejected`／`refused` ⛔ 顯示成「未啟用」；`invalid_data` ⛔ 給「請稍後再試」。

═══ 限頻／memo／鎖：**什麼被保證、什麼不被保證**（⚠️ 不得宣稱「全域每營業日一次」）═══
被保證（同一個 Python 行程內，且模組沒有被重新載入）：
  (a) 同一個台北日期內，成功讀取一次後，再按不會對上游發第二次請求（回 `memo_hit`）。
  (b) 併發按壓（多執行緒／多個瀏覽器分頁的同一行程）：整段「查 memo → 讀取 → 寫 memo」在 `_LOCK` 內序列執行，所以只發 **1** 次請求；
      等鎖的呼叫者拿到的是 memo 命中（若第一次成功）或 L1 冷卻期內的同一份失敗複本（若第一次失敗；L1 冷卻不打上游）。
  (c) 失敗不入 memo；失敗後的重複按壓走 L1 既有冷卻（行程內記憶體、遞增退避）；403／429 一律由 L1 單次嘗試、不重試、不降級直連（見 L1 docstring）。
  (d) 台北日期一換（跨 00:00 台北時間），memo 鍵不同 → 會重新讀取一次。
**不被保證**：
  (e) **跨行程重啟不限**：重啟 Streamlit、開第二個行程、模組被重新載入（dev 熱重載）→ memo 與冷卻都歸零，可再讀一次。
  (f) 多個行程（多部機器／多個 server）各有各的 memo；本檔不做任何跨行程協調、不落盤、不使用檔案鎖。
  (g) 同一行程內**舊結果不會因為官方更新而被刷新**——它是「本程序先前同日讀取的結果」，不是「最新」。
  (h) 鎖是**行程內**的 `threading.Lock`；讀取期間（L1 總時限 30 秒）其他按壓會被擋住等待。
所以本檔只能說「同一行程、同一台北日期內，成功後不再發請求」，**不能**說「全域每營業日只打一次」。

═══ 缺值（`no_data`／`invalid_data`）的行程內短冷卻（第二輪 Y1）═══
L1 冷卻只記 `fetch_failed`（transient／rejected／refused）；HTTP 200 但回空陣列（`no_data`）或內容無法解析（`invalid_data`）既不入 memo、L1 也不冷卻，
連按會每次都打上游。故 L3 對這兩個結果碼另設**行程內短冷卻**（失敗退避，CLAUDE.md §1.A-3 (b)）：
- 鍵＝(端點, 台北日期)；狀態放在 `MarketDayMemo` 內（與 memo 同一結構、同一把 `_LOCK`），**不是**第三個模組層可變狀態。
- 時序：第一次缺值 → 冷卻 `FAIL_COOLDOWN_SEC`（180 秒）；冷卻期滿後**再**缺值 → 加倍（360、720…），上限 `MISSING_COOLDOWN_MAX_SECONDS`（1800 秒）；
  冷卻期滿後再安靜超過一個上限期間才重新從 180 秒算。時鐘一律用呼叫端注入的 `now`（或取得鎖後的當下 UTC），不另讀 `time`。
- 冷卻期內再按 ＝ **不發請求**，回與原結果碼相同的 `no_data`／`invalid_data`（`from_cooldown=True`），VM 固定句多一句「短時間內不重複讀取」（候選文案，待 Copy Gate）。
  冷卻命中**不**更新冷卻紀錄（不延長、不加倍、不改時點）。
- 成功（入 memo）即清除該鍵冷卻；台北日期一換鍵不同＝可再讀；冷卻期滿＝可再讀一次。
- **不改變** transient／rejected／refused 的既有行為（仍只走 L1 冷卻）；`fetch_error`（注入的 fetch 丟例外／型別不對，僅代表契約錯誤，不是上游回應）**不**套冷卻。
- 同樣**僅行程內**：重啟、多行程、模組重載不限，**不宣稱全域**。

═══ 已知使用者影響（Y2；客戶核准的「端點×台北日期」設計，本檔**不改行為**）═══
memo 以台北日期為鍵：若在盤前／官方尚未發布當日資料時讀到的是**前一營業日**的資料，同一台北日期內再按會回 `memo_hit`（不重新讀取），
畫面上的**資料日可能早於台北今日**。畫面已顯示資料日與「此為本程序先前同日讀取的結果」備註；要重新讀取需換台北日期或重啟行程。
這是設計取捨（限頻優先），不是 bug；要改成有 TTL／依資料日判斷屬客戶／總管裁示。

═══ 隔離 helper（`_hosted`／`_check_loopback_proof`／`_resolve_roots`）═══
語意自既有的「本機日K檔查一檔」服務的 `_hosted`／`_check_proof`／`_resolve_roots` **自帶一份**（⛔ import 他服務的私有函式）；
`tests/test_market_day_local_service.py` 以 ≥100 組輸入對拍證明與舊服務逐一相同（含結果碼對映）。
"""
from __future__ import annotations

import os
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from shared.fail_cooldown import FAIL_COOLDOWN_SEC
from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.local_lookup_result import format_taipei_fetched_at_text
from shared.ui2_contract.market_day import (
    REASON_BAD_REQUEST,
    REASON_DISABLED,
    REASON_FETCH_ERROR,
    REASON_HOSTED,
    REASON_INVALID_DATA,
    REASON_NO_DATA,
    REASON_PROOF_FAILED,
    REASON_REFUSED,
    REASON_REJECTED,
    REASON_TRANSIENT,
    MarketDayState,
    MarketDayVM,
    build_non_ok_vm,
    build_ok_vm,
)
from src.data.stock.stock_latest_ohlcv import TAIPEI_UTC_OFFSET_HOURS
from src.data.stock.twse_market_day import (
    ENDPOINT_FMTQIK,
    ERR_INVALID_DATA,
    ERR_NO_DATA,
    STATE_FETCH_FAILED,
    STATE_INVALID_DATA,
    STATE_NO_DATA,
    STATE_OK,
    TwseMarketDayResult,
    result_from_fetch,
)
from src.data.stock.twse_openapi_client import fetch_endpoint

# ── 具名常數 ────────────────────────────────────────────────────────────
#: 啟用旗標的環境變數名；值必須**精確**為 `"1"`（預設關閉）。⛔ 與其他功能的旗標共用或衍生。
ENV_LOCAL_MARKET_DAY = "UI2_LOCAL_MARKET_DAY"
MARKET_DAY_ENABLED_VALUE = "1"
#: 視為「本機」的位址／Host（精確比對；`::1:8501` 這類未括號 IPv6 不在其中）。鏡像既有本機服務的同名常數（對拍測試釘相等）。
LOOPBACK_ADDRESSES: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
#: 託管負向證據（NV：推測的最小集，只能多拒，不能單獨當隔離）。鏡像既有本機服務（對拍測試釘相等）。
HOSTED_CWD_PREFIXES: tuple[str, ...] = ("/mount/src",)
HOSTED_ENV_MARKERS: tuple[str, ...] = ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV")
#: 唯一視為「已有路徑安全測試」的平台。
SUPPORTED_OS_NAME = "posix"
#: 結果碼（封閉集合）：`ok`／`memo_hit` 之外皆為 L0 原因代碼。
CODE_OK = "ok"
CODE_MEMO_HIT = "memo_hit"
ALL_CODES = (CODE_OK, CODE_MEMO_HIT, REASON_DISABLED, REASON_PROOF_FAILED, REASON_HOSTED, REASON_NO_DATA, REASON_INVALID_DATA,
             REASON_REJECTED, REASON_REFUSED, REASON_TRANSIENT, REASON_FETCH_ERROR, REASON_BAD_REQUEST)
#: L1 抓取失敗短碼（`twse_openapi_client.ERR_*` 同值）；見 `_classify`（以 if 鏈對映，**不**用模組層 dict——本檔唯一可變狀態只有 memo）。
_FETCH_REFUSED, _FETCH_REJECTED, _FETCH_TRANSIENT = "refused", "rejected", "transient"
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))
#: 缺值（no_data／invalid_data）行程內短冷卻：起始秒數沿用共用元件預設；上限同 L1 冷卻（遞增退避、上限 30 分鐘）。
MISSING_COOLDOWN_SECONDS = FAIL_COOLDOWN_SEC
MISSING_COOLDOWN_MAX_SECONDS = 1800.0
_MISSING_REASONS = (REASON_NO_DATA, REASON_INVALID_DATA)


@dataclass(frozen=True)
class MarketDayOutcome:
    """一次讀取的結果（不可變）：L0 VM＋固定結果碼。`ok`／`memo_hit` 才有數字；其餘 VM 皆無數字。
    `from_cooldown=True`＝本次是缺值冷卻命中（**沒有**發請求；碼仍是原本的 `no_data`／`invalid_data`）。"""
    vm: MarketDayVM
    code: str
    from_cooldown: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.vm, MarketDayVM) or self.code not in ALL_CODES or type(self.from_cooldown) is not bool:
            raise ValueError("MarketDayOutcome 欄位不合")
        ok_like = self.code in (CODE_OK, CODE_MEMO_HIT)
        if ok_like != (self.vm.state is MarketDayState.OK) or (self.code == CODE_MEMO_HIT) != self.vm.from_memo:
            raise ValueError("結果碼與 VM 態不一致")
        if self.from_cooldown and self.code not in _MISSING_REASONS:
            raise ValueError("只有 no_data／invalid_data 有冷卻命中")


class MarketDayMemo:
    """行程內 memo＋缺值短冷卻：鍵＝(端點, 台北日期 ISO)。
    - `_data`：成功的 `TwseMarketDayResult`；同一端點只留一筆（換日即取代，記憶體有界）。
    - `_cool`：缺值冷卻紀錄 `(結果碼, 連續次數, 記下時點, 冷卻到期時點)`；同一端點只留一筆；成功入 memo 即清除。
    ⛔ 本類別**不自帶鎖**：所有存取必須在本模組的 `_LOCK` 內（AST 守衛釘住）。時鐘由呼叫端傳入（不讀 `time`）。"""

    def __init__(self) -> None:
        self._data: dict[tuple[str, str], TwseMarketDayResult] = {}
        self._cool: dict[tuple[str, str], tuple[str, int, datetime, datetime]] = {}

    def get(self, key: tuple[str, str]) -> TwseMarketDayResult | None:
        return self._data.get(key)

    def put(self, key: tuple[str, str], value: TwseMarketDayResult) -> None:
        for k in [k for k in self._data if k[0] == key[0]]:
            del self._data[k]
        self._data[key] = value
        for k in [k for k in self._cool if k[0] == key[0]]:        # 成功 → 清除該端點的缺值冷卻
            del self._cool[k]

    def cooldown_code(self, key: tuple[str, str], now_utc: datetime) -> str | None:
        """冷卻期內回原結果碼（`no_data`／`invalid_data`），否則 None。**純查詢，不改紀錄**（命中不延長、不加倍）。"""
        rec = self._cool.get(key)
        if rec is not None and now_utc < rec[3]:
            return rec[0]
        return None

    def note_missing(self, key: tuple[str, str], code: str, now_utc: datetime) -> None:
        """記下一次缺值（只在**真的發了請求**之後呼叫）。冷卻期滿後再缺值＝連續次數加一（秒數加倍、上限 `MISSING_COOLDOWN_MAX_SECONDS`）；
        期滿後再安靜超過一個上限期間＝重新從 1 算。"""
        rec = self._cool.get(key)
        streak = 1
        if rec is not None and now_utc <= rec[3] + timedelta(seconds=MISSING_COOLDOWN_MAX_SECONDS):
            streak = rec[1] + 1
        seconds = min(MISSING_COOLDOWN_SECONDS * (2 ** (streak - 1)), MISSING_COOLDOWN_MAX_SECONDS)
        for k in [k for k in self._cool if k[0] == key[0]]:
            del self._cool[k]
        self._cool[key] = (code, streak, now_utc, now_utc + timedelta(seconds=seconds))

    def clear(self) -> None:
        self._data.clear()
        self._cool.clear()

    def __len__(self) -> int:
        return len(self._data)                                      # 只算成功 memo（冷卻紀錄另見 `cooldown_count`）

    def cooldown_count(self) -> int:
        return len(self._cool)


#: 行程內預設 memo 與其鎖（本模組**唯一**的可變狀態／同步原語）。測試請注入自己的 `MarketDayMemo`。
_PROCESS_MEMO = MarketDayMemo()
_LOCK = threading.Lock()


# ── A. 隔離（自帶一份；語意同既有本機服務）────────────────────────────────
def _resolve_roots(repo_root: object, cwd: object) -> tuple[Path, Path] | None:
    try:
        return Path(repo_root).resolve(), Path(cwd).resolve()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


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
    return type(value) is str and value in LOOPBACK_ADDRESSES      # 型別嚴格：非 str（含 list、str 子類別）一律不是本機


def _loopback_proof_ok(proof: LocalProof) -> bool:
    if not _is_loopback(proof.bind_address):
        return False
    if proof.headers_present is not True:
        return False
    if not _is_loopback(proof.request_host):
        return False
    if proof.proxy_header_names:
        return False
    return True


def _is_aware(now: object) -> bool:
    try:
        return isinstance(now, datetime) and now.tzinfo is not None and now.utcoffset() is not None
    except Exception:                                         # noqa: BLE001 — 自訂 tzinfo 的 utcoffset 丟例外 → 視為不合法（bad_request），不讓公開函式 raise
        return False


def _fspath_str(value: object) -> str | None:
    """`os.fspath(value)` 且結果必須是 str；bytes／拋例外／非 PathLike → None。"""
    try:
        out = os.fspath(value)                                # type: ignore[arg-type]
    except Exception:                                         # noqa: BLE001 — 任何 __fspath__ 例外都視為型別不符
        return None
    return out if isinstance(out, str) else None


_PROOF_FIELDS = ("bind_address", "headers_present", "request_host", "proxy_header_names")


# ── B. 讀取與組裝 ────────────────────────────────────────────────────────
def _default_fetch(*, now_utc: datetime, today: date) -> TwseMarketDayResult:
    """預設 L1 讀取：`fetch_endpoint(FMTQIK)` 恰一次＋`result_from_fetch`。⛔ 傳 transport／cooldown（用 L1 預設＝真網路＋行程內冷卻）。"""
    return result_from_fetch(fetch_endpoint(ENDPOINT_FMTQIK, now_utc=now_utc), today=today)


def _outcome(code: str, vm: MarketDayVM) -> MarketDayOutcome:
    return MarketDayOutcome(vm=vm, code=code)


def _failure(code: str, *, cooldown: bool = False) -> MarketDayOutcome:
    return MarketDayOutcome(vm=build_non_ok_vm(code, cooldown=cooldown), code=code, from_cooldown=cooldown)


def _ok_outcome(result: TwseMarketDayResult, *, from_memo: bool) -> MarketDayOutcome:
    """成功結果 → OK outcome（取 `rows[-1]`＝最新資料日）。任何形狀不合 → `invalid_data`（⛔ 補值）。"""
    try:
        row = result.rows[-1]
        fetched = result.fetched_at.astimezone(_TAIPEI_TZ)
        vm = build_ok_vm(close_points=row.taiex_close_points, change_points=row.change_points, as_of=row.date.isoformat(),
                         fetched_at_text=format_taipei_fetched_at_text(fetched), from_memo=from_memo)
    except (ValueError, TypeError, AttributeError, IndexError, OverflowError):
        return _failure(REASON_INVALID_DATA)
    return _outcome(CODE_MEMO_HIT if from_memo else CODE_OK, vm)


def _classify(result: object) -> str | None:
    """L1 結果 → 失敗原因代碼；成功回 None。型別不對 → fetch_error。"""
    if not isinstance(result, TwseMarketDayResult) or result.endpoint_id != ENDPOINT_FMTQIK:
        return REASON_FETCH_ERROR
    if result.state == STATE_OK:
        return None if result.rows else REASON_INVALID_DATA
    if result.state == STATE_NO_DATA and result.error_code == ERR_NO_DATA:
        return REASON_NO_DATA
    if result.state == STATE_INVALID_DATA and result.error_code == ERR_INVALID_DATA:
        return REASON_INVALID_DATA
    if result.state == STATE_FETCH_FAILED:
        if result.error_code == _FETCH_REFUSED:
            return REASON_REFUSED
        if result.error_code == _FETCH_REJECTED:
            return REASON_REJECTED
        if result.error_code == _FETCH_TRANSIENT:
            return REASON_TRANSIENT
    return REASON_FETCH_ERROR


def run_market_day_local_read(proof: LocalProof, *, environ: Mapping[str, str] | None = None, now: datetime | None = None,
                              repo_root: object = None, cwd: object = None, os_name: str | None = None,
                              fetch: Callable[..., TwseMarketDayResult] | None = None,
                              memo: MarketDayMemo | None = None) -> MarketDayOutcome:
    """見模組 docstring。**呼叫端只應在使用者明示按下按鈕時呼叫**（本檔不排程、不輪詢）。永不 raise。

    Args:
        proof:     L5 取得的本機證據（`LocalProof`）；本檔自行重驗，不信任布林。
        environ:   注入環境（預設 `os.environ`）。
        now:       注入「現在」（須 aware；預設當下 UTC）。台北日期由它推得，並作為抓取時間的時鐘注入 L1。
        repo_root: 注入 repo 根（預設本檔推導）；cwd：注入工作目錄（預設 `os.getcwd()`）；os_name：注入 `os.name`。
        fetch:     注入讀取函式 `fetch(*, now_utc, today) -> TwseMarketDayResult`（測試用；預設 `_default_fetch`）。
        memo:      注入 memo（測試用；預設行程內 `_PROCESS_MEMO`）。
    """
    env = os.environ if environ is None else environ
    cwd_given = None if cwd is None else _fspath_str(cwd)
    repo_given = None if repo_root is None else _fspath_str(repo_root)
    if (not isinstance(proof, LocalProof) or not all(hasattr(proof, f) for f in _PROOF_FIELDS)
            or not isinstance(env, Mapping)
            or (now is not None and not _is_aware(now))
            or (cwd is not None and cwd_given is None)
            or (repo_root is not None and repo_given is None)
            or (fetch is not None and not callable(fetch))
            or (memo is not None and not isinstance(memo, MarketDayMemo))):
        return _failure(REASON_BAD_REQUEST)
    platform = os.name if os_name is None else os_name
    if type(platform) is not str or platform != SUPPORTED_OS_NAME:
        return _failure(REASON_DISABLED)                      # 非 POSIX：未啟用（先於旗標判斷）
    flag = env.get(ENV_LOCAL_MARKET_DAY)
    if flag != MARKET_DAY_ENABLED_VALUE:
        return _failure(REASON_DISABLED)                      # 此前未碰檔案系統、未取 cwd
    try:
        cwd_value = os.getcwd() if cwd_given is None else cwd_given
    except OSError:
        return _failure(REASON_HOSTED)                        # cwd 不可取＝無法排除託管 → fail closed
    if not _loopback_proof_ok(proof):
        return _failure(REASON_PROOF_FAILED)
    repo = Path(__file__).resolve().parents[2] if repo_given is None else repo_given
    if _hosted(env, cwd_value, _resolve_roots(repo, cwd_value)):
        return _failure(REASON_HOSTED)

    store = _PROCESS_MEMO if memo is None else memo
    reader = _default_fetch if fetch is None else fetch
    with _LOCK:                                               # 整段「查 memo → 讀取 → 寫 memo」序列化：併發按壓只發一次請求
        try:
            now_utc = datetime.now(timezone.utc) if now is None else now.astimezone(timezone.utc)   # 取得鎖之後才取時鐘：等鎖不會讓台北日期／抓取時間過舊
            today = now_utc.astimezone(_TAIPEI_TZ).date()
        except Exception:                                     # noqa: BLE001 — 自訂 tzinfo 例外／極端 `now` 的 OverflowError → bad_request（BaseException 照常傳播）
            return _failure(REASON_BAD_REQUEST)
        key = (ENDPOINT_FMTQIK, today.isoformat())
        hit = store.get(key)
        if hit is not None:
            return _ok_outcome(hit, from_memo=True)
        cooling = store.cooldown_code(key, now_utc)
        if cooling is not None:
            return _failure(cooling, cooldown=True)           # 缺值冷卻期內：不發請求
        try:
            result = reader(now_utc=now_utc, today=today)
        except Exception:                                     # noqa: BLE001 — 任何例外只留固定碼，不回顯原文
            return _failure(REASON_FETCH_ERROR)
        reason = _classify(result)
        if reason is not None:
            if reason in _MISSING_REASONS:
                store.note_missing(key, reason, now_utc)      # 缺值：進行程內短冷卻（fetch_failed 另走 L1 冷卻、fetch_error 不冷卻）
            return _failure(reason)
        outcome = _ok_outcome(result, from_memo=False)
        if outcome.code == CODE_OK:
            store.put(key, result)                            # 只有成功且通過組裝才入 memo（並清除缺值冷卻）
        elif outcome.code in _MISSING_REASONS:
            store.note_missing(key, outcome.code, now_utc)    # 組裝階段才發現不可顯示（如 >2 位小數）＝invalid_data，同樣冷卻
        return outcome

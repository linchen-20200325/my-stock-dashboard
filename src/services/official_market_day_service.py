"""src/services/official_market_day_service.py — 「大盤當日資料」單日官方事實的 L3 薄服務（R23.162 客戶核准 O-1a；O-1b 開高低收擴充；**正式 caller 恰此一檔**）。

核准範圍（c7352046385 逐字）：「核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外、線框與Copy及DG-PIT單日原值用途，依原Gate交B施工。」
==========================================================================================================================================
- **唯一**呼叫 #1306 的 L1 `twse_openapi_client.fetch_endpoint(...)` 的 production 檔（AST 形狀鎖：`tests/test_twse_openapi_no_production_caller.py`）。
- 只由 `app_ui2.py`（L6）在**隔離本機旗標＋loopback＋非託管**成立時注入、只由使用者在畫面上按下明示按鈕那一輪呼叫；
  ⛔ 排程／常駐／自動重讀／公開 Cloud／落盤／本地快取檔／session 持久／`real_feed` 接線（rerun 隱式取數）。
- 只輸出**單日**官方原值（收盤指數、官方漲跌點數、資料日、抓取時間；O-1b 另加同日開盤／最高／最低）；⛔ 成交量／成交金額（單位官方未載；VM 連欄位都沒有）、
  ⛔ 自算漲跌幅／前日比、⛔ 與任何既有卡（Yahoo／parquet）算差值、⛔ 假 OHLC／20／60 日 K、⛔ 客戶 CSV 路徑。

═══ O-1b（客戶 r19 c7396754377 核准 B；r20 c7400329499 權利；r21 c7400341588 Copy；旗標預設關，**不**授權 production 啟用或公開部署）═══
DEC-181 窄例外由「一次明示點按 1 端點 1 請求」擴為「**FMTQIK 與開高低收端點各 1 請求、每次明示點按總計至多 2 次**」。順序與規則（逐條，皆有測試）：
1. **先 FMTQIK、後開高低收**。FMTQIK 沒有可顯示的收盤（失敗／空／無效／範圍外／被拒絕／冷卻中）→ **不發**第二個請求（沒有收盤就沒有可對帳的東西；也不讓失敗放大成 2 次請求）。
2. 兩個端點各自一份 memo／冷卻／L1 失敗冷卻：**每端點同一台北日期成功後不再發請求**。收盤已入 memo、開高低收尚未成功時，之後的點按**只**重試開高低收端點
   （受 L1 冷卻與本檔內容冷卻限制），收盤 memo **不受影響、不被覆寫**（「已入 memo 的收盤列不得被破壞」）。
3. **對帳**：`pair_facts_and_ohlc`（L1 既有純函式；兩者皆 OK、最新資料日相同、所有共同日期 `math.isclose(TAIEX, ClosingIndex, abs_tol=0.005)`）通過才顯示開高低；
   日期不同／對帳不符／任一端失敗／字串值缺／顯示範圍外／位數無法證明 → 開高低收子態**「無法判定」**（⬜），**收盤列照舊顯示**；失敗不當 0、不補值。
4. **當日停止（`rejected_days`，以日為鍵）＝任一端點被拒絕（403／429）當日兩端點皆停**（保守，保留）。收盤已入 memo 時，當日停止後點按回**收盤列（開高低收無法判定）**，零請求。
5. 連按／併發：單飛鎖內「查 memo → 查當日停止 → 查冷卻 → 取數 → 寫 memo」；總 GET 數＝每端點至多 1（成功後 0）。取不到鎖者立即回「收盤 memo（若有）或固定失敗態」，不取數、不等待。
⚠️ 對 Y1／Y2／429／日鍵／鎖／raw 精度／白名單**沒有任何放寬**：L1 `twse_openapi_client` 一字未動；本檔仍不接受 transport／時鐘／冷卻參數；每個端點仍恰一個呼叫點、無迴圈／遞迴包覆、不自動重試。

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

═══ 取數與保守限頻（客戶 R23.162＋G c7347720820／c7352107325；總管 R23.167／R23.163 裁示）═══
⚠️ **官方未載明任何頻率上限**；以下全是**本專案自設的保守規則**，不是官方規定，也**不**是「每日一次」之類的保證。
鍵＝（端點、**台北日期**；`today` 由本檔以台北時區 `now` 推得，⛔ UTC 日期）。
- **成功**（解析 OK、通過本檔顯示範圍檢查）→ 存**行程內 memo**（記憶體；不落盤；不是 session 資料）：同鍵之後的任何呼叫（連按、**其他 session**、其他執行緒）
  直接回同一份、**不再打上游**；台北日期換日後舊鍵清除（新日期新鍵）。**失敗不入 memo。**
- **單飛（非阻塞）**：「查 memo → 查當日停止 → 查冷卻 → 取數 → 寫 memo」在同一把鎖內；多執行緒／多 session 同時按，**上游呼叫次數＝1**。
  取不到鎖（別的 session 正在取數）者**立即**回固定失敗態「讀取失敗」（⛔ 不等待、不取數、不排隊）。已有成功 memo、或本日已被拒絕時走**免鎖快路徑**（只讀），所以不會被取數中的 session 擋住。
- **被拒絕（L1 `rejected`；含 HTTP 403 與 HTTP 429）→ 本行程、同一台北日期內不再發任何 GET**（`rejected_days`；以台北日期為鍵，換日才解除）。
  日鍵取**該失敗本身的 `fetched_at`** 的台北日（QA Y-2；L1 冷卻複本保留原失敗時間）：23:59:50 被拒、次日 00:00:10 拿到冷卻複本時**不**把次日記成停止日；
  跨台北日後本檔不擋，但 L1 冷卻未到期時仍回冷卻複本、不打上游（見 `_rejection_stop_days`）。
  429：R23.170 明定 403／429 都要當日停止、不能用冷卻代替；L1 已把 429 改歸 `rejected`（原歸 `transient`），本檔的停止條件（只看 L1 `error_code`）不變即涵蓋
  （見測試 `test_day_stop_follows_the_l1_error_code`、`test_429_stops_all_gets_for_the_rest_of_the_taipei_day`）。畫面文案沿用既有「讀取失敗」，未新增。
- **其他抓取失敗**（`transient`／`refused`）：走 #1306 L1 既有 `FailCooldown`（冷卻期內不重打、回同一份失敗；不重試、不降級、TLS 驗證開——L1 已保證）。
- **取到但內容不可用**（`no_data` 空陣列／`invalid_data`／顯示範圍外）：不入 memo（避免把「尚未發布」凍成一整天的答案）；改走本檔的**同一個** `FailCooldown` 元件，
  冷卻期內回同一份結果、不重打上游。
- **鎖與時鐘 fail closed**：取不到鎖／鎖不可用／取不到台北日期 → **不取數**、回「讀取失敗」（紅，既有固定句），**不**假裝成功、**不**等待。
  取捨：持鎖者在鎖內等網路（時間由 L1 決定），期間其他 session 按按鈕會**立刻**看到「讀取失敗」（可在持鎖者完成後再按）；換來的是一次壞回應**不會**讓所有 session 的按鈕一起卡住（P r01）。
- **冷卻複本**：L1 冷卻期內回的是前一次失敗的複本（`from_cooldown=True`，沒有打上游）→ 固定失敗態；不入 memo、不寫本檔冷卻、不重打。
- ⚠️ **據實限制**：memo、冷卻、當日停止與鎖都只存在**本行程記憶體**。行程重啟（Streamlit 重新部署／crash／手動重開）即重置；多個行程各自獨立。
  跨行程重啟的保守規則**無法在不落盤的前提下成立**，本檔**不**為此落盤、不寫任何快取檔（客戶 R23.162 明列「不得落盤」）。
  因此本檔只保證：**同一行程、同一台北日期內，成功後不再發請求；被拒絕後不再發請求**——不是更大範圍的保證。
- ⚠️ **已知使用者影響**：memo 以台北日期為鍵；若在盤前或官方尚未發布當日資料時讀到的是前一營業日的資料，同一台北日期內再按會沿用該份（不重打）。
  卡面顯示的資料日是**資料列的日期**（不是今天），逾期則帶既有「⚠ 過期 N 天」標示；本檔不改此行為（屬產品取捨，已回報總管）。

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
    format_points, source_credit, source_credit_ohlc,
)
from src.data.stock.twse_market_day import (
    ENDPOINT_FMTQIK, ENDPOINT_MI_5MINS_HIST, STATE_FETCH_FAILED, STATE_NO_DATA, STATE_OK, TwseMarketDayResult, pair_facts_and_ohlc,
    result_from_fetch,
)
from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, fetch_endpoint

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
#: L1 回這些失敗短碼時，本行程同一台北日期內不再發任何 GET。
DAY_STOP_ERROR_CODES: frozenset[str] = frozenset({ERR_REJECTED})
#: 時鐘合理性基線（R23.172 B8）。下界＝本功能開發基線日（R23.162 於 2026-12 核准、施工起點 main 合併於 2026-12-02；早於此日的系統時鐘不可能是「現在」）；
#: 上界＝下界＋明示寬限（5 年；超過代表時鐘錯、或這份程式已久未維護——兩者都不該去打官方站）。⚠️ 保守粗檢，**不是**時間同步證明；基線與寬限日後可調，改值須同步測試。
CLOCK_BASELINE_DAY = date(2026, 12, 1)
CLOCK_GRACE_DAYS = 5 * 365
CLOCK_MAX_DAY = CLOCK_BASELINE_DAY + timedelta(days=CLOCK_GRACE_DAYS)
_STD_DATETIME = datetime
_CLOCK_UNREADABLE = "clock_unreadable"
_CLOCK_IMPLAUSIBLE = "clock_implausible"
_PROOF_FIELDS = ("bind_address", "headers_present", "request_host", "proxy_header_names")
_OK = None


class MarketDayState:
    """行程內狀態（**只在記憶體**）：成功 memo、單飛鎖、當日停止、「取到但內容不可用」的冷卻。測試請注入自己的實例以隔離。

    - `memo`：鍵＝（FMTQIK 端點, 台北日期 ISO）→ `OfficialMarketDayVM`（**收盤列**；成功結果；不可變；`ohlc_state` 恆為 UNDETERMINABLE）。⚠️ 此 dict 只放收盤列，其語意與 O-1a 相同。
    - `facts_memo`：同鍵 → 該收盤列所依據的、已通過 L1 驗證的 FMTQIK 結果（`TwseMarketDayResult`；之後只重試開高低收端點時，對帳需要它；不對外顯示）。
    - `ohlc_memo`：鍵＝（開高低收端點, 台北日期 ISO）→ **收盤＋開高低收**都已驗證對帳通過的 `OfficialMarketDayVM`（成功後同日不再發任何請求）。
    - `rejected_days`：L1 回 `rejected`（含 403、429）的台北日期 ISO 集合（日鍵＝該失敗 `fetched_at` 的台北日，見 `_rejection_stop_days`）；
      **任一端點被拒＝該日兩端點皆不再發 GET**，換日（新日期不在集合內）才解除；舊日期隨每次寫入清除（有界，至多兩筆）。
    - `content_cooldown`：本檔的冷卻（`no_data`／`invalid_data`／顯示範圍外／對帳不符），沿用同一個共用元件與遞增上限；鍵含端點，兩端點各自計。
    - `lock`：單飛鎖。**非阻塞**取鎖：已有別的 session 在取數時，其他 session **立即**回固定失敗態或（已有收盤 memo 時）收盤列（不等待、不取數）。
    換日時三個 memo 一併清除舊日期。
    """

    def __init__(self, *, content_cooldown: FailCooldown | None = None) -> None:
        self.lock = threading.Lock()
        self.memo: dict[tuple[str, str], OfficialMarketDayVM] = {}
        self.facts_memo: dict[tuple[str, str], TwseMarketDayResult] = {}
        self.ohlc_memo: dict[tuple[str, str], OfficialMarketDayVM] = {}
        self.rejected_days: set[str] = set()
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
    """aware datetime 且 `utcoffset()`／台北日期都算得出來（拋例外的 tzinfo、超出範圍的極端值一律視為不合格；只攔 Exception，不吞 KeyboardInterrupt）。"""
    try:
        if not (isinstance(now, datetime) and now.tzinfo is not None and now.utcoffset() is not None):
            return False
        taipei_today(now)
        return True
    except Exception:                                    # noqa: BLE001 — 任何轉換失敗＝取不到可信的台北日期
        return False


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
    if row.taiex_close_raw_text is None or row.change_raw_text is None:   # L1 沒帶字串值（契約被破壞或手工列）：無法證明顯示未丟位數 → fail closed
        return _empty_vm(JudgementState.UNDETERMINABLE)
    try:
        close_text = format_points(row.taiex_close_points, raw_text=row.taiex_close_raw_text)
        change_text = format_points(row.change_points, raw_text=row.change_raw_text)
    except ValueError:
        return _empty_vm(JudgementState.UNDETERMINABLE)
    days = staleness_days(result.as_of, today=today)
    if days is None:                                               # 新鮮度無法判定：不顯示有值卡（⛔ 默默當作新鮮）
        return _empty_vm(JudgementState.UNDETERMINABLE)
    try:
        fetched_text = format_taipei_fetched_at_text(result.fetched_at.astimezone(_TAIPEI_TZ))   # 抓取時間（台北）；極端值轉換溢位 → 無法判定
        as_of_iso = result.as_of.isoformat()
        credit = source_credit(as_of_iso)
    except (OverflowError, ValueError, OSError):
        return _empty_vm(JudgementState.UNDETERMINABLE)
    stale = days > STALE_DAYS_DAILY
    return OfficialMarketDayVM(
        state=FieldState.STALE if stale else FieldState.OK,
        close_text=close_text, change_text=change_text, as_of=as_of_iso,
        fetched_at_text=fetched_text, source_text=credit, stale_days=days if stale else None)


# ── 讀取（單飛＋memo＋冷卻）────────────────────────────────────────────────
def _clock_day(injected_now: datetime | None) -> tuple[date, str] | str:
    """讀時鐘並算出台北日期。**取數之前**的時鐘合理性檢查（R23.172 B8）：

    成功 → `(台北日期, ISO)`；否則回一個**固定的失敗類別字串**（呼叫端 fail closed，**不取數**）：
    - `_CLOCK_UNREADABLE`：讀時鐘／轉台北日期拋例外，或讀到的不是 aware datetime（naive、`utcoffset()` 為 None）→ 「讀取失敗」；
    - `_CLOCK_IMPLAUSIBLE`：能轉成台北日期，但落在保守基線範圍之外（`CLOCK_BASELINE_DAY` ≤ 台北日期 ≤ `CLOCK_MAX_DAY`）→ 「無法判定」。
    ⚠️ **能解析 ≠ 可信**：本檢查只擋「明顯不合理」的時鐘（1970／0001／2000／2099／2100…），**不**宣稱時間已精確同步，也無法發現基線範圍內的偏差。
    快路徑與持鎖後重讀**都**走這裡（同一個函式，同一個判定）。"""
    try:
        now = datetime.now(timezone.utc) if injected_now is None else injected_now
        if not (isinstance(now, _STD_DATETIME) and now.tzinfo is not None and now.utcoffset() is not None):   # `_STD_DATETIME`：不受測試替換 `datetime` 名稱影響
            return _CLOCK_UNREADABLE
        today = taipei_today(now)
    except Exception:                                                # noqa: BLE001 — 取不到台北日期：不取數
        return _CLOCK_UNREADABLE
    if not (CLOCK_BASELINE_DAY <= today <= CLOCK_MAX_DAY):
        return _CLOCK_IMPLAUSIBLE
    return today, today.isoformat()


def _rejection_stop_days(fetch, today: date) -> set[str]:
    """被拒絕（`rejected`）時要記入 `rejected_days` 的台北日期（QA Y-2）。

    日鍵取**該失敗結果本身的 `fetched_at`** 換算的台北日，而不是當下時間：L1 冷卻期內回的是**前一次失敗的複本**（`from_cooldown=True`，
    `fetched_at` 保留原失敗時間）。台北 23:59:50 被拒 → 次日 00:00:10 拿到冷卻複本時，若用當下時間會把「次日」也記成停止日；
    改用 `fetched_at` 則記在前一日。效果：同一台北日內仍不再發 GET；跨台北日後本檔不擋，但 L1 冷卻未到期時仍回冷卻複本、不打上游。
    保守規則（不讓停止變弱）：
    - `fetched_at` 不是 aware datetime／換算失敗 → 只記今天（等同舊行為）；
    - `fetched_at` 的台北日 ≥ 今天（同日；或取數途中剛跨午夜、時鐘偏差）→ 今天也一併記入（`{今天, fetched 日}`）；
    - 只有 `fetched_at` 的台北日**早於**今天（跨日的冷卻複本）時，才**不**記今天。"""
    today_iso = today.isoformat()
    try:
        at = fetch.fetched_at                                        # L1 `OpenApiFetch`；取不到（契約被破壞）→ 下方 except：保守，只記今天
        if not (isinstance(at, _STD_DATETIME) and at.tzinfo is not None and at.utcoffset() is not None):
            return {today_iso}
        fetched_day = taipei_today(at)
    except Exception:                                                # noqa: BLE001 — 換算失敗：保守，只記今天
        return {today_iso}
    if fetched_day < today:
        return {fetched_day.isoformat()}
    return {today_iso, fetched_day.isoformat()}


def _clock_failure_vm(reason: str) -> OfficialMarketDayVM:
    """時鐘檢查失敗的固定態：不合理＝無法判定（灰）；讀不到／型別不合＝讀取失敗（紅，既有固定句）。兩者都**沒有**取數。"""
    return _empty_vm(JudgementState.UNDETERMINABLE if reason == _CLOCK_IMPLAUSIBLE else FieldState.UNAVAILABLE)


def _with_ohlc(close: OfficialMarketDayVM, open_text: str, high_text: str, low_text: str, ohlc_source_text: str) -> OfficialMarketDayVM:
    """收盤列＋開高低收（OK）。收盤欄逐欄照搬，不重算、不改。"""
    return OfficialMarketDayVM(
        state=close.state, close_text=close.close_text, change_text=close.change_text, as_of=close.as_of,
        fetched_at_text=close.fetched_at_text, source_text=close.source_text, stale_days=close.stale_days,
        ohlc_state=FieldState.OK, open_text=open_text, high_text=high_text, low_text=low_text, ohlc_source_text=ohlc_source_text)


def _ohlc_overlay(close: OfficialMarketDayVM, paired) -> OfficialMarketDayVM | None:
    """對帳結果 → 「收盤＋開高低收」VM；任何無法證明的情形 → None（呼叫端回**收盤列**、開高低收「無法判定」；⛔ 補 0、⛔ 猜）。

    必須同時成立：配對狀態 OK（兩端 OK、同一資料日、所有共同日期收盤對帳通過）；配對的資料日＝收盤列的資料日（縱深）；
    開／高／低皆有 L1 字串值（沒有就無法證明顯示未丟位數）且在顯示範圍內；`format_points` 對三者都不 raise。"""
    if paired.state != STATE_OK or paired.ohlc is None or paired.ohlc.date.isoformat() != close.as_of:
        return None
    o = paired.ohlc
    raws = (o.open_raw_text, o.high_raw_text, o.low_raw_text)
    pts = (o.open_points, o.high_points, o.low_points)
    if any(r is None for r in raws) or not all(close_in_display_range(v) for v in pts):
        return None
    try:
        texts = [format_points(v, raw_text=r) for v, r in zip(pts, raws)]
        credit = source_credit_ohlc(close.as_of)
        return _with_ohlc(close, texts[0], texts[1], texts[2], credit)
    except ValueError:
        return None


def _read(state: MarketDayState, injected_now: datetime | None) -> OfficialMarketDayVM:
    """先走**免鎖快路徑**（只讀、不取數、不碰鎖，所以不會與取數中的 session 互相擋住）：
    ① 「收盤＋開高低收」已入 memo → 回它；② 收盤已入 memo 且本日已被拒絕 → 回**收盤列**（⚠️ 順序：memo 先於當日停止，已取得的收盤不得被「讀取失敗」蓋掉）；
    ③ 沒有收盤 memo 且本日已被拒絕 → 固定失敗態。其餘才**非阻塞**取鎖：取不到＝別的 session 正在取數 → **立即**回（收盤 memo 若有，否則）固定失敗態（不等待、不取數）；鎖不可用也一樣。"""
    cd = _clock_day(injected_now)
    if isinstance(cd, str):
        return _clock_failure_vm(cd)
    day = cd[1]
    full = state.ohlc_memo.get((ENDPOINT_MI_5MINS_HIST, day))
    if full is not None:
        return full
    close = state.memo.get((ENDPOINT_FMTQIK, day))
    fallback = close if close is not None else _empty_vm(FieldState.UNAVAILABLE)
    if day in state.rejected_days:
        return fallback
    try:
        acquired = state.lock.acquire(blocking=False)                # 單飛；⛔ 不阻塞：一次壞回應不得讓所有 session 的按鈕一起卡住
    except Exception:                                                # noqa: BLE001 — 鎖不可用（被換成壞物件等）
        return fallback
    if not acquired:
        return fallback
    try:
        return _read_locked(state, injected_now)
    finally:
        state.lock.release()


def _purge_other_days(state: MarketDayState, day: str) -> None:
    """換日：舊台北日期的三個 memo 一併清除（有界）。"""
    for memo in (state.memo, state.facts_memo, state.ohlc_memo):
        for old in [k for k in memo if k[1] != day]:
            del memo[old]


def _read_locked(state: MarketDayState, injected_now: datetime | None) -> OfficialMarketDayVM:
    cd = _clock_day(injected_now)                                   # 持鎖後**重讀**時鐘（快路徑到取得鎖之間可能已換日；取數的台北日期以此為準）；同一個合理性檢查再做一次
    if isinstance(cd, str):
        return _clock_failure_vm(cd)
    today, day = cd
    full = state.ohlc_memo.get((ENDPOINT_MI_5MINS_HIST, day))
    if full is not None:
        return full                                                # 收盤＋開高低收都已入 memo：不再打上游
    close = state.memo.get((ENDPOINT_FMTQIK, day))
    if close is None:
        if day in state.rejected_days:
            return _empty_vm(FieldState.UNAVAILABLE)               # 被拒絕（403／429 等）：本行程當日不再發任何 GET
        close = _read_close_locked(state, today, day)
        if not close.has_value:
            return close                                           # 沒有收盤就不發第二個請求
    return _read_ohlc_locked(state, today, day, close)


def _read_close_locked(state: MarketDayState, today: date, day: str) -> OfficialMarketDayVM:
    """FMTQIK 一個請求（沿 O-1a 規則不變）：成功且可顯示 → 收盤列入 `memo`（連同 `facts_memo`）；否則回對應的無值態。"""
    key = (ENDPOINT_FMTQIK, day)
    prev, gen = state.content_cooldown.begin(key)
    if prev is not NO_HIT:
        return prev                                                # 取到但內容不可用的冷卻：回同一份、不重打
    fetch = fetch_endpoint(ENDPOINT_FMTQIK)
    if not fetch.ok and fetch.error_code in DAY_STOP_ERROR_CODES:
        stop = _rejection_stop_days(fetch, today)                  # 日鍵取「該失敗本身的 fetched_at」的台北日（QA Y-2；冷卻複本保留原失敗時間）
        state.rejected_days = {d for d in state.rejected_days if d == day} | stop                # 當日停止（舊日期順手清掉；至多兩筆）
    if fetch.from_cooldown:                                        # L1 冷卻期內回的是「前一次失敗的複本」：沒有打上游 → 固定失敗態；不入 memo、不計為新失敗（`result_from_fetch` 會丟掉這個旗標，所以在這之前先映射）
        return _empty_vm(FieldState.UNAVAILABLE)
    try:
        result = result_from_fetch(fetch, today=today)
    except ValueError:                                             # L1 契約被破壞（不應發生）：視為讀取失敗，不假成功
        return _empty_vm(FieldState.UNAVAILABLE)
    vm = _vm_from_result(result, today)
    if vm.has_value:
        _purge_other_days(state, day)                              # 換日：舊台北日期的 memo 清除
        state.memo[key] = vm
        state.facts_memo[key] = result
        state.content_cooldown.success(key)
    elif result.state != STATE_FETCH_FAILED:                       # 抓取失敗由 L1 冷卻／當日停止負責；其餘（空／無效／範圍外）走本檔冷卻
        state.content_cooldown.fail(key, gen, vm)
    return vm


def _read_ohlc_locked(state: MarketDayState, today: date, day: str, close: OfficialMarketDayVM) -> OfficialMarketDayVM:
    """開高低收端點一個請求，並與已入 memo 的 FMTQIK 結果對帳。**無論結果如何都回得出收盤列**：任何失敗、拒絕、冷卻、對帳不符 → 回 `close`（開高低收「無法判定」）；
    只有對帳通過才回「收盤＋開高低收」並入 `ohlc_memo`。⛔ 不改動、不移除 `memo` 內的收盤列。"""
    if day in state.rejected_days:
        return close                                               # 當日停止（任一端點被拒＝兩端點皆停）
    key = (ENDPOINT_MI_5MINS_HIST, day)
    prev, gen = state.content_cooldown.begin(key)
    if prev is not NO_HIT:
        return close                                               # 本檔的冷卻（空／無效／範圍外／對帳不符）：不重打
    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)
    if not fetch.ok and fetch.error_code in DAY_STOP_ERROR_CODES:
        stop = _rejection_stop_days(fetch, today)
        state.rejected_days = {d for d in state.rejected_days if d == day} | stop
    if fetch.from_cooldown:                                        # L1 冷卻複本：沒有打上游
        return close
    try:
        result = result_from_fetch(fetch, today=today)
    except ValueError:                                             # L1 契約被破壞（不應發生）：開高低收無法判定，收盤照舊
        return close
    if result.state == STATE_FETCH_FAILED:                         # 抓取失敗由 L1 冷卻／當日停止負責
        return close
    overlay = None
    facts = state.facts_memo.get((ENDPOINT_FMTQIK, day))
    if result.state == STATE_OK and facts is not None:
        try:
            overlay = _ohlc_overlay(close, pair_facts_and_ohlc(facts, result, today=today))
        except ValueError:                                         # 配對引數不合（不應發生）：無法證明 → 無法判定
            overlay = None
    if overlay is None:                                            # 空／無效／範圍外／日期不同／對帳不符：走本檔冷卻，不入 memo
        state.content_cooldown.fail(key, gen, close)
        return close
    state.ohlc_memo[key] = overlay
    state.content_cooldown.success(key)
    return overlay


def run_official_market_day(request: MarketDayRequest, *, environ: Mapping[str, str] | None = None, now: datetime | None = None,
                            repo_root: object = None, cwd: object = None, os_name: str | None = None,
                            state: MarketDayState | None = None) -> MarketDayResponse:
    """見模組 docstring。全部參數皆可注入（測試用）；預設取 `os.environ`／當下 UTC／本檔推導的 repo 根／`os.getcwd()`／`os.name`／行程內預設狀態。測試要換掉真連網請改替換 L1 的 `_default_transport`（模組級替換點；本檔不接受 transport 參數）。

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
    vm = _read(_DEFAULT_STATE if state is None else state, now)
    return MarketDayResponse(op=OP_READ, ok=True, vm=vm)

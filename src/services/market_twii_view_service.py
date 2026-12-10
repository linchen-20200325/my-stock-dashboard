"""src/services/market_twii_view_service.py — 📊 市場頁圖 A（台股指數）的薄 L3 讀取層。

單一職責：把 L1 `macro_cache_reader.load_twii_close()` 的 **Series + `.attrs`**（`is_stale`／`stale_reason`／`as_of`／
`age_days`／`upstream_error`）原樣帶到 L5。

為什麼不用 `macro_v2_service.get_twii_ohlc()` / `get_chart_series()`：兩者回傳 list／dict，**不帶 attrs**
（A 規格 §4.1.2：「圖 A 應走 `load_twii_close` 的 attrs，否則違反 §2.4『過期須帶 is_stale』」）。
L5 不得 import L1（CLAUDE.md §8.2 硬規則 4）⇒ 由本層包一層；**本層不改 L1、不新增資料源、不算任何指標**。

§1 Fail Loud：
- 讀不到（檔不存在／壞檔／缺欄／空）→ `ok=False` 並寫明原因；⛔ 不回空殼讓畫面以為「有資料但沒東西」。
- attrs 缺（新鮮度判定本身壞掉）→ `is_stale=None`（⬜ 未判定），⛔ 不當成「新鮮」。
- 不快取（本機 parquet 讀取，毫秒級）⇒ 不存在「失敗被凍成 TTL 那麼久」的問題（v3 §02 第 3 點 a）。

窗口天數沒有預設值：「畫幾天」是畫面決策（屬 L5，同 `macro_v2_service.get_twii_ohlc` 的作法），避免兩處各有一份。
"""
from __future__ import annotations

from dataclasses import dataclass
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

#: 資料來源說明（給「查看依據」用；與 A 規格 §4.1.2 圖 A 來源列同一個說法）。
# 內部對照：data_cache/twii_ohlcv.parquet（Yahoo:^TWII:chart，每日 cron 更新）；畫面上只寫白話。
# ~~"本地加權指數歷史快取（來源 Yahoo，每日更新）"~~（DEC-191 / C1 2026-11-18 有意識的文案變更，不是漏刪：
# 固定字樣「每日更新」在資料停更時與實況不符〔K7／M-23〕；舊值仍成立的理由＝cron 本意為每日；被權衡掉＝常數不隨新鮮度變，不應承諾頻率。
# 只拿掉「，每日更新」；來源／as_of／新鮮度判定／數值一律未動。）
TWII_SOURCE_TEXT: str = "本地加權指數歷史快取（來源 Yahoo）"


@dataclass(frozen=True)
class TwiiTrendView:
    """加權指數收盤序列＋新鮮度事實（唯讀）。

    Attributes:
        ok: 有可畫的序列。
        xs: ISO 日期（升序），與 `close` 等長。
        close: 收盤價（已 dropna，⛔ 不補值）。
        n_available: 快取檔裡全部可用的列數（窗口之前）。
        as_of: 最後一筆資料日（ISO）；`ok=False` → None。
        is_stale: True／False；None ＝ 新鮮度沒判定出來（⬜）。
        stale_reason: 過期原因（原樣轉述 L1）；沒有則 ""。
        age_days: 距今天數（L1 判定）；None ＝ 未提供。
        upstream_error: 上游最後一次錯誤（`metadata.last_error`，原樣轉述）；沒有則 ""。
        upstream_state: 最近一次抓取的三態（B2／DEC-148；`""`／`NO_NEW_DATA`／`FETCH_FAILED`／`UNDETERMINED`），
            由 L0 `shared.upstream_state.classify_upstream` 統一判定。與 `is_stale`（資料新鮮度）、`upstream_error`
            （原樣 last_error）**各自獨立**；`""` ＝ 沒有上游問題。attrs 缺此欄但有 `upstream_error`（舊快取讀取路徑）→
            由 `upstream_error` 單獨判定（純標記字串 → UNDETERMINED，不預設成功）。
        error: `ok=False` 時的原因；`ok=True` 則 ""。
        failed: True ＝ 讀取時丟了**例外**（系統真出錯，L5 可標紅）；False 的 `ok=False` ＝ 檔不存在／壞檔／缺欄／空
            （「讀不到」，L5 標灰）。v3 §02 灰紅分離。**語意不變**（舊 UI 等既有 consumer 依此）。
        read_corrupt／read_corrupt_error: W-TWII-CORRUPT-A（方案 A，DEC-241）新增的**獨立**欄位：L1 空結果的 `read_status`
            屬壞檔類（壞檔／截斷／必要欄位缺失／結構轉型錯誤）→ True；只有 UI2 TWII 卡與日 K 的紅色路徑讀它，`failed`／`error` 不動。
        source: 資料來源說明。
        ohlc_requested: 呼叫端是否要求日 K（`with_ohlc=True`）。
        ohlc_ok: 日 K 視窗是否通過 L0 `shared.twii_ohlc_contract.validate_ohlc_window`；
            None ＝ 沒要求（⛔ 不等於合格）。
        ohlc_error: 不合格的原因碼（`shared.twii_ohlc_contract` 常數）；合格或沒要求 → ""。
        ohlc_detail: 不合格的說明（含出事日期）；合格或沒要求 → ""。
        open／high／low: 日 K 開高低（**只在 `ohlc_ok is True` 才填**，與 `xs`／`close` 同一批列等長）；
            不合格 → 一律空 tuple（⛔ 不部分填、不剔除壞棒後照畫）。
        n_ohlc: 合格日 K 的根數；可少於要求的 n（資料不足 ⇒ 由 L5 顯示「不足」，⛔ 不補）。不合格 → 0。
        as_of_future: Issue #1202：資料日是否晚於**本次呼叫的單一台北基準日**（`as_of > 基準日` 才 True；等於不算）。
            True／False ＝ 已與基準日比對；None ＝ 沒有可信基準日、或 `as_of` 缺失／無法解析 → ⛔ 不判未來
            （維持既有 fail-closed／stale 語意）。基準日是 UI「資料日期可顯示性」的台北牆鐘，⛔ 不是官方
            `published_at`、⛔ 不是交易日公布／PIT 證據。與 `age_days<0 → None＋is_stale=True`（下）各自獨立、不改。
        as_of_ambiguous: G-5（#1199 總管裁示 2）：**卡片實際採用的最新觀測日期**在輸入收盤序列中有多列（值相同或不同皆然）＝來源歧義。
            True → 卡片路徑 `ok=False`、`close`／`xs` 為空（⛔ 取末筆、⛔ 平均、⛔ 去重擇一）；L5 以既有灰色「無法判定」呈現。
            與 `ok=False` 的其他原因（讀不到、價格無效、NaN 最新日）互斥：那些維持 False。`with_ohlc=True` 同一個判定（同一個 `_s`），
            但該路徑 `ok` 不變（日 K 走自己的 `DUPLICATE_DATE` 灰態，不連動成「資料未取得」）。歷史重複而最新日唯一 → False。
            L1 不去重；本旗標只由 L3 以唯讀 index 判定。
    """

    ok: bool
    xs: tuple[str, ...] = ()
    close: tuple[float, ...] = ()
    n_available: int = 0
    as_of: str | None = None
    is_stale: bool | None = None
    stale_reason: str = ""
    age_days: int | None = None
    upstream_error: str = ""
    upstream_state: str = ""
    error: str = ""
    failed: bool = False
    source: str = TWII_SOURCE_TEXT
    # ── Issue #1099 PR-1：日 K OHLC（加性欄位，全部有預設值且附在最後 ⇒ 既有建構方式不受影響）──
    ohlc_requested: bool = False
    ohlc_ok: bool | None = None
    ohlc_error: str = ""
    ohlc_detail: str = ""
    open: tuple[float, ...] = ()
    high: tuple[float, ...] = ()
    low: tuple[float, ...] = ()
    n_ohlc: int = 0
    # ── W-TWII-CORRUPT-A（DEC-241）：壞檔類讀取（獨立欄位；⛔ 不動 `failed` 的語意——舊 UI 等既有 consumer 仍把它當灰態）──
    #: True ＝ L1 `read_status` 屬壞檔類（壞檔／截斷／必要欄位缺失／結構轉型錯誤）；只有 UI2 TWII 卡與日 K 的紅色路徑讀它。
    read_corrupt: bool = False
    #: 壞檔類的說明（`ParquetCorrupt: {read_status}: {detail}`）；⛔ 不外露到使用者畫面（UI2 只取型別名＋固定句），只進 log。
    read_corrupt_error: str = ""
    # ── Issue #1202：未來資料日旗標（加性尾欄、預設 None ⇒ 既有建構方式不受影響）──
    as_of_future: bool | None = None
    # ── G-5：最新觀測日重複 → 來源歧義旗標（加性尾欄、預設 False ⇒ 既有建構方式不受影響）──
    as_of_ambiguous: bool = False

    def __post_init__(self) -> None:
        # Issue #1140 C2：負的 age_days ＝ 資料日晚於基準日（未來日；L1 `compute_cache_staleness` D2 照實保留負值供診斷）。
        # 這種資料**無法判定新鮮度**：⛔ 不顯示「過期 -N 天」、⛔ 不截成 0 天、⛔ 不當 fresh／未判定的 OK。
        # 此處是三條消費路徑（收盤卡／日 K／圖 A）共用的唯一出口：天數改 None（"天數未知"）、is_stale 強制 True
        # （與 L1 D2「視為過期」同向）；原因說明 `stale_reason` 原樣保留（來源可追溯）。
        if self.age_days is not None and self.age_days < 0:
            object.__setattr__(self, "age_days", None)
            object.__setattr__(self, "is_stale", True)
        # B2(DEC-148):有 upstream_error 但沒帶 upstream_state(舊讀取路徑／直接建構)→ 由 last_error 單獨判定
        # (純空抓取標記 → UNDETERMINED,不預設成功;其他錯誤字串 → FETCH_FAILED)。判定規則只在 L0 一處。
        if not self.upstream_state and self.upstream_error:
            from shared.upstream_state import classify_upstream, upstream_state_value
            object.__setattr__(self, "upstream_state",
                               upstream_state_value(classify_upstream(self.upstream_error)[0]))


def _iso(v) -> str | None:
    """日期／Timestamp／字串 → 'YYYY-MM-DD'；None／空 → None（⛔ 不用今天代替）。"""
    if v is None:
        return None
    _s = str(v).strip()
    return _s[:10] if _s else None


def get_twii_trend_view(n_trading_days: int, *, with_ohlc: bool = False, today=None) -> TwiiTrendView:
    """加權指數最近 `n_trading_days` 個交易日的收盤＋新鮮度（`with_ohlc=True` 另附日 K OHLC 契約結果）。

    Args:
        n_trading_days: 取尾端幾列（parquet 每一列就是一個交易日）；< 1 → `ValueError`（⛔ 不默默回空）。
        with_ohlc: False（預設）＝ 原行為（只讀 `load_twii_close`）；True ＝ 改讀 `load_twii_ohlc` **一次**
            （單一快照），收盤卡欄位語意不變，另以 L0 契約驗證尾端 n 列日 K（Issue #1099 PR-1，DEC-156）。
        today: 基準日（測試注入）；None → 本次呼叫**只取一次**台北今日（`_taipei_today()`），同一個值明確傳給
            L1 `today=`（新鮮度）、卡片的未來日比對（`as_of_future`）與日 K 的 `validate_ohlc_window(today=)`
            （Issue #1202：不再讓 host 本地日與台北日各取一次）。此日期僅是 UI 的台北牆鐘顯示基準，⛔ 不是
            `published_at`／PIT。台北日取不到 → 該值為 None：L1 沿用自己的預設、`as_of_future=None`（不判未來）。
    """
    if n_trading_days < 1:
        raise ValueError(f"n_trading_days 必須 ≥ 1，收到 {n_trading_days!r}")
    if with_ohlc:
        return _get_twii_trend_view_with_ohlc(n_trading_days, today=today)
    _l1_today, _base = _card_base(today)
    try:
        from src.data.macro.macro_cache_reader import load_twii_close
        _s = load_twii_close() if _l1_today is None else load_twii_close(today=_l1_today)
    except Exception as _e:  # noqa: BLE001 — 讀不到就講出來（§1），由 L5 決定灰／紅
        print(f"[market_twii_view_service] load_twii_close 失敗：{scrub_secrets(repr(_e))}")
        return TwiiTrendView(ok=False, failed=True, error=f"{type(_e).__name__}: {_e}")
    if _s is None or len(_s) == 0:
        _bad_read = _corrupt_read_reason(_s)
        if _bad_read:
            # 方案 A（DG-TWII-CORRUPT-STATE）：壞檔／截斷／必要欄位缺失／結構錯誤 ＝ 系統真錯誤 → `read_corrupt`（UI2 紅，既有固定文案）；
            # 缺檔／合法空表（無紅色原因碼）維持下一行的灰「資料未取得」。
            # `failed` 維持 False、`error` 維持既有灰態說明：舊 UI（圖 A 等）行為不變；UI2 讀 `read_corrupt` 走紅。
            return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT, read_corrupt=True, read_corrupt_error=_bad_read)
        return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT)
    _attrs = getattr(_s, "attrs", {}) or {}
    _amb = _latest_date_ambiguity(_s)
    if _amb:
        # G-5：最新觀測日有多列 ⇒ 來源歧義，卡片不得呈現任何看似有效的收盤（⛔ 取末筆／平均／去重擇一）。
        # 沿用既有「讀不到」灰態字樣（legacy 不新增使用者可見文案）；UI2 以 `as_of_ambiguous` 走既有「無法判定」。具體原因只進 log。
        print(f"[market_twii_view_service] 最新資料日重複，來源歧義，卡片不用：{_amb}")
        return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT, as_of_ambiguous=True)
    _bad = _card_price_problem(_s, _attrs, n_trading_days)
    if _bad:
        # Issue #1140 C1：收盤價必須是有限正值（與日 K 契約 `price_problem` 同一規則）；⛔ 不補 0／不剔除壞值後照畫。
        # 畫面沿用既有「讀不到」灰態字樣（不新增使用者可見文案）；具體原因只進 log。
        print(f"[market_twii_view_service] 收盤價未通過價格有效性檢查，整段不用：{_bad}")
        return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT)
    return TwiiTrendView(**_close_view_kwargs(_s, _attrs, n_trading_days, base=_base))


#: 讀不到（檔不存在／壞檔／缺欄／空）時的說明（灰，非例外）。
_UNREADABLE_TEXT: str = "加權指數歷史快取讀不到（檔案不存在、壞檔、缺欄或內容為空）"


def _corrupt_read_reason(_obj) -> str:
    """方案 A：L1 空結果的 `.attrs["read_status"]` 屬壞檔類（`READ_STATUS_RED`）→ 回 `ParquetCorrupt: …`（供 `failed=True`），
    否則（缺檔／合法空表／沒有 read_status）回 `""`。⛔ 不重讀檔、不補值；error 字串的型別前綴沿用 `Type: msg` 慣例。"""
    try:
        from src.data.macro.macro_cache_reader import READ_STATUS_RED
        _a = getattr(_obj, "attrs", None) or {}
        _st = _a.get("read_status")
        if _st in READ_STATUS_RED:
            return f"ParquetCorrupt: {_st}: {_a.get('read_detail') or '—'}"
    except Exception as _e:  # noqa: BLE001 — 判定本身出錯不得改變既有灰態（保守維持原行為），但要講出來（§1）
        print(f"[market_twii_view_service] 讀取原因碼判定失敗（維持灰態）：{scrub_secrets(repr(_e))}")
        return ""
    return ""


def _latest_date_ambiguity(_s) -> str:
    """G-5：卡片實際採用的最新觀測日期（`_s` 尾端那一列的日期）在輸入序列中是否有多列（合格 → `""`）。

    唯讀 `Series.index`：⛔ 不去重、⛔ 不改序列、⛔ 不看值（值相同或不同皆歧義）。只看**最新日**：重複只在遠端歷史、
    最近收盤唯一 → `""`（卡片與日 K 的隔離語意保留，日 K 仍依自身視窗規則拒畫）。輸入是 L1 dropna 之後的收盤序列
    （與卡片顯示的值同源）；with_ohlc／非 ohlc 兩條路徑對**同一個** `_s` 呼叫本函式 ⇒ 判定一致。"""
    if _s is None or len(_s) < 2:
        return ""
    _latest = _iso(_s.index[-1])
    if _latest is None:
        return ""
    _n = sum(1 for _i in _s.index if _iso(_i) == _latest)
    return f"{_latest} 在收盤序列有 {_n} 列" if _n > 1 else ""


def _card_price_problem(_s, _attrs: dict, n_trading_days: int) -> str:
    """收盤卡／圖 A 的價格有效性（first violation wins；合格 → `""`）。只驗**價格欄**，規則＝L0 `price_problem`。

    - 視窗內任何一筆收盤不是有限正值（≤ 0、±inf、非數值）→ 整段不合格（同日 K ⛔ 剔除壞棒後照畫）。
    - L1 `load_twii_close` 對 NaN 只 dropna（有 log）：若**最新一列**的 close 是 NaN，被剔除後尾端會是前一天的值，
      但 `attrs["as_of"]`（來自原始檔最大日期）仍是最新日 ⇒ 卡片會把舊收盤標成新資料日。兩者對不上 → 不合格。
    """
    from shared.twii_ohlc_contract import price_problem

    _tail = _s.tail(n_trading_days)
    for _idx, _v in zip(_tail.index, _tail.values):
        _code = price_problem(_v)
        if _code:
            return f"{_code} {_iso(_idx)} close={_v!r}"
    _as_of = _iso(_attrs.get("as_of"))
    if _as_of is not None and _tail.shape[0] and _as_of != _iso(_tail.index[-1]):
        return f"NOT_FINITE 最新資料日 {_as_of} 的收盤為空值（最後一筆有效收盤是 {_iso(_tail.index[-1])}）"
    return ""


def _close_view_kwargs(_s, _attrs: dict, n_trading_days: int, *, base=None) -> dict:
    """收盤序列＋attrs → `TwiiTrendView` 的收盤卡欄位（with_ohlc 兩條路徑共用，語意只寫一處）。

    `base`＝本次呼叫的單一基準日（`datetime.date`）；None → `as_of_future=None`（不判未來）。"""
    _tail = _s.tail(n_trading_days)
    _is_stale = _attrs.get("is_stale")
    _age = _attrs.get("age_days")
    _up_err = str(_attrs.get("upstream_error") or "")
    _up_state = str(_attrs.get("upstream_state") or "")       # 缺 → TwiiTrendView.__post_init__ 由 upstream_error 判定
    _as_of = _iso(_attrs.get("as_of")) or _iso(_tail.index[-1])
    return dict(
        ok=True,
        xs=tuple(_iso(_i) or "" for _i in _tail.index),
        close=tuple(float(_v) for _v in _tail.values),
        n_available=int(len(_s)),
        as_of=_as_of,
        as_of_future=_as_of_future(_as_of, base),
        is_stale=(bool(_is_stale) if _is_stale is not None else None),
        stale_reason=str(_attrs.get("stale_reason") or ""),
        age_days=(int(_age) if isinstance(_age, (int, float)) and not isinstance(_age, bool) else None),
        upstream_error=_up_err,
        upstream_state=_up_state,
    )


def _taipei_today():
    """台北今日（日 K 未來日判定的預設基準；台灣無 DST）。"""
    from datetime import datetime

    from shared.twii_ohlc_contract import taipei_tz
    return datetime.now(taipei_tz()).date()


def _as_date(v):
    """基準日 → `datetime.date`；不是日期型別 → None（⛔ 不猜、不用今天代替）。"""
    from datetime import date, datetime

    if isinstance(v, datetime):
        return v.date()
    return v if isinstance(v, date) else None


def _card_base(today):
    """卡片路徑的單一基準日：回 `(傳給 L1 的 today, 比對用的 date)`。

    注入的 `today` 優先（原物件照傳 L1，維持既有行為）；否則**只取一次**台北今日，同一個值給 L1 與比對。
    台北日取不到 → `(None, None)`：L1 沿用自己的預設、`as_of_future=None`（沒有可信基準 ⛔ 不判未來）。"""
    if today is not None:
        return today, _as_date(today)
    try:
        _d = _taipei_today()
    except Exception as _e:  # noqa: BLE001 — 沒有可信基準日：不判未來，維持既有 fail-closed／stale 語意（§1，有 log）
        print(f"[market_twii_view_service] 取不到台北今日，這次不判斷資料日是否在未來：{scrub_secrets(repr(_e))}")
        return None, None
    return _d, _d


def _as_of_future(as_of, base) -> bool | None:
    """資料日是否晚於基準日（嚴格 `>`；等於＝今日資料，不算未來）。

    無基準日、`as_of` 缺失或不是有效 ISO 日期 → None（⛔ 不判、⛔ 不當 False 稱「最新」）。純比較，不讀時鐘。"""
    if base is None or not isinstance(as_of, str):
        return None
    import re
    from datetime import date

    # 嚴格 `YYYY-MM-DD`（ASCII、fullmatch）：⛔ `fromisoformat` 在新版 Python 也吃 `20261118`／週日期等寬鬆格式。
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", as_of):
        return None
    try:
        _d = date.fromisoformat(as_of)
    except ValueError:
        return None
    return _d > base


def _get_twii_trend_view_with_ohlc(n_trading_days: int, *, today=None) -> TwiiTrendView:
    """`with_ohlc=True`：一次讀 `load_twii_ohlc`（單一快照）→ 收盤卡欄位＋日 K 契約結果。

    - 收盤卡欄位（ok／xs／close／as_of／is_stale…）與 `with_ohlc=False` **同語意**：close 欄 dropna 後取尾端 n 列。
    - 日 K：取**原始**（未 dropna、未去重）尾端 n 列交 L0 `validate_ohlc_window`，as_of 用卡片同一個值 ⇒
      卡片與圖同源；不合格 → `ohlc_ok=False`＋原因碼，OHLC tuple 一律空（收盤卡照常可用）。
    - 讀取丟例外 → 沿用既有 `failed=True` 路徑（紅）。
    """
    from shared.twii_ohlc_contract import (
        DUPLICATE_DATE, EMPTY, OHLC_OK, READ_FAILED, WINDOW_MISMATCH, validate_ohlc_window,
    )
    try:
        # Issue #1202：本次呼叫只取一次基準日（注入優先，否則台北今日），L1／卡片比對／日 K 驗證共用同一個值。
        _base_in = today if today is not None else _taipei_today()
        _base = _as_date(_base_in)
        from src.data.macro.macro_cache_reader import load_twii_ohlc
        _df = load_twii_ohlc(today=_base_in)
        if _df is None or len(_df) == 0:
            _bad_read = _corrupt_read_reason(_df)
            if _bad_read:
                # 方案 A：壞檔類 → `read_corrupt`（UI2 紅；日 K 一律不畫；ohlc_error 同既有讀取失敗碼）；`failed` 不動。
                return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT, read_corrupt=True, read_corrupt_error=_bad_read,
                                     ohlc_requested=True, ohlc_ok=False, ohlc_error=READ_FAILED, ohlc_detail=_bad_read)
            return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT, ohlc_requested=True, ohlc_ok=False,
                                 ohlc_error=EMPTY, ohlc_detail=_UNREADABLE_TEXT)
        _attrs = dict(getattr(_df, "attrs", {}) or {})
        _close_raw = _df["close"]
        _s = _close_raw.dropna()
        from shared.na_drop_log import log_na_drop
        log_na_drop(_close_raw, _s, tag="market_twii_view_service/with_ohlc", series="twii_ohlcv.parquet:close")
        if len(_s) == 0:
            return TwiiTrendView(ok=False, error=_UNREADABLE_TEXT, ohlc_requested=True, ohlc_ok=False,
                                 ohlc_error=EMPTY, ohlc_detail="收盤欄全為空值")
        _kw = _close_view_kwargs(_s, _attrs, n_trading_days, base=_base)
        _amb = _latest_date_ambiguity(_s)       # G-5：與卡片路徑同一個判定（同一個 `_s`）；`ok` 不變，見 TwiiTrendView.as_of_ambiguous
        if _amb:
            _kw = {**_kw, "as_of_ambiguous": True}

        _win = _df.tail(n_trading_days)
        _dates = tuple(_iso(_i) or "" for _i in _win.index)
        _ok, _code, _detail = validate_ohlc_window(
            _dates,
            tuple(_win["open"].tolist()), tuple(_win["high"].tolist()),
            tuple(_win["low"].tolist()), tuple(_win["close"].tolist()),
            tuple((_v if isinstance(_v, str) else None) for _v in _win["fetched_at"].tolist()),
            as_of=_kw["as_of"],
            today=_base_in,
        )
        if _ok and _amb:
            # n 很小（例：1）時視窗只含重複兩列中的一列，L0 看不到重複；最新日歧義 ⇒ 日 K 同樣保守不畫（與卡片一致）。
            _ok, _code, _detail = False, DUPLICATE_DATE, f"{_amb}（日 K 視窗不含其餘重複列，仍保守不畫）"
        if _ok and _dates != _kw["xs"]:
            # 同快照自檢：通過驗證的視窗（無 NaN close）理應與收盤卡的 dropna 尾端是同一批列；不是就 fail-closed。
            _ok, _code, _detail = False, WINDOW_MISMATCH, (
                f"日 K 視窗 {len(_dates)} 列（{_dates[:1]}…{_dates[-1:]}）≠ 收盤序列 {len(_kw['xs'])} 列")
        if not _ok:
            print(f"[market_twii_view_service] 日 K 契約不合格：{_code} {_detail}")
            return TwiiTrendView(**_kw, ohlc_requested=True, ohlc_ok=False, ohlc_error=_code, ohlc_detail=_detail)
        return TwiiTrendView(
            **{**_kw, "xs": _dates, "close": tuple(float(_v) for _v in _win["close"].tolist())},
            ohlc_requested=True, ohlc_ok=True, ohlc_error=OHLC_OK, ohlc_detail="",
            open=tuple(float(_v) for _v in _win["open"].tolist()),
            high=tuple(float(_v) for _v in _win["high"].tolist()),
            low=tuple(float(_v) for _v in _win["low"].tolist()),
            n_ohlc=len(_dates),
        )
    except Exception as _e:  # noqa: BLE001 — 讀不到就講出來（§1），由 L5 決定灰／紅
        print(f"[market_twii_view_service] load_twii_ohlc／日 K 契約失敗：{scrub_secrets(repr(_e))}")
        return TwiiTrendView(ok=False, failed=True, error=f"{type(_e).__name__}: {_e}",
                             ohlc_requested=True, ohlc_ok=False, ohlc_error=READ_FAILED,
                             ohlc_detail=f"{type(_e).__name__}: {_e}")

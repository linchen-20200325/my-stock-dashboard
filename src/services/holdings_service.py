"""src/services/holdings_service.py — 「你持有哪幾檔」的**唯讀** L3 介面（L3 Service）。

═══ 這一支為什麼存在 ═══════════════════════════════════════════════
在本檔之前，`src/services/` 底下**沒有任何一支**回傳「你持有哪幾檔、各幾張、
均價多少」。
⚠️ **這句全稱句是別組（AUD-5 稽核）窮舉 `src/services/` 全部 public 函式後的結論，
本檔作者沒有自己重跑那次窮舉**（§-2 規則 6 據實標明）。本檔的存在**不依賴**它成立：
就算真的漏了一支同義的舊介面，那也是「重複取數實作」要合併的問題（v3 §01-2），
不會讓本檔的唯讀契約或呼叫端的四態判定變錯。
唯一產得出那份 list 的是 L5 私有函式
`src/ui/etf/etf_tab_dividend_station._load_holdings_from_portfolio()` ——
住在一個 UI 檔裡、名字底線開頭、而且會直接 `st.caption` / `st.warning`。
別的畫面要用它只有兩條路：跨檔取用底線開頭的私有符號（`CLAUDE.md §8.2.A.2`
**V-PICKER-PRIV-1** 登記的那種違憲），或再抄一份（第二套取數實作，v3 §01-2 明文禁止）。
**本檔就是第三條路：把那份清單抽成一支住在 L3 的公開唯讀介面。**

⚠️ **既有的 L5 私有版本本批一個字都沒有動。** 它仍是既有 🏦 ETF ›存股戰情室
分頁在用的實作。本檔**不是**它的替換品，兩者暫時並存 —— 併檔屬 v3 §01-2 的
「消除重複取數」，但那要動既有分頁，落在 `CLAUDE.md §-1`（沒有 user 指派
／沒有 bug 觸發就不動）與 §8.4 step 4 的範圍閘門，**不在本批**。
（誠實揭露，不是漏做：見本檔「已知差異」。）

═══ 👤 我的 P1（DEC-083 Q6／Q7）：讀哪一本、分析哪一本 ═══════════════════════
客戶原文 Q7：「🛡️ 持股／🎯 標的／⚡ 行動等頁只能讀這個共同選擇。不得再以『名稱排序第一本』作為不可見的業務決策。」
- 讀哪一本 Sheet：`get_binding_state(ssot=True)` ⇒ 只有 active Sheet（兩格綁定同一本）才算綁；
  ~~觀察清單那半讀個股通道 `_get_active_stock_sheet_id()`~~（有意識的修改，⛔ 不是漏刪：Q6「組合與觀察清單
  使用同一本 active Sheet」）⇒ 觀察清單讀**同一本** `_sid`。
- 分析哪一本：~~`list_portfolios()` 回 `sorted()` ⇒ 取 `_names[0]`／`_wnames[0]`~~（有意識的移除，⛔ 不是漏刪：
  那正是客戶點名禁止的「名稱排序第一本」）⇒ 讀 L3 `portfolio_binding_service.get_active_selection()`：
  選定在清單裡 → 只讀那一本；選定名稱不在清單 → `SELECTION_MISSING`、不讀；沒選定 → `SELECTION_NOT_SELECTED`、
  **不讀任何一本**（只有一本也要使用者明確選）。觀察清單同理，另有「明確不使用」`SELECTION_SKIPPED`；
  觀察清單沒選定時持股照常。守衛（AST 禁 `_names[0]`／`_wnames[0]`）：`tests/test_me_p1_holdings.py`。

═══ 這個檔**一律唯讀** ═════════════════════════════════════════════
本檔只呼叫 L1 `gsheet_portfolio` 的**讀取面**：
`list_portfolios` / `load_portfolio` / `list_stock_watchlists` / `load_stock_watchlist`。
**不呼叫**任何 `save_*` / `delete_*` / `create_*` / `rename_*` / `add_to_*`，
也**不呼叫** `clear_read_cache()`（那會清掉別的頁正在用的讀取快取 —— 雖然不寫
Google，卻是對別人可見的副作用）。
守衛：`tests/test_p04_hold_view.py::TestHoldingsServiceIsReadOnly`。

═══ 分層 ═══════════════════════════════════════════════════════════
L3 → L1（`gsheet_portfolio`）是 §8.2 的正常方向。
📌 👤 我的 P1（DEC-083 Q6，有意識的修改）：觀察清單改讀與投資組合同一本 active Sheet ⇒ 本檔**已不再**呼叫下面
那支私有 accessor（下面這段保留為當時的判定紀錄）。
⚠️ ~~本檔取「個股清單 Sheet id」時呼叫 L1 的**私有** accessor~~（同上，已不呼叫）
`_get_active_stock_sheet_id()`。這**不是** V-PICKER-PRIV-1：
  · V-PICKER-PRIV-1 登記的違憲是 **L5 → L1 私有**（實例 `tab_stock_picker.py`），
    它同時踩到「L5 不得直呼 L1」與「EX-PASSTHRU-1 不涵蓋 private symbol」兩條；
  · 本檔是 **L3 → L1**，那條硬規則不適用，且 repo 內已有兩處同型既成範式：
    `src/services/watchlist_service.py`（`_get_active_stock_sheet_id`）與
    `src/services/portfolio_binding_service.py`（`_get_active_sheet_id`）。
  · 「投資組合 Sheet」那一側**連私有 accessor 都不碰** —— 走 L3 public
    `portfolio_binding_service.get_binding_state().sheet_id`（見下一段）。
**這是判定，不是全稱句**：本檔沒有查證過「repo 內只有那兩處」。

═══ 為什麼一定要**顯式**把 `sheet_id` 傳下去（踩過的坑）═══════════════
L1 的四支讀取函式背後是 `@st.cache_data(ttl=TTL_15MIN)` 的內部 `_*_cached` 函式。
（SEC-1 起快取鍵＝（呼叫 Google 的身分指紋, 實際 sheet_id, …）—— L1 已自行把 `None`
解析成 active sheet 再建鍵；修 SEC-1 之前鍵裡**沒有身分**，且傳 `None` 時鍵**恆為空**、
真正的 sheet 在函式內部才解析 —— 於是**換一本 Sheet 之後 15 分鐘內會拿到上一本的資料**
（張冠李戴）。）顯式傳 `sheet_id=` 仍是本檔的做法：讀哪一本由 caller 說清楚，不靠 L1 猜。
`portfolio_binding_service.get_binding_state()` 的註解已把這個坑寫明白
（「§ P3a 稽核 #3」）。本檔照辦：**每一次呼叫都顯式帶 `sheet_id=`。**

═══ §1 Fail Loud：哪一半炸了、要不要往上拋 ═══════════════════════════
**投資組合（你真正持有的部位）讀取失敗 → `raise`。** 不 best-effort、不回半份。
理由不是潔癖：80/20 配置偏離、未實現損益、停利判定的**分母都是整份清單**，
少一半算出來的百分比看起來完全正常、實際上是錯的 —— 那正是 §1「錯誤的數字比
沒有數字更危險」。呼叫端要的是一張紅卡，不是一個看起來很合理的假比例。

**觀察清單（你還沒買的候選）讀取失敗 → 不 raise，記在 `watchlist_error`。**
它不進任何金額計算（`held=False`），只影響「換入優先從你的觀察清單挑」這一項；
為了它把整個戰情室變紅，就是把「一格壞」放大成「整頁壞」。
⚠️ **但它不可以被靜默吞掉** —— 呼叫端拿得到 `watchlist_error`，必須顯示。

**沒有綁 Sheet ≠ 失敗。** 回 `bound=False` ＋ 空清單，由呼叫端畫成灰的
「你還沒綁」（`CLAUDE.md §1.A` 第 4 點：把「還沒做」畫成紅色錯誤是捏造故障）。

═══ 已知差異（與 L5 既有版本逐項對照，誠實列出）═════════════════════
1. **本檔會去重**：同一檔同時出現在 Portfolio（held）與 Watchlist（觀察）時，
   **只留 held 那一列**。既有 L5 版本會產出兩列。去重的理由是下游：
   `get_switch_in_candidates(exclude=…)` 與 `build_switch_advice` 的
   「換入優先觀察清單綠燈」若看到你已持有的那一檔，就會**叫你買你已經有的東西**。
   比對用 L0 `T.normalize_ticker()`（去 `.TW` / `.TWO` 再比），否則
   `2330` 與 `2330.TW` 會被當兩檔。
2. **本檔不呼叫任何 `st.*`**：既有 L5 版本用 `st.caption` / `st.warning` 報告
   每一半的結果；那是 UI 行為，L3 不該有。本檔改成「把事實放進回傳值」，
   由呼叫端決定怎麼講（`portfolio_name` / `more_portfolios` / `watchlist_error` …）。
3. **本檔對投資組合那半 fail loud**（上一段），既有 L5 版本是 best-effort。

⚠️ 上面三點是**本檔與那一支的差異**，不是「repo 內只有這兩份」的全稱句。
"""
from __future__ import annotations

from dataclasses import dataclass
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


@dataclass(frozen=True)
class HoldingsResult:
    """一次唯讀讀取的結果。**空清單是有效結果，不是故障。**

    Attributes:
        holdings: `[{'ticker','name','held','asset_kind','asset_class',
            'lots','avg_price'}, …]`。欄位與既有 L5 版本**逐欄同構**（下游
            `dividend_station_service` 的一整排函式吃的就是這個形狀）。
            ⚠️ `lots` / `avg_price` 對**觀察清單**那些列一律是 `None` ——
            `stock_watchlist` 分頁的 schema 只有 `name` / `ticker` / `updated_at`
            三欄，**根本沒有張數與均價**。填 0 會讓 80/20 與停利把它算成
            「持有 0 張、成本 0 元」（§1 不猜、不填 0）。
            `get_holdings(keep_blank=True)` 時，**持有列**也可能是 `None`
            （Sheet 上那一格是空白）—— 同樣是缺值，不是 0。
        bound: 有沒有綁到「投資組合」那本 Sheet（＝ 有沒有可讀的來源）。
            `False` ＋ 空清單 = 你還沒綁，**這是有效結果**。
        logged_in: Google 有沒有登入（由 L3 `get_binding_state()` 帶下來）。
        portfolio_name: 實際讀的那一本組合名。空 = 沒讀到任何一本。
        watchlist_name: 實際讀的那一份觀察清單名。
        more_portfolios: 那本 Sheet 裡還有**別本**組合沒有被讀。
            ~~（本檔只取第一本，與既有 L5 版本同行為）~~（👤 我的 P1，有意識的修改：
            現行只讀使用者在「👤 我的」選定的那一本）。呼叫端必須講出來，否則使用者會以為
            畫面上就是他的全部部位。
        more_watchlists: 同上，觀察清單那一側。
        watchlist_error: 觀察清單那半讀取失敗的 `repr(e)`；空字串 = 沒有失敗。
            **不得被呼叫端吞掉**（§1）。
    """

    holdings: tuple[dict, ...] = ()
    bound: bool = False
    logged_in: bool = False
    portfolio_name: str = ""
    watchlist_name: str = ""
    more_portfolios: bool = False
    more_watchlists: bool = False
    watchlist_error: str = ""
    #: 1.0-B2(只加不改):登入已逾時(見 `BindingState.login_expired`)。為 True 時 `bound=False`
    #: ＋ 空清單,呼叫端畫灰色「登入已逾時」卡(⛔ 不是紅色讀取失敗)。
    login_expired: bool = False
    #: Sheet Safety 批 B1(只加不改,2026-10-25):投資組合那半「沒讀到」的原因。空字串 = 讀到了。
    #: `worksheet_missing`:這本 Sheet 沒有 `portfolios` 分頁(讀取不再替你建)—— 是**有效的空**
    #: (灰),⛔ 不是讀取失敗;表頭不符 / 權限 / 網路等照舊往上拋(§1,見 `get_holdings` Raises)。
    portfolio_issue: str = ""
    #: 同上,觀察清單那半:`worksheet_missing`(灰,有效的空)或 L1 `classify_read_error` 代碼
    #: (此時 `watchlist_error` 亦非空 —— 那半讀取失敗照舊記錄、不靜默)。
    watchlist_issue: str = ""
    #: 👤 我的 P1(只加不改,DEC-083 Q7):投資組合那半的選定狀態(`SELECTION_*`)。空字串 = 不適用
    #: (沒綁 / 沒有分頁 / 這本 Sheet 一本組合都沒有)。
    portfolio_selection: str = ""
    #: 同上,觀察清單那半(另有 `SELECTION_SKIPPED`:使用者明確選了「不使用觀察清單」)。
    watchlist_selection: str = ""
    #: 這本 Sheet 裡有幾本組合(`None` = 沒讀到 / 不適用;⛔ 不寫 0)。
    portfolio_names_n: "int | None" = None
    #: `get_binding_state(ssot=True).active_state`(`ACTIVE_*`;給呼叫端分辨「沒綁」與「兩本不同」)。
    active_state: str = ""
    #: 使用者選定、但這本 Sheet 裡找不到的名稱(`SELECTION_MISSING` 時才有;給呼叫端照實說)。
    portfolio_selected_missing: str = ""
    watchlist_selected_missing: str = ""

    @property
    def held(self) -> tuple[dict, ...]:
        """真正**持有**的那些列（`held=True`）。觀察清單不算持有。"""
        return tuple(_h for _h in self.holdings if _h.get("held"))

    @property
    def held_tickers(self) -> tuple[str, ...]:
        """已持有代號（原樣，未去後綴）—— 給 `get_switch_in_candidates(exclude=…)`。

        ⚠️ 這裡**刻意不做正規化**：L3 `get_switch_in_candidates()` 自己會用
        `T.normalize_ticker()` 把 exclude 與候選兩邊都正規化後再比對
        （它的註解把「後綴盲 → 已持有卻被推換入」這個 bug 寫得很清楚）。
        在這裡先去一次後綴，等於把同一個規則寫成兩份（§2.1 SSOT）。
        """
        return tuple(str(_h.get("ticker") or "") for _h in self.held)


#: 👤 我的 P1(DEC-083 Q7):選定狀態代碼(`HoldingsResult.portfolio_selection` / `watchlist_selection`)。
SELECTION_OK = "selected"               # 選定的那一本在清單裡 ⇒ 只讀那一本
SELECTION_NOT_SELECTED = "not_selected"  # 清單有名字、但使用者還沒選 ⇒ ⛔ 不讀任何一本(不替你挑)
SELECTION_MISSING = "selection_missing"  # 選定的名稱不在清單裡(例:Sheet 上被改名 / 刪掉)⇒ 不讀
SELECTION_SKIPPED = "skipped"            # 只用於觀察清單:使用者明確選「不使用觀察清單」


def _pick(names, selected: str) -> "tuple[str, str]":
    """清單 ＋ 使用者選定 → `(要讀的名稱, 選定狀態)`。⛔ 沒選定不退回任何一本(Q7)。純函式。"""
    if not selected:
        return "", SELECTION_NOT_SELECTED
    if selected not in names:
        return "", SELECTION_MISSING
    return selected, SELECTION_OK


def _row(ticker: str, *, held: bool, lots=None, avg_price=None) -> dict:
    """組一列。種類／類別**由代號規則判**，與「它躺在哪一份清單裡」脫鉤。

    這一條沿用既有 L5 版本的行為（user 2026-08 裁示）：一檔 ETF 就算被放進
    觀察清單，它仍然是 ETF，不會因為換一個分頁就變成個股。
    核心／衛星以「ETF ↔ 個股」近似（郭俊宏：核心＝配息 ETF、衛星＝成長股）——
    **這是近似，主題型 ETF 會被算成核心**，下游 UI 已在卡面註記此限制。
    """
    from shared import dividend_station_thresholds as T   # L3 → L0（正常方向）

    _kind = T.classify_asset_kind(ticker)
    return {
        "ticker": ticker,
        "name": "",
        "held": held,
        "asset_kind": _kind,
        "asset_class": (T.ASSET_CORE if _kind == T.KIND_ETF else T.ASSET_SATELLITE),
        "lots": lots,
        "avg_price": avg_price,
    }


def get_holdings(*, keep_blank: bool = False, resolve_names: bool = True) -> HoldingsResult:
    """讀出目前的持股清單（投資組合 ＋ 觀察清單）。**純讀不寫。**

    👤 我的 P1：只讀 active Sheet 裡使用者**選定**的那一本組合 / 那一份觀察清單（見檔頭專段）。
    resolve_names（加性參數，預設 True ＝ 既有行為）：False ⇒ 不補中文名（只要代號的呼叫端用，例：板塊資金持股標示）。

    Args:
        keep_blank: 加性參數（Q4 2026-09-26），預設 False ＝ 既有行為一字不變
            （L1 呼叫連參數都不多帶）。True → 投資組合裡「張數／均價」是**空白格**的列
            **保留**為持有列，缺的那一欄是 `None`（⛔ 不是 0）；下游
            `dividend_station_service` / `portfolio_deep_service` 本來就對 `None` 誠實略過
            並揭露「缺張數／均價」。不開的話，一本每列都缺張數或均價的組合會**整本消失**，
            呼叫端只能把它講成「Sheet 是空的」。語意見 L1 `parse_portfolio_records`。

    Returns:
        `HoldingsResult`。沒有綁 Sheet → `bound=False` ＋ 空清單（**有效結果**）。

    Raises:
        Exception: **投資組合那半**讀取失敗時原樣往上拋（§1 Fail Loud）——
            半份清單算出來的 80/20 與損益看起來正常、實際是錯的。
            觀察清單那半失敗**不會**走到這裡，改記在 `watchlist_error`。
        RuntimeError: 綁定狀態本身讀失敗（`BindingState.read_error` 非空：讀登入 token /
            Sheet 識別碼拋例外）—— 那不是「沒有綁 Sheet」，**不得**回 `bound=False` ＋ 空清單
            冒充有效結果（2026-09-26 批次 7）。訊息＝`read_error` 原文。

    ⚠️ 一次呼叫最多打 Google 四次（列組合名 / 讀組合 / 列清單名 / 讀清單），
    四支在 L1 背後都是 `@st.cache_data(ttl=TTL_15MIN)`（SEC-1 起鍵含身分指紋＋實際
    sheet_id），且本檔**顯式帶 `sheet_id=`**（見檔頭「為什麼一定要顯式傳 sheet_id」）。
    """
    from src.data.portfolio import gsheet_portfolio as _gsp    # L3 → L1（正常方向）
    from src.services.portfolio_binding_service import (       # L3 → L3
        STATUS_UNBOUND,
        get_active_selection,
        get_binding_state,
    )

    # 👤 我的 P1(DEC-083):~~`get_binding_state()`(legacy 通道 ＋ secrets 預設)~~ → 新版 SSOT。
    _state = get_binding_state(ssot=True)
    # 讀失敗 ≠ 沒綁：綁定那一步就讀不到，持股清單無從談起 → 往上拋（同投資組合那半）。
    _bind_err = str(getattr(_state, "read_error", "") or "")
    if _bind_err:
        raise RuntimeError(_bind_err)
    _sid = str(getattr(_state, "sheet_id", "") or "")
    _bound = bool(_sid) and str(getattr(_state, "status", "")) != STATUS_UNBOUND
    _logged = bool(getattr(_state, "logged_in", False))
    _expired = bool(getattr(_state, "login_expired", False))
    _active_state = str(getattr(_state, "active_state", "") or "")
    _sel = get_active_selection(_sid) if _bound else None

    _out: list[dict] = []
    _pf_name = ""
    _more_pf = False
    _pf_issue = ""
    _pf_sel = ""
    _pf_n = None
    _pf_missing = ""
    if _bound:
        # ⚠️ 這一段**不包 try/except**：投資組合讀取失敗要往上拋（§1，見 docstring）。
        # 1.0-B2：「登入在 binding 與這裡之間被清掉」（L1 `LoginRequiredError`）同樣往上拋 ——
        # 那不是讀取失敗，由呼叫端（`page_hold.load_holdings`）經 `is_login_required_error()` 轉成灰卡。
        # B1:raise_if_missing=True ⇒ 沒有 `portfolios` 分頁時記在 `portfolio_issue`(有效的空),
        # 不讀成「0 本」、也不再被讀取順手建出來;表頭不符 / 其他例外照舊往上拋。
        try:
            _names = _gsp.list_portfolios(sheet_id=_sid, raise_if_missing=True) or []
        except _gsp.SheetWorksheetMissingError:
            _names, _pf_issue = [], _gsp.READ_WORKSHEET_MISSING
        if not _pf_issue:
            _pf_n = len(_names)
        if _names:
            # 👤 我的 P1(Q7):~~`_pf_name, _more_pf = <名稱排序第一本>, len(_names) > 1`~~ → 只讀選定的那一本。
            _want = str(getattr(_sel, "portfolio", "") or "")
            _pf_name, _pf_sel = _pick(_names, _want)
            _more_pf = bool(_pf_name) and len(_names) > 1
            _pf_missing = _want if _pf_sel == SELECTION_MISSING else ""
        if _pf_name:
            # keep_blank 為 False 時**連參數都不帶**：L1 呼叫與改前逐字相同（同一個快取鍵）。
            _recs = (_gsp.load_portfolio(_pf_name, sheet_id=_sid, keep_blank=True)
                     if keep_blank else _gsp.load_portfolio(_pf_name, sheet_id=_sid))
            for _rec in (_recs or []):
                _tk = str(_rec.get("ticker", "") or "").strip().upper()
                if not _tk:
                    continue
                # `parse_portfolio_records` 已保證 lots>0 / avg_price>0 才進來
                # （`keep_blank=True` 時空白格是 `None` ＝ 缺值，⛔ 不是 0）；
                # 這裡原樣搬運，**不補值、不四捨五入**（§1 不加工使用者的成本）。
                _out.append(_row(_tk, held=True, lots=_rec.get("lots"),
                                 avg_price=_rec.get("avg_price")))

    # ── 觀察清單（held=False）。失敗不擋持股本身，但**記下來**、不靜默吞 ──────
    _wl_name = ""
    _more_wl = False
    _wl_err = ""
    _wl_issue = ""
    _wl_sel = ""
    _wl_missing = ""
    try:
        # SEC-3:觀察清單那半也要先登入(與投資組合那半的 `_bound` 同一個前提)。
        # 修前未登入仍會照 `?sheet=` 還原的個股 Sheet 去讀 —— SA fallback 拔掉後那條路
        # 一定拋 LoginRequiredError,會把「還沒登入」畫成紅色的觀察清單錯誤(§1.A 第 4 點:
        # 捏造故障)。未登入 → 不讀,`watchlist_error` 留空,由頁面畫灰色登入卡。
        # 👤 我的 P1(DEC-083 Q6,有意識的修改,⛔ 不是漏刪):~~`_stk_sid = _gsp._get_active_stock_sheet_id()`
        # (個股通道;L3 → L1 私有 accessor)~~ → 與投資組合**同一本** active Sheet(`_bound` 已含「已登入」)。
        _stk_sid = _sid if _bound else ""
        _wnames: list = []
        if _stk_sid and getattr(_sel, "watchlist_skip", False):
            _wl_sel = SELECTION_SKIPPED            # 使用者明確選「不使用觀察清單」⇒ 不讀
        elif _stk_sid:
            try:
                _wnames = _gsp.list_stock_watchlists(sheet_id=_stk_sid, raise_if_missing=True) or []
            except _gsp.SheetWorksheetMissingError:
                _wl_issue = _gsp.READ_WORKSHEET_MISSING   # 沒有分頁 ＝ 有效的空,⛔ 不記成錯誤
            if _wnames:
                # 👤 我的 P1(Q7):~~`_wl_name, _more_wl = <名稱排序第一份>, len(_wnames) > 1`~~ → 只讀選定的那一份。
                _want_wl = str(getattr(_sel, "watchlist", "") or "")
                _wl_name, _wl_sel = _pick(_wnames, _want_wl)
                _more_wl = bool(_wl_name) and len(_wnames) > 1
                _wl_missing = _want_wl if _wl_sel == SELECTION_MISSING else ""
            if _wl_name:
                _seen = {_norm(_h["ticker"]) for _h in _out}
                for _tk in (_gsp.load_stock_watchlist(_wl_name,
                                                      sheet_id=_stk_sid) or []):
                    _tk = str(_tk or "").strip().upper()
                    # 去重：已持有的那一檔不再當「觀察候選」——否則換股建議會
                    # 叫你買你已經有的東西（見檔頭「已知差異」第 1 點）。
                    if not _tk or _norm(_tk) in _seen:
                        continue
                    _seen.add(_norm(_tk))
                    # 觀察清單 schema 只有三欄 → 張數／均價**誠實留 None**，不填 0。
                    _out.append(_row(_tk, held=False, lots=None, avg_price=None))
    except Exception as _e:  # noqa: BLE001 — 觀察清單失敗不擋持股，但要回報（§1）
        _wl_err = repr(_e)
        try:
            _wl_issue = str(_gsp.classify_read_error(_e))
        except Exception:  # noqa: BLE001
            _wl_issue = f"error:{type(_e).__name__}"
        print(f"[holdings_service] 觀察清單讀取失敗（持股本身不受影響）：{_wl_err}")

    # 中文名 best-effort（§1 抓不到留空不捏造）。失敗不擋整份清單。
    try:
        if resolve_names:
            from src.services.dividend_station_service import resolve_holding_names
            resolve_holding_names(_out)
    except Exception as _e:  # noqa: BLE001 — 名稱只是顯示用，抓不到留空
        print(f"[holdings_service] 名稱解析略過：{type(_e).__name__}: {scrub_secrets(str(_e))}")

    return HoldingsResult(
        holdings=tuple(_out), bound=_bound, logged_in=_logged, login_expired=_expired,
        portfolio_name=_pf_name, watchlist_name=_wl_name,
        more_portfolios=_more_pf, more_watchlists=_more_wl,
        watchlist_error=_wl_err, portfolio_issue=_pf_issue, watchlist_issue=_wl_issue,
        portfolio_selection=_pf_sel, watchlist_selection=_wl_sel, portfolio_names_n=_pf_n,
        active_state=_active_state, portfolio_selected_missing=_pf_missing,
        watchlist_selected_missing=_wl_missing)


def _norm(ticker: str) -> str:
    """去重比對用的正規化 —— 走 L0 SSOT，本檔不自己 strip 後綴。"""
    from shared import dividend_station_thresholds as T

    return T.normalize_ticker(ticker)

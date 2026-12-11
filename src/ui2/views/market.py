"""market 頁 view：只渲染 PageVM。

版面（Wireframes §2／Freeze §0.1.6／§16.1-M；P2 起依客戶 2026-11-04 (19)／DEC-133）：
標題 → [今日結論 → 市場目前狀態 → Risk Cap → 是否需要行動 → 下一步 → 主 CTA] → **緊接**「今日主要風險」（L1，⛔ 被插隊）
→ 🇹🇼 台股日 K 主圖／**誠實空槽**＋一行 SPEC →〔Real 日 K 才有：圖外原生 `st.radio`「期間」20／60 日〕→（B-UI2-DELTA-BELOW）今日變化（唯讀、恆不可比較）→ 核心指標卡 → 🤖 OneBrain Outlook（內容不變，只改位置）→ 其餘區塊。
（R7 §2：OneBrain 是頁底**唯一**的 🤖 槽——查一檔結果卡內不再有第二個「研究解釋」占位，GPT c7579908438 Q20。Issue #1108 方向 B 起 OneBrain 移到指標卡之後；DEC-133 G-3 的舊順序「OneBrain → Primary → 指標卡」被 DEC-157 有意識取代，見 docs/DECISIONS.md。）
（Active Contract §3.1：📊 整頁不承載完整 evidence 摺疊——P3 起 L2／L3 evidence 區塊不渲染，VM 完整保留。）
桌機（≥769px）由 CSS 把 狀態／Risk Cap／今日主要風險 排成三 tile（見 shell/css.py）；手機堆疊。

P2 實作形態（線框 F-5 (ii)）：OneBrain 取 VM 既有 L1 section 原樣渲染（`section_l1_html`），只是畫的位置前移；
`render_sections(skip={"onebrain"})` 仍被呼叫（其餘區塊與 L2／L3 呈現政策不變，`test_render_policy_guard_has_teeth` 保有牙）。
空槽與 SPEC 全在 view 內以既有字樣／TWII 卡 freshness 組成；VM／canonical 0 變更。

期間切換（2026-11-26；#1199 留言 7186846291／7186895108 客戶 R16 具名授權）：VM 帶日 K 事實（＝Real-data Preview）時，圖（含圖例、圖內附註、
資料日）之後、「今日變化」之前，加一組**圖外**原生 `st.radio`（horizontal，列標籤「期間」，選項「20 日／60 日」，預設 20；R20 客戶取代前版：120 日另案）。
本檔只畫 widget、不讀資料；所選值由殼（`shell/app.py`）讀 session 後傳給 feed（`read_real_snapshot(days=)`）。
VM 無日 K 事實（誠實空槽）與其他頁不渲染本 widget。⛔ 252／縮放／捲動／降採樣；⛔ 圖 SVG／HTML 內任何控制項。

「大盤當日資料」獨立區塊（2026-12-03；#1199 R23.162 c7352046385 客戶核准 O-1a；DEC-181 本機隔離單次取數**例外，僅此切片**）：
核心指標卡之後、🤖 OneBrain Outlook 之前（⛔ 不在 OneBrain 槽內、⛔ 不併入台股卡／日 K）。旗標關（`market_day is None`）＝**整塊零輸出**（不畫標題、不畫灰字、不加 CSS／markdown／容器；
市場頁與沒有本區塊時逐位元相同；殼層只有 Real 一條路徑（R23.177 No-Fake；原 R23.169「僅 Real 軸傳入」在 FAKE 軸移除後恆成立）；總管 R23.167／R23.163 裁示，取代先前「旗標關也畫標題＋灰字」的做法）；已注入 callable 才先以 `probe`（只過閘門、不連網）決定要不要畫「讀取一次大盤資料」鈕，**只有該鈕被按下的那一輪**才 `read`（事件式單次；結果不存 session／cache／檔，下一次任何互動即消失）。
本檔只畫 VM；取數在 L6 注入的 L3 薄服務，⛔ 本檔 import src.data／requests、⛔ 接 `real_feed`（rerun 隱式取數）。官方原值：收盤＋官方漲跌點數＋資料日／抓取時間／顯名；⛔ 成交量／成交金額、⛔ 走勢、⛔ 自算。
"""
from __future__ import annotations

from html import escape

import streamlit as st

from shared.ui2_contract import text as _T
from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.models import FieldState, PageVM
from shared.ui2_contract.official_market_day import (
    GATE_REASON_CODES, OP_PROBE, OP_READ, REASON_BAD_REQUEST, TEXT_BUTTON_LABEL, MarketDayRequest, MarketDayResponse,
    OfficialMarketDayVM,
)
from src.services.ui2.real_canonical import exception_code
from src.ui2.components.html import (
    delta_below_html, kbar_chart_html, market_l1_html, official_market_day_head_html, official_market_day_unavailable_html,
    official_market_day_unavailable_note_html, official_market_day_vm_html, primary_slot_html, skeleton_slot_html,
)
from src.ui2.views._page import _md, render_cards, render_sections, render_title, section_l1_html
from src.ui2.views.target import derive_local_proof
from shared.ui2_contract.return_keep import valid_kbar_days

#: AC §3.1 缺口空槽草稿開關（**預設關**＝與先前逐位元相同）。開啟後在核心卡／大盤當日資料之後、OneBrain 之前多畫 4 個確定性空槽
#: （國際市場／VIX 與門檻／總經迷你圖／研究圖；`text.MARKET_SKELETON_SLOTS_DRAFT`）。⛔ 私值／新 schema／caller／新 CSS；標題＝Copy 候選。
MARKET_SKELETON_DRAFT: bool = False
ONEBRAIN_SECTION_ID = "onebrain"
TWII_CARD_ID = "twii"

#: 📊 日 K「期間」radio（純 UI 狀態；`ui2_` 前綴＋模組頂層字串常數，G9）。殼（`shell/app.py`）以同值常數讀取所選值（測試釘相等）。
KEY_KBAR_DAYS = "ui2_kbar_days"
#: R7-RETURN-FILTER：離頁再回時保留的期間（客戶核准的四把具名鍵之一；與 `shared/ui2_contract/return_keep.py` 同值，測試釘相等；G9 要求本檔自有頂層常數）。
KEY_KEEP_KBAR_DAYS = "ui2_keep_kbar_days"
KEY_KBAR_DAYS_BOX = "ui2_kbar_days_box"     # container key（CSS／量測錨點 `.st-key-ui2_kbar_days_box`；非 session_state）
#: 核准選項（客戶 R20 具名授權 #1199 留言 7191058929：全裝置 20／60 日；⛔ 120 另案、⛔ 252）；第一個＝預設。與 feed／canonical 各一份，測試釘相等。
KBAR_DAY_OPTIONS: tuple[int, ...] = (20, 60)
KBAR_DAYS_DEFAULT = KBAR_DAY_OPTIONS[0]
KBAR_DAYS_LABEL = "期間"

#: 📊「大盤當日資料」區塊（R23.162 O-1a）：明示按鈕的 widget key（純 UI 狀態；`ui2_` 前綴＋模組頂層字串常數，G9）與區塊容器 key（錨點；非 session_state）。
#: ⛔ 本檔不存任何結果進 session／cache／檔：結果只在按下按鈕的那一輪畫出，下一次任何互動即消失（`st.button` 只在被按的那一輪回 True）。
KEY_MARKET_DAY_READ = "ui2_market_day_read"
KEY_MARKET_DAY_BOX = "ui2_market_day_box"


def kbar_days_label(days: int) -> str:
    """選項標籤（只有核准字串「20 日」「60 日」）。"""
    return f"{days} 日"


def kept_kbar_days() -> int:
    """R7-RETURN-FILTER：離頁再回時的期間初值＝session 內保留值（必經 `KBAR_DAY_OPTIONS` 驗證；不合法／沒有＝預設）。"""
    kept = valid_kbar_days(st.session_state.get(KEY_KEEP_KBAR_DAYS), KBAR_DAY_OPTIONS)
    return KBAR_DAYS_DEFAULT if kept is None else kept


def _remember_kbar_days() -> None:
    """`on_change`：使用者改選期間時，把**已驗證**的值寫進保留鍵（只此一處寫入；不合法＝不寫）。"""
    picked = valid_kbar_days(st.session_state.get(KEY_KBAR_DAYS), KBAR_DAY_OPTIONS)
    if picked is not None:
        st.session_state[KEY_KEEP_KBAR_DAYS] = picked


def _kbar_period_picker() -> None:
    """圖外原生 radio（horizontal；原生 radiogroup／checked＝選中態語意、方向鍵切換、Tab 進出）。value＝int 天數。
    初值經 `index=` 還原（⛔ 不寫 widget key）；改選時 `on_change` 寫回保留鍵。"""
    with st.container(key=KEY_KBAR_DAYS_BOX):
        st.radio(KBAR_DAYS_LABEL, KBAR_DAY_OPTIONS, key=KEY_KBAR_DAYS, horizontal=True, format_func=kbar_days_label,
                 index=KBAR_DAY_OPTIONS.index(kept_kbar_days()), on_change=_remember_kbar_days)


# ════════════════════════════════════════════════════════════════════
# 📊「大盤當日資料」（R23.162 客戶核准 O-1a；DEC-181 本機隔離單次取數**例外**，僅此切片）。
# L5 邊界：⛔ import src.data／requests／任何取數實作；只呼叫 L6 注入的 callable（接 `MarketDayRequest`、回 `MarketDayResponse`）。
# 旗標關（`market_day is None`）＝整塊零輸出（R23.167／R23.163 裁示）；已注入（opt-in）後先 `probe`（只過閘門、不連網）：不通過＝標題＋核准灰字「功能目前無法使用」；
# 通過＝畫明示按鈕；**只有按鈕被按下的那一輪**才 `read`（每次按下至多一次），其他任何 rerun 零呼叫。
# ════════════════════════════════════════════════════════════════════
def _read_proof() -> tuple[LocalProof | None, str | None]:
    """極薄的 Streamlit 讀取（取不到＝None，不 raise；L5 不讀環境／secrets）。證據的轉換與判斷交 `derive_local_proof`（L3 另行重驗）。"""
    try:
        raw = st.context.headers
    except Exception:  # noqa: BLE001
        raw = None
    try:
        bind = st.get_option("server.address")
    except Exception:  # noqa: BLE001
        bind = None
    return derive_local_proof(raw, bind)


def call_market_day(market_day, op: str) -> MarketDayResponse:
    """**唯一**呼叫注入 callable 的位置（probe／read 都經這裡；測試以 AST 鎖定本檔只有一個對 `market_day` 的呼叫）。

    每次呼叫都重新取證據（取不到＝固定拒絕碼、⛔ 呼叫 callable）→ 建請求 → `try/except Exception` 呼叫（任何例外：probe＝閘門關；read＝紅色「讀取失敗」，
    只 log 例外類別名、⛔ 訊息／顯示）→ 回傳型別或 op 不符視同例外。"""
    proof, code = _read_proof()
    if proof is None:
        return MarketDayResponse(op=op, ok=False, reason_code=code if code in GATE_REASON_CODES else REASON_BAD_REQUEST)
    try:
        request = MarketDayRequest(op=op, proof=proof)
    except (ValueError, TypeError):
        return MarketDayResponse(op=op, ok=False, reason_code=REASON_BAD_REQUEST)
    try:
        resp = market_day(request)
    except Exception as e:  # noqa: BLE001 — 本邊界唯一的寬例外；固定分類，不帶任何原文
        print(f"[ui2.market_day] failed: {exception_code(e)}")
        return _unexpected(op)
    if not isinstance(resp, MarketDayResponse) or resp.op != op:
        print("[ui2.market_day] failed: bad_response")
        return _unexpected(op)
    return resp


def _unexpected(op: str) -> MarketDayResponse:
    if op == OP_READ:
        return MarketDayResponse(op=OP_READ, ok=True, vm=OfficialMarketDayVM(state=FieldState.UNAVAILABLE))
    return MarketDayResponse(op=op, ok=False, reason_code=REASON_BAD_REQUEST)


def render_official_market_day(market_day) -> None:
    """市場頁「大盤當日資料」獨立區塊（核心卡之後、OneBrain 之前）。`market_day`＝L6 注入的 callable 或 None（旗標關＝**零輸出**，連容器都不建）。"""
    if market_day is None:
        return
    with st.container(key=KEY_MARKET_DAY_BOX):
        if not call_market_day(market_day, OP_PROBE).ok:
            _md(official_market_day_unavailable_html())
            return
        _md(official_market_day_head_html())
        clicked = st.button(TEXT_BUTTON_LABEL, key=KEY_MARKET_DAY_READ)
        if clicked:                               # 事件式單次：只有這一輪取數；結果不存 session／cache／檔
            resp = call_market_day(market_day, OP_READ)
            if resp.ok and resp.vm is not None:
                _md(official_market_day_vm_html(resp.vm))
            else:                                  # 按下時閘門已不成立（例如 headers 消失）：同一句灰字，⛔ 原因碼
                _md(official_market_day_unavailable_note_html())


def render(vm: PageVM, market_day=None) -> None:
    render_title(vm)
    _md(market_l1_html(vm.context.first_screen, vm.context.main_risk))
    # Issue #1108（方向 B）：台股 Primary（日 K 主圖／誠實空槽）→ 核心指標卡 → 🤖 OneBrain Outlook（內容不變，只動位置）。
    # 台股 Primary 誠實空槽＋一行 SPEC（來源／資料日＝TWII 卡 freshness）。
    # Issue #1099 PR-2（DEC-156）：VM 帶日 K 事實（Real-data Preview）時，同一位置改畫日 K 主圖（含灰／紅誠實狀態）；
    # 沒有日 K 事實 → 照舊誠實空槽（⛔ 假 K 棒）。
    twii = next((c for c in vm.context.cards if c.card_id == TWII_CARD_ID), None)
    _md(kbar_chart_html(vm.context.kbar) if vm.context.kbar is not None else primary_slot_html(twii))
    if vm.context.kbar is not None:       # 期間切換：只在日 K 事實存在時（Real；含紅／灰態——整窗錯誤時仍可切）；空槽沒有
        _kbar_period_picker()
    # B-UI2-DELTA-BELOW（D1＝BELOW）：「今日變化」（唯讀、恆不可比較）在 Primary 之後、核心指標卡之前；位置在量測錨點之下，不影響 L1／Primary 的首屏餘裕。
    if vm.context.delta is not None:
        _md(delta_below_html(vm.context.delta))
    render_cards(vm)
    render_official_market_day(market_day)     # R23.162 O-1a：核心卡之後、OneBrain 之前的獨立區塊（旗標關＝零輸出）
    if MARKET_SKELETON_DRAFT:
        for _sid, _title in _T.MARKET_SKELETON_SLOTS_DRAFT:
            _md(skeleton_slot_html(_sid, _title, _T.MARKET_SKELETON_REASON))
    onebrain = next((s for s in vm.context.sections if s.section_id == ONEBRAIN_SECTION_ID and s.level == "L1"), None)
    if onebrain is not None:
        _md(f'<div class="ui2-m-onebrain" data-ui2-l1="onebrain">{section_l1_html(onebrain)}</div>')
    render_sections(vm, skip={ONEBRAIN_SECTION_ID} if onebrain is not None else frozenset())

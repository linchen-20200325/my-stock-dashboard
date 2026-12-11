"""target 頁 view：只渲染 PageVM。

雙模式（Freeze §3／§16.2）：頂部 `市場精選｜即時查一檔` 切換，**不得同時完整展開**——
切換只改呈現切片（`PresentationSlice.active_mode`），兩個模式的內容仍都在 `PageVM.context`。
Ad-hoc 查詢＝session-only：本檔只寫 `ui2_` 前綴的純 UI 狀態（模式）；⛔ 持股／觀察／候選池／strategy／Sheet。
搜尋框與搜尋 CTA 在 Preview 為 disabled（⛔ 真查詢／real-data fetch）。
"""
from __future__ import annotations

import streamlit as st

from html import escape
from typing import NamedTuple

from shared.ui2_contract.local_lookup_request import (
    FINMIND_FALLBACK_OUTCOME, FINMIND_OUTCOME_CREDENTIAL_MISSING, FINMIND_OUTCOME_ERROR, FINMIND_OUTCOME_INVALID_DATA,
    FINMIND_OUTCOME_NO_DATA, FINMIND_OUTCOME_REFUSED, FINMIND_OUTCOME_REJECTED, FINMIND_OUTCOME_SHAPE, FINMIND_OUTCOME_TRANSIENT,
    OP_FINMIND_QUERY, OP_LIST, OP_QUERY, REASON_BAD_REQUEST, REASON_FILE_INVALID, REASON_FILE_NOT_REGULAR,
    REASON_FILE_TOO_LARGE, REASON_FILE_UNREADABLE, REASON_NO_REQUEST_CONTEXT, REASON_PARSE_FAILED, SOURCE_KIND_FINMIND_ACCOUNT,
    LocalLookupRequest, LocalLookupResponse, LocalProof, build_local_proof,
)
from shared.ui2_contract.local_lookup_result import (
    TEXT_FINMIND_CREDENTIAL_MISSING, TEXT_FINMIND_INVALID_DATA, TEXT_FINMIND_MODE_NOTE, TEXT_FINMIND_NO_DATA,
    TEXT_FINMIND_QUERY_UNSUCCESSFUL_CHIP, TEXT_FINMIND_REFUSED, TEXT_FINMIND_REJECTED, TEXT_FINMIND_RESULT_NOTE,
    TEXT_FINMIND_TRANSIENT, TEXT_FINMIND_UNAVAILABLE, TEXT_LOCAL_FAILED_CHIP, TEXT_LOCAL_FAILED_NOTICE, TEXT_LOCAL_FILE_LABEL,
    TEXT_LOCAL_NO_FILES, TEXT_LOCAL_UNAVAILABLE,
)
from shared.ui2_contract.models import PageVM
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP
from shared.ui2_contract.quote_view import QuoteView, QuoteViewState, build_quote_view
from shared.ui2_contract.return_keep import valid_lookup_text, valid_mode
from shared.ui2_contract.target_selection import parse_ticker_input
from shared.ui2_contract.text import LK_RESEARCH_POINTER, LOOKUP_INPUT_LABEL, LOOKUP_SUBMIT_LABEL
from shared.ui2_contract.tones import ChipTone
from src.services.ui2.real_canonical import exception_code
from src.ui2.components.html import (
    LOOKUP_P1_STATES, chip_html, local_lookup_result_html, lookup_result_html, lookup_status_html, search_html,
    target_first_screen_html,
)
from src.ui2.views._page import BOTTOM_SLOT_SECTION_ID, _md, render_cards, render_page_bottom_slot, render_sections, render_title

#: 查一檔「研究解釋」指標句開關（**預設關**＝輸出與 main 逐位元相同）。開啟後，🔎 查一檔模式有結果（本機結果／已查詢）時，在結果與頁底 OneBrain 槽之間
#: 多畫一行指標句（`text.LK_RESEARCH_POINTER`，GPT 定稿）。⛔ 不新增 🤖 區塊／AI caller／跳轉；lk_f3 仍是 not_provided、不入 SHOWN_FOLDS（T26／M31）。
LK_RESEARCH_POINTER_DRAFT: bool = False
KEY_TARGET_MODE = "ui2_target_mode"       # 純 UI 狀態（目前展開的模式）
KEY_TARGET_MODE_BOX = "ui2_target_mode_box"   # container key（CSS／量測錨點；非 session_state）
# ── 股票代號輸入（B-UI2-LOOKUP-P1-INPUT-1；功能開關預設關，開關由 app_ui2.py 讀取後以參數注入，本檔不讀 secrets／環境）──
KEY_LOOKUP_FORM = "ui2_lookup_form"           # st.form key（非 session_state）
KEY_LOOKUP_TEXT = "ui2_lookup_text"           # text_input widget（字串）
KEY_LOOKUP_STATE = "ui2_lookup_state"         # 只存安全枚舉字串（QuoteViewState.value）；⛔ 物件
KEY_LOOKUP_SYMBOL = "ui2_lookup_symbol"       # 只存已解析代號字串（無效／空＝""）
# ── 本機日K檔查詢（M2；僅 `render_with_local_lookup`；L6 以參數注入 callable，本檔不 import L1／L2／L3）──
KEY_LOCAL_FILE = "ui2_local_file"             # selectbox（只存 basename 字串；選項來自注入 callable 的 list 回應）
KEY_LOCAL_QUERIED = "ui2_local_queried"       # "1"＝最近一次提交有效（只是旗標字串；⛔ 不存 vm／資料／檔案內容）
KEY_LOCAL_SUBMITTED_FILE = "ui2_local_submitted_file"   # 已送出的檔名（basename 字串）；重查前須仍等於目前選單且在最新清單內


#: R7-RETURN-FILTER：客戶核准的具名鍵（與 `shared/ui2_contract/return_keep.py` 同值，測試釘相等；G9 要求本檔自有頂層常數）。
KEY_KEEP_TARGET_MODE = "ui2_keep_target_mode"
KEY_KEEP_LOOKUP_TEXT = "ui2_keep_lookup_text"
_MODE_IDS = (MODE_CURATED, MODE_LOOKUP)


def kept_target_mode() -> str | None:
    """R7-RETURN-FILTER：離頁再回時的標的模式初值＝session 內保留值（必經模式枚舉驗證；不合法／沒有＝None＝走預設）。"""
    return valid_mode(st.session_state.get(KEY_KEEP_TARGET_MODE), _MODE_IDS)


def _remember_target_mode() -> None:
    """`on_change`：使用者改選模式時，把**已驗證**的值寫進保留鍵（不合法＝不寫）。"""
    picked = valid_mode(st.session_state.get(KEY_TARGET_MODE), _MODE_IDS)
    if picked is not None:
        st.session_state[KEY_KEEP_TARGET_MODE] = picked


def kept_lookup_text() -> str:
    """R7-RETURN-FILTER：輸入框初值＝上一次**已提交且驗證通過**的查詢文字（必經代號格式驗證；沒有／不合法＝空字串＝與原預設相同）。"""
    return valid_lookup_text(st.session_state.get(KEY_KEEP_LOOKUP_TEXT)) or ""


def _remember_lookup_text(view: QuoteView) -> None:
    """提交處理段寫回（form 內 widget 不可掛 `on_change`）：只存**驗證通過**的正規化代號；無效提交＝不動保留值。"""
    kept = valid_lookup_text(view.symbol)
    if kept is not None:
        st.session_state[KEY_KEEP_LOOKUP_TEXT] = kept


def _forget_stale_query_on_entry() -> None:
    """剛進頁（輸入框 widget 尚未建立＝離頁後 Streamlit 已丟掉其狀態）時，清掉上一輪留下的「提交結局」殘留：
    ①「最近一次提交有效」旗標——輸入框現在帶回保留文字，旗標若仍在會讓舊查詢在沒有使用者動作下自動重跑（違反零自動取數）；
    ② 提交狀態與已解析代號——無效提交留下的「代號無效」提示不得在返回後與帶回的上一個有效文字並列（誤導）。結果／提示永不保留。"""
    if KEY_LOOKUP_TEXT in st.session_state:
        return
    if st.session_state.get(KEY_LOCAL_QUERIED) == "1":
        st.session_state[KEY_LOCAL_QUERIED] = ""
    if st.session_state.get(KEY_LOOKUP_STATE, QuoteViewState.NOT_LOADED.value) != QuoteViewState.NOT_LOADED.value:
        st.session_state[KEY_LOOKUP_STATE] = QuoteViewState.NOT_LOADED.value
    if st.session_state.get(KEY_LOOKUP_SYMBOL):
        st.session_state[KEY_LOOKUP_SYMBOL] = ""


def lookup_submission_view(raw: object) -> QuoteView:
    """提交時的唯一處理：驗證代號 → 畫面狀態。P1 無資料（loaded=False）⇒ 只會得到 SELECTION_INVALID 或 NOT_LOADED。"""
    return build_quote_view(parse_ticker_input(raw), loaded=False, fetch_error=None, close=None,
                            trade_date=None, fetched_at=None, source=None, is_stale=False)


def _render_lookup_input(placeholder: str) -> None:
    """頂端輸入元件：st.form（僅在 submit 時處理一次）。⛔ 取數／持股／Sheet；『加入觀察』維持 disabled（在結果區，未動）。"""
    _forget_stale_query_on_entry()
    with st.form(KEY_LOOKUP_FORM, border=False):
        raw = st.text_input(LOOKUP_INPUT_LABEL, key=KEY_LOOKUP_TEXT, placeholder=placeholder,
                            label_visibility="collapsed", value=kept_lookup_text())
        submitted = st.form_submit_button(LOOKUP_SUBMIT_LABEL)
    if submitted:                                   # 未提交＝不驗證、不呼叫 parse
        view = lookup_submission_view(raw)
        _remember_lookup_text(view)
        st.session_state[KEY_LOOKUP_STATE] = view.state.value
        st.session_state[KEY_LOOKUP_SYMBOL] = view.symbol or ""
    try:
        state = QuoteViewState(st.session_state.get(KEY_LOOKUP_STATE, QuoteViewState.NOT_LOADED.value))
    except ValueError:
        state = QuoteViewState.NOT_LOADED
    if state not in LOOKUP_P1_STATES:
        state = QuoteViewState.NOT_LOADED
    _md(lookup_status_html(state, st.session_state.get(KEY_LOOKUP_SYMBOL) or None))


# ════════════════════════════════════════════════════════════════════
# 本機日K檔查詢：L5 邊界（P-M2j §三）。全是小純函式／極薄 Streamlit 讀取，便於單測。
# ⛔ 零檔案系統動作：任何拒絕都發生在呼叫注入的 callable 之前；⛔ 不輸出例外原文／路徑／檔名以外內容。
# ════════════════════════════════════════════════════════════════════
#: 邊界拒絕或 L3 失敗時，顯示為紅色「讀取失敗」的原因碼（系統真的讀不到／檔案本身有問題）；其餘一律灰色「無法使用」。
LOCAL_FAILED_CODES = frozenset({REASON_FILE_INVALID, REASON_FILE_NOT_REGULAR, REASON_FILE_TOO_LARGE,
                                REASON_FILE_UNREADABLE, REASON_PARSE_FAILED})


def derive_local_proof(raw_headers: object, bind_address: object) -> tuple[LocalProof | None, str | None]:
    """由 `st.context.headers`（原始物件）與 `server.address` 取 `LocalProof`；失敗回 `(None, reason_code)`（⛔ 呼叫 L3）。

    - 無 `get_all`（含 None、一般 dict）→ `no_request_context`；
    - `get_all("host")` 筆數：0 → `no_request_context`；≥2 → `bad_request`（StreamlitHeaders 同名多值只回第一個，故必須先數）；
    - 單一 Host 值＋其餘標頭的第一個值組成 mapping，交 `build_local_proof`；ValueError／TypeError → `bad_request`。
    ⛔ 本函式不判斷是否本機（那是 L3 的事）。"""
    get_all = getattr(raw_headers, "get_all", None)
    if not callable(get_all):
        return None, REASON_NO_REQUEST_CONTEXT
    try:
        hosts = get_all("host")
    except Exception:  # noqa: BLE001 — 取不到＝無法證明；固定碼
        return None, REASON_BAD_REQUEST
    if not isinstance(hosts, list):            # 真 StreamlitHeaders.get_all 只回 list；tuple／str／None／generator 一律「不可證」→ 拒絕
        return None, REASON_BAD_REQUEST
    if len(hosts) == 0:
        return None, REASON_NO_REQUEST_CONTEXT
    if len(hosts) != 1 or not isinstance(hosts[0], str):
        return None, REASON_BAD_REQUEST
    try:
        mapping = {"host": hosts[0]}
        for k in raw_headers:                                   # type: ignore[attr-defined]
            if isinstance(k, str) and k.strip().lower() != "host":
                mapping[k] = raw_headers[k]                     # type: ignore[index]
        return build_local_proof(bind_address, mapping), None
    except (ValueError, TypeError):
        return None, REASON_BAD_REQUEST
    except Exception:  # noqa: BLE001 — 其他任何讀取失敗亦不洩漏
        return None, REASON_BAD_REQUEST


def _read_proof() -> tuple[LocalProof | None, str | None]:
    """極薄的 Streamlit 讀取（取不到＝None，不 raise；L5 不讀環境／secrets）。"""
    try:
        raw = st.context.headers
    except Exception:  # noqa: BLE001
        raw = None
    try:
        bind = st.get_option("server.address")
    except Exception:  # noqa: BLE001
        bind = None
    return derive_local_proof(raw, bind)


def _fail_response(op: str, code: str) -> LocalLookupResponse:
    return LocalLookupResponse(op=op, ok=False, reason_code=code)


def call_local(local_lookup, op: str, *, symbol: str | None = None, filename: str | None = None) -> LocalLookupResponse:
    """**唯一**呼叫注入 callable 的位置（list／query 都經這裡；測試以 AST 鎖定本檔只有一個對 `local_lookup` 的呼叫）。

    每次呼叫都：① 重新取證據（`derive_local_proof`；拒絕＝固定碼，⛔ 不呼叫 callable、零檔案系統動作）→ ② 建 `LocalLookupRequest`
    （ValueError／TypeError → `bad_request`）→ ③ 以 `try/except Exception` 呼叫 callable（任何例外 → 固定碼 `file_unreadable`，
    只 log 例外類別名；⛔ 訊息、⛔ 顯示）→ ④ 回傳型別／op 不符 → 同一固定碼。"""
    proof, code = _read_proof()
    if proof is None:
        return _fail_response(op, code or REASON_BAD_REQUEST)
    try:
        request = LocalLookupRequest(op=op, proof=proof, symbol=symbol, filename=filename)
    except (ValueError, TypeError):
        return _fail_response(op, REASON_BAD_REQUEST)
    try:
        resp = local_lookup(request)
    except Exception as e:  # noqa: BLE001 — 本邊界唯一的寬例外；固定分類
        print(f"[ui2.local_lookup] failed: {exception_code(e)}")
        return _fail_response(op, REASON_FILE_UNREADABLE)
    if not isinstance(resp, LocalLookupResponse) or resp.op != op:
        print("[ui2.local_lookup] failed: bad_response")
        return _fail_response(op, REASON_FILE_UNREADABLE)
    return resp


def _finmind_unexpected_response(op: str) -> LocalLookupResponse:
    """FinMind 模式「callable 擲例外／回傳型別或 op 不符」的固定回應：L0 細分碼 `fetch_error`（粗碼與 vm 依 L0 `FINMIND_OUTCOME_SHAPE`，不在本檔重寫對映）。
    `op` 由 `call_finmind` 傳入（`OP_FINMIND_QUERY` 的唯一使用處仍是 `call_finmind`）。"""
    reason, _has_vm = FINMIND_OUTCOME_SHAPE[FINMIND_FALLBACK_OUTCOME]
    return LocalLookupResponse(op=op, ok=False, reason_code=reason, finmind_outcome=FINMIND_FALLBACK_OUTCOME)


def call_finmind(local_lookup, symbol: str) -> LocalLookupResponse:
    """**FinMind 模式唯一**呼叫注入 callable 的位置（與 `call_local` 分開；不重用它；本檔對 `local_lookup` 的直接呼叫恰兩處：這裡與 `call_local`）。
    只由 `_render_finmind_block` 在「使用者明示提交」的那一輪呼叫，**每次提交至多呼叫一次**；其他任何 rerun 零呼叫（測試以 AST＋AppTest 計次鎖定）。

    ① 重新取證據（`derive_local_proof`；拒絕＝固定碼，⛔ 呼叫 callable）→ ② 建 `finmind_query` 請求（symbol 必填、無 filename；ValueError／TypeError → `bad_request`）
    → ③ `try/except Exception` 呼叫 callable（任何例外 → L0 固定細分碼 `FINMIND_FALLBACK_OUTCOME`（＝`fetch_error`，未知／非預期）＝沿既有紅卡「讀取失敗」、不猜原因、不加句；只 log 例外類別名；⛔ 訊息、⛔ 顯示）
    → ④ 回傳型別／op 不符 → 同一固定細分碼。⚠️ 失敗碼只能用 finmind_query 允許的集合（L0 驗證；`file_*` 在此 op 是 ValueError），故不沿用 `call_local` 的 `file_unreadable`；
    也**不**把細分結果餵回 `call_local`（該路徑會變成假 `file_unreadable`／虛擬檔名）。
    ⛔ 不存回傳值（不進 session／cache／檔）；呼叫端只在本輪畫出。"""
    op = OP_FINMIND_QUERY
    proof, code = _read_proof()
    if proof is None:
        return _fail_response(op, code or REASON_BAD_REQUEST)
    try:
        request = LocalLookupRequest(op=op, proof=proof, symbol=symbol)
    except (ValueError, TypeError):
        return _fail_response(op, REASON_BAD_REQUEST)
    try:
        resp = local_lookup(request)
    except Exception as e:  # noqa: BLE001 — 本邊界的寬例外；固定分類，不帶任何原文（也不含憑證）
        print(f"[ui2.local_lookup] failed: {exception_code(e)}")
        return _finmind_unexpected_response(op)
    if not isinstance(resp, LocalLookupResponse) or resp.op != op:
        print("[ui2.local_lookup] failed: bad_response")
        return _finmind_unexpected_response(op)
    return resp


def local_notice_html(code: str) -> str:
    """失敗／拒絕的固定畫面：`FAILED_CODES`＝紅「讀取失敗」（沿用 `quote_view` 文案）；其餘＝灰單一句（不洩漏哪個檢查失敗）。"""
    if code in LOCAL_FAILED_CODES:
        chip = chip_html(TEXT_LOCAL_FAILED_CHIP, ChipTone.DANGER)
        detail = f'<span class="ui2-row__detail">{escape(TEXT_LOCAL_FAILED_NOTICE)}</span>'
    else:
        chip, detail = chip_html(TEXT_LOCAL_UNAVAILABLE, ChipTone.NEUTRAL_INFO), ""
    return (f'<div class="ui2-ll" data-ui2-l1="local_lookup_notice"><div class="ui2-ll__status">{chip} {detail}</div></div>')


def local_response_html(resp: LocalLookupResponse) -> str:
    """查詢回應 → HTML：有 vm（成功或 parse_failed 的缺值態）畫結果；否則依固定碼畫失敗／拒絕。"""
    if resp.vm is not None:
        return local_lookup_result_html(resp.vm)
    return local_notice_html(resp.reason_code or REASON_BAD_REQUEST)


def finmind_note_html(text: str, kind: str) -> str:
    """FinMind 模式的灰色說明小字（F1 模式說明／F3 空表說明／F8 結果附註）：沿用既有 `.ui2-ll__note`（小字、淡色；⛔ 紅／琥珀）。"""
    return f'<div class="ui2-ll__note" data-ui2-finmind-note="{escape(kind)}">{escape(text)}</div>'


def _finmind_notice_html(chip: str, state: str, detail: str = "") -> str:
    """FinMind 模式的固定提示卡（`state` 只是畫面分類標籤，⛔ 不是 L0 原因碼——失敗畫面不得印出任何固定原因碼）。"""
    tail = f' <span class="ui2-row__detail">{escape(detail)}</span>' if detail else ""
    return (f'<div class="ui2-ll" data-ui2-l1="local_lookup_notice" data-ui2-finmind-state="{escape(state)}">'
            f'<div class="ui2-ll__status">{chip}{tail}</div></div>')


def finmind_response_html(resp: LocalLookupResponse) -> str:
    """FinMind 查詢回應 → 本輪結果 HTML（#1199 R23.138 分態；灰≠琥珀≠紅分離，v3 §02）。每個出口都附 F8（結果只在本次顯示）。

    **只依 L0 的封閉細分碼 `resp.finmind_outcome` 選字樣**（不看自由字串、不用原因碼推測；`finmind_outcome` 為 None 的失敗一律灰「FinMind 查詢功能目前無法使用」）：
    ok＋vm → 結果卡；`no_data`／`invalid_data`（皆帶缺值 vm）→ 琥珀「資料未備（非 0）」卡＋各自一句說明（⛔ 請稍後再試、⛔ 盲重試）；
    `credential_missing` → 灰＋F2（⛔ 畫成「未啟用」）；`rejected`／`refused` → **琥珀 WARNING chip「查詢未成功」**＋各自一句（拒絕與未送出分述；與 `no_data`／`invalid_data` 的「資料未備」chip 可分）；
    `transient` → 紅「讀取失敗」＋F5；`fetch_error`（未知／非預期）→ 沿既有紅卡（不猜原因、不加句）。
    ⛔ 回顯遠端訊息／token／URL／例外原文／原因碼（回應物件本來就不帶）；⛔ 出現「日K檔」字樣。"""
    note = finmind_note_html(TEXT_FINMIND_RESULT_NOTE, "result")
    outcome = resp.finmind_outcome
    if resp.ok and resp.vm is not None:
        return local_lookup_result_html(resp.vm) + note
    if resp.vm is not None and outcome in (FINMIND_OUTCOME_NO_DATA, FINMIND_OUTCOME_INVALID_DATA):
        text, kind = ((TEXT_FINMIND_NO_DATA, "no_data") if outcome == FINMIND_OUTCOME_NO_DATA else (TEXT_FINMIND_INVALID_DATA, "invalid_data"))
        return local_lookup_result_html(resp.vm) + finmind_note_html(text, kind) + note
    if resp.ok or resp.vm is not None:                # 不合形狀（成功卻無 vm／未知缺值回應）：fail-safe 灰
        outcome = None
    if outcome == FINMIND_OUTCOME_CREDENTIAL_MISSING:
        body = _finmind_notice_html(chip_html(TEXT_FINMIND_CREDENTIAL_MISSING, ChipTone.NEUTRAL_INFO), "no_credential")
    elif outcome == FINMIND_OUTCOME_REFUSED:
        body = _finmind_notice_html(chip_html(TEXT_FINMIND_QUERY_UNSUCCESSFUL_CHIP, ChipTone.WARNING), "refused", TEXT_FINMIND_REFUSED)
    elif outcome == FINMIND_OUTCOME_REJECTED:
        body = _finmind_notice_html(chip_html(TEXT_FINMIND_QUERY_UNSUCCESSFUL_CHIP, ChipTone.WARNING), "rejected", TEXT_FINMIND_REJECTED)
    elif outcome == FINMIND_OUTCOME_TRANSIENT:
        body = _finmind_notice_html(chip_html(TEXT_LOCAL_FAILED_CHIP, ChipTone.DANGER), "transient", TEXT_FINMIND_TRANSIENT)
    elif outcome == FINMIND_OUTCOME_ERROR:
        body = _finmind_notice_html(chip_html(TEXT_LOCAL_FAILED_CHIP, ChipTone.DANGER), "unexpected", TEXT_LOCAL_FAILED_NOTICE)
    else:       # 沒有細分碼（not_enabled／bind／host／proxy／hosted／bad_request…）或未知：一律灰單句（不洩漏原因；⛔ 紅、⛔ 日K檔）
        body = _finmind_notice_html(chip_html(TEXT_FINMIND_UNAVAILABLE, ChipTone.NEUTRAL_INFO), "unavailable")
    return body + note


class LocalOutcome(NamedTuple):
    """`_render_local_block` 的結果：`html`＝要畫在結果區的 HTML（無則 None）；`replaces_lookup`＝結果區不得再畫舊查詢區；
    `query_shown`＝本次渲染確實執行並顯示了查詢（成功、缺值或失敗皆算）→ 查詢摘要卡不再渲染（其「尚未開放」字樣與結果矛盾）。"""
    html: str | None
    replaces_lookup: bool
    query_shown: bool


def _render_finmind_block(placeholder: str, local_lookup) -> LocalOutcome:
    """本機 FinMind 帳號查詢（#1199 R23.136／R23.137；事件式單次取數）：代號輸入＋送出鈕（st.form）。

    **只有使用者按下送出鈕的那一輪**才呼叫 `call_finmind`（至多一次）；其他任何 rerun（切模式／切頁／其他 widget）`submitted` 為 False＝**零呼叫**。
    結果只在該提交輪畫出：⛔ 不存 session（本函式不寫任何 `session_state`；唯一的狀態是 form 內 text_input 自己的 widget 值）、⛔ cache、⛔ 持久化；
    下一次互動後結果消失，畫面以 F8 如實說明。代號不合法＝灰字、零呼叫。
    **不沿用** CSV 路徑「已送出代號等於目前代號就每次 rerun 重查」的行為（那在此會變成每次 rerun 都連網取數）。"""
    with st.form(KEY_LOOKUP_FORM, border=False):
        raw = st.text_input(LOOKUP_INPUT_LABEL, key=KEY_LOOKUP_TEXT, placeholder=placeholder,
                            label_visibility="collapsed")
        submitted = st.form_submit_button(LOOKUP_SUBMIT_LABEL)
    _md(finmind_note_html(TEXT_FINMIND_MODE_NOTE, "mode"))                          # F1（灰）
    view = lookup_submission_view(raw) if submitted else None
    if view is None or not view.symbol:                                             # 未提交（尚未查詢）或代號無效：灰色狀態列，零呼叫
        _md(lookup_status_html(view.state if view is not None else QuoteViewState.NOT_LOADED, None))
        return LocalOutcome(None, False, False)
    return LocalOutcome(finmind_response_html(call_finmind(local_lookup, view.symbol)), True, True)


def _render_local_block(placeholder: str, local_lookup, *, show_result: bool, search=None) -> LocalOutcome:
    """代號輸入＋本機日K檔選擇（同一個 form）。

    session_state 只寫 `ui2_` 前綴常數 key、值為 str；⛔ 存 vm／資料。每次渲染都重新 list（受控目錄可能變動）。
    **已送出的查詢只有在「已送出的（代號、檔名）仍等於目前輸入框與選單、且檔名仍在最新清單內」時才重查並顯示**；
    否則清掉查詢旗標（不顯示舊結果）——涵蓋：檔案消失（選單回預設）、切頁再回來（widget 狀態被清空）、換代號。
    清單不可用／空 → 退回原代號輸入，並在兩個模式都顯示固定灰字說明（不洩漏原因碼）。"""
    listing = call_local(local_lookup, OP_LIST)
    if listing.ok and listing.source_kind == SOURCE_KIND_FINMIND_ACCOUNT:      # R23.137 模式探知：FinMind 帳號模式（無資料、無網路）→ 另一條路徑；CSV 路徑逐字不變
        if not show_result:                                                      # 「市場精選」模式：維持原 disabled 搜尋框（與旗標關相同；此模式不取數、不畫表單）
            if search is not None:
                _md(search_html(search))
            return LocalOutcome(None, False, False)
        return _render_finmind_block(placeholder, local_lookup)
    if not listing.ok and listing.source_kind == SOURCE_KIND_FINMIND_ACCOUNT:  # R23.138 G1：FinMind 旗標下的 list 失敗（託管／loopback／proxy／無 request context／旗標衝突…）：灰「FinMind 查詢功能目前無法使用」（⛔ 日K檔字樣、⛔ 原因碼）
        _render_lookup_input(placeholder)
        _md(_finmind_notice_html(chip_html(TEXT_FINMIND_UNAVAILABLE, ChipTone.NEUTRAL_INFO), "unavailable"))
        return LocalOutcome(None, True, False)
    names = listing.filenames if listing.ok else ()
    if not listing.ok or not names:
        _render_lookup_input(placeholder)
        _md(local_notice_html(listing.reason_code or REASON_BAD_REQUEST) if not listing.ok else local_notice_html_no_files())
        return LocalOutcome(None, True, False)
    if st.session_state.get(KEY_LOCAL_FILE) not in names:        # 檔案被移走／竄改：fail closed 回預設
        st.session_state.pop(KEY_LOCAL_FILE, None)
    _forget_stale_query_on_entry()
    with st.form(KEY_LOOKUP_FORM, border=False):
        raw = st.text_input(LOOKUP_INPUT_LABEL, key=KEY_LOOKUP_TEXT, placeholder=placeholder,
                            label_visibility="collapsed", value=kept_lookup_text())
        picked = st.selectbox(TEXT_LOCAL_FILE_LABEL, list(names), key=KEY_LOCAL_FILE)
        submitted = st.form_submit_button(LOOKUP_SUBMIT_LABEL)
    if submitted:
        view = lookup_submission_view(raw)
        _remember_lookup_text(view)
        st.session_state[KEY_LOOKUP_STATE] = view.state.value
        st.session_state[KEY_LOOKUP_SYMBOL] = view.symbol or ""
        st.session_state[KEY_LOCAL_SUBMITTED_FILE] = picked if isinstance(picked, str) else ""
        st.session_state[KEY_LOCAL_QUERIED] = "1" if view.symbol else ""
    current_symbol = parse_ticker_input(raw).symbol or ""
    symbol = st.session_state.get(KEY_LOOKUP_SYMBOL) or ""
    submitted_file = st.session_state.get(KEY_LOCAL_SUBMITTED_FILE) or ""
    if st.session_state.get(KEY_LOCAL_QUERIED) == "1":
        if symbol and symbol == current_symbol and submitted_file and submitted_file == picked and picked in names:
            if not show_result:
                return LocalOutcome(None, False, False)
            html = local_response_html(call_local(local_lookup, OP_QUERY, symbol=symbol, filename=submitted_file))
            return LocalOutcome(html, True, True)
        st.session_state[KEY_LOCAL_QUERIED] = ""                  # 輸入已與送出時不同／檔案消失／重新進頁：不顯示舊結果
    try:
        state = QuoteViewState(st.session_state.get(KEY_LOOKUP_STATE, QuoteViewState.NOT_LOADED.value))
    except ValueError:
        state = QuoteViewState.NOT_LOADED
    if state not in LOOKUP_P1_STATES:
        state = QuoteViewState.NOT_LOADED
    _md(lookup_status_html(state, current_symbol or None))
    return LocalOutcome(None, False, False)


def local_notice_html_no_files() -> str:
    chip = chip_html(TEXT_LOCAL_NO_FILES, ChipTone.NEUTRAL_INFO)
    return f'<div class="ui2-ll" data-ui2-l1="local_lookup_notice"><div class="ui2-ll__status">{chip}</div></div>'


def render(vm: PageVM) -> None:
    """現行標的頁（簽名維持 `render(vm)`；功能開關關閉時唯一入口，輸出與改動前逐元素相同）。"""
    _render(vm, lookup_input=False)


def render_with_lookup(vm: PageVM) -> None:
    """股票代號輸入元件的獨立入口（⛔ 不經 `VIEWS`）：頂端以股票代號輸入元件取代 disabled searchbox。
    **Q2（R23.146 方案 i）起 `shell/app.py` 不再於「單獨旗標」時呼叫它**（單獨旗標會多出可按、卻不取數的「查詢」，是預覽驗收的最大誤導點）；
    輸入框與「查詢」鈕只在 `local_lookup` 注入的本機取數模式才出現（`render_with_local_lookup`）。本入口保留作該輸入元件的直接入口（測試以此驗證元件行為）。"""
    _render(vm, lookup_input=True)


def render_with_local_lookup(vm: PageVM, local_lookup) -> None:
    """本機日K檔查詢的獨立入口（由 `shell/app.py` 在 `local_lookup is not None` 時改呼叫；⛔ 不經 `VIEWS`）。
    `local_lookup`＝L6 注入的 callable（接 `LocalLookupRequest`、回 `LocalLookupResponse`）；L5 不 import L1／L2／L3。"""
    _render(vm, lookup_input=True, local_lookup=local_lookup)


def _render(vm: PageVM, *, lookup_input: bool, local_lookup=None) -> None:
    t = vm.context.target
    assert t is not None, "target 頁 VM 缺 TargetVM"
    mode = vm.slice.active_mode or t.default_mode
    labels = {m.mode_id: m.label for m in t.modes}
    render_title(vm, mode=mode)
    # ① 模式切換（W-3：兩模式都外露搜尋框；膠囊式 radio，與導覽同一套 DOM 無關 CSS 技巧）
    with st.container(key=KEY_TARGET_MODE_BOX):
        mode_ids = [m.mode_id for m in t.modes]
        kept_mode = kept_target_mode()
        st.radio("模式", mode_ids, key=KEY_TARGET_MODE, horizontal=True,
                 format_func=lambda m: labels[m], label_visibility="collapsed",
                 index=mode_ids.index(kept_mode) if kept_mode in mode_ids else 0, on_change=_remember_target_mode)
    # ② 搜尋框＋搜尋 CTA（兩模式都在）。lookup_input 預設關＝與原路徑逐字相同；開＝頂端輸入元件取代 disabled searchbox。
    local = LocalOutcome(None, False, False)
    if local_lookup is not None:
        local = _render_local_block(t.search.placeholder, local_lookup, show_result=(mode == MODE_LOOKUP), search=t.search)
    elif lookup_input:
        _render_lookup_input(t.search.placeholder)
    else:
        _md(search_html(t.search))
    # ③ 查詢摘要＋W-4 市場 context 一行＋②③（依模式取摘要；context 不變）
    summary = t.lookup.summary if mode == MODE_LOOKUP else vm.context.first_screen.current_state
    if local.query_shown:       # 本機查詢已執行：結果區（線框 R23.50）沒有「查詢摘要」卡，不渲染其「尚未開放」字樣
        _md(target_first_screen_html(vm.context.first_screen, summary, show_summary=False))
    else:
        _md(target_first_screen_html(vm.context.first_screen, summary))
    # ④ 只展開目前模式
    if mode == MODE_CURATED:
        render_cards(vm, content_mode=MODE_CURATED)
        render_sections(vm, mode=MODE_CURATED, skip={BOTTOM_SLOT_SECTION_ID})
    elif local.html is not None:
        _md(local.html)                                     # 本機查詢結果／固定失敗畫面（取代舊結果區）
    elif local.replaces_lookup:
        pass                                                # 本機入口被拒絕／無檔：灰字說明已畫在輸入框下方，不再畫舊結果區
    else:
        _md(lookup_result_html(t.lookup))
        if t.lookup.queried:
            render_sections(vm, mode=MODE_LOOKUP, extra=t.lookup.sections, skip={BOTTOM_SLOT_SECTION_ID})
    if LK_RESEARCH_POINTER_DRAFT and mode == MODE_LOOKUP and (local.html is not None or (not local.replaces_lookup and t.lookup.queried)):
        _md(f'<div class="ui2-ll__note" data-ll-pointer="research">{escape(LK_RESEARCH_POINTER)}</div>')   # 指標句：只指向頁底單一 OneBrain 槽
    render_page_bottom_slot(vm)      # R6-UI-S3：頁底單一 OneBrain 槽（兩模式共用；內容原樣）

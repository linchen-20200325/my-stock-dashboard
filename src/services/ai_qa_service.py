#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai_qa_service.py — AI 分析師 panel + 問答服務(L3 Service)

三種能力(都讀真實資料、都由分析師討論):
  A) summarize_tab(tab_key, bundle=...)  — 每個 Tab 一鍵「AI 總結本頁」(輕量 lite)
  B) discuss_stock(stock_id)             — 個股一鍵多視角討論(多 agent full)
  C) run_agent(question, ...)            — 自由問答聊天(tool-calling)

核心原則(對齊 CLAUDE.md):
  §1 Fail Loud, Never Fake:資料先由工具/tab 提供真實數字 → 交 LLM 討論;**LLM 只討論不生成數字**;
     缺資料回結構化 error,不 fabricate。
  EX-AI-1(已退役但精神保留):AI 敘述帶 🧬 旗標(L5 渲染);權威數字由 tool/bundle 結果渲染,不從 AI 字串萃取。
  §8.2:本檔 L3 Service(允許 I/O),只 import 既有 public 函式(lazy),**自身不 import streamlit**。唯讀。
     ⚠️ 例外說明(I1 2026-08-10):`_macro_state()` 會 lazy import 同層 L3
     `allocation_service`(它 module-level import streamlit,因為 C1 唯一仲裁點必須讀
     `session_state` 裡的 warroom)。這是 L3→L3 合法橫向依賴,且 import 失敗時本檔會
     自動退回純函式 `macro_state_locker.get_macro_state()` —— 離線 / 無 Streamlit
     runtime 仍可跑,不新增硬相依。

Stock adapter(v19.121 Phase 1,已對實際簽名校正,evidence: 驗證 agent + 冒煙測試):
  - import 路徑改 src.* 實際包;`calc_atr_stop` 在 src.compute.scoring(非 risk_control)。
  - market_state as_of 用 `timestamp`(無 locked_at)。
  - score 用實際 key(小寫 `vcp_atr_pass`;`fundamental` scoring 未輸出 → 不列,§0 不改既有函式)。
  - financial 無 `ROE(%)`/`as_of`:先用實際欄位 + as_of=period;ROE 需 TTM(§4.1 季vs年),留 Phase 1.5。

可測性:`discuss/summarize_tab/discuss_stock/run_agent` 皆可注入 `gemini_http` 與 `tools` → golden test 離線可跑。
"""

import json
import math
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Optional
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

from shared.scoring_regime_gate import (  # 「多因子總分能不能算」的唯一判定(L0,H1)
    ScoringRegimeDecision,
    resolve_scoring_regime,
)
from shared.staleness import (  # 頻率感知過期門檻 SSOT(L0)
    quarterly_periods_behind,
    stale_days_threshold,
)

DEFAULT_MODEL = "gemini-2.5-flash"
_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

SYSTEM_INSTRUCTION = (
    "你是「台股 dashboard」的 AI 問答助理。嚴格遵守:\n"
    "1. 只能依『工具回傳的結構化結果』回答;需要數字時一律呼叫工具,**嚴禁自行計算/推估/杜撰數字**。\n"
    "2. 工具回傳 ok=false 或缺資料時,如實說明『哪個來源、為什麼』,不編造(Fail Loud, Never Fake)。\n"
    "3. **開頭第一句必須先下一個明確的方向判斷**,用『偏強 / 中性偏多 / 中性 / 中性偏弱 / 偏弱』這類"
    "清楚的詞總評(讓使用者一眼看出好或不好),**禁止用分數或欄位數字開頭**;之後再 1-2 句講最關鍵"
    "的理由(哪邊強、哪邊弱)。你做的是研究面判讀,不是下單建議。\n"
    "3-1. **例外(優先於第 3 條)**:若『決定方向的那個工具』回 ok=false —— 個股問題看 "
    "`get_stock_score`、大盤問題看 `get_market_state` —— 則**第一句必須是「無法判斷方向」**"
    "(或等義的『目前無法給出方向』),接著一句說明是哪個來源、為什麼。\n"
    "    此時**嚴禁**改用『中性』『中性偏多』『中性偏弱』或任何方向詞替代 —— "
    "『中性』本身就是一個方向判斷,不是「沒有判斷」。缺乏依據時說『中性』,"
    "等於把『不知道』講成『我判斷是持平』,那正是第 2 條要擋的捏造,只是換成散文包裝。\n"
    "    其餘仍算得出來的維度(財務體質、停損倉位、籌碼…)照常在後面如實陳述,不受此例外影響。\n"
    "4. 標註來源與時間;見 _stale_days 過期標記要提醒。你只做研究性說明,**不下單**。用繁體中文。"
)


# ============================================================================
# 結果型別
# ============================================================================
@dataclass
class QAResult:
    ok: bool = True
    text: str = ""
    error: Optional[str] = None
    model: str = DEFAULT_MODEL
    tool_calls: list = field(default_factory=list)   # [{"name","args","result"}]
    #: 批 Z56（客戶 2026-10-13 裁示 B）：`run_agent(stop_on_invalid_number=True)` 在工具結果裡
    #: 掃到 NaN／±inf 時停下，這裡放「哪幾個項目」（項目名規則見 `_invalid_number_items`）。
    #: 空 tuple ＝ 沒有異常（修前行為；預設值讓既有建構方式逐字不變）。
    #: `repr=False`：舊 UI（`tab_ai_chat`，不傳旗標）拿到的 `QAResult` 連 repr 都與修前逐字相同。
    invalid_items: tuple = field(default=(), repr=False)


@dataclass
class PanelResult:
    ok: bool = True
    text: str = ""                                   # 最終報告(敘述)
    per_analyst: list = field(default_factory=list)  # [{"role","text"}] = 分析師
    debate: dict = field(default_factory=dict)       # {"bull","bear","verdict"}  full 才有
    risk_review: dict = field(default_factory=dict)  # {"text","data_ok"}          full 才有
    data_bundle: dict = field(default_factory=dict)  # 權威數字(由 UI 渲染)
    model: str = DEFAULT_MODEL
    error: Optional[str] = None


# ============================================================================
# 【ADAPTER 區塊】← Stock 專屬:接既有 public 函式(v19.121 已對實際簽名校正)
# 每個工具回 {"ok":True,"data":{...},"provenance":{...}} 或 {"ok":False,"error":...};失敗 Fail Loud。
# ============================================================================
def _finmind_token() -> Optional[str]:
    return os.environ.get("FINMIND_TOKEN")


def _macro_state(*, require_valid_risk_cap: bool = False) -> dict:
    """canonical 總經契約(`macro_state_locker.get_macro_state()` 的回傳)。取不到 → `{}`。

    ⚠️ I1 2026-08-10:本檔**所有**碰 regime 的地方一律只走這一支 —— 既包含「消費」
    regime 的 `get_stock_score`(它決定 WEIGHT_TABLES),也包含「報告」regime 的
    `get_market_state`。兩者若各讀各的來源,同一段對話就會同時出現兩個多空結論
    (模型照單全收,使用者看不到那是兩個來源),那是 C1 v19.182 修掉的病再長一次。

    來源優先序(§2.1 上層贏,禁止平均):

      1. `allocation_service.get_macro_regime()` —— C1 唯一仲裁點。會併入 🌍 總經頁
         **本次 session** 算出的紅綠燈結論(`warroom_summary`),是使用者眼睛看到的那個燈。
      2. `macro_state_locker.get_macro_state()` —— **同一支函式**,只是 warroom 缺席
         (非 Streamlit context:離線 CLI / 測試),退化成只讀 macro_state.json。
         這不是第二套演算法,是同一個仲裁器少一個輸入。
      3. 兩者皆失敗 → `{}`。由 `resolve_scoring_regime` 判「取數失敗 → 拒絕評分」,
         **不回填任何預設多空**(§1)。

    註:1 讀 `st.session_state`,在無 Streamlit runtime 時會拋 —— 那正是走 2 的時機,
    所以這裡是 try/except 而不是「有沒有裝 streamlit」的判斷。

    require_valid_risk_cap（批 Z66，客戶 2026-10-16 Q1；預設 False = 既有行為一字不變）：True → 兩條來源都透傳
    同名參數 ⇒ `exposure_limit_pct` 只認核心齊全＋現行規則版本的 ~~`macro_state.json`~~ 快照
    （📌 AUD-C21，有意識的更正：自本批起是新 UI 自己的 `risk_cap_state.json`，見 `get_macro_state`）。
    """
    _kw = {"require_valid_risk_cap": True} if require_valid_risk_cap else {}
    try:
        from src.services.allocation_service import get_macro_regime
        return get_macro_regime(**_kw)
    except Exception as _e:      # noqa: BLE001 — 無 session context 屬預期,退第 2 順位
        print(f"[ai_qa regime] get_macro_regime 不可用({type(_e).__name__}: {scrub_secrets(str(_e))})"
              f" → 退回 macro_state_locker.get_macro_state()(僅讀 macro_state.json)")
    try:
        from src.services.macro_state_locker import get_macro_state
        return get_macro_state(**_kw)
    except Exception as _e:      # noqa: BLE001 — §1:取數失敗就是失敗,不猜一個 regime
        print(f"[ai_qa regime] get_macro_state 也失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}")
        return {}


def _scoring_regime() -> ScoringRegimeDecision:
    """「這次能不能算多因子總分」的判定(H1 L0 gate,與 🏆 個股組合同一支)。"""
    return resolve_scoring_regime(_macro_state())


def _not_loaded_pending_breadth_tail() -> str:
    """QA-6 MUST-2：「總經尚未載入＋代理廣度不計分」時 `_regime_blocked_error` 的結尾句（⛔ 不給更新後重問的救法）。

    說明句讀 L0 SSOT（late import 同 `resolve_scoring_regime` 的作法；本檔 ⛔ 不另寫一份事實）。
    """
    from shared.regime_arbiter import NOT_LOADED_PENDING_BREADTH_EXPLAIN
    return (f"{NOT_LOADED_PENDING_BREADTH_EXPLAIN}。因此更新後本工具也仍不輸出多因子評分,"
            "**不得**建議使用者靠更新資料取得評分。")


def _regime_blocked_error(dec: ScoringRegimeDecision) -> str:
    """regime 不可用時 `get_stock_score` 回的 error 字串(**會原樣進 Gemini payload**)。

    為什麼對話情境要「整份拒絕」,而不是像 🏆 個股組合那樣「只留白總分、其餘照顯示」
    ——────────────────────────────────────────────────────────────────
    `stock_score` 只有 `total`(與由它推導的 `grade`)是 regime 的函數;
    `trend/momentum/chip/volume/risk` 五個子分數不吃 regime。所以理論上可以
    「回子分數、不回總分」。表格情境這樣做是對的:空白格就是空白格,使用者
    無從把它填起來。

    **但這裡的下游是 LLM,空白格會被自動填。** 六因子加權表就是「把這幾個子分數
    合成一個數字」的規則;把五個子分數交給一個被 `SYSTEM_INSTRUCTION` 第 3 條
    要求「開頭第一句必須先下明確方向判斷」的模型,它幾乎一定會自己綜合 ——
    而未加權綜合 = 悄悄選了一組等權重,正是本次要擋的捏造,只是改用散文包裝、
    且使用者無法稽核。故這裡採**更嚴**的作法:整個工具回 ok=False。

    代價很小:`discuss_stock` 另外兩支工具(財務體質、停損/倉位)不吃 regime,
    照常回真實數字,`discuss()` 只有在**全部**工具都失敗時才不呼叫 LLM。
    """
    return (
        f"無法計算多因子評分:{dec.reason}。"
        "多因子總分的 6 因子加權表(config.WEIGHT_TABLES)分 bull / neutral / bear 三態,"
        "總經沒有結論時任選一組都等於替使用者做一個大盤判斷,"
        "因此本工具**完全不輸出分數與等級**(§1 寧可不給,不給假的)。"
        "**這不是個股資料抓取失敗,也不代表這檔股票不好** —— 是大盤狀態未知。"
        "請如實說明這一點,**不得**用其他工具的數字或自己的判斷推估總分/等級/名次。"
        # DEC-075 回修（MUST-2）：缺真實廣度 ⇒ ⛔ 不給「一鍵更新」救法（I-4）；其餘原因逐字照舊。
        + ("更新資料不會改變這個狀態:要等正式的市場廣度(漲跌家數)資料來源接上,"
           "**不得**建議使用者靠更新資料解決。"
           if getattr(dec, "breadth_unevaluated", False) else
           # 📌 QA-6 MUST-2（2026-10-23，PR #910，有意識的修改，⛔ 不是漏刪；決策者 AI 總管）：總經尚未載入＋代理廣度
           #   不計分時，下一行舊救法「按一鍵更新…再問一次」不屬實（載入後位階仍未評估、本工具照樣拒評）⇒ 改說屬實的
           #   那句（L0 SSOT `shared.regime_arbiter.NOT_LOADED_PENDING_BREADTH_EXPLAIN`，同 `_tool_get_market_state`）；
           #   旗標為 True（代理計分）時 `not_loaded_pending_breadth` 恆 False ⇒ 下一行舊句逐字照舊。
           _not_loaded_pending_breadth_tail()
           if getattr(dec, "not_loaded_pending_breadth", False) else
           "救法:先開 🌍 總經頁按「🚀 一鍵更新全部數據」讓紅綠燈算出結論,再問一次。")
        + "不受影響、仍可正常使用:財務體質(get_financial_health)、"
        "停損與倉位(get_risk_plan)、大盤籌碼(get_market_leading)、ETF 品質(get_etf_quality)。"
    )


def _tool_get_market_state(*, require_valid_risk_cap: bool = False) -> dict:
    """目前總經/大盤狀態 —— 與 `get_stock_score` 用的是**同一份** canonical 契約。

    I1 2026-08-10 改:原碼直接讀 `macro_state.json` 的 `market_regime`(AI 鎖定快照),
    而評分那邊(修好之後)走 C1 仲裁契約。兩者在「快照過期」或「只有 warroom 有結論」
    時會給出不同的多空結論 —— 同一段對話兩個 regime。現在都走 `_macro_state()`。
    """
    # 批 Z66（Q1）：`require_valid_risk_cap=True`（新 UI 問答頁經 `run_agent` 傳入）⇒ 曝險上限只認有效快照，
    #   且非有效快照的「鎖定快照額外欄位」（風險等級／Macro_Phase）也不附 —— 那是同一份上限的說明。
    _ms = _macro_state(require_valid_risk_cap=True) if require_valid_risk_cap else _macro_state()
    from shared.regime_arbiter import is_breadth_unevaluated, unevaluated_breadth_explain
    if is_breadth_unevaluated(_ms):
        # 📌 QA-4 S-1（2026-10-23，有意識的修改，⛔ 不是漏刪）：~~`UNEVALUATED_BREADTH_EXPLAIN`（「目前只有…代理值」）~~
        #   在 ^TWII 全滅（連代理值也沒有）時不屬實 ⇒ 依本輪有沒有被擋下的代理值二選一；拿不準 ⇒ 中性句。
        try:
            from src.services.allocation_service import get_breadth_proxy_presence
            _proxy = get_breadth_proxy_presence()
        except Exception as _e:  # noqa: BLE001 — 拿不準 ⇒ 中性句（⛔ 不猜任何一邊）
            print(f"[ai_qa] get_breadth_proxy_presence 失敗：{scrub_secrets(repr(_e))} —— 改用中性句")
            _proxy = None
        # DEC-075 回修（MUST-2）：缺真實廣度 ⇒ ⛔ 不說「macro_state.json 無快照」（檔案可能有效，只是 (a) 不採用）、
        #   ⛔ 不叫人一鍵更新（I-4）。其餘未評估原因的既有文案逐字照舊（下一段）。
        return {"ok": False,
                "error": (unevaluated_breadth_explain(_proxy) + "。"
                          "(§1:未評估就是未評估,**不退回「中性/震盪」當預設**;"
                          "請勿把「未評估」講成「市場中性」,也**不得**建議使用者靠更新資料解決。)")}
    from shared.regime_arbiter import (NOT_LOADED_PENDING_BREADTH_EXPLAIN,
                                       is_not_loaded_pending_breadth)
    if is_not_loaded_pending_breadth(_ms):
        # 📌 DH-REGIME-NOWARROOM（2026-10-23，PR #910，有意識的修改，⛔ 不是漏刪；決策者 AI 總管）：冷啟動＋代理廣度不計分時，
        #   下一段舊句的「macro_state.json 無可用的鎖定快照」不屬實（檔案可能有效，只是依 DEC-075 不採用），
        #   「按一鍵更新」也不會讓位階成立 ⇒ 改說屬實的那句；旗標為 True 時下一段舊句逐字照舊。
        return {"ok": False,
                "error": (NOT_LOADED_PENDING_BREADTH_EXPLAIN + "。"
                          "(§1:未評估就是未評估,**不退回「中性/震盪」當預設**;"
                          "請勿把「未評估」講成「市場中性」;可以提醒使用者更新載入資料,"
                          "但**不得**說更新之後就會有多空位階。)")}
    if not isinstance(_ms, dict) or not _ms.get("is_loaded"):
        return {"ok": False,
                "error": ("總經尚未評估:🌍 總經紅綠燈本次 session 未算出結論,"
                          "且 macro_state.json 無可用的鎖定快照。"
                          "請先開 🌍 總經頁按「🚀 一鍵更新全部數據」。"
                          "(§1:未評估就是未評估,**不退回「中性/震盪」當預設**;"
                          "請勿把「未評估」講成「市場中性」。)")}
    _data = {
        "regime": _ms.get("regime"),
        "light": _ms.get("light"),
        "regime_source": _ms.get("source"),
        "health": _ms.get("health"),
        "defense": _ms.get("defense"),
        "exposure_limit_pct": _ms.get("exposure_limit_pct"),
        "traffic_light": _ms.get("traffic_light"),
        # 趨勢面**輸入**(價格 vs 均線 + 外資現貨),不是紅綠燈結論。key 名寫死提醒,
        # 否則模型會把它當成第二個 regime 講出來(C1 修掉的那一類誤用)。
        "trend_regime_僅為輸入非結論": _ms.get("trend_regime"),
    }
    # macro_state.json 鎖定快照才有、canonical 契約未涵蓋的欄位(標明來源,避免與上方混淆)
    _file = {}
    try:
        from src.services.macro_state_locker import load_macro_state, macro_state_is_expired
        # ~~_file = load_macro_state() or {}~~
        # 📌 AUD-C21（客戶 2026-10-16，有意識的變更，⛔ 不是漏刪）：旗標開（新 UI 問答頁）⇒ 附加欄位／有效判斷／
        #   `as_of` 改讀新 UI 自己的系統風險上限快照（與 `get_macro_state` 收上限的同一個檔），⛔ 不再讀
        #   舊 UI 會整份覆寫的 `macro_state.json`；旗標關 ⇒ 逐字同修前。
        if require_valid_risk_cap:
            # 📌 AUD-C21 N2／NB-5（有意識的變更）：路徑走與 `get_macro_state` 同一支 `risk_cap_state_path`
            #   （⛔ 不寫 cwd 相對字面）；且**只有**同一次契約真的收了新檔上限（帶回 `risk_cap_disclosure`、
            #   快照時間對得上）才附它的欄位與 `as_of` —— 沒收 ⇒ 與「沒有上限」同樣處理（不附、as_of=None）。
            from src.services.macro_state_locker import risk_cap_state_path
            _disc = _ms.get("risk_cap_disclosure")
            _file = (load_macro_state(risk_cap_state_path()) or {}) if _disc is not None else {}
            if _file and _file.get("timestamp") != getattr(_disc, "snapshot_ts", None):
                _file = {}      # 兩次讀檔之間被換掉了 ⇒ 不是收上限的那一份，⛔ 不附
        else:
            _file = load_macro_state() or {}
        # DL-f1-s65：過期裁決（`MACRO_VERDICT_MAX_AGE_DAYS`）的附加欄位不送 AI 問答 ——
        # 與 canonical 契約同一條期限（`get_macro_state` 已把過期檔當不存在）。
        if macro_state_is_expired(_file):
            _file = {}
    except Exception as _e:      # noqa: BLE001 — 附加欄位缺席不影響主結論
        print(f"[ai_qa regime] 讀 macro_state.json 附加欄位失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}")
    _extra = {k: _file[k] for k in ("systemic_risk_level", "Macro_Phase") if k in _file}
    # 批 Z34（客戶 2026-10-10 Q-z12／Q-z14）：規則引擎 8 項輸入全缺時落檔的 fail-safe（「系統異常」＋引擎的
    #   `missing_inputs`）是「缺資料」，不得把它的「危險／系統異常」當鎖定快照結論附給 AI；同 §十一 判斷式。
    #   AI 失敗檔（無 missing_inputs）、部分有效檔（不是「系統異常」）照舊附。
    if _file.get("market_regime") == "系統異常" and _file.get("missing_inputs"):
        _extra = {}
    if require_valid_risk_cap:
        from shared.risk_cap_policy import is_valid_risk_cap_snapshot
        if not is_valid_risk_cap_snapshot(_file):
            _extra = {}
    if _extra:
        # AUD-C21：旗標開時這幾個欄位來自 `risk_cap_state.json` ⇒ 鍵名照實標來源（旗標關逐字同修前）。
        _data["鎖定快照額外欄位_risk_cap_state_json" if require_valid_risk_cap
              else "鎖定快照額外欄位_macro_state_json"] = _extra
    return {"ok": True, "data": _data,
            "provenance": {"source": f"canonical 總經契約(仲裁來源:{_ms.get('source')})",
                           "as_of": _file.get("timestamp")}}


def _tool_get_stock_score(stock_id: str) -> dict:
    # ── I1 §1:regime 不可用 → 不評分,而且**先擋再抓** ────────────────────
    # 原碼 `regime=_regime()`:macro_state.json 不存在時 `normalize_regime(None)`
    # 回 "neutral",except 也回 "neutral" → 直接餵 score_single_stock,
    # 使用者拿到一組用「震盪」權重算出來、看起來完全正常的分數與等級。
    # (H1 已在 🏆 個股組合修掉同型的最後一處;這裡是**另一個消費端**,漏網。)
    # 既然拒絕輸出,就沒有理由先去打 FinMind / Yahoo —— 提前 return 省一趟 I/O。
    _dec = _scoring_regime()
    if not _dec.usable:
        return {"ok": False, "error": _regime_blocked_error(_dec)}
    try:
        from src.data.core import StockDataLoader
        from src.compute.scoring import score_single_stock
    except Exception as e:
        return {"ok": False, "error": f"import 失敗:{e}"}
    loader = StockDataLoader()
    df, err, name = loader.get_combined_data(stock_id, days=400)
    if err or df is None or len(df) == 0:
        return {"ok": False, "error": f"個股資料抓取失敗({stock_id}):{err or 'empty'}"}
    rev_df = None
    try:
        rev_df, _ = loader.get_monthly_revenue(stock_id)   # 選配:缺了評分仍可算(基本面因子內部自處理)
    except Exception:
        rev_df = None
    res = score_single_stock(df=df, stock_id=stock_id, stock_name=name, regime=_dec.regime,
                             revenue_df=rev_df)
    # 實際輸出 key(無 fundamental;vcp_atr_pass 為小寫,evidence: scoring_engine.py:436-452)
    # `regime` 一併帶出:總分是 regime 的函數,不標出來模型無從說明「這是哪一組權重算的」(§2.2)。
    keys = ("total", "grade", "trend", "momentum", "chip", "volume", "risk",
            "momentum_signal", "vcp_atr_pass", "vcp_atr_label", "squeeze_label", "regime")
    as_of = str(df["date"].iloc[-1]) if "date" in getattr(df, "columns", []) else None
    return {"ok": True,
            "data": {"stock_id": stock_id, "stock_name": name,
                     **{k: res.get(k) for k in keys if k in res}},
            "provenance": {"source": "FinMind/TWSE/Yahoo (T+1)", "as_of": as_of}}


def _calc_single_quarter_roe(net_inc_k, equity_k):
    """單季 ROE(%) = 單季稅後淨利 ÷ 股東權益 × 100(§4.1:單季 ≠ 年化,標籤須註明「單季」;
    兩者同為千元 → 約分後無量綱)。分母(股東權益)須為正的有限數,否則回 None
    (§1/§4.4:不 silent ÷0、不腦補;淨利可負 → 合法負 ROE = 虧損)。"""
    try:
        ni = float(net_inc_k)
        eq = float(equity_k)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(ni) and math.isfinite(eq)) or eq <= 0:
        return None
    return round(ni / eq * 100, 2)


def _tool_get_financial_health(stock_id: str) -> dict:
    try:
        from src.data.core import fetch_financial_statements
    except Exception as e:
        return {"ok": False, "error": f"import 失敗:{e}"}
    fd = fetch_financial_statements(stock_id, token=_finmind_token())
    if not isinstance(fd, dict) or fd.get("error"):
        return {"ok": False, "error": f"財報抓取失敗({stock_id}):{(fd or {}).get('error', 'unknown')}"}
    # 實際欄位(evidence: data_loader.py:2352-2403)。
    want = ("負債比率(%)", "毛利率(%)", "現金佔總資產(%)", "應收帳款天數", "EPS", "is_finance")
    _data = {"stock_id": stock_id, **{k: fd.get(k) for k in want if k in fd}}
    # v19.123 Phase 1.5:單季 ROE(誠實標籤;年化 TTM 需多季淨利來源,fetcher 只給單季,不硬湊 §1)
    _roe_q = _calc_single_quarter_roe(fd.get("稅後淨利(千)"), fd.get("股東權益(千)"))
    if _roe_q is not None:
        _data["ROE(單季%)"] = _roe_q
    return {"ok": True, "data": _data,
            # cadence="quarterly":季報 as_of=季末 → 新鮮度改判**發布期數**(法定公告截止日
            # Q1 5/15 / Q2 8/14 / Q3 11/14 / Q4 年報次年 3/31),不用任何日曆天門檻,
            # 否則當期最新一季會被誤標「已過期100+天」(G3;SSOT: shared/staleness.quarterly_periods_behind)
            "provenance": {"source": "FinMind 季報 (季後~45d,公告日對齊)",
                           "as_of": fd.get("period"), "cadence": "quarterly"}}


def _tool_get_market_leading(days: int = 7) -> dict:
    try:
        from src.data.macro import build_leading_fast
    except Exception as e:
        return {"ok": False, "error": f"import 失敗:{e}"}
    df = build_leading_fast(days=int(days), token=_finmind_token())
    if df is None or len(df) == 0:
        return {"ok": False, "error": "先行指標抓取失敗(空表)"}
    last = df.iloc[-1].to_dict()
    # 只挑重點欄位(整列 dump 有 16+ 欄雜訊);PCR 實際欄名為「選PCR」(evidence: leading_indicators.py)
    want = ("日期", "外資", "投信", "自營", "選PCR", "韭菜指數", "融資餘額", "前十大留倉", "source")
    data = {str(k): _jsonable(last[k]) for k in want if k in last}
    if not data:
        data = {str(k): _jsonable(v) for k, v in last.items()}   # 欄名若變動 → 退回整列(fail-soft 不漏資料)
    return {"ok": True, "data": data,
            "provenance": {"source": "FinMind/TAIFEX (T+1)", "as_of": str(last.get("日期", ""))}}


def _tool_get_risk_plan(stock_id: str, capital_twd: float = 1_000_000) -> dict:
    try:
        from src.data.core import StockDataLoader
        from src.compute.scoring import calc_atr_stop          # ← 在 scoring,非 risk_control
        from src.compute.risk import RiskController
    except Exception as e:
        return {"ok": False, "error": f"import 失敗:{e}"}
    loader = StockDataLoader()
    df, err, name = loader.get_combined_data(stock_id, days=120)
    if err or df is None or len(df) == 0:
        return {"ok": False, "error": f"個股資料抓取失敗({stock_id}):{err or 'empty'}"}
    entry = float(df["close"].iloc[-1])
    stop = calc_atr_stop(df, entry_price=entry)
    # ── I1:本工具**不必**因為 regime 未評估而拒絕輸出 ──────────────────────
    # 查證(2026-08-10,evidence: `compute/risk/risk_control.py::RiskController`):
    # `position_size()` 只用 `self.max_single_weight`(= MAX_POSITION_PER_STOCK 常數),
    # **完全沒有讀 regime**;regime 只影響 `target_exposure` / `max_stock_budget`,
    # 而本工具沒有呼叫那兩個。停損價/ATR/張數/金額因此都不是 regime 的函數
    #  ⇒ 這裡原本傳的那個捏造 'neutral' 是**惰性**的(不改變任何回傳數字),
    #    但它是顆地雷:哪天 position_size 開始吃 regime,就會靜默變成造假。
    # 作法:算得出來才傳真值;算不出來就不傳(不假裝知道)。
    # 守衛:`tests/test_i1_ai_qa_regime.py::test_position_size_is_regime_independent`
    #       —— position_size 一旦真的開始吃 regime,那條會紅,必須回來改成拒絕輸出。
    _dec = _scoring_regime()
    _rc_kw = {"regime": _dec.regime} if _dec.usable else {}
    alloc = RiskController(portfolio_value=float(capital_twd), **_rc_kw).position_size(price=entry)
    return {"ok": True,
            "data": {"stock_id": stock_id, "stock_name": name, "entry_price": entry,
                     "stop_loss": stop.get("stop_loss"), "atr": stop.get("atr"),
                     "stop_pct": stop.get("stop_pct"),
                     "position_lot": alloc.get("lots"), "allocated_twd": alloc.get("allocated")},
            "provenance": {"source": "計算自最新 close + ATR",
                           "as_of": str(df["date"].iloc[-1]) if "date" in df.columns else None}}


def _tool_get_etf_quality(etf_id: str) -> dict:
    # 包 L2 compute_etf_quality(自抓 L1:AUM/費用率/配息/beta),同 _tool_get_stock_score lazy-import 模式。
    # v19.129:讓 agent 能查/比較 ETF 品質(user 問「ETF 哪個好」時工具化,非 AI 腦補)。
    try:
        from src.compute.etf import compute_etf_quality, normalize_etf_ticker
    except Exception as e:
        return {"ok": False, "error": f"import 失敗:{e}"}
    ticker = normalize_etf_ticker(etf_id)
    if not ticker:
        return {"ok": False, "error": f"ETF 代碼無效:{etf_id!r}(需 4-6 位數字,如 0050 / 00878)"}
    q = compute_etf_quality(ticker)
    # Fail-Loud:抓取失敗 / 4 因子全缺 → compute_etf_quality 回 stars=None(§1 不假裝有分數)
    if not isinstance(q, dict) or q.get("stars") is None:
        return {"ok": False, "error": f"ETF 品質評分失敗({ticker}):{(q or {}).get('_err', 'unknown')}"}
    keys = ("stars", "score", "weakest", "coverage", "factors")
    return {"ok": True,
            "data": {"etf_id": ticker, **{k: q.get(k) for k in keys if k in q}},
            # 慢變基本面屬性,無單一 as_of(不套過期標記);coverage<1 表部分因子缺,AI 應提醒
            # #1208 GPT 2026-11-17 定稿（留言 6955097932）：候選來源說明，不冒稱命中（無逐因子 hit-level 證據）；
            # as_of 維持 None（多個慢變因子無共同資料日）。
            "provenance": {"source": "ETF 品質（AUM／Beta 候選：yfinance；費用率候選：SITCA→元大投信〔僅主動式 ETF〕"
                                     "→yfinance；配息穩定度：既有配息資料；缺值不補）",
                           "as_of": None}}


REAL_TOOLS: dict = {
    "get_market_state": _tool_get_market_state,
    "get_stock_score": _tool_get_stock_score,
    "get_financial_health": _tool_get_financial_health,
    "get_market_leading": _tool_get_market_leading,
    "get_risk_plan": _tool_get_risk_plan,
    "get_etf_quality": _tool_get_etf_quality,
}

TOOLS_SCHEMA: list = [
    {"name": "get_market_state", "description": "目前總經/大盤狀態(多空 regime、建議曝險、景氣階段)。",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "get_stock_score", "description": "個股量化評分(總分/等級/各因子)。",
     "parameters": {"type": "object", "properties": {"stock_id": {"type": "string"}}, "required": ["stock_id"]}},
    {"name": "get_financial_health", "description": "個股財務體質(負債比/毛利率/現金佔比/EPS/單季ROE)。",
     "parameters": {"type": "object", "properties": {"stock_id": {"type": "string"}}, "required": ["stock_id"]}},
    {"name": "get_market_leading", "description": "大盤先行/籌碼(法人買賣超、PCR、韭菜指數)。",
     "parameters": {"type": "object", "properties": {"days": {"type": "integer"}}}},
    {"name": "get_risk_plan", "description": "依最新價與 ATR 給停損與倉位。",
     "parameters": {"type": "object", "properties": {"stock_id": {"type": "string"}, "capital_twd": {"type": "number"}},
                    "required": ["stock_id"]}},
    {"name": "get_etf_quality",
     "description": "ETF 品質評分(1-5星/綜合分數[0,1]/最弱因子/涵蓋率;因子=規模AUM、費用率、配息穩定度、beta)。"
                    "比較多檔 ETF 時每檔各呼叫一次。",
     "parameters": {"type": "object", "properties": {"etf_id": {"type": "string"}}, "required": ["etf_id"]}},
]


# ============================================================================
# 分析師 panel 設定(每視角一段 persona)
# ============================================================================
PANELS = {
    "general": [("重點", "你是資深分析師,負責抓出這頁資料的重點與明顯變化。"),
                ("風險", "你是風險分析師,負責指出這頁資料裡的風險與需注意之處。")],
    "stock": [("基本面", "你是基本面分析師,只看估值與獲利(EPS/毛利/負債)。"),
              ("技術籌碼", "你是技術與籌碼分析師,只看動能、法人買賣、融資。"),
              ("風險", "你是風險分析師,只看下檔風險、停損、曝險與資料品質。")],
    "macro": [("總經", "你是總經分析師,依 regime、曝險建議、法人與 PCR 判讀順逆風。")],
}
MODERATOR = ("主持人", "你是主持人,綜合各分析師觀點給平衡結論。")
DEBATE = {"bull": "你是多方研究員,基於下列分析師觀點提出買進理由,但不得杜撰數字。",
          "bear": "你是空方研究員,基於下列分析師觀點提出風險與賣出理由,但不得杜撰數字。",
          "judge": "你是裁判,綜合多空給出 buy/hold/avoid 與一句理由,不新增數字。"}
RISK_PERSONA = "你是風控,檢查資料完整度、曝險與結論一致性,保守為上,不新增數字。"
REPORT_PERSONA = "你是研究撰稿,把上述綜合成 4–6 句結論,標註資料時間,不新增數字。"

TAB_TOOLS = {
    "macro": [("get_market_state", {}), ("get_market_leading", {"days": 7})],
}
TAB_CONTEXT = {"macro": "macro"}


# ============================================================================
# 共用小工具
# ============================================================================
def _jsonable(v):
    try:
        json.dumps(v)
        return v
    except Exception:
        return str(v)


def _json_safe(obj):
    """遞迴把 numpy/pandas scalar、set、Timestamp 等非標準 JSON 型別轉成可序列化物件。
    工具結果 / bundle 送 Gemini(json.dumps)前**必過** —— 否則 numpy bool/int 會炸
    `TypeError: Object of type bool is not JSON serializable`(v19.124 修:個股問答整段死掉)。
    dict/list 遞迴;numpy scalar 走 `.item()` 轉 python 原生;其餘無法序列化者退成 str(不丟資料、不炸)。"""
    if obj is None or type(obj) in (bool, int, float, str):
        return obj
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(v) for v in obj]
    _item = getattr(obj, "item", None)          # numpy/pandas scalar → python 原生
    if callable(_item):
        try:
            return _json_safe(_item())
        except Exception:
            pass
    try:
        json.dumps(obj)
        return obj
    except Exception:
        return str(obj)


# ── 批 Z56：工具結果裡的無效數值（NaN／±inf）→ 停止，不送 Gemini ──────────────────
#: 英文欄名的工具 → 項目名。⛔ 不新造：每一個都是該工具 `TOOLS_SCHEMA` 描述裡的既有字串
#: （守衛：`tests/test_batch_z56.py` 逐一驗「是 description 的子字串」）。
#: 工具 data 的欄名本身是中文（例：`get_market_leading` 的「外資」「選PCR」、
#: `get_financial_health` 的「毛利率(%)」）時，直接用那個欄名，不查本表。
TOOL_ITEM_NAMES: dict = {
    "get_market_state": "目前總經/大盤狀態",
    "get_stock_score": "個股量化評分",
    "get_financial_health": "個股財務體質",
    "get_market_leading": "大盤先行/籌碼",
    "get_risk_plan": "停損與倉位",
    "get_etf_quality": "ETF 品質評分",
}


def _has_cjk(text: str) -> bool:
    return any("\u4e00" <= _ch <= "\u9fff" for _ch in str(text))


def _invalid_number_items(tool_name: str, result) -> tuple:
    """`_json_safe` 之後的工具結果裡，**數值型**欄位是 NaN／±inf（`shared.station_specs.is_invalid_number`）
    的項目名（依出現順序、去重）。沒有 → `()`。

    · 只看 int／float（⛔ 不看 bool、⛔ 不看字串：字串欄位如股名、來源、日期本來就不是數字，
      拿 `is_invalid_number` 去判會把每一個字串都判成異常）。
    · 項目名：最近一層**含中文**的欄名；一路上都是英文欄名 → `TOOL_ITEM_NAMES[tool_name]`
      （查無此工具 → 工具名本身，只有測試注入的工具會走到）。
    """
    from shared.station_specs import is_invalid_number   # 區域 import：L0 純函式，零依賴

    _fallback = TOOL_ITEM_NAMES.get(tool_name, tool_name)
    _out: list = []

    def _walk(node, label: str) -> None:
        if isinstance(node, dict):
            for _k, _v in node.items():
                _walk(_v, str(_k) if _has_cjk(_k) else label)
        elif isinstance(node, (list, tuple)):
            for _v in node:
                _walk(_v, label)
        elif (isinstance(node, (int, float)) and not isinstance(node, bool)
              and is_invalid_number(node)):
            if label not in _out:
                _out.append(label)

    _walk(result, _fallback)
    return tuple(_out)


def _parts(resp: dict) -> list:
    try:
        return resp["candidates"][0]["content"]["parts"] or []
    except Exception:
        return []


def _reply_failure(resp) -> Optional[str]:
    """一份**沒有文字**的 Gemini 回覆，是「模型真的沒話說」還是「被擋 / 格式壞掉」。

    回 `None` ＝ 格式完整、**明講 `finishReason == "STOP"`** —— 這才是**有效的空回答**；
    `content` / `content.parts` **缺席也算**（Gemini REST 會把空 list / 空物件整個省略，
    自然結束的空回答常長成 `{"content":{"role":"model"},"finishReason":"STOP"}` —— 那不是故障）。
    其餘一律回一段**上游原文**當證據（⛔ 不自己寫一句解釋）：
      · `promptFeedback.blockReason`（問題本身被擋，通常連 candidates 都沒有）；
      · `candidates[0].finishReason` 不是 `STOP`（SAFETY / RECITATION / MAX_TOKENS /
        MALFORMED_FUNCTION_CALL / OTHER …：回答被擋或被截斷成空）；
      · `finishReason` **缺席**（＝ FINISH_REASON_UNSPECIFIED，模型沒有說它停了）、
        或結構缺件／型別不對（沒有 / 空的 candidates、候選不是物件、content 不是物件、
        parts 不是 list）→ `_shape_evidence`：出事那一層**實際收到的形狀**。

    ⚠️ **只給 `run_agent(fail_on_blocked_reply=True)` 用，`_parts()` 一字未動**：
    `_parts()` 把上述三種都吞成 `[]`（「📖 憑什麼」頁 AI 問答卡因此把被擋畫成
    「有效結果」）；它另外還被 `_gemini_text()`（分析師 panel）用，本批 ⛔ 不動那些呼叫端。
    """
    if not isinstance(resp, dict):
        return _shape_evidence("", resp)
    _pf = resp.get("promptFeedback")
    if isinstance(_pf, dict) and _pf.get("blockReason"):
        return json.dumps({"promptFeedback": {k: _pf[k] for k in ("blockReason", "blockReasonMessage")
                                              if k in _pf}},
                          ensure_ascii=False, default=str)
    if "candidates" not in resp:
        return _shape_evidence("", resp)
    _cands = resp["candidates"]
    if not isinstance(_cands, list) or not _cands:
        return _shape_evidence("candidates", _cands)
    _cand = _cands[0]
    if not isinstance(_cand, dict):
        return _shape_evidence("candidates[0]", _cand)
    _fr = _cand.get("finishReason")
    if _fr and _fr != "STOP":
        return json.dumps({k: _cand[k] for k in ("finishReason", "finishMessage") if k in _cand},
                          ensure_ascii=False, default=str)
    if _fr != "STOP":
        return _shape_evidence("candidates[0]", _cand)
    _c = _cand.get("content", {})
    if not isinstance(_c, dict):
        return _shape_evidence("candidates[0].content", _c)
    _p = _c.get("parts", [])
    if not isinstance(_p, list):
        return _shape_evidence("candidates[0].content.parts", _p)
    return None


def _shape_evidence(path: str, node) -> str:
    """`_reply_failure` 的結構證據：出事那一層（`path` ＝ 上游 JSON 欄位路徑，根層留空）**實際收到什麼**。

    物件列成 `{key: 型別名}`（空物件 `{}`，⛔ 不帶內容）；`null` / 空值 / 數字照原值；
    其餘（非空 list、字串）只列型別名 —— ⛔ 不把一整包上游內容倒進錯誤訊息。
    全部是上游收到的東西，⛔ 沒有一句自寫的解釋。
    """
    if isinstance(node, dict):
        _v = {k: type(node[k]).__name__ for k in sorted(node)}
    elif not node or isinstance(node, (bool, int, float)):
        _v = node
    else:
        _v = type(node).__name__
    return json.dumps({path: _v} if path else _v, ensure_ascii=False, default=str)


# ── 錯誤訊息金鑰洗白 + Gemini 錯誤友善化(v19.128 修 429 錯誤把 ?key=API_KEY 印到 UI)──
# requests 的 HTTPError str 含完整 URL(含 ?key=<GEMINI_KEY>);直接把 exception 塞進 UI 錯誤字串
# = 金鑰洩漏。任何要渲染給使用者的錯誤都必須先過 _scrub_secrets。
# 2026-09-26:兩條 regex 與函式體**逐字**下沉 L0 `shared/secret_scrub.py`(給 L5 共用,
# L5 不得跨層取本檔私有符號);本檔名稱照舊,行為對任何輸入 byte-identical
# (守衛:tests/test_v2_silent_fail_b11_hold_misc.py::TestAiQaByteIdentical)。
from shared.secret_scrub import scrub_query_secrets as _scrub_secrets  # noqa: E402 — 就地 import,讓這段的來歷留在原處


def _fmt_gemini_error(prefix: str, e) -> str:
    """統一 Gemini 呼叫錯誤:先洗白金鑰;429 額度上限給友善提示(而非丟原始 HTTPError)。"""
    msg = _scrub_secrets(f"{type(e).__name__}: {e}")
    if "429" in msg or "Too Many Requests" in msg or "RESOURCE_EXHAUSTED" in msg:
        return f"{prefix}:已達 Gemini 免費額度上限(429 Too Many Requests),請稍候約 30~60 秒再試。"
    if ("Service Unavailable" in msg or "UNAVAILABLE" in msg
            or "503 Server Error" in msg or "overloaded" in msg):
        return f"{prefix}:Gemini 服務暫時過載/無法使用(503),已自動退避重試多次仍失敗,請稍候 1~2 分鐘再試。"
    return f"{prefix}:{msg}"


def _annotate_staleness(result: dict, *, today=None) -> dict:
    """給 tool result 補過期標記(這份 dict 會**原樣 json.dumps 進 Gemini payload**)。

    ⚠️ 這裡的誤判成本比 UI 燈號高一階:模型看到 `_stale_days` 就會在建議裡寫
    「此為 N 天前的舊資料」,而使用者只看得到那句話,看不到判準。故:

    - **季頻(台股季報)不用天數門檻**(G3 2026-08-08)。季報 as_of = 季末,
      下一份何時出現由**法定公告截止日**決定,而那四個日子不等距
      (Q1 5/15 / Q2 8/14 / Q3 11/14 皆季末 +45 天;**Q4 年報是次年 3/31,+90 天**)
      ⇒ Q3 之後要等 4.5 個月才有下一份,當期 Q3 的 as_of 年齡上限 196 天。
      舊碼的 `STALE_DAYS_QUARTERLY = 150` 於是**每年約 3/02–4/14** 對一份
      完全當期的 Q3 財報標「已過期 150+ 天」,AI 再據此寫進投資建議 ——
      §1 反過來被濫用成「把當期當過期」。改判**落後幾個發布期**,
      規則本體 = `shared.staleness.quarterly_periods_behind`(與健診頁同源)。
    - 其餘 cadence(daily / 未宣告)行為完全不變,仍走
      `stale_days_threshold`(§8.5:一次只改一件事)。

    Parameters
    ----------
    today : date | None
        基準日;None → UTC 今天。**測試必須注入**,否則斷言會隨執行當天飄
        (季頻判準有 4 個相位,吃執行日的測資必然出現「某幾天才紅」的假綠/假紅)。
    """
    try:
        prov = result.get("provenance") or {}
        as_of = prov.get("as_of")
        if as_of:
            d = datetime.fromisoformat(str(as_of)[:10]).replace(tzinfo=timezone.utc)
            _today = today or datetime.now(timezone.utc).date()
            age = (_today - d.date()).days
            _cadence = prov.get("cadence", "daily")
            if _cadence == "quarterly":
                # 以「期」判定;≥1 期才標,並同時給出可行動的期數
                # (「落後 182 日」對季報是無意義的數字,模型只會學會忽略它)。
                _behind = quarterly_periods_behind(d.date(), today=_today)
                if _behind is not None and _behind >= 1:
                    result["_stale_quarters"] = _behind
                    result["_stale_days"] = age
            elif age > stale_days_threshold(_cadence):
                result["_stale_days"] = age
    except Exception:
        pass
    return result


def _run_tool(tools: dict, name: str, args: dict) -> dict:
    fn = tools.get(name)
    if fn is None:
        return {"ok": False, "error": f"未知工具:{name}"}
    try:
        out = fn(**args) if args else fn()
        result = _annotate_staleness(out if isinstance(out, dict) else {"ok": True, "data": out})
        return _json_safe(result)   # v19.124:送 Gemini(json.dumps)前確保可序列化(numpy bool/int 等)
    except Exception as e:                                   # Fail Loud
        return {"ok": False, "error": _scrub_secrets(f"{name} 失敗:{type(e).__name__}: {e}")}


# 暫時性上游錯誤(限流 429 + 過載/中斷 5xx,如 503 Service Unavailable)→ 退避重試;
# 非此清單(4xx 設定/prompt 錯、200)不重試。Google 過載時常回 503,單次即拋對 UX 太脆。
_GEMINI_RETRIABLE_STATUS = frozenset({429, 500, 502, 503, 504})


def _make_default_http(api_key: str, model: str, *, max_attempts: int = 3) -> Callable[[dict], dict]:
    """預設 Gemini REST(Stock L3 允許 I/O)。★Fund(L2 禁 requests):請改注入走 infra/llm 的 gemini_http。

    暫時性上游錯誤(429/5xx,如 503 Service Unavailable)自動退避重試 max_attempts 次;
    仍失敗才拋(fail-loud,§1)。永久性錯誤(4xx 設定/prompt)不重試,直接拋。
    """
    def _http(payload: dict) -> dict:
        import time
        import requests  # lazy
        for _attempt in range(max_attempts):
            # v19.170:憑證只走 header,不進 query string / URL(避免落入 access log)
            r = requests.post(_GEMINI_URL.format(model=model),
                              headers=({"x-goog-api-key": api_key} if api_key else None),
                              json=payload, timeout=30)
            # 暫時性且還有重試額度 → 指數退避後再試。退避 min(8, 1.5·2^attempt),封頂 8s。
            # 註:max_attempts=3 時實際只 sleep 兩次(attempt 0→1.5s、attempt 1→3s);
            # 最後一次(attempt 2)不 sleep,直接落到 raise_for_status 拋(fail-loud §1)。
            if r.status_code in _GEMINI_RETRIABLE_STATUS and _attempt < max_attempts - 1:
                time.sleep(min(8.0, 1.5 * (2 ** _attempt)))
                continue
            r.raise_for_status()   # 200 放行;重試用盡或永久性錯誤 → 拋(fail-loud §1)
            return r.json()
        raise RuntimeError("Gemini retry 迴圈異常終止(max_attempts < 1?)")  # 防禦,理論不可達
    return _http


def _gemini_text(http: Callable[[dict], dict], system: str, user: str) -> str:
    resp = http({"system_instruction": {"parts": [{"text": system}]},
                 "contents": [{"role": "user", "parts": [{"text": user}]}]})
    return "".join(p.get("text", "") for p in _parts(resp) if isinstance(p, dict) and "text" in p).strip()


def _normalize_bundle(bundle: dict) -> dict:
    """接受工具結構(含 ok/data/provenance)或 tab 直接丟的 {名稱:資料},統一成結構化。"""
    out = {}
    for k, v in (bundle or {}).items():
        v = _json_safe(v)   # v19.124:tab 傳的 session_state 資料可能含 numpy/DataFrame → 先轉 JSON-safe
        if isinstance(v, dict) and ("ok" in v or "data" in v or "error" in v):
            out[k] = _annotate_staleness(v)
        else:
            out[k] = {"ok": v is not None,
                      "data": v if isinstance(v, dict) else {"值": v},
                      "provenance": {}}
    return out


def _bundle_brief(bundle: dict, cap: int = 700) -> str:
    lines = []
    for name, r in bundle.items():
        if r.get("ok"):
            prov = r.get("provenance", {})
            data = json.dumps(r.get("data", {}), ensure_ascii=False, default=str)[:cap]
            tag = f"　⚠️過期{r['_stale_days']}d" if r.get("_stale_days") else ""
            lines.append(f"[{name}] as_of={prov.get('as_of')} 來源={prov.get('source')}{tag}: {data}")
        else:
            lines.append(f"[{name}] 資料缺失: {r.get('error')}")
    return "\n".join(lines)


# ============================================================================
# A/B) 分析師 panel:discuss / summarize_tab / discuss_stock
# ============================================================================
def discuss(context: str, bundle: dict, question: Optional[str] = None, *, mode: str = "lite",
            api_key: Optional[str] = None, gemini_http: Optional[Callable[[dict], dict]] = None,
            model: str = DEFAULT_MODEL) -> PanelResult:
    """讓分析師 panel 討論『已備妥的真實資料(bundle)』。mode: lite(單次) / full(多 agent)。"""
    bundle = _normalize_bundle(bundle)
    if not any(r.get("ok") for r in bundle.values()):        # Fail Loud:無真實資料就不討論
        return PanelResult(ok=False, error="無可用資料,無法討論(見各項 error)", model=model, data_bundle=bundle)
    http = gemini_http or _make_default_http(api_key or "", model)
    brief = _bundle_brief(bundle)
    roles = PANELS.get(context, PANELS["general"])
    q = f"\n使用者問題:{question}" if question else ""

    if mode == "lite":
        role_list = "、".join(r[0] for r in roles)
        sys = (f"你要模擬一個分析師小組討論,角色:{role_list}。只依『下列工具資料(真實數字)』討論,"
               "**嚴禁自行計算或杜撰數字**;資料沒有的說『資料未涵蓋』。先每角色一句觀點,再給 3–5 句綜合結論。"
               "標註資料時間。用繁體中文。")
        try:
            text = _gemini_text(http, sys, f"工具資料:\n{brief}{q}")
        except Exception as e:
            return PanelResult(ok=False, error=_fmt_gemini_error("Gemini 失敗", e), model=model, data_bundle=bundle)
        return PanelResult(ok=True, text=text, model=model, data_bundle=bundle)

    # full:「(儀表板資料) → 3 分析師 → 多空辯論 → 風控 → 報告」,無 ingest 抓取
    def _call(system, user):
        return _gemini_text(http, system + " 用繁體中文。", user)
    views = []
    try:
        views = [{"role": role, "text": _call(persona + " 只依提供資料,不得杜撰數字。給你這一角色觀點(3–4 句)。",
                                              f"資料:\n{brief}{q}")} for role, persona in roles]
        vbrief = "\n".join(f"[{v['role']}] {v['text']}" for v in views)
        bull = _call(DEBATE["bull"], f"分析師觀點:\n{vbrief}\n資料:\n{brief}")
        bear = _call(DEBATE["bear"], f"分析師觀點:\n{vbrief}\n資料:\n{brief}")
        verdict = _call(DEBATE["judge"], f"多方:{bull}\n空方:{bear}")
        n_ok = sum(1 for r in bundle.values() if r.get("ok"))
        risk_text = _call(RISK_PERSONA, f"資料完整度:{n_ok}/{len(bundle)};辯論結論:{verdict}\n資料:\n{brief}")
        report = _call(REPORT_PERSONA, f"分析師:\n{vbrief}\n辯論:{verdict}\n風控:{risk_text}\n資料:\n{brief}{q}")
    except Exception as e:
        return PanelResult(ok=False, error=_fmt_gemini_error("Gemini 失敗", e), model=model,
                           data_bundle=bundle, per_analyst=views)
    return PanelResult(ok=True, text=report, per_analyst=views,
                       debate={"bull": bull, "bear": bear, "verdict": verdict},
                       risk_review={"text": risk_text, "data_ok": f"{n_ok}/{len(bundle)}"},
                       model=model, data_bundle=bundle)


def summarize_tab(tab_key: str, *, bundle: Optional[dict] = None, stock_id: Optional[str] = None,
                  context: str = "general", mode: str = "lite", api_key: Optional[str] = None,
                  gemini_http: Optional[Callable[[dict], dict]] = None, tools: Optional[dict] = None) -> PanelResult:
    """每個 Tab 的「AI 總結本頁」。優先用 tab 已載好的 bundle;否則用 TAB_TOOLS 抓;個股頁給 stock_id。"""
    if bundle is not None:
        return discuss(context, bundle, mode=mode, api_key=api_key, gemini_http=gemini_http)
    if stock_id:
        return discuss_stock(stock_id, api_key=api_key, gemini_http=gemini_http, tools=tools, mode="full")
    specs = TAB_TOOLS.get(tab_key)
    if not specs:
        return PanelResult(ok=False, error=f"tab『{tab_key}』未提供 bundle 也未定義 TAB_TOOLS")
    got = _fetch_bundle(specs, tools or REAL_TOOLS)
    return discuss(TAB_CONTEXT.get(tab_key, "general"), got, mode=mode, api_key=api_key, gemini_http=gemini_http)


def discuss_stock(stock_id: str, question: Optional[str] = None, *, mode: str = "full",
                  api_key: Optional[str] = None, gemini_http: Optional[Callable[[dict], dict]] = None,
                  tools: Optional[dict] = None, capital_twd: float = 1_000_000) -> PanelResult:
    """個股一鍵多視角討論。抓評分/財務/風險 → panel 討論(可帶 question)。"""
    specs = [("get_stock_score", {"stock_id": stock_id}),
             ("get_financial_health", {"stock_id": stock_id}),
             ("get_risk_plan", {"stock_id": stock_id, "capital_twd": capital_twd})]
    got = _fetch_bundle(specs, tools or REAL_TOOLS)
    return discuss("stock", got, question, mode=mode, api_key=api_key, gemini_http=gemini_http)


def _fetch_bundle(specs: list, tools: dict) -> dict:
    return {name: _run_tool(tools, name, args) for name, args in specs}


# ============================================================================
# C) 自由問答聊天(tool-calling 迴圈)
# ============================================================================
def _history_to_contents(history: Optional[list], max_turns: int = 8) -> list:
    out = []
    for m in (history or [])[-max_turns:]:
        role = "user" if m.get("role") == "user" else "model"
        if str(m.get("content", "")):
            out.append({"role": role, "parts": [{"text": str(m["content"])}]})
    return out


def run_agent(question: str, history: Optional[list] = None, *, api_key: Optional[str] = None,
              gemini_http: Optional[Callable[[dict], dict]] = None, tools: Optional[dict] = None,
              model: str = DEFAULT_MODEL, max_rounds: int = 4,
              fail_on_blocked_reply: bool = False,
              stop_on_invalid_number: bool = False,
              require_valid_risk_cap: bool = False) -> QAResult:
    """自由問答(tool-calling 迴圈)。

    fail_on_blocked_reply:
        True → 最後一輪**沒有文字**且回覆被擋 / 格式壞掉(判定見 `_reply_failure`)時回
        `ok=False` ＋ 上游原文,⛔ 不再回 `ok=True` ＋ 空字串冒充「模型沒話說」(§1)。
        格式完整、自然結束的空回答照舊 `ok=True, text=""`;有文字的回答一律不受影響。
        預設 False = 本參數出現之前的行為,一個 byte 不差(🧬 AI 問答舊分頁 `tab_ai_chat` 不傳)。
    stop_on_invalid_number:
        批 Z56(客戶 2026-10-13 裁示 B)。True → 每一輪工具跑完後掃結果(`_invalid_number_items`);
        有 NaN／±inf → **不送下一輪給 Gemini**,回 `ok=False`、`error` 為客戶句
        `{項目}資料異常，無法計算，不下結論。`(逐項串接)、`invalid_items` 為項目名。
        ⛔ 不拿替代值補、⛔ 不把異常值改寫後照送(資料層與 AI 層分離:AI 收不到這份資料)。
        修前此情境會在 `requests.post(json=...)` 拋 InvalidJSONError,被畫成「Gemini 呼叫失敗」。
        預設 False = 本參數出現之前的行為,一個 byte 不差(`tab_ai_chat` 不傳)。
    require_valid_risk_cap:
        批 Z66(客戶 2026-10-16 Q1)。True 且 `tools` 未指定 → `get_market_state` 改用
        `_tool_get_market_state(require_valid_risk_cap=True)`:系統風險上限只認核心齊全＋現行規則版本的
        ~~`macro_state.json`~~ 快照(📌 AUD-C21 有意識的更正:新 UI 自己的 `risk_cap_state.json`),
        其餘(舊 UI 寫的、舊版本)→ `exposure_limit_pct=None`。新 UI 問答頁傳 True。
        預設 False = 本參數出現之前的行為,一個 byte 不差(`tab_ai_chat` 不傳)。
    """
    if tools is None and require_valid_risk_cap:
        tools = {**REAL_TOOLS,
                 "get_market_state": lambda: _tool_get_market_state(require_valid_risk_cap=True)}
    tools = tools if tools is not None else REAL_TOOLS
    http = gemini_http or _make_default_http(api_key or "", model)
    contents = _history_to_contents(history) + [{"role": "user", "parts": [{"text": question}]}]
    tool_calls: list = []
    for _ in range(max_rounds):
        try:
            resp = http({"system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
                         "contents": contents, "tools": [{"function_declarations": TOOLS_SCHEMA}]})
        except Exception as e:
            return QAResult(ok=False, error=_fmt_gemini_error("Gemini 呼叫失敗", e), model=model, tool_calls=tool_calls)
        parts = _parts(resp)
        fcalls = [p["functionCall"] for p in parts if isinstance(p, dict) and "functionCall" in p]
        if fcalls:
            contents.append({"role": "model", "parts": [{"functionCall": fc} for fc in fcalls]})
            rparts = []
            _bad: list = []
            for fc in fcalls:
                name, args = fc.get("name", ""), (fc.get("args") or {})
                result = _run_tool(tools, name, args)
                tool_calls.append({"name": name, "args": args, "result": result})
                rparts.append({"functionResponse": {"name": name, "response": result}})
                if stop_on_invalid_number:
                    _bad += [_i for _i in _invalid_number_items(name, result) if _i not in _bad]
            if _bad:
                from shared.station_specs import invalid_data_text
                _msg = "".join(invalid_data_text(_i) for _i in _bad)
                print(f"[ai_qa run_agent] 工具結果含無效數值(NaN/±inf)→ 停止、不送 Gemini:{_bad}")
                return QAResult(ok=False, error=_msg, model=model, tool_calls=tool_calls,
                                invalid_items=tuple(_bad))
            contents.append({"role": "user", "parts": rparts})
            continue
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and "text" in p).strip()
        if fail_on_blocked_reply and not text:
            _why = _reply_failure(resp)
            if _why is not None:
                _why = _scrub_secrets(_why)
                print(f"[ai_qa run_agent] 空回覆且被擋/格式異常 → ok=False:{_why}")
                return QAResult(ok=False, error=f"Gemini 呼叫失敗:{_why}", model=model, tool_calls=tool_calls)
        return QAResult(ok=True, text=text, model=model, tool_calls=tool_calls)
    return QAResult(ok=True, text="(已達最大工具呼叫輪數;請看下方工具結果。)", model=model, tool_calls=tool_calls)


# ============================================================================
# 內建 selftest(離線,免金鑰)
# ============================================================================
def _selftest() -> int:
    class _Http:
        def __init__(self, script): self.script, self.calls = list(script), 0
        def __call__(self, payload):
            self.calls += 1
            return self.script.pop(0) if self.script else {"candidates": [{"content": {"parts": [{"text": "…"}]}}]}
    txt = lambda t: {"candidates": [{"content": {"parts": [{"text": t}]}}]}
    fcall = lambda n, a: {"candidates": [{"content": {"parts": [{"functionCall": {"name": n, "args": a}}]}}]}
    tools = {"get_stock_score": lambda stock_id: {"ok": True, "data": {"total": 82, "grade": "A", "stock_id": stock_id},
                                                  "provenance": {"source": "FinMind", "as_of": "2026-07-11"}},
             "get_financial_health": lambda stock_id: {"ok": True, "data": {"毛利率(%)": 55},
                                                       "provenance": {"source": "FinMind"}},
             "get_risk_plan": lambda stock_id, capital_twd=1e6: {"ok": True, "data": {"stop_loss": 800},
                                                                 "provenance": {"source": "calc"}}}

    print("== selftest 1/6: 聊天 tool-calling + 數字只從工具 ==")
    g = _Http([fcall("get_stock_score", {"stock_id": "2330"}), txt("2330 評分 82。")])
    r = run_agent("2330 評分?", api_key="x", gemini_http=g, tools=tools)
    assert r.ok and r.tool_calls[0]["result"]["data"]["total"] == 82 and g.calls == 2
    print("  ok")

    print("== selftest 2/6: 聊天 Fail Loud ==")
    def boom(stock_id): raise RuntimeError("quota")
    r = run_agent("2330?", api_key="x", gemini_http=_Http([fcall("get_stock_score", {"stock_id": "2330"}), txt("")]),
                  tools={"get_stock_score": boom})
    assert r.tool_calls[0]["result"]["ok"] is False and "quota" in r.tool_calls[0]["result"]["error"]
    print("  ok")

    print("== selftest 3/6: panel lite(單次呼叫)==")
    bundle = {"評分": {"ok": True, "data": {"total": 82}, "provenance": {"source": "FinMind", "as_of": "2026-07-11"}}}
    g = _Http([txt("基本面:估值合理。風險:留意回檔。綜合:偏多但控管風險。")])
    p = discuss("stock", bundle, mode="lite", gemini_http=g)
    assert p.ok and p.text and g.calls == 1 and p.data_bundle["評分"]["data"]["total"] == 82
    print("  ok")

    print("== selftest 4/6: panel full(3 分析師→辯論→風控→報告)==")
    g = _Http([txt("基本面"), txt("技術籌碼"), txt("風險"), txt("多方"), txt("空方"),
               txt("hold"), txt("風控OK"), txt("最終報告")])
    p = discuss("stock", bundle, mode="full", gemini_http=g)
    assert p.ok and len(p.per_analyst) == 3 and g.calls == len(PANELS["stock"]) + 5
    assert p.debate.get("verdict") == "hold" and p.risk_review.get("text") == "風控OK" and p.text == "最終報告"
    print("  ok")

    print("== selftest 5/6: panel 無資料 → Fail Loud(不呼叫 LLM)==")
    g = _Http([txt("不該被呼叫")])
    p = discuss("stock", {"評分": {"ok": False, "error": "來源全敗"}}, mode="lite", gemini_http=g)
    assert p.ok is False and g.calls == 0
    print("  ok")

    print("== selftest 6/6: discuss_stock / summarize_tab 用注入工具 ==")
    g = _Http([txt("a"), txt("b"), txt("c"), txt("多"), txt("空"), txt("hold"), txt("風控"), txt("報告")])
    p = discuss_stock("2330", gemini_http=g, tools=tools, mode="full")
    assert p.ok and p.data_bundle["get_stock_score"]["data"]["total"] == 82 and p.text == "報告"
    g2 = _Http([txt("本頁總結")])
    p2 = summarize_tab("任意頁", bundle={"重點": {"ok": True, "data": {"x": 1}, "provenance": {}}}, gemini_http=g2)
    assert p2.ok and p2.text == "本頁總結"
    print("  ok")

    print("\nai_qa_service selftest 全部通過 ✅")
    return 0


if __name__ == "__main__":
    raise SystemExit(_selftest())

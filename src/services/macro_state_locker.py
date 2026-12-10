"""
macro_state_locker.py — L3 策略層：AI 解讀引擎 + 實體狀態鎖 v2.0
------------------------------------------------------------------
架構分工（理科 / 文科）：
  calculate_system_state(macro_numbers) → dict   [理科：Python 算曝險]
  MacroStateLocker.execute_and_lock(system_state, news_list)
    → 呼叫 Gemini AI（只輸出 analysis_summary）
    → 合併 system_state + AI 解讀 → 原子寫入 macro_state.json

前端 (app.py) 只需呼叫 load_macro_state() 唯讀讀取。
"""
from __future__ import annotations

import json
import os
import re
from typing import Callable

from shared import signal_thresholds as _ST
from src.config import TAIWAN_ADVISOR_PERSONA as _PERSONA
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


# ── 預設 Fail-safe 狀態 ─────────────────────────────────────
_DEFAULT_STATE: dict = {
    "market_regime": "系統異常",
    "systemic_risk_level": "危險",
    "exposure_limit_pct": 0,
    "Macro_Phase": "系統異常",
    "analysis_summary": (
        "系統防護機制啟動：無法取得有效的總經與新聞數據，"
        "強制將風險部位降至零。請執行 AI 裁決後更新。"
    ),
    "timestamp": "",
}

# ── 硬否決紅線常數 SSOT（v19.178 AI-SSOT）──────────────────────────
# 原為 calculate_system_state() 內 inline 裸數字（-35000 / 30）。抽出理由：
# `section_news_ai` 的 AI context 需要**如實告訴 LLM 這條硬否決線**，若在 prompt
# 內另抄一份數字 → 兩處各自漂移（§3.3 反捏造）。數值完全未變，僅具名。
# ⚠️ 與 `shared/macro_buckets.fut_net`（黃 -10000 / 紅 -20000，籌碼桶燈號）
#    **刻意不同源**：那組是「短線急殺桶」的分級燈；本常數是「曝險上限硬否決」
#    的單一觸發線，且必須**與指數跌破 MA5 同時成立**才生效，門檻更嚴屬設計。
MACRO_VETO_FUTURES_NET_SHORT_LOTS: float = -35000.0
"""外資期貨淨口硬否決線（單位：TX 當量口＝大台淨口＋0.25×小台淨口）。
淨口 < 本值 **且** 指數跌破 MA5 → 強制曝險上限 MACRO_VETO_FUTURES_EXPOSURE_CAP_PCT。
原 calculate_system_state inline `-35000`。"""

MACRO_VETO_FUTURES_EXPOSURE_CAP_PCT: int = 30
"""外資期貨硬否決觸發後的曝險上限（%）。原 calculate_system_state inline `30`。"""

MACRO_VETO_SAHM_EXPOSURE_CAP_PCT: int = 20
"""薩姆規則（美國衰退警報）觸發後的曝險上限（%）。原 inline `20`。"""

MACRO_VETO_PMI_CONTRACTION_LEVEL: float = 48.0
"""PMI 連兩月硬否決的收縮水位。連續兩月 < 本值 → 曝險上限降至
MACRO_VETO_PMI_EXPOSURE_CAP_PCT。原 inline `48`。
⚠️ 與 `shared/macro_buckets.ism_pmi`（黃 50 / 紅 46）刻意不同源：那是桶燈號分級，
本值是「連兩月」複合條件的硬否決線，取兩者之間的 48 屬設計。"""

MACRO_VETO_PMI_EXPOSURE_CAP_PCT: int = 40
"""PMI 連兩月收縮觸發後的曝險上限（%）。原 inline `40`。"""

MACRO_EXPOSURE_BULLISH_MIN_PCT: int = 70
"""曝險 ≥ 本值 → 風險等級「安全」/ 市場體制「多頭」。原 inline `70`。"""

MACRO_EXPOSURE_NEUTRAL_MIN_PCT: int = 40
"""曝險 ≥ 本值（且 < BULLISH）→「警告」/「震盪」；< 本值 →「危險」/「空頭」。原 inline `40`。"""

# ── AI 核心 Prompt 模板（台股AI戰情室 v3.0）──────────────────
_PROMPT_TEMPLATE = """\
# 台股 AI 戰情室：總體經濟與大盤判讀提示語

## Role（角色定義）
你是「台股 AI 戰情室」首席總經分析師，擁有 20 年台股與全球宏觀研究經驗。
你的任務是整合量化指標、籌碼數據與財經新聞，輸出一份精確、可直接指導操作的大盤戰情判讀報告。

## Absolute Constraints（絕對約束）
1. 資訊隔離：【絕對禁止】腦補或使用預訓練知識中的具體數字。解讀必須 100% 基於下方 Data 標籤內的內容。
2. 絕對服從：你必須絕對服從系統計算出的「曝險上限 (exposure_limit_pct)」。曝險 <{exposure_neutral_min_pct}% → 系統已判「危險／空頭」，解讀必須偏向防禦；曝險 ≥{exposure_bullish_min_pct}% → 系統已判「安全／多頭」，可偏向樂觀。（此為系統分級門檻，與畫面同源）
3. 標的禁令：【絕對禁止】在報告中建議任何個股、ETF 或特定標的。
4. 百分比禁令：analysis_summary 中不得出現任何持股百分比數字（如「60%」「持股七成」）。

## Input Data
<System_State>
{system_state_json}
</System_State>

<Macro_Quantitative_Data>
{macro_data_str}
</Macro_Quantitative_Data>

<News_Headlines>
{news_string}
</News_Headlines>

## Output Protocol（輸出協議）
請直接輸出符合以下格式的 JSON（禁止包含任何 ```json 標記或說明文字）：
{{
  "traffic_light": "🟢 多頭市場|🟡 震盪整理|🔴 空頭防禦（三選一，須與 exposure_limit_pct 一致）",
  "market_level": "大盤位階與 BIAS240 評價（25 字以內）",
  "data_deep_dive": "資金國際連動、法人散戶博弈、潛在背離隱患的深度解析（80 字以內）",
  "risk_warning": "具體系統性風險警示，最多 3 點以頓號分隔（50 字以內，無重大風險則輸出「暫無重大風險」）",
  "strategy": "大盤戰略方向與操作建議（45 字以內，不可含持股百分比數字）",
  "analysis_summary": "精煉一句話總結，語氣冷靜客觀（25 字以內，不可含百分比數字）"
}}"""


def _default_gemini_call(prompt: str) -> str:
    """內建 Gemini API 呼叫,自動 fallback 多模型。
    A1 v18.386:HTTP 細節抽至 src.services.ai_fetcher.post_gemini SSOT。"""
    _key = os.environ.get("GEMINI_API_KEY", "")
    if not _key:
        return "⚠️ 缺少 GEMINI_API_KEY"
    from src.services.ai_fetcher import post_gemini
    text, _ = post_gemini(
        _key, prompt,
        models=["gemini-2.5-flash-lite", "gemini-2.5-flash",
                "gemini-2.0-flash", "gemini-2.0-flash-lite"],
        persona=_PERSONA,
        temperature=0.3,
        max_tokens=600,
        timeout=120,
        retries_per_model=1,
        retry_after_parse=False,
        inter_model_sleep=0,
    )
    return text or "⚠️ AI 服務暫時無法使用(已嘗試所有模型)"


class MacroStateLocker:
    """
    AI 總裁決引擎。

    Parameters
    ----------
    llm_client : callable, optional
        接受 (prompt: str) → str 的可呼叫物件。
        預設使用內建 _default_gemini_call（直接呼叫 Gemini REST API）。
        測試時可傳入 mock，避免 HTTP 呼叫。
    state_file_path : str
        實體狀態鎖檔案路徑，預設 macro_state.json。
    """

    def __init__(
        self,
        llm_client: Callable[[str], str] | None = None,
        state_file_path: str = "macro_state.json",
    ) -> None:
        self._llm = llm_client or _default_gemini_call
        self.state_file_path = state_file_path
        self.default_state = _DEFAULT_STATE.copy()

    # ── 公開入口 ────────────────────────────────────────────
    def execute_and_lock(
        self,
        system_state: dict,
        news_list: list[str],
        macro_context: str = "",
    ) -> bool:
        """
        接收 Python 預算好的 system_state（理科），呼叫 AI 生成 4 段判讀報告（文科），
        合併後原子寫入 macro_state.json。

        Returns True on success, False on failure (fail-safe written).
        """
        news_str = (
            "\n".join(f"- {n}" for n in news_list)
            if news_list
            else "無重大異常新聞"
        )
        state_json_str = json.dumps(system_state, ensure_ascii=False, indent=2)
        prompt = self._build_prompt(state_json_str, news_str, macro_context)

        try:
            raw_response = self._llm(prompt)
            if raw_response.startswith("⚠️"):
                raise ValueError(raw_response)

            ai_out = self._extract_json(raw_response)
            final = {
                **system_state,
                "exposure_limit_pct": max(
                    0, min(100, int(system_state.get("exposure_limit_pct", 0)))
                ),
                "traffic_light":   str(ai_out.get("traffic_light", "")),
                "market_level":    str(ai_out.get("market_level", "")),
                "data_deep_dive":  str(ai_out.get("data_deep_dive", "")),
                "risk_warning":    str(ai_out.get("risk_warning", "")),
                "strategy":        str(ai_out.get("strategy", "")),
                "analysis_summary": str(ai_out.get("analysis_summary", "")),
                "timestamp": _now_str(),
            }
            self._write_state_lock(final)
            print(f"[MacroStateLocker] ✅ {final.get('market_regime')} / "
                  f"曝險上限 {final['exposure_limit_pct']}%")
            return True

        except Exception as _e:
            print(f"[MacroStateLocker] ❌ {scrub_secrets(str(_e))}，啟動 Fail-safe")
            _fs = self.default_state.copy()
            _fs["timestamp"] = _now_str()
            self._write_state_lock(_fs)
            return False

    def lock_system_state_only(self, system_state: dict) -> dict:
        """Write rule-based system_state to the state lock without calling AI.

        AUD-C21（2026-10-16）：回傳**實際落檔的那一份** dict（舊 UI 呼叫端不接回傳值，行為不變）——
        新 UI 寫端（`risk_cap_apply`）拿它經 `write_state_snapshot` 原樣再寫一份到 `macro_state.json`，
        兩個檔逐位元組相同（同一個 `timestamp`，⛔ 不呼叫兩次各取一次時鐘）。

        DL-f1-s13／s65：呼叫端（§十一）會在 `system_state` 裡多帶 `m1b_m2_data_month`
        （本次計分實際用到的 M1B/M2 資料月；代理／缺值 → None），照 `**system_state` 原樣落檔。
        裁決產生時間仍是 `timestamp`；有效期限由 `get_macro_state` 依它判
        （`shared.staleness.MACRO_VERDICT_MAX_AGE_DAYS`）。
        """
        # 批 Z34（Q-z14）：收到 `calculate_system_state` 的 fail-safe（「系統異常」）時，摘要沿用 `_DEFAULT_STATE`
        #   原句（與 execute_and_lock 失敗時寫下的 fail-safe 同形），不寫「曝險上限 0%（Python 規則引擎計算）」。
        _failsafe = system_state.get("market_regime") == _DEFAULT_STATE["market_regime"]
        final = {
            **system_state,
            "exposure_limit_pct": max(0, min(100, int(system_state.get("exposure_limit_pct", 0)))),
            "analysis_summary": (
                _DEFAULT_STATE["analysis_summary"] if _failsafe
                else f"曝險上限 {system_state.get('exposure_limit_pct', 0)}%（Python 規則引擎計算）"),
            "timestamp": _now_str(),
        }
        self._write_state_lock(final)
        return final

    def write_state_snapshot(self, state_dict: dict) -> None:
        """把一份**已組好**的快照原子寫入 `state_file_path`（AUD-C21；與 `lock_system_state_only` 同一支寫檔）。

        ⛔ 不補 `timestamp`／`analysis_summary`、不夾 `exposure_limit_pct` —— 呼叫端給的就是最終內容
        （新 UI 雙寫：第二個檔要與第一個檔逐位元組相同）。
        """
        self._write_state_lock(state_dict)

    # ── 內部方法 ────────────────────────────────────────────
    def _build_prompt(self, state_json_str: str, news_str: str, macro_context: str = "") -> str:
        # v19.178 AI-SSOT：曝險分級門檻改插值,不在 prompt 內寫死(§3.3)。
        # 原文寫「≤30% 防禦」與 calculate_system_state 實際的「<40% = 危險/空頭」
        # 不一致 —— 曝險 30~40% 時系統已判空頭,AI 卻可能仍讀成「不到防禦線」。
        return _PROMPT_TEMPLATE.format(
            system_state_json=state_json_str,
            macro_data_str=macro_context or "（量化數據未提供）",
            news_string=news_str,
            exposure_neutral_min_pct=MACRO_EXPOSURE_NEUTRAL_MIN_PCT,
            exposure_bullish_min_pct=MACRO_EXPOSURE_BULLISH_MIN_PCT,
        )

    def _extract_json(self, raw_text: str) -> dict:
        """清洗 LLM 輸出，強制取出 JSON。"""
        text = re.sub(r"```json|```", "", raw_text).strip()
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"LLM 回傳無法解析為 JSON：{raw_text[:120]}")

    def _write_state_lock(self, state_dict: dict) -> None:
        """原子寫入，防止 Streamlit 讀取到寫入一半的殘缺 JSON。"""
        temp_path = self.state_file_path + ".tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(state_dict, f, ensure_ascii=False, indent=4)
            os.replace(temp_path, self.state_file_path)
        except BaseException:
            # AUD-C24：寫入或 os.replace 失敗（含 KeyboardInterrupt）⇒ 清掉本次留下的 .tmp，原例外原樣上拋（⛔ 不吞）。
            #   清理本身失敗（OSError）只放棄清理，⛔ 不蓋過原例外。成功路徑的寫檔語意（暫存檔＋os.replace）一個字不變。
            try:
                os.remove(temp_path)
            except OSError:
                pass
            raise


# ── 前端唯讀工具函式 ────────────────────────────────────────
def load_macro_state(state_file_path: str = "macro_state.json") -> dict:
    """
    Streamlit 前端唯讀讀取實體狀態鎖。
    讀取失敗時回傳 default_state，確保 UI 不崩潰。

    `exposure_limit_pct` 契約（v19.171）：檔內有值 → int；**缺 key → None**，
    語意是「本次沒有硬否決天花板」，而**不是**「天花板 = 0%」。
    """
    return _load_macro_state_checked(state_file_path)[0]


def _load_macro_state_checked(state_file_path: str = "macro_state.json"):
    """`load_macro_state` 的本體：回 (state, 讀檔/解析例外或 None)。

    B6-r5(2026-09-27):讀檔／JSON 失敗時 `load_macro_state` 降級成 `_DEFAULT_STATE`
    (行為不變),但 strict 呼叫端要的是**原始例外**,不是降級後的「系統異常」。
    """
    try:
        with open(state_file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # v19.171 §1 Fail Loud:**缺 key → None,不得靜默填 0**(等價 fillna(0))。
        # 原本 `int(data.get(..., 0))` 的災難路徑:macro_state.json 有合法
        # market_regime 但缺這個欄位(手改 / 部分寫入 / 舊版格式)時 →
        # get_macro_state 會回 exposure_limit_pct=0 →
        # `Cap('系統風險上限', 0, 'macro_state 規則引擎（分數計算：VIX／PMI／M1B-M2／BIAS240／PCR；三大硬否決紅線：薩姆／PMI／外資期貨）')`
        # → 全站顯示「最終建議持股 0%」,而且理由文案**謊稱**是規則引擎的硬否決。
        # 真實的 0% 只能來自 `calculate_system_state` 實際算出 0(它一定寫這個 key),
        # 不能來自「欄位缺失」。None → 下游 `get_macro_state` 視為「無 cap」。
        # 注意:值存在但無法轉 int(如 "N/A")仍走 except → _DEFAULT_STATE(行為不變)。
        _exposure_raw = data.get("exposure_limit_pct")
        data["exposure_limit_pct"] = (
            int(_exposure_raw) if _exposure_raw is not None else None)
        return data, None
    except Exception as _e:  # noqa: BLE001 — 降級同修前;例外交給 strict 呼叫端
        return _DEFAULT_STATE.copy(), _e


# ── ① 總經→選股 接線（v19.148）：canonical macro_state 契約 ──────────────
# regime 中→英正規化 SSOT。macro_state.json 存中文 market_regime、warroom_summary 已英文;
# 消費端(個股頁加碼三問 / 個股組合評分 / AI regime)一律用英文 {bull,neutral,caution,bear}。
_REGIME_ZH_TO_EN: dict = {
    "多頭": "bull", "多頭市場": "bull",
    "震盪": "neutral", "震盪整理": "neutral", "盤整": "neutral",
    "空頭": "bear", "空頭防禦": "bear",
    "系統異常": "neutral",   # fail-safe → 中性(不誤判多空方向)
}
_REGIME_EN = ("bull", "neutral", "caution", "bear")


def _is_finite_number(value) -> bool:
    """value 是否為有限實數（None / 非數字 / NaN / inf → False）。

    C1 v19.182：`get_macro_state` 判 `is_loaded` 用。原本只判 `is not None`，
    健康分為 NaN 時會被當成「已評估」，再一路傳進姿態油門變成 nan% 持股。
    """
    try:
        _f = float(value)
    except (TypeError, ValueError, OverflowError):   # OverflowError(超大 int)視同非有限(批 Y2,X2-n2)
        return False
    return _f == _f and _f not in (float('inf'), float('-inf'))


def normalize_regime(value) -> str:
    """任意 regime 字串(中/英/含 emoji/市場後綴)→ 英文 {bull,neutral,caution,bear}。

    無法辨識 / 空 → "neutral"(§1:寧中性不誤判多空)。修 ai_qa_service `_regime()` 原本
    回中文 → WEIGHT_TABLES(英文 key)永遠 fallback neutral 的 bug(v19.148 ①接線)。
    """
    if not value:
        return "neutral"
    s = str(value).strip()
    if s.lower() in _REGIME_EN:
        return s.lower()
    for _zh, _en in _REGIME_ZH_TO_EN.items():
        if _zh in s:          # 容 emoji/後綴,如 "🟢 多頭市場" 命中 "多頭市場"
            return _en
    return "neutral"


def get_macro_state(warroom_summary: dict | None = None, *,
                    state_file_path: str = "macro_state.json",
                    strict: bool = False,
                    now=None,
                    require_valid_risk_cap: bool = False,
                    risk_cap_state_file_path: str | None = None) -> dict:
    """『總經 tab 已算好的狀態』→ 全站唯一的 canonical 總經契約（① 接線 + C1 仲裁）。

    來源優先序（§2.1 上層贏、**禁止平均**）::

        1. warroom_summary['effective_regime']    ← 紅綠燈決策樹的生效結論（P1）
        2. warroom_summary 原始欄位重算 arbiter    ← 舊 session / section_state
                                                     只寫了 primitives 的相容路徑
        3. macro_state.json['market_regime']      ← AI 鎖定快照（規則引擎曝險分級）
        4. 皆無 → 'unknown'（**不是** 'neutral'）

    📌 DEC-075 D-1(a)（2026-10-23，含 QA3 MUST-R1 回修）：warroom **存在**而健康分非有限時，第 3 條**不生效** ——
    原因標「缺真實廣度」（`SOURCE_UNEVALUATED_BREADTH`）、或代理廣度不計分
    （`shared.signal_thresholds.BREADTH_PROXY_SCORING_ENABLED` 為 False）⇒ 位階 'unknown'、`is_loaded=False`。
    旗標為 True 且原因不是廣度時照舊退第 3 條。~~warroom **不存在**時第 3 條照舊生效（本批未改）。~~
    📌 DH-REGIME-NOWARROOM（2026-10-23，PR #910，有意識的更新，⛔ 不是漏刪；決策者 AI 總管，依兩組獨立調查裁定冷啟動
    屬 DEC-075 D-1(a) 射程）：warroom **不存在**（冷啟動未載入；或 `calc_traffic_light` 三源全空、warroom 被移除）
    且代理廣度不計分（同一旗標為 False）時，第 3 條**同樣不生效** ⇒ `UNLOADED_VERDICT`（'unknown'／⬜／
    `SOURCE_UNLOADED`）、對外 `is_loaded=False`。內部 strict 拋錯／`file_error` 判斷照舊（有效檔不拋）；
    `exposure_limit_pct`（Risk Cap，DEC-044／048）照舊讀檔、不受影響。旗標為 True 時第 3 條照舊生效（舊語意）。

    Returns:
        dict::

            {
              'regime':             'bull'|'neutral'|'caution'|'bear'|'unknown',
              'light':              '🟢'|'🟡'|'🔴'|'⬜',
              'source':             哪條分支/來源生效（regime_arbiter.SOURCE_*）,
              'trend_regime':       趨勢面**輸入**（raw mkt_info['regime']），僅供揭露,
              'health':             float | None,
              'defense':            bool,
              'exposure_limit_pct': int | None,
              'traffic_light':      str | None（燈號卡的中文 label）,
              'is_loaded':          bool,
            }

    C1 v19.182 修了什麼
    -------------------
    舊碼 `normalize_regime(_wr.get("regime"))` 讀的是 **raw `mkt_info['regime']`**
    —— 那是趨勢面**輸入**，不是紅綠燈的結論。於是 `regime='bull'` 但健康分跌破
    防禦門檻的那天，總經頁燈號卡印 🔴 空頭防禦，而吃本函式的置底常駐條 /
    ETF 配置橫幅 / 個股組合評分照樣拿到 `'bull'`。現在一律走
    `shared.regime_arbiter`（與燈號卡同一個仲裁器）。

    另修 §1 違規：未評估時舊碼經 `normalize_regime(None)` 回 `'neutral'`
    —— 把「不知道」偽裝成「判斷為震盪」。現改回 `'unknown'` + `light='⬜'`。

    純函式:warroom_summary 由 caller 從 session 傳入(本層不碰 session_state);只讀檔。

    strict(v2「💼 我的持股」總經位階／建議水位卡用;預設 False = 既有行為一字不變):
      True → **讀不出來 ≠ 未評估**。warroom 不可用、且 `state_file_path` **存在**卻不可用
      (讀檔／JSON 失敗被 `load_macro_state` 降級成 `_DEFAULT_STATE`、或檔內就是
      `execute_and_lock` 失敗時寫下的 Fail-safe「系統異常」、或缺 `market_regime`)
      → `raise`,不回 is_loaded=False —— 否則 caller 會把「總經讀壞了」畫成
      「本輪未評估」(§1 靜默失敗)。檔案**不存在**仍回未評估(那才是真的還沒評估)。
      warroom **可用**、檔存在卻不可用(B6-r4)→ 不拋(位階由 warroom 撐得住),
      但回傳多一個 `file_error` 鍵(str)—— 曝險上限那條輸入是讀壞了,不是「沒有天花板」。
      只有這一種情形才有該鍵;strict=False 一律沒有。

    require_valid_risk_cap（批 Z66，客戶 2026-10-16 Q1；預設 False = 既有行為一字不變，舊 UI 不傳）:
      True → `exposure_limit_pct`（系統風險上限）**只**取自 `shared.risk_cap_policy.is_valid_risk_cap_snapshot`
      為 True 的檔（`required_core_ok is True` 且規則版本＝現行）；其餘檔（舊 UI 寫的、批 Z66 以前的、
      核心不齊的）→ `exposure_limit_pct=None`（＝沒有系統風險上限 ⇒ 新頁「建議持股：無法判定」）。
      7 天有效期照舊由上方 `macro_state_is_expired` 判（同一條）。⚠️ 只管**上限**這一個值：
      位階（來源優先序第 3 條）、`is_loaded`、`strict` 的拋錯判斷一律不受影響。
      新 UI（`src/ui/views/**`）與它呼叫的服務經 `allocation_service.get_allocation(require_valid_risk_cap=True)`
      ／`get_macro_regime(require_valid_risk_cap=True)`／`ai_qa_service.run_agent(require_valid_risk_cap=True)` 傳入。
      📌 AUD-C21（客戶 2026-10-16，有意識的變更，⛔ 不是漏改）：上段「只取自…為 True 的檔」的那個檔，自本批起是
      新 UI 自己的 `risk_cap_state_file_path`（預設 ＝ `state_file_path` 同目錄的
      `shared.risk_cap_policy.RISK_CAP_STATE_FILE`；production 兩者都用預設 ⇒ `risk_cap_state.json`），
      **不再是** `state_file_path`（`macro_state.json`，舊 UI 每次寫入都會整份覆寫它）。收件條件：讀得出來、
      `market_regime` 非 None／「系統異常」、`macro_state_is_expired` 為 False（看**它自己的** timestamp）、
      `is_valid_risk_cap_snapshot` 為 True、`exposure_limit_pct` 有值。⛔ 沒有退回讀 `macro_state.json`
      上限的路（沒有新檔 ⇒ 沒有上限 ⇒「無法判定」）。位階／`is_loaded`／strict 拋錯／舊檔的 `file_error`
      一律照舊只看 `state_file_path`（AUD-C22 不在本批）。
      回傳 dict 多一個鍵 `risk_cap_disclosure`（`shared.risk_cap_policy.RiskCapDisclosure`；收了新檔的上限才有值，
      否則 None）—— 資料完整性揭露與上限出自**同一次讀檔**。strict ＋ 新檔**存在卻讀不出來** ⇒ 帶
      `file_error`（舊檔沒有 `file_error` 時才帶；舊檔的 `file_error` 逐字不變）。新檔不存在 ⇒ 沒有上限（不是錯誤）。
      旗標關（預設、舊 UI）⇒ 本段全部不執行、回傳逐鍵同修前。
      📌 AUD-C21 B1（AI 總管決策）：上句「舊檔的 `file_error` 逐字不變」只在 warroom **不可用**時成立；
      旗標開 ＋ warroom 可用 ⇒ ⛔ 不帶舊檔的 `file_error`（新 UI 的上限不讀舊檔、位階不靠舊檔）。
      新檔上限值格式不對（字串／bool／NaN／非整數／超出 0~100）⇒ 沒有上限，strict 帶新檔的 `file_error`。
    """
    from shared import regime_arbiter as _RA

    _wr = warroom_summary or {}
    _read_exc = None   # B6-r5:只在 strict 取原始讀檔／解析例外
    try:
        if strict:
            _file, _read_exc = _load_macro_state_checked(state_file_path)
            _file = _file or {}
        else:
            _file = load_macro_state(state_file_path) or {}
    except Exception:  # noqa: BLE001 — 檔讀不到當未評估,不炸
        _file = {}

    # C1 v19.182:`health_score` 存在但不是有限數（上游把 score 餵成 NaN 時
    # `round(nan, 1)` 仍是 nan，`is not None` 為 True）→ 舊碼會判 is_loaded=True
    # 再一路把 nan 傳進姿態油門。NaN 不是一個健康分，視同未載入（§1）。
    _wr_ok = bool(_wr) and _is_finite_number(_wr.get("health_score"))
    # ── DEC-075 D-1(a)（客戶 2026-10-23，行為變更，有意識的修改，⛔ 不是漏刪）──────────────
    # 上一行 `_wr_ok`（C1 v19.182「NaN 視同未載入」）**本身一字未改**；新增的是它的一個例外讀法：
    # warroom 健康分非有限數、**且** warroom 自己標明原因是「缺真實市場廣度」
    # （`regime_source == SOURCE_UNEVALUATED_BREADTH`，DEC-074 B）⇒ warroom **仍是權威來源**：
    # 位階一併未評估（`regime='unknown'`、`is_loaded=False`），⛔ 不退 `macro_state.json`
    # 規則引擎位階（客戶原文「不允許…靜默 fallback 到另一套規則引擎產生位階結論」）。
    # ⚠️ 只限 breadth 原因：其他原因的 health 非有限（F1 三源全敗＝`SOURCE_UNLOADED`、上游 NaN…）
    # 照舊視同 warroom 不存在、退檔案位階（C1 v19.182／AUD-C22 其餘語意不動）。
    # 舊理由（「NaN 不是一個健康分」）仍成立；被權衡掉的只是「health 缺席 ⇒ 一律退檔」。
    # ── DEC-075 D-1(a) 回修（QA3 MUST-R1，2026-10-23，行為變更，有意識的修改，⛔ 不是漏刪）────────────
    # 舊讀法（上段第 3 句）：「⚠️ 只限 breadth 原因：其他原因的 health 非有限 … 照舊視同 warroom 不存在、退檔案位階」。
    # 破口：^TWII 全滅時（ADL 與旌旗備援兩個代理廣度都源自 ^TWII ⇒ 旌旗整包缺、大盤分也缺、法人／期貨還在），
    #   L2 `calc_traffic_light` 沒有「被擋下的代理值」可觸發 breadth 原因 ⇒ 標 `SOURCE_UNLOADED`
    #   ⇒ 舊讀法退回 `macro_state.json` 規則引擎位階、`is_loaded=True` ⇒ AI 評分用該位階權重、找標的頁套濾網
    #   ＝ DEC-075 不採用的 (b)（「資料越少、結論越多」）。
    # 新讀法：代理廣度不計分（`shared.signal_thresholds.BREADTH_PROXY_SCORING_ENABLED` 為 False）時，
    #   repo 內沒有任何能讓健康分成立的真實廣度 ⇒ warroom 存在而 health 非有限，**不論 L2 標的原因為何**，
    #   健康分都必然受「缺真實廣度」所限 ⇒ 位階一併未評估（與上方 breadth 原因分支**同一輸出**），⛔ 不退檔。
    #   L2 的原因標記／擋燈文案／油門／explainer 一律不動（QA3 實測放寬 L2 會讓失敗態 golden 變紅）。
    # 舊理由（「非 breadth 原因的未評估，檔案位階是合法的第 3 順位來源」）在旗標開啟（代理計分）時仍成立 ——
    #   旗標開 ⇒ 本條不觸發、行為同上段舊讀法；被權衡掉的只是「旗標關時仍容許退檔」。
    # ~~warroom 不存在（`not _wr`）的路徑**本條不碰**（總管裁定事項，見回報）。~~
    # 📌 2026-10-23 更新（有意識的更新，⛔ 不是漏刪；決策者 AI 總管）：warroom 不存在路徑改由下方 `_nowr_no_real_breadth` 處理。
    _wr_no_real_breadth = (bool(_wr) and not _wr_ok
                           and not _ST.BREADTH_PROXY_SCORING_ENABLED)
    _wr_breadth = (bool(_wr) and not _wr_ok
                   and (_wr.get("regime_source") == _RA.SOURCE_UNEVALUATED_BREADTH
                        or _wr_no_real_breadth))
    _file_ok = bool(_file) and _file.get("market_regime") not in (None, "系統異常")
    # DL-f1-s65（客戶 2026-10-02 頁 1 ③「裁決設有效期限」）：過期裁決**視同不存在**——
    # 不進位階、不給曝險上限（＝建議持股上限）、strict 也不當「讀壞了」拋（過期 ≠ 讀壞）。
    # 走的全是「檔案不存在」那條既有路徑；`now` 只給測試注入。
    _file_expired = _file_ok and macro_state_is_expired(_file, now=now)
    if _file_expired:
        _file_ok = False
    # DEC-075 D-1(a)：`_wr_breadth` 時 warroom 仍是權威來源（位階＝未評估）⇒ 下方 strict 拋錯／`file_error`
    #   判斷視同「有來源撐住」；回傳的 `is_loaded` 在組 `_out` 前另行改回 False（見下）。
    _is_loaded = _wr_ok or _file_ok or _wr_breadth
    # ── DH-REGIME-NOWARROOM（2026-10-23，PR #910，行為變更，有意識的修改，⛔ 不是漏刪）────────────────────────
    # 舊讀法（上方 DEC-075 D-1(a) 回修段末句）：「warroom 不存在（`not _wr`）的路徑**本條不碰**」⇒ 冷啟動／warroom 被 pop
    #   時仍退 `macro_state.json` 規則引擎位階（`SOURCE_FILE_RULE_ENGINE`）、`is_loaded=True`。
    # 破口：同一畫面**載入前**顯示規則引擎多空、**載入後**顯示 ⬜ —— 使用者無法辨識結論來源已換，
    #   正是客戶 DEC-075 D-1(a) 原文「不允許在使用者無法清楚辨識的情況下，靜默 fallback 到另一套規則引擎產生位階結論」。
    #   總管依兩組獨立調查裁定冷啟動屬 D-1(a) 射程（客戶 2026-10-23 指示不得只登 BACKLOG 延後）。
    # 新讀法：warroom 不可用、不是上方 breadth 分支、檔案有效、且代理廣度不計分（**呼叫當下**讀 L0 旗標）⇒
    #   位階 `UNLOADED_VERDICT`、對外 `is_loaded=False`。⚠️ 內部 `_is_loaded` **保留原值**（只在組 `_out` 前改，
    #   比照 `_wr_breadth`）⇒ 有效檔在 strict 下不拋、不讓持股頁轉紅；檔案無效／損毀時既有 strict 拋錯／`file_error` 不變。
    #   ⛔ 不動 Risk Cap：`exposure_limit_pct` 照舊從檔讀（DEC-044／048 授權的 7 天有效上限）。
    # 舊理由（「檔案位階是合法的第 3 順位來源」）在旗標為 True（代理計分）時仍成立 ⇒ 旗標 True 本條不觸發、行為同修前。
    _nowr_no_real_breadth = (not _wr_ok and not _wr_breadth and _file_ok
                             and not _ST.BREADTH_PROXY_SCORING_ENABLED)
    # 批 Z36（Q-z19，客戶 2026-10-10 核准 A）：規則引擎 ~~8 項~~數值輸入**全缺**時落檔的 fail-safe（「系統異常」＋
    #   [📌 批 Z66（客戶 2026-10-16 Q2，有意識的變更，⛔ 不是漏刪）：「全缺」自 Z66 起＝**所有啟用中的**數值輸入全缺（停用的 M1B／M2 不算）]
    #   `missing_inputs`，批 Z34；判斷式同 §十一 `section_news_ai`／`ai_qa_service`）是「缺資料、尚未形成有效評估」，
    #   不是「讀壞了」⇒ strict 也比照非 strict／檔不存在走既有未評估路徑（不拋、不帶 `file_error`）。
    #   AI 裁決失敗檔（`execute_and_lock` 寫的 fail-safe，無 `missing_inputs`）、讀檔／JSON 失敗、缺 `market_regime` 照舊。
    _file_no_data = (_file.get("market_regime") == "系統異常" and bool(_file.get("missing_inputs")))
    # B6-r5:讀檔／JSON 失敗 → 帶原始例外 repr(檔名＋例外),不帶降級後的「系統異常」;
    # 讀得出來但內容不可用(Fail-safe／缺鍵)→ 同修前帶 market_regime。
    _strict_detail = (
        f"{os.path.basename(state_file_path)}: "
        + (repr(_read_exc) if _read_exc is not None
           else f"market_regime={_file.get('market_regime')!r}"))
    if (strict and not _is_loaded and os.path.exists(state_file_path) and not _file_expired
            and not _file_no_data):
        raise RuntimeError(_strict_detail)

    # B6-r4（加性）：strict ＋ warroom 可用 ＋ 檔**存在**卻不可用 → 位階照算（warroom 撐得住），
    # 但「macro_state 曝險上限」那條輸入是**讀壞了**、不是「本次沒有天花板」。
    # 回傳 dict 多帶 `file_error`（**只在這一種情形才有這個鍵**）；預設 strict=False、
    # 檔不存在、檔可用 → 一個鍵都不多（逐位元組同修前）。
    _file_error = ""
    if (strict and _wr_ok and not _file_ok and os.path.exists(state_file_path)
            and not _file_expired and not _file_no_data):
        _file_error = _strict_detail
    # DEC-075 D-1(a)：breadth 未評估時 warroom 同樣撐得住位階（＝未評估）⇒ 檔讀壞不拋、改帶 `file_error`（同上）。
    if (strict and _wr_breadth and not _file_ok and os.path.exists(state_file_path)
            and not _file_expired and not _file_no_data):
        _file_error = _strict_detail
    # 📌 AUD-C21 B1（2026-10-16，AI 總管決策，有意識的變更，⛔ 不是漏改）：旗標開（新 UI）＋ warroom 可用時，
    #   上面那條 B6-r4 `file_error` 守的「曝險上限那條輸入讀壞了」已不成立 —— 新 UI 的上限自本批起不讀
    #   `macro_state.json`（只讀新檔）；位階又由 warroom 撐住、不靠舊檔。若照舊帶出，舊 UI 一次 AI 裁決失敗
    #   （`execute_and_lock` 寫的 fail-safe）就會把持股頁卡⑤打成紅、而新檔的有效上限一個字都沒變。
    #   ⇒ 旗標開且 warroom 可用：⛔ 不帶舊檔的 `file_error`。warroom 不可用時（位階真的落到舊檔，AUD-C22）
    #   上方 strict 拋錯與本段一律照舊；旗標關（舊 UI）逐位元組同修前。
    if require_valid_risk_cap and _wr_ok:
        _file_error = ""
    if require_valid_risk_cap and _wr_breadth:   # DEC-075 D-1(a)：位階同樣不靠舊檔（同上）
        _file_error = ""

    _health = _wr.get("health_score") if _wr_ok else None
    _exposure = _file.get("exposure_limit_pct") if _file_ok else None
    # ~~if require_valid_risk_cap and _exposure is not None:~~
    # ~~    # 批 Z66（Q1）：只認核心齊全＋現行規則版本的檔（fail-safe 方向：認不出來 ⇒ 沒有上限 ⇒「無法判定」）~~
    # ~~    from shared.risk_cap_policy import is_valid_risk_cap_snapshot~~
    # ~~    if not is_valid_risk_cap_snapshot(_file):~~
    # ~~        _exposure = None~~
    # 📌 AUD-C21（客戶 2026-10-16，有意識的變更，⛔ 不是漏刪）：舊寫法的有效判斷（核心齊全＋現行版本）**照搬**到
    #   新 UI 自己的檔；被權衡掉的只是「上限讀 `macro_state.json`」這個前提 —— 舊 UI 每次寫入都把它整份覆寫。
    _rc_disclosure = None
    if require_valid_risk_cap:
        _exposure, _rc_disclosure, _rc_error = _read_risk_cap_snapshot(
            risk_cap_state_file_path if risk_cap_state_file_path is not None
            else risk_cap_state_path(state_file_path), now=now)
        if _rc_error:
            print(f"[macro_state_locker] ⚠️ 新 UI 系統風險上限快照讀不出來 → 本輪沒有上限：{_rc_error}")
            if strict and not _file_error:
                _file_error = _rc_error
    _trend_regime = _wr.get("regime") if _wr_ok else None

    if _wr_ok:
        _eff = _wr.get("effective_regime")
        if _eff:
            # 快路徑：紅綠燈已把仲裁結果寫進 warroom（section_traffic_light）。
            # ⚠️ 不能無條件套 `normalize_regime()` —— 它不認得 'unknown'，會把它
            # 正規化成 'neutral'，等於把「未評估」重新偽裝成「震盪」（§1）。
            # 已是 canonical 值就直接用；只有非 canonical（中文 / emoji / 舊格式）
            # 才走正規化。
            _regime = str(_eff).strip().lower()
            if _regime not in _RA.REGIME_LIGHT:
                _regime = normalize_regime(_eff)
            _light = _wr.get("light") or _RA.light_for_regime(_regime)
            _source = _wr.get("regime_source") or _RA.SOURCE_NEUTRAL_FALLTHROUGH
        else:
            # 相容路徑：`section_state.py` 的 `_wr_sum.update({...})` 只寫 primitives
            # （traffic_light / health_score / regime / market_score / futures_net…），
            # 不寫 effective_regime。此處用**同一個** arbiter 由 primitives 重算 ——
            # 是同一份實作的第二個呼叫點，不是第二套演算法（給定同輸入必同輸出）。
            _v = _RA.arbitrate_regime(
                trend_regime=_trend_regime,
                market_score=_wr.get("market_score"),
                health=_health,
                futures_net_lots=_wr.get("futures_net"),
            )
            _regime, _light, _source = _v.regime, _v.light, _v.source
    elif _wr_breadth:
        # DEC-075 D-1(a)：缺真實廣度 ⇒ 位階未評估（⛔ 不退檔案位階）。
        _regime = _RA.UNEVALUATED_BREADTH_VERDICT.regime
        _light = _RA.UNEVALUATED_BREADTH_VERDICT.light
        _source = _RA.UNEVALUATED_BREADTH_VERDICT.source
    elif _file_ok and not _nowr_no_real_breadth:   # DH-REGIME-NOWARROOM：代理廣度不計分時不退檔案位階
        _regime = normalize_regime(_file.get("market_regime"))
        _light = _RA.light_for_regime(_regime)
        _source = _RA.SOURCE_FILE_RULE_ENGINE
    else:
        # §1 Fail Loud：未評估 → 'unknown' / ⬜，**絕不退回 'neutral'**。
        _regime = _RA.UNLOADED_VERDICT.regime
        _light = _RA.UNLOADED_VERDICT.light
        _source = _RA.UNLOADED_VERDICT.source

    try:
        from src.compute.macro.macro_helpers import HEALTH_DEFENSE_THRESHOLD as _HD
    except Exception:  # noqa: BLE001 — 門檻取不到用 SSOT 預設 35(macro_buckets)
        _HD = 35.0
    _defense = (_regime in ("bear", "caution")) or (
        _health is not None and float(_health) < float(_HD))

    if _wr_breadth:
        # DEC-075 D-1(a)：缺真實廣度 ⇒ 位階未評估 ⇒ 對外 `is_loaded=False`（姿態帶／濾網走既有未評估路徑）。
        _is_loaded = False
    if _nowr_no_real_breadth:
        # DH-REGIME-NOWARROOM：位階未評估（`UNLOADED_VERDICT`）⇒ 對外 `is_loaded=False`（同上）。
        _is_loaded = False

    _out = {
        "regime": _regime,
        "light": _light,
        "source": _source,
        "trend_regime": _trend_regime,
        "health": (float(_health) if _health is not None else None),
        "defense": bool(_defense),
        "exposure_limit_pct": (int(_exposure) if _exposure is not None else None),
        "traffic_light": (_wr.get("traffic_light") if _wr_ok else None),
        "is_loaded": bool(_is_loaded),
    }
    if require_valid_risk_cap:
        _out["risk_cap_disclosure"] = _rc_disclosure
    if _file_error:
        _out["file_error"] = _file_error
    return _out


def risk_cap_state_path(state_file_path: str = "macro_state.json") -> str:
    """新 UI 系統風險上限快照檔的路徑：`state_file_path` 同目錄的 `RISK_CAP_STATE_FILE`。

    預設 `macro_state.json` ⇒ `risk_cap_state.json`。讀端（`get_macro_state`）、寫端（`risk_cap_apply`）、
    AI 問答（`ai_qa_service`）一律經本函式解析，⛔ 不各自拼路徑。
    """
    from shared.risk_cap_policy import RISK_CAP_STATE_FILE
    return os.path.join(os.path.dirname(state_file_path), RISK_CAP_STATE_FILE)


def _valid_new_cap(raw):
    """AUD-C21 N1：新檔上限值必須是**真的數字**（int／float，⛔ bool、⛔ 字串）、有限、0~100、而且是整數值。

    ⛔ 不截斷：50.9 不是「50」—— 本 repo 沒有上限值的進位 SSOT（寫端 `lock_system_state_only` 一律落 int），
    非整數值 ⇒ 檔案不是寫端寫的樣子 ⇒ 視為格式錯誤。50.0 這種整數值浮點數照收（轉 int，不是捨入）。
    回 int 或 None（不合格）。只用在新檔；舊檔路徑（`_load_macro_state_checked`）一字未動。
    """
    import math as _m
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return None
    if isinstance(raw, float) and (not _m.isfinite(raw) or not raw.is_integer()):
        return None
    if not (0 <= raw <= 100):
        return None
    return int(raw)


def _read_risk_cap_snapshot(path: str, *, now=None):
    """AUD-C21：讀新 UI 的系統風險上限快照 →（上限或 None, 揭露或 None, 讀檔錯誤字串或 ""）。

    只有一種情形回上限：讀得出來、是 JSON 物件、`market_regime` 非 None／「系統異常」、未過期、
    `is_valid_risk_cap_snapshot`、`exposure_limit_pct` 是 0~100 的整數值（`_valid_new_cap`）。
    檔不存在 ⇒ `(None, None, "")`（沒有上限，⛔ 不是錯誤）；存在卻讀不出來／JSON 壞／不是物件 ⇒ 錯誤字串；
    其餘條件都過、只有上限值格式不對（字串、bool、NaN、非整數、超出 0~100）⇒ 沒有上限＋錯誤字串
    （格式錯誤的檔 ≠「無法判定」，strict 呼叫端據此轉紅）。上限值為 null／缺 ⇒ 沒有上限、不算錯誤。
    ⛔ 不讀、不退回 `macro_state.json`。
    """
    from shared.risk_cap_policy import is_valid_risk_cap_snapshot, risk_cap_disclosure_from_snapshot
    _name = os.path.basename(path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None, None, ""
    except Exception as _e:  # noqa: BLE001 — 讀壞了：據實回錯誤字串（呼叫端 log／strict 轉紅）
        return None, None, f"{_name}: {_e!r}"
    if not isinstance(data, dict):
        return None, None, f"{_name}: 內容不是 JSON 物件（{type(data).__name__}）"
    if data.get("market_regime") in (None, "系統異常"):
        return None, None, ""
    if macro_state_is_expired(data, now=now):
        return None, None, ""
    if not is_valid_risk_cap_snapshot(data):
        return None, None, ""
    _raw = data.get("exposure_limit_pct")
    if _raw is None:
        return None, None, ""
    _cap = _valid_new_cap(_raw)
    if _cap is None:
        return None, None, f"{_name}: exposure_limit_pct={_raw!r} 不是 0~100 的整數值"
    return _cap, risk_cap_disclosure_from_snapshot(data), ""


# ── 理科引擎：Python 規則計算總經狀態 ─────────────────────
#: `calculate_system_state` 的 8 個數值輸入（M2N-f3 缺值契約與 `missing_inputs` 的順序以此為準）。
_ENGINE_NUMERIC_INPUTS: tuple = (
    "VIX_Index", "ISM_PMI_or_OECD_CLI", "PMI_Prev_Month", "M1B_YoY_pct", "M2_YoY_pct",
    "BIAS240_pct", "PCR", "Futures_Net_Short",
)

#: M1B-M2 資金項（spread）用到的兩個輸入（批 Z66，客戶 2026-10-16 Q2）。
_M1B_M2_LEG_INPUTS: tuple = ("M1B_YoY_pct", "M2_YoY_pct")

#: M1B-M2 腿停用時寫進 `Macro_Phase` 的揭露字（措辭比照 `market_strategy` 的「M1B-M2 資金活水已停用…不計分」）。
M1B_M2_LEG_DISABLED_LABEL: str = "M1B-M2 資金活水已停用（不計分）"


def engine_disabled_inputs() -> tuple:
    """規則引擎**目前停用**（不計分、也不算「未評估」）的數值輸入，依 `_ENGINE_NUMERIC_INPUTS` 順序。

    批 Z66（客戶 2026-10-16 Q2）：M1B-M2 腿與 `shared.signal_thresholds.M1B_M2_LEG_ENABLED` 同步 ——
    False ⇒ `("M1B_YoY_pct", "M2_YoY_pct")`；True ⇒ `()`。**呼叫當下**才讀 L0 開關（不在 import 時綁死），
    引擎與 L3 `macro_engine_inputs`（`not_evaluated`）共用這一支，⛔ 不各自判斷。
    """
    return () if _ST.M1B_M2_LEG_ENABLED else _M1B_M2_LEG_INPUTS


def calculate_system_state(macro_numbers: dict, *, include_veto_flags: bool = False) -> dict:
    """
    Rule-based quantitative engine (理科 brain).
    包含三大硬否決紅線（Physical Lock），覆蓋分數計算結果。
    新增輸入：Sahm_Rule_Triggered / PMI_Prev_Month / Futures_Net_Short / Index_Below_MA5

    輸入單位契約（§4.1 量綱；caller 有責任先換算，本函式**不做刻度偵測**）
    ────────────────────────────────────────────────────────────────
    ==============================  ==========================================
    key                             刻度 / 單位
    ==============================  ==========================================
    ``VIX_Index``                   指數點（17.1）
    ``ISM_PMI_or_OECD_CLI``         PMI 水位（0~100，非 YoY）
    ``PMI_Prev_Month``              同上，前一月
    ``M1B_YoY_pct`` / ``M2_YoY_pct``  **百分點**（3.2 表示 3.2%，非 0.032）
    ``BIAS240_pct``                 **百分點**（+33.0 表示 +33%）
    ``PCR``                         **標準比值刻度**（0.5~2.0）⚠️ 見下
    ``Futures_Net_Short``           TX **當量口**（大台淨口 ＋ 0.25×小台淨口），負 = 淨空
    ``Sahm_Rule_Triggered``         bool
    ``Index_Below_MA5``             bool
    ==============================  ==========================================

    ⚠️ **``PCR`` 只收標準比值刻度**（0.5~2.0，與
    `src/config/config.py` `MACRO_ALERT_RULES['pcr']` 同刻度）。
    **不得**直接餵 `li_latest['選PCR']` —— 那是 `leading_indicators` 寫入時
    已 ×100 的**百分比刻度**（50~200）。歷史 bug（v19.180 B2-b 修）：實測
    126.80 直接進來 → `pcr > 1.5` 恆真 → 曝險分數系統性 −10 → 曝險上限恆低
    10 個百分點。取值端請一律經 `shared.pcr_scale.normalize_pcr_to_ratio()`
    換算；刻度不明時該 helper 回 `None`，本函式收到 None 當缺值（見下段），PCR 項不加不扣。

    缺值契約（M2N-f3，2026-10-03 批 X2；CLAUDE.md §1「缺值 ≠ 0、不得填任意預設值」）
    ────────────────────────────────────────────────────────────────
    上表 8 個數值輸入任一為缺鍵／None／非數值／NaN／±inf → **當缺**，不再代入預設值
    （修前：VIX 20、PMI 50、PMI_Prev 50、M1B 0、M2 0、BIAS240 0、PCR 1.0、Futures 0）：
      · 用到它的計分項與硬否決紅線**整條不算**（不加不扣、不觸發）；
      · M1B、M2 任一缺 → 資金項（spread）整條不算、不貼「資金緊縮」（修前缺一邊時 spread 變成
        單邊值：缺 M1B ⇒ −M2 扣分；缺 M2 ⇒ +M1B 加分）；
      · BIAS240 的「VIX 偏高或 PMI 收縮」共振條件：缺的那一個視為不成立（同修前預設值的結果）；
      · 回傳多一個 `missing_inputs`（缺的輸入鍵名，依上表順序）—— **只在有缺時才帶**，
        8 個都是有限數值時回傳與修前逐字相同。
      · ~~8 個**全缺**（且薩姆未觸發）→ 不計分，回既有 fail-safe `_DEFAULT_STATE` 的~~
        ~~regime／風險／曝險／Macro_Phase（「系統異常」）＋ `missing_inputs`（批 Z34，客戶 Q-z14）。~~
        📌 批 Z66（客戶 2026-10-16 Q2，有意識的變更，⛔ 不是漏刪）：**所有啟用中的**數值輸入全缺（且薩姆未觸發）→ 不計分，回既有 fail-safe
        `_DEFAULT_STATE` 的 regime／風險／曝險／Macro_Phase（「系統異常」）＋ `missing_inputs`（批 Z34，
        客戶 Q-z14）。M1B-M2 腿停用時「啟用中」＝其餘 6 項（見下段）；腿開啟時＝8 項（＝修前）。
    兩個 bool 輸入（Sahm／MA5）不在此列，照舊（None → False）。

    M1B-M2 腿停用（批 Z66，客戶 2026-10-16 Q2；開關 `shared.signal_thresholds.M1B_M2_LEG_ENABLED`）
    ────────────────────────────────────────────────────────────────
    開關為 False（現行）→ M1B／M2 **停用、不計分**：
      · spread 計分（＞3 → +15、＞0 → +5、＜−3 → −10）與「資金緊縮」標記整條不算 ——
        客戶：已有正式停用語意、現有證據區分力不足，⛔ 不得讓停用的訊號繼續默默抬高風險上限；
      · M1B／M2 **不算缺值**（不進 `missing_inputs`、不算進「N 項未評估」）；改回報
        `disabled_inputs`（停用的鍵名，依上表順序；**只在開關為 False 時才帶**）；
      · 上游兩邊都給了有限值時，`Macro_Phase` 多一個 `M1B_M2_LEG_DISABLED_LABEL` 揭露（停用 ≠ 缺資料）；
      · 「全缺」fail-safe 改為「**啟用中**的數值輸入全缺」—— 只有 M1B／M2 有值的輸入照樣 fail-safe。
    開關為 True → 與修前逐字相同（M1B-M2 照舊計分；無 `disabled_inputs`）。計分程式碼刻意保留不刪
    （同 `market_strategy` 的處置；重新啟用是另一次裁示，且須升 `shared.risk_cap_policy.RISK_CAP_RULESET_VERSION`）。

    `include_veto_flags`（批 Z65，客戶 2026-10-14 題2＝A；預設 False ⇒ 輸出與修前逐字相同）
    ────────────────────────────────────────────────────────────────
    True → 回傳多一個 `veto_flags`：``{"sahm", "pmi_contraction", "futures_ma5": bool,
    "fail_safe": bool}``。三條紅線的值**就是下方該分支是否實際進入**（在分支內設定，⛔ 不另寫一份
    條件重算）；~~`fail_safe=True` 只出現在「8 項數值全缺」的 fail-safe 回傳~~
    （📌 批 Z66（客戶 2026-10-16 Q2，有意識的變更，⛔ 不是漏刪））`fail_safe=True` 只出現在「**所有啟用中的**數值輸入全缺」的 fail-safe 回傳 —— 此時三條一律 False，
    語意是「**沒有評估**」，⛔ 不是「未觸發」。其餘既有鍵的值一個都不受影響。
    **為什麼是 opt-in 而不是一律帶**：舊 UI `section_news_ai` 把整份 `_system_state`
    `json.dumps` 進 AI prompt、並原樣 `**` 進 `lock_system_state_only` 落檔 —— 一律帶等於改了
    舊 UI 送給 LLM 的內容與寫出的檔（客戶 2026-10-13 舊 UI 凍結）。只有新 UI 的
    `src/services/risk_cap_apply.py` 會傳 True。

    本函式**刻意不在內部塞刻度判斷**：規則引擎的職責是「照契約算分」，
    一旦引擎自己猜刻度，錯誤就會被吸收在引擎裡、caller 永遠不會發現送錯值
    （§1：掩蓋問題 ≠ 解決問題）。守衛屬於取值端。
    """
    def _b(key):
        v = macro_numbers.get(key)
        if isinstance(v, bool): return v
        return str(v).lower() in ('true', '1', 'yes') if v is not None else False

    def _f(key):
        # M2N-f3：有限實數 → float；缺鍵／None／非數值／NaN／±inf → None（當缺，不代預設值）
        v = macro_numbers.get(key)
        return float(v) if _is_finite_number(v) else None

    _nums = {k: _f(k) for k in _ENGINE_NUMERIC_INPUTS}
    # 批 Z66（Q2）：停用的輸入不計分、也不算缺（開關 True 時 `_disabled` 為空 ⇒ 與修前逐字相同）
    _disabled = engine_disabled_inputs()
    _enabled = tuple(k for k in _ENGINE_NUMERIC_INPUTS if k not in _disabled)
    missing_inputs = [k for k in _enabled if _nums[k] is None]
    vix         = _nums["VIX_Index"]
    pmi         = _nums["ISM_PMI_or_OECD_CLI"]
    pmi_prev    = _nums["PMI_Prev_Month"]
    m1b_yoy     = _nums["M1B_YoY_pct"]
    m2_yoy      = _nums["M2_YoY_pct"]
    bias240     = _nums["BIAS240_pct"]
    pcr         = _nums["PCR"]
    futures_net = _nums["Futures_Net_Short"]  # 負值 = 淨空單
    sahm        = _b("Sahm_Rule_Triggered")
    below_ma5   = _b("Index_Below_MA5")

    # 批 Z34（Z9-n2，客戶 2026-10-10 Q-z14＝A）：~~8 項~~數值輸入**全缺**時，下方計分只剩中性基準 60，
    #   修前落檔「震盪／警告／曝險上限 60%」—— 沒有任何資料卻給出正常投資結論。改回既有 fail-safe
    #   `_DEFAULT_STATE`（「系統異常」；`get_macro_state` 既有規則視同未載入、不給曝險上限），不新增任何數字。
    #   薩姆規則 bool 已觸發屬「有資料」，照舊走下方紅線（not sahm 才短路）。至少一項有效 → 本段不進、輸出逐字不變。
    #   批 Z66（Q2）：「全缺」＝**啟用中**的數值輸入全缺（停用的 M1B／M2 有值也不能讓它逃過 fail-safe）。
    if len(missing_inputs) == len(_enabled) and not sahm:
        _fs_out = {
            "market_regime": _DEFAULT_STATE["market_regime"],
            "systemic_risk_level": _DEFAULT_STATE["systemic_risk_level"],
            "exposure_limit_pct": _DEFAULT_STATE["exposure_limit_pct"],
            "Macro_Phase": _DEFAULT_STATE["Macro_Phase"],
            "missing_inputs": missing_inputs,
        }
        if _disabled:
            _fs_out["disabled_inputs"] = list(_disabled)
        if include_veto_flags:
            # 批 Z65：fail-safe 沒有跑任何紅線 ⇒ 三條 False ＋ fail_safe=True（＝未評估，⛔ 不是「未觸發」）
            _fs_out["veto_flags"] = {"sahm": False, "pmi_contraction": False,
                                     "futures_ma5": False, "fail_safe": True}
        return _fs_out

    score = 60  # 中性基準

    # VIX 恐慌指數（缺 → 整條不算）
    if vix is not None:
        if vix >= 35:    score -= 30
        elif vix >= 28:  score -= 20
        elif vix >= 22:  score -= 10
        elif vix <= 14:  score += 10

    # PMI 經濟動能（缺 → 整條不算）
    if pmi is not None:
        if pmi < 46:     score -= 20
        elif pmi < 50:   score -= 10
        elif pmi > 55:   score += 10
        elif pmi > 52:   score += 5

    # M1B-M2 資金流動（任一缺 → 整條不算；不以 0 代入另一邊）
    # 批 Z66（Q2）：腿停用 ⇒ spread 不算（不計分、不貼「資金緊縮」）；兩邊都有值時只做停用揭露
    _leg_on = not _disabled
    _m1b_m2_both = m1b_yoy is not None and m2_yoy is not None
    spread = (m1b_yoy - m2_yoy) if (_leg_on and _m1b_m2_both) else None
    if spread is not None:
        if spread > 3:    score += 15
        elif spread > 0:  score += 5
        elif spread < -3: score -= 10

    # BIAS240 雙重共振才扣分：高乖離需同時伴隨 VIX 偏高或 PMI 收縮（缺的那一個視為不成立）
    _bias_resonance = (vix is not None and vix >= 22) or (pmi is not None and pmi < 50)
    if bias240 is not None:
        if bias240 > 15 and _bias_resonance:
            score -= 15
        elif bias240 < -10:
            score += 10

    # PCR 期權恐慌比（缺 → 整條不算）
    if pcr is not None:
        if pcr > 1.5:   score -= 10
        elif pcr < 0.7: score += 5

    # ── 初始曝險（分數計算結果）─────────────────────────────
    exposure = max(0, min(100, round(score / 10) * 10))

    # ── 三大硬否決紅線 (Hard Veto Physical Lock) ────────────
    veto_labels: list[str] = []
    # 批 Z65：各分支**實際進入**時才設 True（`include_veto_flags=True` 時輸出；預設不輸出）
    _veto_sahm = _veto_pmi = _veto_futures = False

    # v19.178 AI-SSOT：以下 6 個門檻原為 inline 裸數字，本版抽為模組常數（§3.3）。
    # **數值完全未變**，行為零位移；抽出目的是讓 AI prompt 能引用同一份真相。

    # 紅線一：薩姆規則（美國衰退警報）→ 強制上限
    if sahm:
        exposure = min(exposure, MACRO_VETO_SAHM_EXPOSURE_CAP_PCT)
        veto_labels.append("🚨薩姆規則觸發")
        _veto_sahm = True

    # 紅線二：ISM PMI 連兩月低於收縮水位 → 強制上限
    if (pmi is not None and pmi_prev is not None
            and pmi < MACRO_VETO_PMI_CONTRACTION_LEVEL and pmi_prev < MACRO_VETO_PMI_CONTRACTION_LEVEL):
        exposure = min(exposure, MACRO_VETO_PMI_EXPOSURE_CAP_PCT)
        veto_labels.append(f"⚠️PMI連兩月收縮({pmi_prev:.1f}→{pmi:.1f})")
        _veto_pmi = True

    # 紅線三：外資期貨大額淨空 + 指數跌破 MA5 → 強制上限
    if futures_net is not None and futures_net < MACRO_VETO_FUTURES_NET_SHORT_LOTS and below_ma5:
        exposure = min(exposure, MACRO_VETO_FUTURES_EXPOSURE_CAP_PCT)
        veto_labels.append(f"🚨期貨淨空{abs(futures_net):.0f}口+破MA5")
        _veto_futures = True

    # ── 依硬否決後的曝險重新評定等級 ────────────────────────
    if exposure >= MACRO_EXPOSURE_BULLISH_MIN_PCT:   risk_level, regime = "安全", "多頭"
    elif exposure >= MACRO_EXPOSURE_NEUTRAL_MIN_PCT: risk_level, regime = "警告", "震盪"
    else:                                            risk_level, regime = "危險", "空頭"

    labels = veto_labels.copy()
    if pmi is not None and pmi < 50 and not any("PMI" in l for l in labels):
        labels.append(f"PMI收縮({pmi:.1f})")
    if vix is not None and vix > 25:
        labels.append(f"VIX高波動({vix:.1f})")
    if spread is not None and spread < 0:
        labels.append("資金緊縮")
    if not _leg_on and _m1b_m2_both:                       # 批 Z66：停用 ≠ 缺資料，要說出來
        labels.append(M1B_M2_LEG_DISABLED_LABEL)
    if bias240 is not None and bias240 > 15 and _bias_resonance:
        labels.append("均線過熱")
    if missing_inputs:                                     # 批 Z9（X2-n1）：N>0 才寫，N=0 ⛔「0 項未評估」
        labels.append(f"{len(missing_inputs)} 項未評估（缺資料不計分）")
    macro_phase = "、".join(labels) if labels else "環境正常"

    _out = {
        "market_regime": regime,
        "systemic_risk_level": risk_level,
        "exposure_limit_pct": exposure,
        "Macro_Phase": macro_phase,
    }
    if missing_inputs:
        # M2N-f3：有缺才帶（8 個都有值時回傳與修前逐字相同）
        _out["missing_inputs"] = missing_inputs
    if _disabled:
        # 批 Z66（Q2）：停用的輸入（開關 False 時一律帶；True 時不帶 ⇒ 與修前逐字相同）
        _out["disabled_inputs"] = list(_disabled)
    if include_veto_flags:
        _out["veto_flags"] = {"sahm": _veto_sahm, "pmi_contraction": _veto_pmi,
                              "futures_ma5": _veto_futures, "fail_safe": False}
    return _out


# ── 工具 ────────────────────────────────────────────────────
#: `_now_str()` 寫入 `timestamp` 的格式（台北時間、不帶時區字樣）。讀寫兩端共用。
_TIMESTAMP_FMT = "%Y-%m-%d %H:%M:%S"


def _now_str() -> str:
    from datetime import datetime, timezone, timedelta
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime(_TIMESTAMP_FMT)


def macro_state_is_expired(state: dict | None, *, now=None) -> bool:
    """`macro_state.json` 裁決是否已過有效期限（DL-f1-s65）。

    依 `timestamp`（`_now_str()` 寫入的台北時間）算年齡，超過
    `shared.staleness.MACRO_VERDICT_MAX_AGE_DAYS` 日曆天 → 過期。
    `timestamp` 缺／空／解析不了，或超前現在超過 `MACRO_VERDICT_FUTURE_SKEW_DAYS` → **視為過期**（§1：確認不了裁決產生時間，
    就不得把它當成當下的天花板；對齊 `staleness.gate_for_realtime` 的 fail-safe）。

    Args:
        state: 讀出的 dict（可為 None → 過期）。
        now: 基準時間（aware datetime；測試注入）。None → 現在（台北時間）。
    """
    from datetime import datetime, timezone, timedelta
    from shared.staleness import MACRO_VERDICT_FUTURE_SKEW_DAYS, MACRO_VERDICT_MAX_AGE_DAYS
    _tz = timezone(timedelta(hours=8))
    _ts = (state or {}).get("timestamp") if isinstance(state, dict) else None
    try:
        _made = datetime.strptime(str(_ts), _TIMESTAMP_FMT).replace(tzinfo=_tz)
    except (TypeError, ValueError):
        return True
    _now = now if now is not None else datetime.now(_tz)
    if (_made - _now) > timedelta(days=MACRO_VERDICT_FUTURE_SKEW_DAYS):
        return True     # D3 QA：超前現在超過時鐘誤差 → 時間戳不可信，當過期（否則永不過期）
    return (_now - _made) > timedelta(days=MACRO_VERDICT_MAX_AGE_DAYS)

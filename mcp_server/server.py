"""mcp_server/server.py — 台股資料 MCP Server(無頭第二前端,v20 首波)。

把已過憲法把關的 L3 service 包成 MCP 工具,讓 Claude Desktop / Cursor 等 MCP client
用對話查台股。本檔為 **orchestrator**(同 app.py L6 / scripts cron)——允許**往下**跨層
import L3 service + L1 fetcher(§8.2 orchestrator 慣例:app.py / update_forward_test_freeze.py
皆如此);本檔只做「組裝 + 序列化」,不寫任何業務邏輯 / 門檻 / 公式(那些留在 L2/L3)。
⚠️ orchestrator 身分不涵蓋「去 L5 UI 取數」(方向錯,非例外)——E2 2026-08 已把 PE /
名稱 fetcher 從 `src.ui.tabs.yield_screener` 下沉到 L1 `src.data.stock.yield_pe_fetcher`。

架構定位(§8.2):
    Streamlit 網頁 (app.py, L6) ─┐
                                 ├─→ L3 Service ─→ L1 Data(多源 fallback + provenance)
    本 MCP Server (sibling)    ─┘
  現有 L1/L2/L3/UI 全部不碰,純新增 adapter → 零回歸風險。

首波工具(唯讀):
  - screen_stocks:全台股基本面選股綜合排名(= 選股網「開始選股」/ cron 凍結 **同源**
    get_ranked_picks;§8 SSOT 保證三處組裝不漂移)。

§1 fail-loud:選股缺料(季快照未就緒 / 存活池空 / 上游全敗)→ 回 ok=False + 具體 reason,
**不編造清單、不填 0**。工具例外一律轉結構化錯誤回傳(帶 source),不讓 server 崩、也不吞掉。

啟動:python -m mcp_server.server   (stdio 模式,供 Claude Desktop 掛載)
"""
from __future__ import annotations

import calendar as _cal
import datetime as _dt
import math
import re
import sys
from pathlib import Path
from urllib.parse import unquote as _unquote

# orchestrator:確保可從專案根 import src.*（同 scripts/update_forward_test_freeze.py:27）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastmcp import FastMCP  # noqa: E402 — 須在 sys.path 注入後
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

_UTC = _dt.timezone.utc

mcp = FastMCP("台股資料台(my-stock-dashboard)")


def _now_utc_iso() -> str:
    """抓取當下 UTC ISO 字串(provenance:回傳資料的 fetched_at)。"""
    return _dt.datetime.now(_UTC).isoformat(timespec="seconds")


# ── 對外介面契約輔助(MCP-CONTRACT-ASOF;純加性,不動評分／篩選數值)────────────
_ERR_MAX_LEN = 200
_TOP_N_MIN, _TOP_N_MAX = 1, 300
_RE_URL = re.compile(r"https?://[^\s\"'<>)\]]+", re.IGNORECASE)
_RE_PCT = re.compile(r"%[0-9A-Fa-f]{2}")
_RE_JWT = re.compile(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}(?:\.[A-Za-z0-9_\-]*)?")
_RE_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/\-=]{6,}")
# Cookie／Set-Cookie:整個值(含多組 a=b; c=d)遮到引號／括號／行尾;鍵可帶引號(dict／JSON repr)
_RE_COOKIE = re.compile(r"(?i)\b(set-cookie|cookie)\b[\"']?\s*[:=]\s*[\"']?[^\r\n\"'}]*")
# 金鑰型 kv:鍵與分隔符之間允許引號(`{'token':'x'}`、`"api_key": "x"`)
_RE_KV_SECRET = re.compile(
    r"(?i)\b([\w\-]*(?:token|api[_\-]?key|apikey|secret|passw(?:or)?d|authorization|auth|cookie|sig(?:nature)?)[\w\-]*)"
    r"[\"']?\s*[=:]\s*[\"']?[^\s\"',;&)}]+")
# requests／urllib3 ConnectionError 形態:host='…'、port=…(NAS 中繼站主機與埠不外露)
_RE_HOSTPORT = re.compile(r"(?i)\b(host(?:name)?|port|server|proxy)\b\s*=\s*[\"']?[^\s\"',)\]}]+[\"']?")
_RE_IPV4_PORT = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}:\d{1,5}\b")
_RE_IPV4_PRIVATE = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|127\.\d{1,3}\.\d{1,3}\.\d{1,3}"
    r"|192\.168\.\d{1,3}\.\d{1,3}|169\.254\.\d{1,3}\.\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
_RE_EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
_RE_WIN_PATH = re.compile(r"[A-Za-z]:\\[^\s\"'<>|]+")
_RE_UNIX_PATH = re.compile(r"(?<![\w:/.\-])(?:~|\.{1,2})?(?:/[\w.@+\-]+){2,}/?")
# 相對 URL(`/proxy?url=…`):以 / 開頭且帶 ? 者整段收斂(query 常夾內層 URL 與 token)
_RE_REL_URL = re.compile(r"(?<![\w:/.\-])/[^\s'\")\]]*\?[^\s'\")\]]*")
_RE_LONG_SECRET = re.compile(r"\b(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[A-Za-z])[A-Za-z0-9_\-]{24,}\b")
_RE_HEX_SECRET = re.compile(r"\b[A-Fa-f0-9]{24,}\b")


def _url_to_host(m) -> str:
    """URL → 只留 scheme://host(去 path／query／fragment／userinfo;query 常夾 token)。"""
    _u = m.group(0)
    _mm = re.match(r"(https?://)(?:[^/@\s]*@)?([^/?#:\s]+)", _u, re.IGNORECASE)
    return f"{_mm.group(1)}{_mm.group(2)}/…" if _mm else "<url>"


def _sanitize_error(msg) -> str:
    """對外錯誤字串去敏＋截斷:URL 只留主機、token／金鑰樣式與長亂碼遮蔽、檔案路徑改 <path>。

    例外訊息(FinMind／yfinance／requests)常夾完整 URL(query 帶 token)、本機路徑；MCP
    輸出會被下游 LLM／client 看見 → 不外露(§ 資安;只去敏顯示,不改 server 端 stderr log)。
    """
    try:
        _t = str(msg)
    except Exception:  # noqa: BLE001 — 連 str() 都炸 → 固定占位
        return "<unprintable error>"
    # 百分比編碼先解(最多兩層):`url=https%3A%2F%2F…%3Ftoken%3Dx` 解開後才比對得到 URL／kv 規則
    for _ in range(2):
        if not _RE_PCT.search(_t):
            break
        _t = _unquote(_t)
    _t = _RE_URL.sub(_url_to_host, _t)
    _t = _RE_JWT.sub("***", _t)
    _t = _RE_BEARER.sub(lambda m: f"{m.group(1)} ***", _t)
    _t = _RE_COOKIE.sub(lambda m: f"{m.group(1)}=***", _t)
    _t = _RE_KV_SECRET.sub(lambda m: f"{m.group(1)}=***", _t)
    _t = _RE_HOSTPORT.sub(lambda m: f"{m.group(1)}=<redacted>", _t)
    _t = _RE_IPV4_PORT.sub("<ip>", _t)
    _t = _RE_IPV4_PRIVATE.sub("<ip>", _t)
    _t = _RE_EMAIL.sub("<email>", _t)
    _t = _RE_WIN_PATH.sub("<path>", _t)
    _t = _RE_REL_URL.sub("<path>", _t)      # 須在 _RE_UNIX_PATH 之前:否則多段路徑先被吃掉、query 殘留
    _t = _RE_UNIX_PATH.sub("<path>", _t)
    _t = _RE_HEX_SECRET.sub("***", _t)
    _t = _RE_LONG_SECRET.sub("***", _t)
    _t = " ".join(_t.split())          # 換行／多空白收斂(traceback 殘片不外露多行)
    if len(_t) > _ERR_MAX_LEN:
        _t = _t[:_ERR_MAX_LEN] + "…"
    return _t


def _safe_exc(e: BaseException) -> str:
    """`TypeName: 去敏訊息`(對外 error 欄位唯一出口)。"""
    return f"{type(e).__name__}: {_sanitize_error(e)}"


def _quarter_end_iso(roc_year, season) -> str | None:
    """(民國年, 季) → 該季季末日 ISO(西元)。型別／範圍不合 → None(不猜)。"""
    try:
        from shared.roc_calendar import roc_to_gregorian_year
        _s = int(season)
        if isinstance(roc_year, bool) or isinstance(season, bool) or _s not in (1, 2, 3, 4):
            return None
        _y = roc_to_gregorian_year(int(roc_year))
        _m = _s * 3
        return _dt.date(_y, _m, _cal.monthrange(_y, _m)[1]).isoformat()
    except Exception:  # noqa: BLE001
        return None


def _snapshot_period() -> dict | None:
    """全市場基本面快照期別(latest.json:roc_year／season／updated_at);讀不到 → None。

    走 L1 `load_fundamentals_snapshot`(同選股主路徑、已快取,不額外抓取)。
    """
    try:
        from src.data.stock.fundamentals_snapshot_loader import (
            load_fundamentals_snapshot,
        )
        _meta = load_fundamentals_snapshot()[2]
        _ry, _se = int(_meta["roc_year"]), int(_meta["season"])
        return {"roc_year": _ry, "season": _se, "label": f"{_ry}Q{_se}",
                "quarter_end": _quarter_end_iso(_ry, _se),
                "updated_at": (str(_meta.get("updated_at")) if _meta.get("updated_at") else None)}
    except Exception as _e:  # noqa: BLE001 — 期別讀不到只影響揭露欄,不擋選股
        print(f"[mcp_server] 快照期別讀取失敗:{type(_e).__name__}", file=sys.stderr)
        return None


def _coerce_top_n(top_n) -> int | None:
    """top_n → int;bool／NaN／inf／非數值 → None(呼叫端 fail-loud,不靜默改值)。"""
    if isinstance(top_n, bool):
        return None
    try:
        _f = float(top_n)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(_f):
        return None
    return int(_f)


_BEAR_FILTER_NOTE = (
    "本工具(與每月凍結／推播 cron 同源)不傳總經 regime → **不套用空頭濾網**;"
    "網頁選股網在總經為 bear／caution 時會剔除「未贏過大盤」者,故該情境下名單可能與網頁不同。"
)


def _build_pe_name_maps() -> tuple[dict, dict]:
    """全市場(上市 TWSE + 上櫃 TPEX)本益比 / 名稱 → (pe_map, name_map)。抓不到 → 兩個空 dict。

    走 SSOT `fetch_pe_name_maps`(**L1** `src/data/stock/yield_pe_fetcher.py`;畫面 / 推播 /
    凍結 / MCP 四 orchestrator 同源),確保「MCP 選股 = 畫面 / cron 選股」且上櫃股同樣有
    估值 + 名稱(§8 SSOT)。pe_low 因子缺 pe_map 時 composite 自動不計入、不記 0(§1),不炸整體。

    E2(2026-08)修:原 import `src.ui.tabs.yield_screener`(L5,無條件 import streamlit)
    —— 本 server 是 headless stdio 進程,不該把 streamlit UI 鏈拉進來。
    """
    try:
        from src.data.stock.yield_pe_fetcher import fetch_pe_name_maps
        return fetch_pe_name_maps()
    except Exception as _e:  # noqa: BLE001 — PE 抓不到 → pe_low 缺料,不炸
        print(f"[mcp_server] 本益比抓取失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}", file=sys.stderr)
        return {}, {}


def _json_safe(obj):
    """遞迴轉 JSON-safe:dict/list 遞迴、NaN→None(§1 缺料留空**不填 0**)、numpy 純量→py 原生。"""
    if isinstance(obj, dict):
        return {_k: _json_safe(_v) for _k, _v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(_v) for _v in obj]
    if isinstance(obj, float) and math.isnan(obj):
        return None
    if hasattr(obj, "item"):        # numpy int/float/bool 純量 → py 原生
        return obj.item()
    return obj


def _df_to_records(df) -> list[dict]:
    """DataFrame → JSON-safe list[dict](NaN→None、numpy→py;走 _json_safe)。"""
    return [_json_safe(_r) for _r in df.to_dict(orient="records")]


def _screen_stocks_impl(factors, top_n) -> dict:
    """screen_stocks 的實作本體(與 MCP 註冊分離 → 可獨立單元測試,不受 decorator 包裝影響)。"""
    from src.services.fundamental_screener_service import (
        SCREEN_ANGLE_LABELS,
        get_ranked_picks,
    )
    _all = list(SCREEN_ANGLE_LABELS.values())   # ['pe_low','eps_high','shortage','rs_leader','trend']
    _as_of = _now_utc_iso()
    _prov = {"as_of": _as_of, "fetched_at": _as_of}
    # M4 fail-loud:factors 必須是 list／tuple／set 且元素皆合法;留空(None／空)=全 5 因子(同畫面預設)。
    # 原「過濾非法 factor、全空 fallback 全 5」會讓拼錯字的呼叫端靜默拿到另一組因子的排名。
    if factors is None or (isinstance(factors, (list, tuple, set, frozenset)) and not factors):
        _factors = list(_all)
    elif isinstance(factors, (list, tuple, set, frozenset)):
        _bad = [f for f in factors if not isinstance(f, str) or f not in _all]
        if _bad:
            return {**_prov, "ok": False, "factors": [],
                    "error": "含非法 factor:" + "、".join(_sanitize_error(repr(b)) for b in _bad[:5]),
                    "valid_factors": _all, "picks": [], "count": 0}
        _factors = [f for f in _all if f in set(factors)]   # 去重並固定順序(同 _all)
    else:
        return {**_prov, "ok": False, "factors": [],
                "error": "factors 必須是字串清單(或留空=全 5 因子)",
                "valid_factors": _all, "picks": [], "count": 0}
    # M4:top_n 夾 [1, 300] 並於回傳揭露(不靜默改值)
    _req = _coerce_top_n(top_n)
    if _req is None:
        return {**_prov, "ok": False, "factors": _factors,
                "error": "top_n 必須是有限整數",
                "top_n_applied_range": [_TOP_N_MIN, _TOP_N_MAX], "picks": [], "count": 0}
    _top = min(max(_req, _TOP_N_MIN), _TOP_N_MAX)
    _disc = {"top_n_requested": _req, "top_n_applied": _top, "top_n_clamped": _top != _req,
             "bear_filter_applied": False, "bear_filter_note": _BEAR_FILTER_NOTE}
    _snap = _snapshot_period()
    _meta = {"snapshot_period": _snap,
             "data_as_of": (_snap or {}).get("quarter_end"),
             "period": (_snap or {}).get("label"),
             "sources": ["fundamentals_snapshot", "yield_pe_fetcher"]}
    try:
        _pe, _nm = _build_pe_name_maps()
        # top_n 給大值(≥300)讓 composite 排名穩定,再於下方 head(top_n);同 cron:83-86
        _cands, _note = get_ranked_picks(
            _factors, top_n=max(_top, 300),
            pe_map=_pe, name_map=_nm, auto_fetch=True,
        )
    except Exception as _e:  # noqa: BLE001 — fail-loud:轉結構化錯誤,不崩 server、不吞
        return {
            **_prov, "ok": False, "factors": _factors, **_disc, **_meta,
            "error": _safe_exc(_e),
            "source": "fundamental_screener_service.get_ranked_picks",
        }
    if _cands is None or _cands.empty or "代碼" not in _cands.columns:
        return {
            **_prov, "ok": False, "factors": _factors, "count": 0, **_disc, **_meta,
            "note": _note or "綜合排名為空(季快照未就緒 / 存活池空)。", "picks": [],
        }
    _picks = _df_to_records(_cands.head(_top))
    return {
        **_prov, "ok": True, "factors": _factors,
        "count": len(_picks), **_disc, **_meta,
        "note": (f"{_note}\n\nℹ️ {_BEAR_FILTER_NOTE}" if _note else f"ℹ️ {_BEAR_FILTER_NOTE}"),
        "picks": _picks,
    }


@mcp.tool
def screen_stocks(factors: list[str] | None = None, top_n: int = 30) -> dict:
    """全台股基本面選股綜合排名(= 選股網「🎯 開始選股」同源)。

    先過「基本面四項全過」存活池,再依所選【因子】的百分位綜合分排序,回綜合分前 N 名。
    這與網頁選股網、每月自動凍結(前進式驗證)走的是**同一支** get_ranked_picks(數字一致)。

    Args:
        factors: 選股因子子集,任選:
                 'pe_low'(低估值/本益比)、'eps_high'(高 EPS)、'shortage'(缺貨動能)、
                 'rs_leader'(抗跌 RS 相對強度)、'trend'(跨季轉強)。
                 留空 = 全 5 因子(同畫面預設)。
        top_n:   回傳綜合分前 N 名(預設 30);夾在 [1, 300],實際值見回傳 top_n_applied。
                 非法 factor／非有限整數 top_n → ok=False(不靜默改值)。

    Returns:
        {ok, as_of(=fetched_at,**UTC 抓取時間,不是資料日**), fetched_at, data_as_of(財報快照季末日),
         period(民國年Qn)、snapshot_period{roc_year,season,updated_at}, sources, factors, count, note,
         top_n_requested／top_n_applied／top_n_clamped, bear_filter_applied(恆 false:本工具不套空頭濾網),
         picks:[{代碼,名稱,綜合分,各因子分}]}。
        缺料因子在 picks 內為 null(非 0)。季快照未就緒 / 存活池空 → ok=False + reason,
        **不編造清單**(§1 fail-loud)。error 欄位已去敏(無 URL query／token／路徑)。
    """
    return _screen_stocks_impl(factors, top_n)


# ════════════════════════════════════════════════════════════════════
# 第二波工具(v20-MCP W2):前進式驗證對帳 + 個股體質(免 AI)
# ════════════════════════════════════════════════════════════════════

def _forward_test_reconcile_impl() -> dict:
    """forward_test_reconcile 實作本體(與 MCP 註冊分離,便於單元測試)。"""
    from src.services.forward_test_service import reconcile_all
    _as_of = _now_utc_iso()
    _prov = {"as_of": _as_of, "fetched_at": _as_of}
    try:
        _per_cohort, _overall = reconcile_all()
    except Exception as _e:  # noqa: BLE001 — fail-loud:轉結構化錯誤,不崩 server
        return {**_prov, "ok": False,
                "error": _safe_exc(_e),
                "source": "forward_test_service.reconcile_all"}
    _cohorts = (_df_to_records(_per_cohort)
                if _per_cohort is not None and not _per_cohort.empty else [])
    _ov = _json_safe(dict(_overall or {}))
    # M5 status:degraded＝雲端凍結紀錄讀取有問題(只用本地對帳);collecting＝尚無 cohort;ok＝有對帳資料
    try:
        from src.services.forward_test_service import sheet_status_is_problem
        _degraded = bool(sheet_status_is_problem(str(_ov.get("sheet_status", ""))))
    except Exception:  # noqa: BLE001 — 判不出 → 不宣稱 degraded,也不宣稱 ok 以外的事
        _degraded = False
    _status = "degraded" if _degraded else ("collecting" if not _cohorts else "ok")
    return {**_prov, "ok": True, "status": _status,
            "data_as_of": None,   # 對帳基準日(現價／0050)L3 未回傳 → 不編造,見 cohorts/overall 內欄位
            "sources": ["forward_test_service.reconcile_all"],
            "overall": _ov, "cohorts": _cohorts}


@mcp.tool
def forward_test_reconcile() -> dict:
    """前進式驗證對帳:凍結過的選股清單,事後用真實現價對帳 vs 0050(零 lookahead)。

    讀「本地 git 追蹤 parquet ∪ Google Sheet」的歷史凍結選股 → 抓現價 + 0050 基準 →
    逐 cohort(凍結批次)計算實際報酬 vs 0050。這是「這套選股實際贏不贏大盤」的誠實計分。

    Returns:
        {ok, as_of(=fetched_at,UTC 抓取時間,不是資料日), fetched_at, status('ok'|'collecting'|'degraded'),
         data_as_of(null:L3 未回傳對帳基準日,不編造), sources, overall(整體統計/含 note), cohorts:[每個凍結批次的對帳列]}。
        尚無凍結紀錄 → ok=True、status='collecting'、cohorts 空、overall.note 說明「收集中」(§1 不偽造績效)。
        status='degraded':雲端凍結紀錄讀不到,只用本地紀錄對帳(見 overall.note)。
    """
    return _forward_test_reconcile_impl()


def _periods_behind(period) -> int | None:
    """財報期別(季末日字串)落後「法定預期最新季」幾期;判不出 → None(不猜、不擋評級)。

    基準日＝台北日期(shared.macro_compute.tw_now;host 為 UTC 時避免 00–08 點差一天)。
    """
    if not period:
        return None
    try:
        from shared.macro_compute import tw_now
        from shared.staleness import quarterly_periods_behind
        return quarterly_periods_behind(period, today=tw_now().date())
    except Exception:  # noqa: BLE001
        return None


def _expected_period() -> str | None:
    """預期最新財報期別(民國年Qn;**含上游遲到緩衝**,與 periods_behind 同基準,兩欄必一致);判不出 → None。"""
    try:
        from shared.macro_compute import tw_now
        from shared.roc_calendar import gregorian_to_roc_year
        from shared.staleness import expected_latest_data_quarter
        _qe = expected_latest_data_quarter(today=tw_now().date())
        return f"{gregorian_to_roc_year(_qe.year)}Q{(_qe.month - 1) // 3 + 1}"
    except Exception:  # noqa: BLE001
        return None


def _stock_health_impl(stock_id) -> dict:
    """stock_health 實作本體(與 MCP 註冊分離,便於單元測試)。"""
    from src.data.core.financial_statements_fetcher import fetch_financial_statements
    from src.services.financial_health_engine import (
        analyze_financial_health,
        no_ai_overall_verdict,
    )
    _sid = str(stock_id or "").strip()
    _as_of = _now_utc_iso()
    _prov = {"as_of": _as_of, "fetched_at": _as_of}
    if not _sid:
        return {**_prov, "ok": False, "error": "stock_id 為空"}
    _failed_ds: dict = {}   # 40·§1：部分 dataset 沒拿到 FinMind 成功回應時由 fetcher 寫入（不傳＝舊行為，旗標被丟棄）
    try:
        _fin = fetch_financial_statements(_sid, failed=_failed_ds)
    except Exception as _e:  # noqa: BLE001 — fail-loud
        return {**_prov, "ok": False, "stock_id": _sid,
                "error": _safe_exc(_e),
                "source": "fetch_financial_statements"}
    # §1：任一 dataset 抓取失敗（例外／status≠200）→ 回傳的 dict 可能「少一張表」卻無 error，
    # 餵引擎會把缺料當 N/A 產出偏高評級。不呼叫引擎、不產評級，列出失敗 dataset。
    if _failed_ds:
        return {**_prov, "ok": False, "stock_id": _sid,
                "error": "財報部分 dataset 抓取失敗，不產出評級："
                         + "、".join(f"{_k}（{_sanitize_error(_v)}）" for _k, _v in sorted(_failed_ds.items())),
                "failed_datasets": {str(_k): _sanitize_error(_v) for _k, _v in _failed_ds.items()},
                "source": "fetch_financial_statements"}
    # §1 關鍵:財報缺料 → **不呼叫引擎、不編造評級**(否則缺料被當 N/A 會誤產高分,
    # 見 headless smoke:error fin_data 竟回 B+)。直接回 fail-loud 說明。
    if not _fin or _fin.get("error"):
        return {**_prov, "ok": False, "stock_id": _sid,
                "error": _sanitize_error((_fin or {}).get("error", "財報資料為空")),
                "source": "fetch_financial_statements"}
    # 空 api_key → analyze_financial_health 純規則計算,不呼叫 Gemini(免金鑰)
    _fh = analyze_financial_health("", _sid, _fin)
    _v = no_ai_overall_verdict(_fin, _fh)
    _period = _fin.get("_period_latest")
    _period = str(_period) if _period else None
    _src = _fin.get("source")
    return {
        **_prov, "ok": True, "stock_id": _sid,
        # M1/M2:資料期別與新鮮度揭露(加性,不改評級;periods_behind 只供 client 判斷,不擋評級)
        "data_as_of": _period, "period": _period,
        "periods_behind": _periods_behind(_period),
        "expected_period": _expected_period(),
        "sources": [str(_src)] if _src else [],
        "source_fetched_at": (str(_fin.get("fetched_at")) if _fin.get("fetched_at") else None),
        "grade": _v.get("grade"),
        "score_pct": _v.get("score_pct"),
        "headline": _v.get("headline"),
        "comment": _v.get("comment"),
        "pass_items": _v.get("pass_items"),
        "fail_items": _v.get("fail_items"),
        "business_model_dna": _fh.get("business_model_dna"),
    }


@mcp.tool
def stock_health(stock_id: str) -> dict:
    """個股「財報體檢」總評(純規則、免 AI 金鑰)。

    v19.174 去識別化:原標題帶稱謂,改為純功能描述(MCP tool docstring 會被下游 LLM 讀到)。

    抓最新一季財報 → 6 大模組(存活/營運/獲利/財務結構/償債/進階診斷)純數學計算 →
    綜合評級 A+/A/B+/C/F + 生死指標通過/警示清單。與網頁「個股 → 財報體檢」同一引擎。

    Args:
        stock_id: 台股代碼(如 "2330")。

    Returns:
        {ok, as_of(=fetched_at,UTC 抓取時間,**不是資料日**), fetched_at, stock_id,
         data_as_of／period(最新財報季末日,西元), periods_behind(落後法定預期最新季幾期;null=判不出,
         >0 表示財報偏舊,**不影響評級**), expected_period(民國年Qn;含上游遲到緩衝,與 periods_behind 同基準), sources, source_fetched_at,
         grade, score_pct, headline, comment, pass_items, fail_items, business_model_dna}。
        財報抓不到 / 為空 → ok=False + error,**不編造體質評級**(§1 fail-loud)。
    """
    return _stock_health_impl(stock_id)


if __name__ == "__main__":
    mcp.run()   # 預設 stdio transport,供 Claude Desktop / Cursor 掛載

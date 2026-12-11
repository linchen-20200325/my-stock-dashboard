"""src/data/core/finmind_client.py — FinMind API v4 統一 client(L1 SSOT)。

D5 v18.437:收斂全專案散落 ~12 處手寫的
`requests.get(FINMIND_API_URL, params=..., headers=..., timeout=...)
 → .json() → status==200 → pd.DataFrame(data)` 請求樣板。

設計原則 — **零行為漂移**:
各 caller 原本的差異(timeout / 是否重試 / 是否帶 end_date / 日期格式)全部以
**參數**保留,本 client 只集中「request + status 判讀 + DataFrame 構造」這段唯一重複的
boilerplate。caller 端各自的 parse / 欄位處理仍留在原處(本來就 site-specific,非重複)。

歷史:原始 helper 位於 `leading_indicators.finmind_get`(總經模組,放錯位置 —
被 data/UI 多層 caller 共用卻住在 macro 檔)。此處為正規 L1 home;
`leading_indicators.finmind_get` 改為 thin re-export,行為(timeout=25, retries=2)不變。

§8.2:L1 Data,可被 L1/L2/L3/L5 import;不 import streamlit / 上層。

適用範圍(D5 step2 實證結論 — 勿再機械收斂)
=============================================
本 client 僅適用「plain requests + 以 JSON body `status==200` 判讀」的 FinMind v4 GET。
已收斂 4 站:monthly_revenue_fetcher ×2、data_loader 月營收方案B、data_loader 季財報REST。

以下 ~14 站「看似重複,語意實不同」,經實測(暫遷後 7 測試紅 → 全數還原)確認**不可收斂**,維持原樣:
- **Proxy Session 站**(`_bps_dl()` / `_bps()` / `_make_proxy_session()` / `_rq_f` / `proxy_helper.fetch_url`):
  帶 NAS Squid proxy 路由 + Retry adapter + `verify=False`(geo-block 繞道核心)。
  本 client 用 plain `requests.get`(verify=True、無代理、無 retry)→ 會丟失代理鏈直接失敗。
  涵蓋 data_loader(_fetch_finmind_inst/price_raw、月營收方案0、get_quarterly_extra、
  fetch_financial_statements 多走 _bps_dl)、app_stock_fetchers(fetch_dividend_data/financials)、
  daily_data_fetchers(_fetch_otc_via_finmind)、macro_core(_pmi_src_finmind 走 fetch_url)。
- **HTTP-status-gating 站**:gate on `resp.status_code==200`(HTTP)而非 JSON `status==200`,
  或消費 status_code 區分 401/403 token 錯誤 / 消費 JSON `msg` 區分額度上限 vs 無資料。
  與本 client 的 JSON-status 語意不同,收斂會改變判讀。涵蓋 share_capital_fetcher、
  tab_stock_picker(_fetch_quarterly_is / _check_* 等)、data_loader(fetch_industry_category /
  fetch_bps_from_finmind)。

若未來要納入上述:需先讓 client 支援「proxy session 注入」+「HTTP-status 模式 / 回傳 status_code」
(屬另案設計,§8 先對齊),**禁止為了 DRY 硬收而丟失代理 / 改變 status 判讀**。

嚴格模式(`strict=True`;窄幅 opt-in,舊 caller 預設行為逐位元不變)
=================================================================
給「本機私人、單次、手動按需」的 caller 用(目前只有 `stock_latest_ohlcv`)。**同一個 `finmind_get`,不是第二個取數引擎**:
- 只准固定 HTTPS 官方 host(`FINMIND_API_URL` 的 scheme 必須是 https、netloc 必須精確等於 `api.finmindtrade.com`;
  否則**不發請求**)。token 缺／空白／含控制字元 → **不發請求**。
- 獨立 `requests.Session`:`trust_env=False`(不讀環境 proxy／NETRC／CA 覆寫)、`proxies` 空、`verify=True`、
  `allow_redirects=False`(任何 3xx 視為拒絕)。token 只走 `Authorization: Bearer`。
- 單次嘗試(忽略 `retries`)、不 sleep、不 fallback;`timeout` 夾到 ≤ `STRICT_MAX_TIMEOUT_SECONDS`。
- HTTP 狀態先於 JSON 判讀:非 200 一律拒絕;JSON 解析失敗／頂層非物件／`status`≠200／`data` 非 list(或含非物件列)一律拒絕。
- 失敗**不 print**、不回顯遠端 `msg`、不含例外原文;只以固定短碼(`FINMIND_STRICT_*`)寫入 `failed`,回傳空表:
  `FINMIND_STRICT_TRANSIENT`(402／429／5xx／逾時／連線例外)、`FINMIND_STRICT_REJECTED`(其餘非 200／3xx／JSON／schema 不符)、
  `FINMIND_STRICT_REFUSED`(送出前就拒絕:host／token／requests 缺／dataset 不合法)。
  成功且 `data` 為空 list → 空表且 `failed` 不記錄(才是「查無資料」)。
"""
from __future__ import annotations

import time
from urllib.parse import urlsplit

import pandas as pd

from src.config import FINMIND_API_URL
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

try:
    import requests
except ImportError:  # 純 .py 環境護欄(同 §1 fail-safe:無 requests → 空結果而非炸)
    requests = None  # type: ignore

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
       "AppleWebKit/537.36 (KHTML, like Gecko)")


def _to_dash(d) -> str | None:
    """日期正規化:'YYYYMMDD' / 'YYYY-MM-DD' / date-like → 'YYYY-MM-DD';None → None。

    支援兩種 caller 慣例(leading_indicators 用 YMD 緊湊;多數 fetcher 用 dash)。
    """
    if d is None:
        return None
    s = str(d)
    if '-' in s:
        return s
    if len(s) == 8 and s.isdigit():
        return f'{s[:4]}-{s[4:6]}-{s[6:]}'
    return s


#: D2-f24:確定是暫時性抓取失敗的狀態碼(HTTP 或 JSON `status`)。額度用罄(402)、限流(429)、伺服器錯誤(5xx)。
#: 其餘非 200(400/401/403/422…:方案不支援 / token / 參數)與「真的沒資料」在這一層分不出來 → 不算(不猜 §1)。
def _is_transient_status(code) -> bool:
    try:
        c = int(code)
    except (TypeError, ValueError):
        return False
    return c in (402, 429) or c >= 500


#: 嚴格模式(`finmind_get(strict=True)`)常數。
STRICT_ALLOWED_SCHEME = "https"
STRICT_ALLOWED_HOST = "api.finmindtrade.com"
#: 嚴格模式唯一允許的 URL(整串全等；scheme／netloc 檢查另作縱深)。
STRICT_ALLOWED_URL = "https://api.finmindtrade.com/api/v4/data"
#: 嚴格模式 timeout 上限(秒)；呼叫端給更大值一律夾到此值，給非正數／非數值則用預設。
STRICT_MAX_TIMEOUT_SECONDS = 30
STRICT_DEFAULT_TIMEOUT_SECONDS = 20
#: 嚴格模式失敗短碼(固定字串；不含 token、URL、查詢字串、遠端文字、例外原文)。
FINMIND_STRICT_REFUSED = "finmind_strict_refused"
FINMIND_STRICT_TRANSIENT = "finmind_strict_transient"
FINMIND_STRICT_REJECTED = "finmind_strict_rejected"
STRICT_FAIL_CODES = (FINMIND_STRICT_REFUSED, FINMIND_STRICT_TRANSIENT, FINMIND_STRICT_REJECTED)


def _build_params(dataset, data_id, start_date, end_date) -> dict:
    """query params(plain／strict 共用；憑證不在其中)。"""
    params: dict = {"dataset": dataset}
    _sd, _ed = _to_dash(start_date), _to_dash(end_date)
    if _sd:
        params["start_date"] = _sd
    if _ed:
        params["end_date"] = _ed
    if data_id:
        params["data_id"] = data_id
    return params


def _strict_json_transient(code) -> bool:
    """嚴格分支專用（不改共用 `_is_transient_status` 與舊預設路徑）：只有 **整數** 402／429／500～599 才是暫時性；
    bool／float（含 inf／nan）／str／None／超出範圍的整數一律 False（→ rejected，不可重試）。永不 raise、不 print、不回顯。"""
    return type(code) is int and (code in (402, 429) or 500 <= code <= 599)


def _strict_url_ok(url) -> bool:
    """固定 HTTPS 官方 URL：**整串**必須全等於 `STRICT_ALLOWED_URL`(不做任何 strip／正規化)；含空白、控制字元、非 ASCII 一律拒。
    縱深:再以 urlsplit 確認 scheme 為 https、netloc 精確等於官方 host(urlsplit 會淨化 \t\r\n 與前導空白,故不得單靠它)。"""
    if not isinstance(url, str) or not url.isascii() or not url.isprintable() or any(c.isspace() for c in url):
        return False
    if url != STRICT_ALLOWED_URL:
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == STRICT_ALLOWED_SCHEME and parts.netloc == STRICT_ALLOWED_HOST


def _strict_token(token):
    """→ 去頭尾空白後的 token；缺／空白／非 str／含空白或控制字元(header 注入)→ None。"""
    if not isinstance(token, str):
        return None
    tok = token.strip()
    if not tok or not tok.isascii() or not tok.isprintable() or any(c.isspace() for c in tok):
        return None
    return tok


def _strict_timeout(timeout):
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not timeout > 0:
        return STRICT_DEFAULT_TIMEOUT_SECONDS
    return min(timeout, STRICT_MAX_TIMEOUT_SECONDS)


def _new_strict_session():
    """嚴格模式專用的獨立 Session：不讀環境(proxy／NETRC／CA 覆寫)、不走代理、驗憑證。"""
    s = requests.Session()
    s.trust_env = False
    s.proxies = {}
    s.verify = True
    s.auth = None
    return s


def _finmind_get_strict(dataset, *, data_id, start_date, end_date, token, timeout, failed) -> "pd.DataFrame":
    """見模組 docstring「嚴格模式」。永不 print、永不 raise、永不重試。"""
    def _fail(code: str) -> "pd.DataFrame":
        if failed is not None:
            failed.append(code)
        return pd.DataFrame()

    if requests is None or not isinstance(dataset, str) or not dataset:
        return _fail(FINMIND_STRICT_REFUSED)
    url = FINMIND_API_URL
    tok = _strict_token(token)
    if not _strict_url_ok(url) or tok is None:
        return _fail(FINMIND_STRICT_REFUSED)           # 送出前拒絕：不建 session、不發請求
    params = _build_params(dataset, data_id, start_date, end_date)
    hdrs = {"User-Agent": _UA, "Accept": "application/json", "Authorization": f"Bearer {tok}"}
    try:
        session = _new_strict_session()
    except Exception:                                  # noqa: BLE001 — 固定短碼，不帶原文
        return _fail(FINMIND_STRICT_REFUSED)
    try:
        r = session.get(url, params=params, headers=hdrs, timeout=_strict_timeout(timeout),
                        allow_redirects=False, verify=True, proxies={})
    except Exception:                                  # noqa: BLE001 — 逾時／連線／TLS 例外：固定短碼，不帶原文
        return _fail(FINMIND_STRICT_TRANSIENT)
    finally:
        try:
            session.close()
        except Exception:                              # noqa: BLE001
            pass
    status = getattr(r, "status_code", None)
    if isinstance(status, bool) or not isinstance(status, int):
        return _fail(FINMIND_STRICT_REJECTED)
    if status != 200:                                  # HTTP 狀態先於 JSON 判讀(含所有 3xx)
        return _fail(FINMIND_STRICT_TRANSIENT if _is_transient_status(status) else FINMIND_STRICT_REJECTED)
    try:
        body = r.json()
    except Exception:                                  # noqa: BLE001
        return _fail(FINMIND_STRICT_REJECTED)
    if not isinstance(body, dict):
        return _fail(FINMIND_STRICT_REJECTED)
    jstatus = body.get("status")
    if type(jstatus) is not int or jstatus != 200:       # 只收整數 200:拒 True／200.0／"200"／缺失(bool 與 float 的 == 會騙過 `!= 200`)
        # R23.137 黃A：嚴格分支改用本地 safe 判斷——JSON 可帶 Infinity／NaN／1e999／巨大整數，共用 `_is_transient_status` 的 int() 會
        # 對 inf 拋 OverflowError（違反「永不 raise」），且會把畸形回應誤歸可重試。非預期型別／非有限／超範圍一律固定 rejected（不可重試）。
        return _fail(FINMIND_STRICT_TRANSIENT if _strict_json_transient(jstatus) else FINMIND_STRICT_REJECTED)
    data = body.get("data")
    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        return _fail(FINMIND_STRICT_REJECTED)
    try:
        return pd.DataFrame(data)
    except Exception:                                  # noqa: BLE001
        return _fail(FINMIND_STRICT_REJECTED)


def finmind_get(dataset: str, *, data_id=None, start_date=None, end_date=None,
                token: str = "", timeout: int = 20, retries: int = 1,
                failed: list | None = None, strict: bool = False) -> "pd.DataFrame":
    """FinMind v4 `data` endpoint 統一查詢。

    Args:
        dataset:    FinMind dataset 名(必填)。
        data_id:    股票/期貨代號;None / '' → 不送(避免 422)。
        start_date: 'YYYY-MM-DD' 或 'YYYYMMDD' 或 None(None → 不送)。
        end_date:   同上;None → 不送(保留 caller 原本省略 end_date 的行為)。
        token:      FinMind API token;空 → 不送(免費額度)。
        timeout:    單次請求秒數(預設 20,對齊多數 fetcher)。
        retries:    嘗試次數(預設 1 = 不重試;leading_indicators 等傳 2)。
        failed:     (D2-f24;預設 None = 既有行為一字不變)傳一個 list 進來 → **確定抓取失敗**時
                    寫一筆說明:最後一次嘗試拋例外(連線/逾時/回應不是 JSON…),或 HTTP／JSON 狀態為
                    402／429／5xx。回傳值不變(仍是空表)。
        strict:     (預設 False = 本函式行為與輸出,含 print,與加此參數前逐位元相同)True → 嚴格模式,
                    見模組 docstring「嚴格模式」:固定官方 HTTPS host、缺 token 不發請求、獨立 Session
                    (trust_env=False／無代理／verify／不跟轉址)、單次嘗試、不 print、失敗只回固定短碼(`FINMIND_STRICT_*`)。

    Returns:
        status==200 → `pd.DataFrame(data)`(可能空);否則 / 例外 / 無 requests → 空 DataFrame。
        §1 Fail-safe:回空 DataFrame 而非 raise,由 caller 依空判斷走 fallback(沿用原行為)。
    """
    if strict:
        return _finmind_get_strict(dataset, data_id=data_id, start_date=start_date, end_date=end_date,
                                   token=token, timeout=timeout, failed=failed)
    if requests is None:
        print("[FinMind] requests 未安裝,回空 DataFrame")
        return pd.DataFrame()

    params = _build_params(dataset, data_id, start_date, end_date)
    # v19.170:憑證只走 header,不進 query string(避免落入 proxy / access log)
    # 原本同時塞進 params 的 token 已移除;下方 hdrs 的 Bearer 為唯一憑證通道。

    hdrs = {"User-Agent": _UA, "Accept": "application/json"}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"

    _attempts = max(1, retries)
    for _i in range(_attempts):
        try:
            r = requests.get(FINMIND_API_URL, params=params, headers=hdrs, timeout=timeout)
            d = r.json()
            if d.get("status") == 200:
                df = pd.DataFrame(d.get("data", []))
                print(f"[FinMind] {dataset} ✅ {len(df)} rows")
                return df
            print(f"[FinMind] {dataset} HTTP={r.status_code} "
                  f"status={d.get('status')} msg={d.get('msg', '')}")
            if failed is not None and (_is_transient_status(r.status_code)
                                       or _is_transient_status(d.get("status"))):
                failed.append(f"{dataset}: HTTP={r.status_code} status={d.get('status')}")
            return pd.DataFrame()
        except Exception as _e:
            print(f"[FinMind] {dataset} attempt {_i + 1} ❌ {type(_e).__name__}: {scrub_secrets(str(_e))}")
            if _i == _attempts - 1:
                if failed is not None:   # D2-f24:確定抓取失敗
                    failed.append(f"{dataset}: {type(_e).__name__}")
                return pd.DataFrame()
            time.sleep(1)
    return pd.DataFrame()

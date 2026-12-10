"""
proxy_helper.py — NAS Squid 代理統一入口
  get_proxies()        → {"http": url, "https": url} 或 None（標準 requests proxies 格式）
  get_proxy_config()   → 同 get_proxies()（別名，向下相容）
  reset_proxy_cache()  → 手動清除 TTL 快取
  make_retry_session() → urllib3 指數退避 Session
  fetch_url()          → 通用抓取（NAS proxy → 自動降級直連）
"""
import threading

import requests
import urllib3
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# v19.106 ①a:thread-local Session 複用(比照 Fund repo infra/proxy v19.333 F6)
_TLS_HTTP = threading.local()

_PROXY_CFG_CACHE = None
_PROXY_CFG_TS    = 0.0
_PROXY_CFG_TTL   = 300

# ── URL 回應快取（API Storm Shield：300s TTL，防重複衝擊 NAS/外部 API）──
_URL_CACHE: dict = {}   # key=(url, params_frozen) → (timestamp, response_text, status_code)
_URL_CACHE_TTL = 300
# v19.83(第六份 review 2-7):原 dict 無上限、過期項只在命中時檢查不刪 —
# Cloud 長跑 process 記憶體單調增長(HTML 回應每筆可達數百 KB)。寫入時統一走
# _url_cache_put:先清過期,仍超額再逐出最舊,上限對齊全站 @st.cache_data
# max_entries 慣例。
_URL_CACHE_MAX = 256
# D2-f41(2026-10-03):寫入端持鎖。原本無鎖 —— 並行寫入(如 `tw_macro.fetch_china_macro` 5 條並行)時,
# 一邊迭代清過期、一邊被別的執行緒寫入/逐出,會拋 `RuntimeError: dictionary changed size during iteration`
# 或逐出時 `min()` 的 KeyError;`fetch_url` 把它當一般錯誤接住 ⇒ 假失敗或多打一次上游。
# 迭代一律對快照(`list(...items())`)做:鎖外還有直接 `_URL_CACHE.clear()` 的呼叫端(強制重抓)。
# 讀取端(`fetch_url` 開頭)改成單次 `.get()`,不再「先查 in、再取值」。
_URL_CACHE_LOCK = threading.Lock()


def _url_cache_put(key, content) -> None:
    """寫入 URL 快取:先逐出過期項,仍超過 _URL_CACHE_MAX 再逐出最舊(D2-f41 起持鎖)。"""
    import time as _t_ucp
    with _URL_CACHE_LOCK:
        _now_ucp = _t_ucp.time()
        _expired = [k for k, (ts, _, _) in list(_URL_CACHE.items())
                    if _now_ucp - ts >= _URL_CACHE_TTL]
        for _k in _expired:
            _URL_CACHE.pop(_k, None)
        while len(_URL_CACHE) >= _URL_CACHE_MAX:
            _snap = list(_URL_CACHE.items())
            if not _snap:                 # 鎖外的 clear() 剛清空
                break
            _oldest = min(_snap, key=lambda kv: kv[1][0])[0]
            _URL_CACHE.pop(_oldest, None)
        _URL_CACHE[key] = (_now_ucp, content, 200)


# get_proxies() 定義於本檔末尾,為 get_proxy_config 的向下相容別名(含 TTL 快取)。
# 原本檔頭另有一份無快取的獨立 def,於 module load 時即被末尾別名覆寫(永不被呼叫,
# ruff F811 確認),屬死碼,已於清碼批次移除 — 唯一實作集中在 get_proxy_config。


def reset_proxy_cache():
    global _PROXY_CFG_CACHE, _PROXY_CFG_TS
    _PROXY_CFG_CACHE = None
    _PROXY_CFG_TS    = 0.0


def get_proxy_config() -> dict | None:
    """
    讀取 NAS Proxy 設定（優先 st.secrets，次選 os.environ）。
    支援兩種格式：
      新格式：PROXY_URL = "http://user:pwd@host:port"
      舊格式：[proxy] section with username/password/endpoint
    回傳：{"http": url, "https": url}  或  None（降級直連）
    """
    global _PROXY_CFG_CACHE, _PROXY_CFG_TS
    import time as _t
    if _PROXY_CFG_CACHE is not None and (_t.time() - _PROXY_CFG_TS) < _PROXY_CFG_TTL:
        return _PROXY_CFG_CACHE if _PROXY_CFG_CACHE else None

    import os as _os
    _url = None
    try:
        import streamlit as _st
        _sec = getattr(_st, 'secrets', {})
        if 'PROXY_URL' in _sec:
            _url = _sec['PROXY_URL']
        elif 'NAS_PROXY_URL' in _sec:
            _url = _sec['NAS_PROXY_URL']
        elif 'proxy' in _sec:
            _p   = _sec['proxy']
            _url = f"http://{_p['username']}:{_p['password']}@{_p['endpoint']}"
    except Exception as _e_sec:
        # v18.343 PR-M1 S-MED:silent pass → stderr。原吞 (a) streamlit 沒裝
        # (ImportError),(b) st.secrets 無此 keys (KeyError),(c) proxy dict
        # 缺 username/password/endpoint (KeyError) — (a) 合法降級到 os.environ;
        # (b)(c) 是 config 寫錯,admin 該看到。下游 fallback 仍走 os.environ。
        # 介面 0 改,只補可觀測性。
        print(f'[_load_proxy_config/secrets] swallow: '
              f'{type(_e_sec).__name__}: {scrub_secrets(str(_e_sec))}',
              file=__import__('sys').stderr)

    if not _url:
        _url = (_os.environ.get('PROXY_URL')
                or _os.environ.get('NAS_PROXY_URL')
                or _os.environ.get('HTTP_PROXY')
                or _os.environ.get('http_proxy'))

    _PROXY_CFG_CACHE = {'http': _url, 'https': _url} if _url else {}
    _PROXY_CFG_TS    = _t.time()
    return _PROXY_CFG_CACHE if _PROXY_CFG_CACHE else None


def make_retry_session() -> requests.Session:
    """urllib3 指數退避 Session：429/5xx 自動重試最多 3 次。

    S7 v19.78(第二份 review):status_forcelist 補 429 — FinMind 匿名限速
    3 req/min,原清單漏 429 導致 rate-limit 直接失敗無退避
    (tw_stock_data_fetcher._RETRY_STATUS 本來就含 429,兩處對齊)。
    Retry 預設 respect_retry_after_header=True,429 帶 Retry-After 時優先遵循。
    """
    _retry = Retry(
        total=3, backoff_factor=0.3,
        status_forcelist=[429, 500, 502, 503, 504],
        raise_on_status=False,
    )
    _s = requests.Session()
    _s.mount('https://', HTTPAdapter(max_retries=_retry))
    _s.mount('http://',  HTTPAdapter(max_retries=_retry))
    return _s


def build_unverified_proxy_session() -> requests.Session:
    """Squid Proxy session,**關閉 TLS 憑證驗證**(`verify=False`)。

    F2(2026-08)§2.1 SSOT:本函式是原本散落 4 份、逐字重複的 `_bps()` 唯一出處
    (`app.py`(L6,違憲)/ `src/services/daily_checklist.py`(L3,死碼)/
     `src/data/macro/leading_indicators.py` / `src/data/daily/daily_data_fetchers.py`)。
    後兩者改為 `import ... as _bps` 別名,呼叫點一字未改。

    ⚠️ **`verify=False` 是既有行為,不是本次新增**:NAS Squid 走自簽憑證,開啟驗證
    會讓所有經代理的請求 SSLError。代價是這條連線**無法偵測中間人**。
    要收掉它必須改為「把 NAS CA 憑證裝進 `verify=<ca_bundle 路徑>`」,屬行為變更,
    需獨立提案 —— F2 這批**刻意不動**(見 PR 描述「verify=False 風險說明」)。

    `build_proxy_session()`(L1 `tw_stock_data_fetcher`)拿不到時降級為裸 Session:
    這是**顯式降級**(直連,無 proxy),非靜默補值 —— 呼叫端拿到的仍是可用 Session,
    後續請求失敗會照常拋(§1)。
    """
    try:
        import urllib3 as _ul3
        _ul3.disable_warnings(_ul3.exceptions.InsecureRequestWarning)
    except Exception:  # noqa: BLE001 — 只是關警告,失敗不影響連線行為
        pass
    try:
        # late import:避免 module load 期就把 src.data.stock 整包依賴鏈拉進來
        # (原 4 份 _bps 皆為此寫法,行為原封不動)。
        from src.data.stock import build_proxy_session as _b
        s = _b()
    except Exception:  # noqa: BLE001 — 顯式降級為直連,見 docstring
        s = requests.Session()
    s.verify = False
    return s


def _get_thread_session(lean: bool = False) -> requests.Session:
    """回傳本執行緒共用 Session(懶建立;lean=無 5xx Retry 版)。

    v19.106(第九份 review ①a):原 fetch_url 每次呼叫新建 Session — 批次抓
    (選股/ETF 多檔/PMI 多源)每個請求都重做 TCP+TLS 握手。比照 Fund repo
    infra/proxy v19.333 F6 改 thread-local 複用連線池;requests.Session 非跨
    執行緒安全,故 per-thread 各一份(ThreadPool worker 各自持有,無鎖競爭)。
    兩種口味對應原本兩條路:lean(attempts=1 延遲敏感,無 urllib3 內層 Retry)/
    retry(5xx/429 指數退避)。
    """
    _attr = 'session_lean' if lean else 'session_retry'
    s = getattr(_TLS_HTTP, _attr, None)
    if s is None:
        s = requests.Session() if lean else make_retry_session()
        setattr(_TLS_HTTP, _attr, s)
    return s


_DETERMINISTIC_4XX = (400, 401, 402, 404, 410, 422)   # 重試只是多打（改版／等級不足／參數錯誤）


def fetch_url(url: str, headers: dict = None,
              params: dict = None, timeout: int = 20,
              attempts: int = 3, status_out: dict | None = None) -> requests.Response | None:
    """
    通用抓取（NAS Squid proxy → 自動降級直連）。
    - API Storm Shield: 300s TTL 快取，相同 URL+params 不重複衝擊 NAS
    - proxy 可用 → SSL verify=False，透過 NAS CONNECT 隧道
    - ProxyError / 403×2 → 自動降級直連
    - 407 → 立即回傳 None（帳密錯誤，不重試）
    - attempts: 外層重試次數（macro 等對延遲敏感的 caller 可傳 1 走 lean path，
      避免 fetch_url 自身吃掉 60s 把上層 as_completed timeout 拖爆）
    - status_out（opt-in，預設 None＝行為與修前逐字相同）：傳入 dict 時，最後一次非 200 回應的
      `status`／`body`(前 140 字)寫進該 dict，**且**對確定性 4xx（400/401/402/404/410/422）不再重試
      （直接進既有降級直連／NAS 中繼 fallback）。供 caller 區分「確定性失敗（404 改版、400 等級不足）」
      與暫時性失敗，配合 `shared.endpoint_breaker` 避免無效外連。
    """
    import time as _t, random as _rnd
    # ── Storm Shield: 命中快取直接回傳 ─────────────────────────────
    _cache_key = (url, tuple(sorted((params or {}).items())))
    _now = _t.time()
    _cache_hit = _URL_CACHE.get(_cache_key)   # D2-f41:單次取值(先查後取之間可能被逐出)
    if _cache_hit is not None:
        _ts, _cached_text, _cached_status = _cache_hit
        if _now - _ts < _URL_CACHE_TTL:
            _mock = requests.models.Response()
            _mock.status_code = _cached_status
            _mock._content = _cached_text
            _mock.encoding = 'utf-8'
            return _mock
    _proxy  = get_proxy_config() or {}
    _verify = not bool(_proxy)
    _hdr = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/124.0.0.0 Safari/537.36'
        ),
        'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8',
    }
    if headers:
        _hdr.update(headers)

    # attempts=1 時用「無 5xx 重試」的 lean Session，避免 urllib3 內層 Retry 再吃 ~2s
    # v19.106 ①a:兩種 Session 皆改 thread-local 複用(原每次新建,批次抓重複 TLS 握手)
    _sess = _get_thread_session(lean=(attempts <= 1))
    _perr  = 0
    _block = 0

    for _attempt in range(max(1, attempts)):
        try:
            _r = _sess.get(url, headers=_hdr, params=params,
                           timeout=timeout, proxies=_proxy, verify=_verify)
            if _r.status_code == 407:
                print('[proxy] 407 Auth Failed — 請確認帳密正確')
                return None
            if _r.status_code == 403:
                _block += 1
                if _block >= 2 or attempts <= 1:
                    break
                _t.sleep(_rnd.uniform(2.5, 6.0))
                continue
            if _r.status_code == 200:
                _path = url.split('?')[0].split('/')[-1] or url.split('/')[2]
                print(f'[Proxy] 已透過 Synology NAS 成功抓取: {_path}')
                _url_cache_put(_cache_key, _r.content)   # v19.83:統一入口(上限+過期清理)
                return _r
            # v19.203 稽核修(§1 Fail Loud):402/429/5xx 等未明列狀態原本被**靜默丟棄**,
            # caller 只看到 None → 記成誤導的「無回應」,掩蓋權限/配額(如 FinMind 402
            # backer-tier)、資源不存在(404)、伺服器錯誤(5xx)的真因。此處明確 log 狀態碼
            # + body 前段(§1 不掩蓋)。**控制流不變** —— 仍走既有重試/直連/NAS 中繼 fallback。
            _bh = ''
            try:
                _bh = (_r.text or '')[:140].replace('\n', ' ').strip()
            except Exception:  # noqa: BLE001 — 讀 body 失敗不該擋 log 主線
                pass
            print(f'[proxy] ⚠️ HTTP {_r.status_code}（非 200/403/407 → 視為失敗）'
                  f' {url[:70]} · body「{_bh}」')
            if status_out is not None:
                status_out['status'] = _r.status_code
                status_out['body'] = _bh
                if _r.status_code in _DETERMINISTIC_4XX:
                    break
        except requests.exceptions.ProxyError as _e:
            _perr += 1
            print(f'[proxy] ProxyError attempt {_attempt + 1}: {scrub_secrets(str(_e))}')
            if attempts > 1 and _attempt < attempts - 1:
                _t.sleep(2)
        except requests.exceptions.Timeout:
            print(f'[proxy] Timeout attempt {_attempt + 1}: {url[:60]}')
            if attempts > 1 and _attempt < attempts - 1:
                _t.sleep(2)
        except Exception as _e:
            print(f'[proxy] Error: {scrub_secrets(str(_e))}')
            break

    # 降級直連：proxy 路徑已失敗(ProxyError 或 403)才觸發。
    # v19.120 修:原門檻 `_block >= 2` 在 attempts=1(lean path)下永遠達不到——
    # 單次 403 只讓 _block=1 且因 `attempts <= 1` 立即 break,直連整段被跳過。
    # 這是 Fed Funds 卡「待取得」主因:其兩條 fallback 都 attempts=1 且都打
    # stlouisfed.org(無非-FRED 逃生口,不像 CPI 有 BLS 直連),proxy 一 403 就死。
    # 改 `_block >= 1`:任一次 proxy 403 都退直連(FRED 為公開 API,直連可通)。
    # 對 attempts>1 多重試路徑無影響——該路徑本就會累到 _block>=2 或先 return 200。
    if _proxy and (_perr > 0 or _block >= 1):
        print(f'[proxy] 降級直連：{url[:80]}')
        try:
            _r_dc = _sess.get(url, headers=_hdr, params=params,
                              timeout=timeout, proxies={}, verify=True)
            if _r_dc.status_code == 200:
                _url_cache_put(_cache_key, _r_dc.content)   # v19.83:統一入口
                return _r_dc
        except Exception as _e_dc:
            print(f'[proxy] 直連失敗：{scrub_secrets(str(_e_dc))}')

    # ── 最後手段：NAS 中繼站（家用台灣住宅 IP 代抓）──────────────────
    # Squid proxy + 直連皆失敗時觸發，繞過資料中心 IP 被 403 擋的官方來源
    # （如 NDC 景氣指標、CIER PMI）。未設 NAS_BASE_URL 時 nas_relay_fetch
    # 回 None → 行為與原本完全一致（純失敗路徑增益，不影響成功路徑）。
    try:
        _relay_url = url
        if params:
            _relay_url = requests.Request('GET', url, params=params).prepare().url
        _r_relay = nas_relay_fetch(_relay_url, timeout=timeout)
        if _r_relay is not None and getattr(_r_relay, 'status_code', 0) == 200:
            _url_cache_put(_cache_key, _r_relay.content)   # v19.83:統一入口
            return _r_relay
    except Exception as _e_relay:
        print(f'[proxy] NAS 中繼 fallback 失敗：{type(_e_relay).__name__}: {scrub_secrets(str(_e_relay))}')
    return None


def get_nas_relay() -> tuple[str, str] | None:
    """讀取 NAS FastAPI 中繼站設定 → (base_url, api_key)；未設定回 None。
    支援 env / st.secrets 的 NAS_BASE_URL（或 NAS_RELAY_URL）+ NAS_API_KEY。"""
    import os as _o
    _base = _o.environ.get('NAS_BASE_URL') or _o.environ.get('NAS_RELAY_URL')
    _key = _o.environ.get('NAS_API_KEY', '')
    if not _base:
        try:
            import streamlit as _s
            _sec = _s.secrets
            _base = _base or _sec.get('NAS_BASE_URL') or _sec.get('NAS_RELAY_URL')
            _key = _key or _sec.get('NAS_API_KEY', '')
        except Exception:
            pass
    if not _base:
        return None
    return (str(_base).rstrip('/'), str(_key or ''))


def nas_relay_fetch(url: str, timeout: int = 15) -> requests.Response | None:
    """透過 NAS FastAPI 中繼站 /proxy 端點，以家用台灣 IP 代為抓取 url。
    成功回 requests.Response（200），未設定/非200/例外回 None。"""
    _cfg = get_nas_relay()
    if _cfg is None:
        return None
    _base, _key = _cfg
    try:
        _r = requests.get(
            f'{_base}/proxy',
            params={'url': url},
            headers={'X-API-Key': _key} if _key else {},
            timeout=timeout,
            verify=False,
        )
        if _r.status_code == 200:
            print(f'[NAS中繼] ✅ {url[:70]} HTTP 200')
            return _r
        print(f'[NAS中繼] HTTP {_r.status_code} {url[:70]}')
    except Exception as _e:
        print(f'[NAS中繼] ❌ {type(_e).__name__}: {scrub_secrets(str(_e))}')
    return None


get_proxies = get_proxy_config  # 向下相容別名（get_proxies 指向有 TTL 快取的版本）


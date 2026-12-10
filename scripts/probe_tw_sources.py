# -*- coding: utf-8 -*-
"""TW 資料源存活探針（v19.112 診斷工具,user 回報出口/PMI 無資料觸發）。

（v19.116 re-run:驗 25s timeout 是否讓 dgtw 慢站在雲端+NAS 成功。）

用途:從 GitHub Actions(美國 IP + PROXY_URL 走 NAS,與 Streamlit Cloud 同視角)
逐一 GET 出口 YoY 與台灣 PMI 兩鏈的候選端點,印出 HTTP 狀態 + 內容摘要,
產出「今天誰活誰死」的存活表 — 供換源提案用真實證據(§3.3 反捏造:
不驗證存活不接源;兩次 FinMind 假 dataset 事故的教訓)。

安全邊界:
- 只做 GET 讀取,不寫任何狀態、不 commit(§1)
- 絕不印 PROXY_URL / token 本身(fetch_url 內建 log 只印目標 URL 尾段)
- 走 production 同一條 `src.data.proxy.fetch_url`(NAS Squid → 直連降級),
  量到的就是正式環境會看到的

執行模式(2026-10-11 第 6 輪起;probe workflow 只跑 `python scripts/probe_tw_sources.py` 不帶參數):
- 無參數(預設)→ 只跑第 8 輪 `probe_round8()`(批 Z43 乾跑,**唯讀**、不寫檔):正式碼新產業別取法
  `fetch_industry_map_bulk()` + 別名群組官方代碼一致性 + 20261007/20261008 正式 `_collect_days` 以舊/新 map
  `compute_sector_daily_net` → `canonicalize_sector_daily` → `compute_bubble` 對照。請求上限 30、間隔 ≥1.5s。
- `--round7` → 只跑第 7 輪 `probe_round7()`(官方產業別欄位驗證,批 Z43 / Q-z29,**唯讀**、不寫檔):
  TWSE openapi t187ap03_L + ISIN strMode=2、TPEx openapi mopsfin_t187ap03_O(+ repo 現行疑錯 URL)+ ISIN
  strMode=4、ISIN 產業別查詢頁 option、FinMind TaiwanStockInfo 原始列;對 ticker_sector.json 全量比對 +
  9 組同義候選 + ETF/ETN 官方分類。請求上限 40、間隔 ≥1.5s。
- `--round6` → 只跑第 6 輪 `probe_round6()`(上櫃外資量級對帳,**唯讀**、不寫檔):20260918/20260923/
  20261008 以正式碼 `_get_tpex_day` + `fetch_tpex_close_day` 算 Σ(外資淨張×1000×收盤)億元 vs TPEx
  insti/summary「外資及陸資(不含外資自營商)」買賣差額比值;以 `data_cache/sector_flow/ticker_sector.json`
  映射板塊,印「半導體業」上櫃外資合計 + 前 10 大個股;印 summary 外資買進/賣出總額。請求上限 20、間隔 ≥1.5s。
- `--round5` → 只跑第 5 輪 `probe_round5()`(批 Z41 正式切換前實測,**唯讀**、不寫 repo 任何檔):
  ① 直接呼叫正式碼 `_get_tpex_day`/`get_tpex_day_status`、`fetch_tpex_close_day`/`get_tpex_close_status`
  (交易日 20261008/20261007/20261001/20260918、非交易日 20261009/20261010);② fetch_url 直打新法人/
  新收盤端點印外殼原值(U1 收盤 tables[0].date / U2 收盤頂層 date / U3 法人 title / U4 totalCount);
  ③ 20261008/20261001「僅上市」vs「上市+上櫃」板塊淨額合理性比較 + TPEx 外資合計 vs insti/summary。
  請求數上限 45(含正式碼內部 fetch_url)、間隔 ≥1.5s。
- `--round4` → 只跑第 4 輪 `probe_round4()`:TPEx 自營避險(G6)金額對帳偏差依證券類別
  (A 普通股 / B ETF 類:債·外幣·其他 / C 其他)拆解;summary meta 全文;summary 變體 ≤2;
  各類 G6 買進前 10 檔。請求數上限 15、間隔 1.5s、timeout 25s。
- `--round3` → 只跑第 3 輪 `probe_round3()`:找外資自營商非零歷史日以區分 dailyTrade
  G1=[2-4]/G3=[8-10]、市場層級「股數×收盤」對 insti/summary 金額對帳、FinMind 10 檔×3 天擴樣、
  休市/日期格式。請求數上限 40、間隔 1.5s、timeout 25s。
- `--round2` → 只跑第 1/2 輪 `probe_tpex_new_site()`:TPEx 新網站法人(insti/dailyTrade)/
  收盤(afterTrading/otc)+ TPEx 舊端點取證 + TPEx 市場彙總(推測路徑)+ TWSE T86/BFI82U
  欄位口徑 + FinMind 匿名交叉驗證;探針內直接驗算(買−賣==買賣超、合計關係、
  最低<=收盤<=最高…)並印成立比例。請求數上限 40、間隔 1.5s、timeout 25s。
- `--legacy` → 只跑舊版 PMI/出口 TARGETS + deep dumps + production smoke(原預設行為)。
- `--all` → 第 8 輪 + 第 7 輪 + 第 6 輪 + 第 5 輪 + 第 4 輪 + 第 3 輪 + 第 1/2 輪 + legacy 全跑。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# 同 update_macro_history.py / calibrate_health_weights.py 既有模式:
# 直跑時 sys.path[0]=scripts/,補 repo root 讓 src.* 可 import。
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

# (標籤, URL, 內容關鍵字 — 有回應時檢查 body 是否含此字,證明不是空殼/攔截頁)
TARGETS: list[tuple[str, str, str]] = [
    # ── 台灣 PMI 鏈(現役 9 源中的關鍵 + 新候選) ──────────────
    ('PMI|CIER-EN 分類頁(新候選)',
     'https://www.cier.edu.tw/en/eco_cat/pmi-en/', 'PMI'),
    ('PMI|CIER-EN 2026-06 文章(新制式)',
     'https://www.cier.edu.tw/en/institution-en/31834/', 'PMI'),
    ('PMI|CIER 中文 2026-06 發布文',
     'https://www.cier.edu.tw/focus-ch/31810/', 'PMI'),
    ('PMI|CIER 舊 slug(預期 404,負對照)',
     'https://www.cier.edu.tw/en/eco/taiwan-manufacturing-pmi-june-2026/', 'PMI'),
    ('PMI|CIER 舊 news list cid21(現役第5源)',
     'https://www.cier.edu.tw/news/list?cid=21', 'PMI'),
    ('PMI|NDC index API(現役第3源)',
     'https://index.ndc.gov.tw/app/data/indicator/PMI', 'PMI'),
    ('PMI|data.gov.tw 6100 meta(現役第2源,cron 已證死)',
     'https://data.gov.tw/api/v2/rest/dataset/6100', 'result'),
    ('PMI|Cnyes 新聞 API(現役第7源)',
     'https://news.cnyes.com/api/v3/news/category/headline?limit=30&q=%E5%8F%B0%E7%81%A3+PMI',
     'title'),
    # ── 出口 YoY 鏈(現役 6 tier 中的 TW 官方段 + 新候選) ─────
    ('EXP|stat.gov.tw 出口年增率頁(現役 Tier0)',
     'https://www.stat.gov.tw/Point.aspx?sid=t.8&n=3587&sms=11480', '出口'),
    ('EXP|MOF trade CSV 202606(現役 Tier2 式1)',
     'https://service.mof.gov.tw/public/Data/statistic/trade/excel/202606.csv', ''),
    ('EXP|data.gov.tw 6053 meta(現役 Tier3)',
     'https://data.gov.tw/api/v2/rest/dataset/6053', 'result'),
    ('EXP|DGBAS nstatdb 貿易表 qryout(新候選,同 CBC PXWeb 引擎)',
     'https://nstatdb.dgbas.gov.tw/dgbasall/webMain.aspx?sys=100&funid=qryout&funid2=A081201010&cycle=41&outkind=4&outmode=8&fldlst=11&codlst0=10&compmode=02.1',
     ''),
    ('EXP|MOF 統計資料庫 njswww 入口(新候選)',
     'https://web02.mof.gov.tw/njswww/WebMain.aspx?sys=100', ''),
    ('EXP|關港貿單一窗口 GA35(新候選)',
     'https://portal.sw.nat.gov.tw/APGA/GA35', '出口'),
    # ── v19.115 option②:美元計價出口序列探勘(對帳財政部頭條 +40.3% USD) ──
    # 海關 6053 為新臺幣千元 → TWD YoY 與美元頭條有匯率落差。探是否有乾淨
    # machine-readable 美元出口 dataset;無則誠實回報 TWD 為自動化卡片正解。
    ('EXP-USD|CKAN 搜「進出口 美元」',
     'https://data.gov.tw/api/3/action/package_search?q=%E9%80%B2%E5%87%BA%E5%8F%A3%20%E7%BE%8E%E5%85%83&rows=8',
     'result'),
    ('EXP-USD|CKAN 搜「出口 美元 統計」',
     'https://data.gov.tw/api/3/action/package_search?q=%E5%87%BA%E5%8F%A3%20%E7%BE%8E%E5%85%83&rows=8',
     'result'),
    ('EXP-USD|關務署 opendata 站台首頁(找美元變體 dataset)',
     'https://opendata.customs.gov.tw/', '美元'),
]


def _snippet(body: str, keyword: str, width: int = 160) -> str:
    """取含關鍵字的鄰近片段(證明內容真實);無關鍵字取開頭。壓成單行。"""
    flat = re.sub(r'\s+', ' ', body)
    if keyword:
        idx = flat.find(keyword)
        if idx >= 0:
            return flat[max(0, idx - 40):idx + width - 40]
    return flat[:width]


# ── v19.114 深挖:錯誤碼面板實錘 stat.gov.tw:no-parse(連得上、解不動) ──
# 對指定頁抓「關鍵字前後文視窗」+ 當場試跑 production 正則 → 用真實內文
# 寫新解析器,不猜(§3.3)。每 pattern 印首個 match 的 groups。
_DEEP_DUMPS: list[tuple[str, str, list[str], list[tuple[str, str]]]] = [
    ('stat.gov.tw 出口年增率頁',
     'https://www.stat.gov.tw/Point.aspx?sid=t.8&n=3587&sms=11480',
     ['出口', '年增率', '出口年增率'],
     [('production 現行', r'(20\d{2})\s*年\s*(\d{1,2})\s*月[^。]{0,80}?'
                          r'出口[^。]{0,30}?年增率?[^\d\-]{0,15}(-?\d{1,3}\.\d)\s*%?'),
      ('寬鬆試探A(值優先)', r'年增率[^\d\-]{0,40}(-?\d{1,3}\.\d)'),
      ('寬鬆試探B(民國年月)', r'(1\d{2})年\s*(\d{1,2})月'),
      ('寬鬆試探C(西元年月)', r'(20\d{2})[年/\-\s]+(\d{1,2})[月]?')]),
    ('CIER-EN 2026-06 slug 頁',
     'https://www.cier.edu.tw/en/eco/taiwan-manufacturing-pmi-june-2026/',
     ['60.7', 'percentage', 'PMI was', 'fell'],
     [('production 現行', r'(?:Manufacturing\s+PMI|PMI)[^.]{0,80}?'
                          r'(?:at|registered|reached|of|stood\s+at|rose\s+to|fell\s+to|was)?'
                          r'[^\d]{0,15}(\d{2}\.\d)\s*(?:%|percent)?'),
      ('寬鬆試探(值域鎖)', r'(\d{2}\.\d)\s*(?:%|percent)')]),
]


def _dump_windows(flat: str, keyword: str, n: int = 4, width: int = 130) -> None:
    start = 0
    for i in range(n):
        idx = flat.find(keyword, start)
        if idx < 0:
            if i == 0:
                print(f'     (無「{keyword}」出現)')
            return
        print(f'     [{keyword}#{i + 1}] …{flat[max(0, idx - 50):idx + width - 50]}…')
        start = idx + len(keyword)


def _deep_dump(fetch_url) -> None:
    print('\n══ 深挖:內文視窗 + production 正則試跑 ══')
    for label, url, keywords, patterns in _DEEP_DUMPS:
        r = fetch_url(url, timeout=20, attempts=2)
        if r is None:
            print(f'❌ {label} | 無回應,無法深挖')
            continue
        try:
            r.encoding = r.encoding or 'utf-8'
            from bs4 import BeautifulSoup
            flat = re.sub(r'\s+', ' ',
                          BeautifulSoup(r.text, 'html.parser')
                          .get_text(' ', strip=True))
        except Exception as e:
            print(f'⚠️ {label} | 取文失敗 {type(e).__name__}: {scrub_secrets(str(e))}')
            continue
        print(f'📄 {label} | HTTP {r.status_code} | 純文字 {len(flat)} chars')
        for kw in keywords:
            _dump_windows(flat, kw)
        for pname, pat in patterns:
            m = re.search(pat, flat)
            if m:
                print(f'   🎯 regex[{pname}] ✅ groups={m.groups()} '
                      f'| 前後文=…{flat[max(0, m.start() - 30):m.end() + 30]}…')
            else:
                print(f'   🎯 regex[{pname}] ❌ 不匹配')


def _deep_dump_v2(fetch_url) -> None:
    """v19.114 第三輪:資料端點探勘。

    第二輪實錘:stat.gov.tw get_text 只剩 2177 字導覽殼(數值 JS 動態載入)、
    CIER-EN 同 URL 時而 94KB 全頁時而 1.5K 殼(回應不穩)。本輪:
    A. nstatdb qryout 47KB 是殼還是真資料表
    B. stat.gov.tw RAW HTML 掃 AJAX/JSON 資料端點
    C. dgtw 6100/6053 metadata resources 枚舉 + 首資源下載試讀
    D. CIER-EN 同 URL 兩連抓驗不穩定性
    """
    from bs4 import BeautifulSoup
    print('\n══ 深挖v2:資料端點探勘 ══')

    # A. nstatdb qryout
    _nstat = ('https://nstatdb.dgbas.gov.tw/dgbasall/webMain.aspx?sys=100'
              '&funid=qryout&funid2=A081201010&cycle=41&outkind=4&outmode=8'
              '&fldlst=11&codlst0=10&compmode=02.1')
    r = fetch_url(_nstat, timeout=20, attempts=2)
    if r is not None:
        r.encoding = r.encoding or 'utf-8'
        flat = re.sub(r'\s+', ' ',
                      BeautifulSoup(r.text, 'html.parser').get_text(' ', strip=True))
        print(f'📄 A.nstatdb qryout | HTTP {r.status_code} | raw {len(r.text)} '
              f'| text {len(flat)}')
        for kw in ('出口', '年增率', '115年', '114年'):
            _dump_windows(flat, kw, n=3)
        for pn, pat in (('民國年月', r'(1\d{2})年\s*(\d{1,2})月'),
                        ('小數值樣本', r'-?\d{1,3}\.\d')):
            ms = re.findall(pat, flat)[:8]
            print(f'   🎯 {pn}: {ms if ms else "無"}')
    else:
        print('❌ A.nstatdb 無回應')

    # B. stat.gov.tw RAW HTML 端點掃描
    _stat = 'https://www.stat.gov.tw/Point.aspx?sid=t.8&n=3587&sms=11480'
    r = fetch_url(_stat, timeout=20, attempts=2)
    if r is not None:
        r.encoding = 'utf-8'
        raw = r.text
        print(f'📄 B.stat.gov.tw RAW | {len(raw)} chars | API/JSON 端點候選:')
        hits = re.findall(
            r'["\']([^"\']{4,120}?(?:api|json|ashx|handler|GetData|Chart)'
            r'[^"\']{0,80})["\']', raw, re.IGNORECASE)
        seen: list[str] = []
        for h in hits:
            if h not in seen:
                seen.append(h)
        for h in seen[:15]:
            print(f'   ↳ {h}')
        if not seen:
            print('   (無命中)')
    else:
        print('❌ B.stat.gov.tw 無回應')

    # C. dgtw metadata resources + 首資源試讀
    for _ds in ('6100', '6053'):
        r = fetch_url(f'https://data.gov.tw/api/v2/rest/dataset/{_ds}',
                      timeout=15, attempts=2,
                      headers={'Accept': 'application/json'})
        if r is None:
            print(f'❌ C.dgtw {_ds} metadata 無回應')
            continue
        try:
            j = r.json()
        except Exception as e:
            print(f'⚠️ C.dgtw {_ds} 非 JSON:{type(e).__name__} '
                  f'| head={r.text[:120]!r}')
            continue
        res = (j.get('result', {}).get('resources') or j.get('resources')
               or j.get('result', {}).get('distribution') or [])
        print(f'📄 C.dgtw {_ds} resources × {len(res)}')
        first_url = None
        for it in res[:6]:
            fmt = str(it.get('format', '?'))
            u = (it.get('url') or it.get('resourceDownloadUrl')
                 or it.get('downloadUrl') or '')
            print(f'   ↳ [{fmt}] {u[:110]}')
            if first_url is None and u:
                first_url = u
        if not res:
            print(f'   (metadata keys={list(j.get("result", j))[:12]})')
        if first_url:
            rc = fetch_url(first_url, timeout=20, attempts=2)
            if rc is None:
                print('   ⬇️ 首資源下載:無回應')
            else:
                head = re.sub(r'\s+', ' ', rc.content[:400].decode(
                    'utf-8-sig', errors='ignore'))[:220]
                print(f'   ⬇️ 首資源 HTTP {rc.status_code} '
                      f'| {len(rc.content)} bytes | head={head!r}')

    # D. CIER-EN 不穩定性
    _cier = 'https://www.cier.edu.tw/en/eco/taiwan-manufacturing-pmi-june-2026/'
    for i in (1, 2):
        r = fetch_url(_cier, timeout=20, attempts=1)
        if r is None:
            print(f'📄 D.CIER-EN 第{i}抓:無回應')
        else:
            flat = re.sub(r'\s+', ' ',
                          BeautifulSoup(r.text, 'html.parser')
                          .get_text(' ', strip=True))
            print(f'📄 D.CIER-EN 第{i}抓 | HTTP {r.status_code} '
                  f'| raw {len(r.text)} | text {len(flat)} | head={flat[:90]!r}')


# ── 2026-08-27 第四輪:CIER-EN「那個數字到底在不在原始 HTML 裡」 ──────
# 前三輪只量到「raw 94218 bytes → html.parser get_text 只剩 1561 chars」,
# 而且在**取出來的文字**裡找不到 60.7 —— 但**從來沒有人去原始 HTML 裡找過那個數字**。
# production(`macro_core._pmi_src_cier_en_monthly`)因此每月回 `no-parse/過時`。
#
# 這一題決定修法,兩條路差很多,不能猜(§3.3):
#   ① 數字**在** raw 裡 → 是 html.parser 把內容吃掉了(requirements 已 pin
#      lxml>=5.3.0)→ 換 parser 或直接對 raw 跑正則,一行的事。
#   ② 數字**不在** raw 裡 → JS 動態載入,正則怎麼改都沒用 → 要換源
#      (ISM World 月報 PDF),那是新增 PDF 解析相依 = 範圍擴大,須先送客戶。
#
# 本段唯讀,只印判讀所需的最小資訊;**不印整頁 HTML**(94KB 進 log 沒有意義)。
_MONTH_NAMES = ['january', 'february', 'march', 'april', 'may', 'june',
                'july', 'august', 'september', 'october', 'november', 'december']

#: 逐字複製自 `macro_core._pmi_src_cier_en_monthly`(該處為 inline,無常數可 import)。
#: 若 production 那條正則變了,這裡要跟著改 —— 本段的意義就是「拿 production 的東西去試跑」。
_PROD_CIER_EN_PAT = (r'(?:Manufacturing\s+PMI|PMI)[^.]{0,80}?'
                     r'(?:at|registered|reached|of|stood\s+at|rose\s+to|fell\s+to|was)?'
                     r'[^\d]{0,15}(\d{2}\.\d)\s*(?:%|percent)?')


def _cier_en_slugs(n_back: int = 3) -> list[str]:
    """與 production 同一套 slug 推算（當月 / -1 / -2），避免探針打到跟線上不同的頁。"""
    import datetime as _dt
    today = _dt.date.today()
    out = []
    for _m_back in range(n_back):
        _y, _m = today.year, today.month - _m_back
        while _m <= 0:
            _m += 12
            _y -= 1
        out.append(f'taiwan-manufacturing-pmi-{_MONTH_NAMES[_m - 1]}-{_y}')
    return out


def _deep_dump_v4_cier_raw(fetch_url) -> None:
    from bs4 import BeautifulSoup
    print('\n══ 深挖v4:CIER-EN 原始 HTML vs 取文後 —— 數字在不在 raw 裡? ══')
    for _slug in _cier_en_slugs():
        url = f'https://www.cier.edu.tw/en/eco/{_slug}/'
        r = fetch_url(url, timeout=20, attempts=2)
        if r is None:
            print(f'❌ {_slug} | 無回應(NAS+直連皆敗)')
            continue
        if r.status_code != 200:
            print(f'⚠️ {_slug} | HTTP {r.status_code}(production 在此就 continue)')
            continue
        r.encoding = 'utf-8'
        raw = r.text or ''
        # 三種表示法：raw / html.parser(production 現用) / lxml(requirements 已 pin)
        reps: list[tuple[str, str]] = [('raw HTML', raw)]
        for _parser in ('html.parser', 'lxml'):
            try:
                reps.append((f'get_text[{_parser}]',
                             re.sub(r'\s+', ' ',
                                    BeautifulSoup(raw, _parser).get_text(' ', strip=True))))
            except Exception as e:
                print(f'   ⚠️ {_parser} 取文失敗 {type(e).__name__}: {scrub_secrets(str(e))}')
        print(f'📄 {_slug} | HTTP 200 | ' +
              ' | '.join(f'{_n} {len(_t)} chars' for _n, _t in reps))
        for _name, _text in reps:
            # 值域鎖 [30, 70]（同 production 的 sanity 範圍）——避免把年份 / 版號當 PMI
            cands = [c for c in dict.fromkeys(re.findall(r'\d{2}\.\d', _text))
                     if 30.0 <= float(c) <= 70.0]
            m = re.search(_PROD_CIER_EN_PAT, _text, re.IGNORECASE)
            print(f'   ↳ [{_name}] 值域內 xx.x 候選={cands[:12] or "無"} '
                  f'| production 正則 {"✅ " + str(m.groups()) if m else "❌ 不匹配"}')
        # raw 裡 PMI 附近的窗（證明內容真的在，不是我們正則寫壞）
        _flat_raw = re.sub(r'\s+', ' ', raw)
        for _kw in ('Manufacturing PMI', 'PMI'):
            _i = _flat_raw.find(_kw)
            if _i >= 0:
                print(f'   ↳ raw「{_kw}」窗 …{_flat_raw[max(0, _i - 60):_i + 200]}…')
                break


# ── 2026-08-27 第五輪:補 v4 的洞 ——「不在 raw 裡」這個結論當時其實不成立 ────
# v4 印候選時寫的是 `cands[:12]`,**只印前 12 個**。而 july-2026 與 june-2026
# 兩頁印出來的 12 個完全相同(['60.5','31.3','57.3',...]) —— 兩個不同月份的
# 報導不可能有一模一樣的內文數字,那 12 個是**版型 boilerplate**(來自 CSS/
# srcset/?ver= 之類的屬性值);真正的 PMI 值若存在,只會排在第 13 個之後,
# **正好被截掉**。拿一份被截斷的清單去斷言「數字不在裡面」= 用沒查證的東西
# 當事實(§3.3 / §-2 規則 6),故本段補洞後才准下結論。
#
# 本段唯讀,只回答一件事:**指定的那個數字,字面上在不在 raw HTML 裡?**
#   - 不截斷:印候選**總數**與**全部**去重候選;
#   - 直接對 raw 做 substring membership(不經 parser、不經正則),最不容易騙人;
#   - 命中就印它在 raw 裡的上下文窗 → 分辨是內文還是版型雜訊;
#   - 印 raw 裡 'PMI' 的出現次數與前幾個窗 → 判斷內文究竟有沒有被送過來。

#: 要在 raw 裡找的目標值。61.5 = user 指定的 2026-07 值;60.7 = 現行 stale-cache
#: 裡的 2026-06 值(cached_at=2026-07-01,見 v19.116 smoke 輸出)。兩個都找,
#: 因為「新月份的頁面上通常同時出現本月值與上月值」,任一命中都證明內文有送。
_CIER_TARGETS = ('61.5', '60.7')


def _windows(text: str, needle: str, limit: int = 3, half: int = 110) -> list[str]:
    """回傳 needle 在 text 中前 limit 次出現的上下文窗(已壓成單行)。"""
    out, start = [], 0
    while len(out) < limit:
        i = text.find(needle, start)
        if i < 0:
            break
        out.append(text[max(0, i - half):i + half])
        start = i + 1
    return out


def _deep_dump_v5_cier_where(fetch_url) -> None:
    print('\n══ 深挖v5:CIER-EN raw HTML —— 不截斷地找那個數字 ══')
    for _slug in _cier_en_slugs():
        url = f'https://www.cier.edu.tw/en/eco/{_slug}/'
        r = fetch_url(url, timeout=20, attempts=2)
        if r is None:
            print(f'❌ {_slug} | 無回應(NAS+直連皆敗)')
            continue
        if r.status_code != 200:
            print(f'⚠️ {_slug} | HTTP {r.status_code}(production 在此就 continue)')
            continue
        r.encoding = 'utf-8'
        raw = r.text or ''
        flat = re.sub(r'\s+', ' ', raw)

        all_hits = re.findall(r'\d{2}\.\d', raw)
        uniq = list(dict.fromkeys(all_hits))
        in_band = [c for c in uniq if 30.0 <= float(c) <= 70.0]
        print(f'📄 {_slug} | HTTP 200 | raw {len(raw)} chars '
              f'| xx.x 總命中 {len(all_hits)} 次 / 去重 {len(uniq)} 個 '
              f'/ 值域[30,70] 內 {len(in_band)} 個')
        # ⚠️ 不加 [:N] —— v4 就是栽在這裡
        print(f'   ↳ 值域內全部候選(未截斷)={in_band or "無"}')

        # 最直接的證據:字面 substring,不經 parser 也不經正則
        for _t in _CIER_TARGETS:
            if _t in raw:
                print(f'   ✅ 目標「{_t}」**字面出現在 raw HTML 裡**,共 {raw.count(_t)} 次')
                for _w in _windows(flat, _t):
                    print(f'      窗 …{_w}…')
            else:
                print(f'   ❌ 目標「{_t}」字面**不在** raw HTML 裡(raw.count=0)')

        n_pmi = flat.count('PMI')
        print(f'   ↳ raw 裡 "PMI" 出現 {n_pmi} 次;前 3 窗:')
        for _w in _windows(flat, 'PMI', limit=3):
            print(f'      …{_w}…')


# ── 2026-08-27 第六輪:dgtw 6100 —— 探針拿得到、production 拿不到,差在哪 ──────
# 同一次 run(33100973836)內:
#   探針 section C  → `📄 C.dgtw 6100 resources × 1` + CSV 下載 HTTP 200 / 2899 bytes
#   production 端到端 → `dgtw./rest/dataset/6100:無回應`、`dgtw.aset/6100/resource:無回應`
# 兩邊打的**第一個 URL 完全相同**(都是 `/api/v2/rest/dataset/6100`,同樣帶
# `Accept: application/json`,production 的 timeout 還更寬:25s/2 vs 探針 15s/2)
# → **不是**「打錯 endpoint」,也**不是** timeout。
#
# 讀 code 後的待驗假設(本段就是要證實/否證它):
#   兩邊從 metadata JSON 撈 resource 清單的 **shape 候選list 不一樣** —
#     探針:      result.resources → resources → **result.distribution**
#     production:result.resources → resources → **data.resources**
#   若 v2 API 實際回的是 DCAT 風格的 `result.distribution[]`,則探針撈得到、
#   production 撈到空 list → 走 `if not _res: continue`,而那條 continue
#   **不寫 errs** → 整段靜默跳過。
#
# 這個假設能同時解釋 log 裡三件本來對不起來的事:
#   (a) 3 個 meta URL 卻只有 2 筆 dgtw errs(v2 靜默跳過,v1 與第三個各 404→無回應);
#   (b) production 區段完全沒有 `Download.ashx` 的 proxy 成功行(CSV 根本沒被下載);
#   (c) 探針同時間同一個 URL 卻拿得到 resources。
#
# 本段唯讀,且**不修改 production** —— 只做三件事:
#   ① 印 metadata JSON 的實際 shape(top-level keys / result keys / 四種候選各自長度);
#   ② 原封呼叫 production 的 `_pmi_src_dgtw`,印它的回傳與它寫進 errs 的內容;
#   ③ 在探針端**模擬**修好後的撈法(加回 distribution),下載 CSV 後交
#      **production 的真 `_parse_dgtw_pmi_csv`** 解析,印出實際數值與日期。
#   ③ 若印得出值 → 修法確定可行,且那個值就是修好後 production 會拿到的值。
#
# ── 2026-08-27 後續:假設**已被證實**,修法已進 production(v19.120 / 23ff938) ──
# 實測 shape 就是 `result.distribution`;candidate 清單已在 macro_core 補上,
# 那條靜默的 `continue` 也改成會寫 errs。**本段因此改變用途,不再是一次性診斷**:
#   舊:證明假設(一次性)          新:**常設 shape drift 偵測**(每次跑都在看)
# 為什麼值得常設 —— 這次事故的形狀是「**來源換了 shape,而我們的候選清單沒跟上,
# 且不會報錯**」。那種漂移沒有任何徵兆:HTTP 200、JSON 合法、程式不拋例外,
# 只有數字悄悄不再更新。本段現在做三件以前沒做的事:
#   (a) **指名** production 的 `or` 鏈會停在哪一個 shape(不再只印「哪些非空」);
#   (b) **反向掃描**整份 JSON 找出所有 resource 清單,凡是 production 候選鏈裡
#       沒有的路徑就喊 SHAPE DRIFT —— 下次同類問題**第一輪探針就會指出來**,
#       不必再像這次燒掉三輪才定位;
#   (c) 印 resource item 的**完整 keys**,並明講 format / URL 是**哪一個欄名**真的有值
#       (v19.120 的第二半 bug 就是 `format` → `resourceFormat` 欄名漂移)。


#: production `_pmi_src_dgtw` 的 resource shape 候選鏈,**順序與 macro_core 那條 `or` 鏈一致**。
#: 該處為 inline 運算式、無常數可 import → 這裡是**複本**;production 那條鏈改了,這裡要跟著改。
#: (同 `_PROD_CIER_EN_PAT` 的既有做法:探針的價值來自「拿 production 的東西去試跑」。)
_PROD_SHAPE_CHAIN: list[tuple[str, tuple[str, ...]]] = [
    ('result.resources', ('result', 'resources')),
    ('resources', ('resources',)),
    ('result.distribution', ('result', 'distribution')),   # v19.120 補上的那一個
    ('data.resources', ('data', 'resources')),
]

#: resource item 用來擺下載連結的欄名(production 同樣依序 or 下去)。
_RES_URL_KEYS = ('url', 'resourceDownloadUrl', 'downloadUrl')


def _dig(obj, path: tuple[str, ...]):
    """依 dotted path 取值;中途不是 dict 就回 None(不拋)。"""
    for _k in path:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(_k)
    return obj


def _find_resource_lists(node, path: str = '', out=None, depth: int = 0):
    """遞迴找出 JSON 裡**所有**長得像 resource 清單的節點(list[dict] 且含 URL 欄)。

    這是 shape drift 偵測的核心:不去猜來源「應該」把清單放在哪,而是把它**實際**
    放的所有位置攤出來,再跟 `_PROD_SHAPE_CHAIN` 對比。少一個路徑就是一次靜默失效。
    """
    if out is None:
        out = []
    if depth > 4:            # 防禦性:metadata 再深就不是 resource 清單了
        return out
    if isinstance(node, list):
        if node and all(isinstance(_i, dict) for _i in node) and any(
                _k in _i for _i in node for _k in _RES_URL_KEYS):
            out.append((path or '<root>', len(node)))
        return out
    if isinstance(node, dict):
        for _k, _v in node.items():
            _find_resource_lists(_v, f'{path}.{_k}' if path else _k, out, depth + 1)
    return out


def _deep_dump_v6_dgtw_shape(fetch_url) -> None:
    import datetime as _dt6
    print('\n══ 深挖v6:dgtw 6100 metadata shape —— 探針 vs production 差在哪 ══')
    meta_url = 'https://data.gov.tw/api/v2/rest/dataset/6100'
    r = fetch_url(meta_url, timeout=25, attempts=2,
                  headers={'Accept': 'application/json'})
    if r is None:
        print(f'❌ metadata 無回應:{meta_url}')
        return
    print(f'📄 metadata HTTP {r.status_code} | {len(r.text)} chars')
    if r.status_code != 200:
        return
    try:
        j = r.json()
    except Exception as e:
        print(f'❌ 非 JSON {type(e).__name__} | head={r.text[:160]!r}')
        return

    _result = j.get('result') if isinstance(j.get('result'), dict) else {}
    print(f'   ↳ top-level keys = {list(j)[:12]}')
    print(f'   ↳ result keys    = {list(_result)[:20]}')
    # ① production 候選鏈逐項量測 + **指名**它的 `or` 會停在哪一個
    #    (原本只印「哪些非空」,讀者還要自己心算 or 的短路順序 —— 這次就是這樣讀漏的)
    _winner = None
    for _name, _shape_path in _PROD_SHAPE_CHAIN:
        _v = _dig(j, _shape_path)
        _desc = f'list × {len(_v)}' if isinstance(_v, list) else type(_v).__name__
        if _winner is None and isinstance(_v, list) and _v:
            _winner = _name
            _desc += '   ← production 的 or 鏈會停在這裡'
        print(f'   ↳ {_name:<19} → {_desc}')
    print(f'   🎯 命中 shape = {_winner or "全部皆空(production 會撈到空 list → 走 200但無 resource)"}')

    # ①-b shape drift:live 回應裡有 resource 清單、但 production 候選鏈沒涵蓋的路徑。
    #     這一行就是為了讓「下次同類問題不必再燒三輪探針」。
    _live_lists = _find_resource_lists(j)
    _known_paths = {_n for _n, _ in _PROD_SHAPE_CHAIN}
    _drift = [(_p, _n) for _p, _n in _live_lists if _p not in _known_paths]
    if _drift:
        print(f'   ⚠️ SHAPE DRIFT:live 有 resource 清單,但 production 候選鏈**沒有**這些路徑 → {_drift}')
        print('      → 照 v19.120 的前例,這會讓 production 撈到空 list 而**不報錯**;'
              '請把路徑補進 macro_core 的 or 鏈與本檔 _PROD_SHAPE_CHAIN(兩邊都要)。')
    elif not _live_lists:
        print('   ⚠️ SHAPE DRIFT:整份 JSON 裡找不到任何 resource 清單 → 是來源本身變了,不是 shape 對不上。')
    else:
        print(f'   ✅ 無 shape drift:live 的 resource 清單 {[_p for _p, _ in _live_lists]} 全在 production 候選鏈內')

    # ② production 現況:原封呼叫,看它到底回什麼、寫了什麼 errs
    print('\n   —— ② production `_pmi_src_dgtw` 原封呼叫（現況）——')
    try:
        from src.data.macro.macro_core import _pmi_src_dgtw
        _errs6: list = []
        _out = _pmi_src_dgtw(_dt6.date.today(), 90, _errs6)
        print(f'   🎯 _pmi_src_dgtw() → {_out!r}')
        print(f'   🎯 它寫進 errs 的內容 = {_errs6}')
    except Exception as _e:
        import traceback
        print(f'   ❌ EXC {type(_e).__name__}: {scrub_secrets(str(_e))}')
        print(scrub_secrets(traceback.format_exc()), file=sys.stderr)

    # ③ resource item 的**真實欄位形狀** + CSV 原始內容佐證。
    #    v19.120 前這裡是「模擬修法」;修法已進 production(23ff938),故改為佐證用 ——
    #    印出 CSV 實際末行,讓 ② 拿到的值可以跟原始資料**逐字對照**,而不是只信一個回傳值。
    print('\n   —— ③ resource 欄位形狀 + CSV 原始內容佐證 ——')
    _res = _dig(j, dict(_PROD_SHAPE_CHAIN)[_winner]) if _winner else []
    if not _res:
        print('   ❌ production 候選鏈全空 → 這一輪 dgtw 這條路必然拿不到值(見上方 drift 判讀)')
        return
    _first = _res[0] if isinstance(_res[0], dict) else {}
    print(f'   ↳ shape={_winner} | resource × {len(_res)} | 第一筆完整 keys = {list(_first)}')
    # v19.120 的**第二半** bug:format 欄名也漂移了(`format` → `resourceFormat`),
    # 舊碼只看 `format` → 恆為空 → CSV 永遠排不到前面。明講哪個欄名真的有值,免得下次再猜。
    print(f'   ↳ format 類欄位有值的是 '
          f'{[_k for _k in ("format", "resourceFormat") if _first.get(_k)] or "都沒有值"} '
          f'(format={_first.get("format")!r} / resourceFormat={_first.get("resourceFormat")!r})')
    print(f'   ↳ URL 類欄位有值的是 '
          f'{[_k for _k in _RES_URL_KEYS if _first.get(_k)] or "都沒有值"}')
    for _it in _res[:4]:
        if not isinstance(_it, dict):
            continue
        _u = (_it.get('url') or _it.get('resourceDownloadUrl')
              or _it.get('downloadUrl') or '')
        print(f'   ↳ [format={_it.get("format", "?")!r}] {_u[:100]}')
        if not _u:
            continue
        _rc = fetch_url(_u, timeout=25, attempts=2)
        if _rc is None or _rc.status_code != 200:
            print(f'      ⬇️ 下載失敗:{"無回應" if _rc is None else _rc.status_code}')
            continue
        _txt = _rc.content.decode('utf-8-sig', errors='ignore')
        _lines = [ln for ln in _txt.splitlines() if ln.strip()]
        print(f'      ⬇️ HTTP 200 | {len(_rc.content)} bytes | {len(_lines)} 行')
        # ⚠️ 這幾行直接回答總管的 Q3:這條路拿得到的**最新月份到哪**
        print(f'      ↳ 首行={_lines[0]!r} | 末3行={_lines[-3:]!r}')
        try:
            from src.data.macro.macro_core import _parse_dgtw_pmi_csv
            for _age in (90, 3650):
                _p = _parse_dgtw_pmi_csv(_txt, today=_dt6.date.today(),
                                         max_age_days=_age)
                print(f'      🎯 _parse_dgtw_pmi_csv(max_age_days={_age}) → {_p!r}')
        except Exception as _e:
            print(f'      ❌ parser EXC {type(_e).__name__}: {scrub_secrets(str(_e))}')


# ══════════════════════════════════════════════════════════════════════════
# 2026-10-11 TPEx 新網站法人/收盤 + TWSE T86/BFI82U 欄位探針（唯讀診斷，預設執行段）
# ──────────────────────────────────────────────────────────────────────────
# 客戶授權上櫃改接櫃買中心新網站 JSON,條件「先 Probe、驗證通過才切換」。沙箱
# egress 連不到 tpex/twse → 由本段在 GH Actions(美國 IP + PROXY_URL→NAS,與
# production 同視角)實打,並**在探針內直接驗算**(買-賣=買賣超、合計關係、
# 收盤落在高低區間…)。只印證據與比例,不下語意結論(語意判定由另組獨立審查)。
# 請求總數上限 _TW_MAX_REQ;每請求間隔 _TW_SLEEP_S 秒(v3 §02:不轟炸來源)。
# ══════════════════════════════════════════════════════════════════════════
import hashlib as _tw_hashlib
import json as _tw_json
import os as _tw_os
import time as _tw_time

_TW_TIMEOUT = 25
_TW_SLEEP_S = 1.5
_TW_MAX_REQ = 40
_TW_REQ_COUNT = 0
_TW_SAMPLE_CODES = ('6488', '5347', '8299')
_TW_SEEN: dict[str, str] = {}          # body sha1 → 首次出現的 label
_TW_SUMMARY: list[tuple[str, str]] = []  # (label, 結果一句話)
_TW_LAST_TEXT = ''                      # 最近一次成功回應的 body 文字(非 JSON 頁面解析用)

# 與 production 一致的 header(_get_tpex_day / fetch_tpex_close_day)
_TW_HDR_TPEX_INST_LEGACY = {'User-Agent': 'Mozilla/5.0', 'Accept': '*/*',
                            'Referer': 'https://www.tpex.org.tw/'}
_TW_HDR_TPEX_CLOSE_LEGACY = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json',
                             'Referer': 'https://www.tpex.org.tw/'}
# 新網站:沿用 fetch_url 預設 Chrome UA,只補 Referer + JSON Accept
_TW_HDR_TPEX_NEW = {'Accept': 'application/json, text/javascript, */*; q=0.01',
                    'Referer': 'https://www.tpex.org.tw/'}
_TW_HDR_TWSE = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}


def _tw_secret_strings() -> list[str]:
    """收集不得出現在 log 的字串(proxy/NAS 連線資訊、金鑰)。"""
    from urllib.parse import urlsplit
    out: set[str] = set()
    for k in ('PROXY_URL', 'NAS_BASE_URL', 'NAS_RELAY_URL', 'NAS_API_KEY', 'FINMIND_TOKEN'):
        v = _tw_os.environ.get(k) or ''
        if len(v) >= 4:
            out.add(v)
            try:
                sp = urlsplit(v)
                for part in (sp.hostname, sp.username, sp.password, sp.netloc):
                    if part and len(part) >= 4:
                        out.add(part)
            except Exception:  # noqa: BLE001 — 非 URL 形式的 key 直接整串遮
                pass
    return sorted(out, key=len, reverse=True)


def _tw_redact(s: str) -> str:
    for sec in _tw_secret_strings():
        s = s.replace(sec, '***')
    return s


def _tw_prepared(url: str, params: dict | None) -> str:
    try:
        import requests
        return requests.Request('GET', url, params=params).prepare().url
    except Exception:  # noqa: BLE001
        return url


def _tw_final_url(r, requested: str) -> str:
    u = str(getattr(r, 'url', '') or '')
    if not u:
        return f'(r.url 空 — 可能為 Storm Shield 快取 mock;請求={requested})'
    nb = (_tw_os.environ.get('NAS_BASE_URL') or _tw_os.environ.get('NAS_RELAY_URL') or '').rstrip('/')
    if nb and u.startswith(nb):
        return f'[經 NAS 中繼 /proxy 代抓;中繼位址已遮] 目標={requested}'
    hist = getattr(r, 'history', None) or []
    chain = ' → '.join(f'{h.status_code}:{h.url}' for h in hist)
    return _tw_redact(u + (f'   (轉址鏈: {chain} → 最終)' if chain else '   (無轉址)'))


def _tw_get(fetch_url, label: str, url: str, params: dict | None = None,
            headers: dict | None = None):
    """單一請求:印 URL/status/Content-Type/body 前 500 字;JSON 則 dump 結構。
    回 (json_obj 或 None, 是否與先前回應重複)。任何失敗都印原因並繼續,不拋。"""
    global _TW_REQ_COUNT, _TW_LAST_TEXT
    _TW_LAST_TEXT = ''
    if _TW_REQ_COUNT >= _TW_MAX_REQ:
        print(f'\n── [略] {label} — 已達請求上限 {_TW_MAX_REQ},不送出')
        _TW_SUMMARY.append((label, '未送出(達上限)'))
        return None, False
    if _TW_REQ_COUNT:
        _tw_time.sleep(_TW_SLEEP_S)
    _TW_REQ_COUNT += 1
    full = _tw_prepared(url, params)
    print(f'\n── [{_TW_REQ_COUNT:02d}] {label}')
    print(f'   請求 URL : {full}')
    try:
        r = fetch_url(url, headers=headers, params=params, timeout=_TW_TIMEOUT, attempts=1)
    except Exception as e:  # noqa: BLE001 — fetch_url 理論上不拋,保險
        print(f'   ❌ EXC {type(e).__name__}: {_tw_redact(scrub_secrets(str(e)))}')
        _TW_SUMMARY.append((label, f'EXC {type(e).__name__}'))
        return None, False
    if r is None:
        print('   ❌ fetch_url 回 None(非 200,或 NAS→直連→中繼皆敗;'
              '實際 HTTP 狀態/錯誤見上方 [proxy]/[NAS中繼] log 行)')
        _TW_SUMMARY.append((label, 'None(非200/全敗,見 [proxy] log)'))
        return None, False
    status = getattr(r, 'status_code', '?')
    ctype = ''
    try:
        ctype = r.headers.get('Content-Type', '') if r.headers is not None else ''
    except Exception:  # noqa: BLE001
        pass
    raw = r.content or b''
    text = raw.decode('utf-8-sig', errors='replace')
    _TW_LAST_TEXT = text
    print(f'   最終 URL : {_tw_final_url(r, full)}')
    print(f'   HTTP {status} | Content-Type: {ctype or "(無)"} | {len(raw)} bytes')
    print(f'   body[:500]: {_tw_redact(text[:500]).replace(chr(10), "⏎").replace(chr(13), "")}')
    sha = _tw_hashlib.sha1(raw).hexdigest()[:12]
    dup_of = _TW_SEEN.get(sha)
    if dup_of is None:
        _TW_SEEN[sha] = label
    try:
        j = _tw_json.loads(text)
    except Exception as e:  # noqa: BLE001
        print(f'   ⚠️ 非 JSON({type(e).__name__}) — sha1={sha}')
        _TW_SUMMARY.append((label, f'HTTP {status} 非 JSON ({len(raw)}B)'))
        return None, dup_of is not None
    if dup_of is not None:
        print(f'   ♻️ body sha1={sha} 與「{dup_of}」完全相同 → 結構不重複 dump')
    else:
        print(f'   body sha1={sha}')
        _tw_dump_json(j)
    _TW_SUMMARY.append((label, f'HTTP {status} JSON {_tw_brief(j)}'
                        + (f' (=「{dup_of}」)' if dup_of else '')))
    return j, dup_of is not None


def _tw_tables(j) -> list[dict]:
    if not isinstance(j, dict):
        return []
    if isinstance(j.get('tables'), list):
        return [t for t in j['tables'] if isinstance(t, dict)]
    if 'fields' in j or 'data' in j:
        return [j]
    return []


def _tw_rows(t: dict) -> list:
    rows = t.get('data')
    if rows is None:
        rows = t.get('aaData')
    return rows if isinstance(rows, list) else []


def _tw_brief(j) -> str:
    if not isinstance(j, dict):
        return type(j).__name__
    ts = _tw_tables(j)
    parts = [f"stat={j.get('stat')!r}", f"date={j.get('date')!r}", f'tables={len(ts)}']
    if ts:
        parts.append('rows=' + '/'.join(str(len(_tw_rows(t))) for t in ts))
    if 'aaData' in j:
        parts.append(f"aaData={len(j.get('aaData') or [])}")
    return ' '.join(parts)


def _tw_dump_json(j) -> None:
    if not isinstance(j, dict):
        print(f'   JSON 頂層型別={type(j).__name__} len={len(j) if hasattr(j, "__len__") else "?"}')
        if isinstance(j, list):
            for x in j[:3]:
                print(f'     {x!r}'[:600])
        return
    print(f'   頂層 keys: {list(j.keys())}')
    for k, v in j.items():
        if k in ('tables', 'data', 'aaData', 'fields'):
            continue
        sv = repr(v)
        print(f'     .{k} = {sv[:400]}{"…" if len(sv) > 400 else ""}')
    if 'aaData' in j:
        aa = j.get('aaData') or []
        print(f'   aaData 列數={len(aa)}')
        for x in aa[:3]:
            print(f'     aaData列: {x!r}')
    ts = _tw_tables(j)
    print(f'   tables 數={len(ts)}' + ('(頂層即 table)' if ts and ts[0] is j else ''))
    for ti, t in enumerate(ts):
        fields = t.get('fields') or []
        rows = _tw_rows(t)
        print(f'   ┌ table[{ti}] title={t.get("title")!r} date={t.get("date")!r} '
              f'totalCount={t.get("totalCount")!r} data列數={len(rows)} fields長度={len(fields)}')
        for fi, fn in enumerate(fields):
            print(f'   │ field[{fi}] = {fn!r}')
        # 第 2 輪:小表(≤20 列,如市場彙總)全列印出;大表只印前 3 列
        for x in (rows if len(rows) <= 20 else rows[:3]):
            print(f'   │ data列: {x!r}')
        for k in t.keys():
            if k not in ('fields', 'data', 'aaData', 'title', 'date', 'totalCount'):
                sv = repr(t[k])
                print(f'   │ .{k} = {sv[:600]}{"…" if len(sv) > 600 else ""}')
        print('   └')


def _tw_n(x):
    """數值化:去千分位/+號/HTML 標籤;空字串、--、---、X 等 → None。"""
    if x is None:
        return None
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = re.sub(r'<[^>]+>', '', str(x)).strip()
    s = s.replace(',', '').replace('+', '').replace('−', '-').replace(' ', '')
    if s in ('', '-', '--', '---', '----', 'X', 'x', 'N/A', 'NA'):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _tw_cell(row, i):
    return row[i] if isinstance(row, (list, tuple)) and i < len(row) else None


def _tw_ratio(rows, idxs, pred, label: str, show_fail: int = 3) -> None:
    """對所有 idxs 皆數值的列計算 pred 成立比例,印不成立樣本。"""
    n_valid = n_ok = n_nontriv = 0
    fails = []
    for row in rows:
        vals = [_tw_n(_tw_cell(row, i)) for i in idxs]
        if any(v is None for v in vals):
            continue
        n_valid += 1
        if all(v != 0 for v in vals[:-1]):
            n_nontriv += 1
        if pred(*vals):
            n_ok += 1
        elif len(fails) < show_fail:
            fails.append((_tw_cell(row, 0), [_tw_cell(row, i) for i in idxs]))
    pct = f'{n_ok / n_valid:.4%}' if n_valid else 'n/a'
    print(f'     {label}: 成立 {n_ok}/{n_valid} = {pct} (前項皆非零的列 {n_nontriv})')
    for code, vs in fails:
        print(f'        ✗ {code}: {vs}')


def _tw_eq(a, b, tol=0.5):
    return abs(a - b) < tol


def _tw_col_stats(fields, rows) -> int:
    ncols = max((len(r) for r in rows if isinstance(r, (list, tuple))), default=0)
    print(f'   [欄位統計] 列數={len(rows)} 最大欄數={ncols}')
    print('     idx | 欄名 | 空/非數值 | 正 | 負 | 零 | 加總 | 非數值樣本')
    for i in range(ncols):
        name = fields[i] if fields and i < len(fields) else f'col{i}'
        nn = pos = neg = zero = 0
        tot = 0.0
        samples: list = []
        for r in rows:
            v = _tw_n(_tw_cell(r, i))
            if v is None:
                nn += 1
                raw = _tw_cell(r, i)
                if len(samples) < 4 and raw not in samples:
                    samples.append(raw)
            elif v > 0:
                pos += 1; tot += v
            elif v < 0:
                neg += 1; tot += v
            else:
                zero += 1
        print(f'     {i:>3} | {name} | {nn} | {pos} | {neg} | {zero} | {tot:,.2f} | {samples!r}')
    return ncols


def _tw_net_classes(fields) -> dict:
    """依欄名把『買賣超/淨』欄歸類(順序重要:先判『不含』再判『外資自營商』)。"""
    cls: dict[str, int] = {}
    for i, fn in enumerate(fields or []):
        s = str(fn)
        if not ('買賣超' in s or '淨' in s or '差額' in s):
            continue
        if '三大法人' in s:
            key = 'total3'
        elif ('外資' in s or '外陸資' in s) and '不含' in s:
            key = 'f_excl'
        elif '外資自營商' in s:
            key = 'f_dealer'
        elif '外資' in s or '外陸資' in s:
            key = 'f_total'
        elif '投信' in s:
            key = 'trust'
        elif '自營' in s and '自行' in s:
            key = 'd_self'
        elif '自營' in s and '避險' in s:
            key = 'd_hedge'
        elif '自營' in s:
            key = 'd_total'
        else:
            key = f'other{i}'
        cls.setdefault(key, i)
    return cls


def _tw_analyze_insti(label: str, fields, rows) -> None:
    print(f'\n   ▶ 法人驗算〔{label}〕')
    if not rows:
        print('     (無資料列,跳過)')
        return
    fields = [str(f) for f in (fields or [])]
    ncols = _tw_col_stats(fields, rows)
    # ① 買進-賣出==買賣超 三欄一組
    print('   [三欄一組 買進−賣出==買賣超]')
    trips = []
    if fields:
        def _np(x: str) -> str:   # 去括號內文(如「(自行買賣)」「(不含外資自營商)」)再判買/賣
            return re.sub(r'[(（][^)）]*[)）]', '', x)
        for i in range(len(fields) - 2):
            a, b, c = _np(fields[i]), _np(fields[i + 1]), _np(fields[i + 2])
            if '買' in a and '賣' not in a and '賣' in b and '買' not in b \
                    and ('買賣超' in c or '淨' in c or '差額' in c):
                trips.append(i)
    if trips:
        for i in trips:
            _tw_ratio(rows, [i, i + 1, i + 2], lambda a, b, c: _tw_eq(a - b, c),
                      f'[{i},{i+1},{i+2}] {fields[i]} − {fields[i+1]} == {fields[i+2]}')
    else:
        print('     (欄名無法辨識三欄組 → 位置掃描:每個連續三欄,印成立比例≥50% 者)')
        for i in range(2, max(ncols - 2, 2)):
            ok = tot = 0
            for r in rows:
                v = [_tw_n(_tw_cell(r, k)) for k in (i, i + 1, i + 2)]
                if None in v:
                    continue
                tot += 1
                ok += _tw_eq(v[0] - v[1], v[2])
            if tot and ok / tot >= 0.5:
                print(f'     位置[{i},{i+1},{i+2}]: {ok}/{tot} = {ok/tot:.4%}')
    # ② 欄名推得的合計關係
    cls = _tw_net_classes(fields)
    print(f'   [淨額欄歸類(依欄名)] { {k: (v, fields[v]) for k, v in cls.items()} }')
    rel = [
        ('外資(不含外資自營商) + 外資自營商 == 外資合計', ['f_excl', 'f_dealer', 'f_total']),
        ('自營商(自行) + 自營商(避險) == 自營商合計', ['d_self', 'd_hedge', 'd_total']),
        ('三大法人 == 外資(不含) + 投信 + 自營商合計', ['f_excl', 'trust', 'd_total', 'total3']),
        ('三大法人 == 外資合計 + 投信 + 自營商合計', ['f_total', 'trust', 'd_total', 'total3']),
        ('三大法人 == 外資(不含) + 外資自營商 + 投信 + 自營商合計',
         ['f_excl', 'f_dealer', 'trust', 'd_total', 'total3']),
        ('三大法人 == 外資(不含) + 投信 + 自行 + 避險', ['f_excl', 'trust', 'd_self', 'd_hedge', 'total3']),
    ]
    for name, keys in rel:
        if all(k in cls for k in keys):
            idxs = [cls[k] for k in keys]
            _tw_ratio(rows, idxs, lambda *v: _tw_eq(sum(v[:-1]), v[-1]),
                      f'{name}  idx={idxs}')
        else:
            print(f'     {name}: 缺欄 {[k for k in keys if k not in cls]} → 無法驗')
    # ③ 名稱無關的暴力搜尋:淨額欄間 a+b==c、a+b+c==d(成立≥98% 且非平凡列≥20)
    net_idx = sorted(set(cls.values())) if cls else []
    if not net_idx:
        net_idx = [i for i in range(2, ncols)]  # 無欄名:全數值欄
    if len(net_idx) <= 12:
        from itertools import combinations
        print(f'   [暴力搜尋 加總關係(名稱無關)] 候選欄={net_idx}')
        cols = {i: [_tw_n(_tw_cell(r, i)) for r in rows] for i in net_idx}
        hits = []
        for k in (2, 3):
            for combo in combinations(net_idx, k):
                for tgt in net_idx:
                    if tgt in combo:
                        continue
                    ok = tot = nt = 0
                    for ri in range(len(rows)):
                        vs = [cols[c][ri] for c in combo]
                        t = cols[tgt][ri]
                        if t is None or None in vs:
                            continue
                        tot += 1
                        if all(v != 0 for v in vs):
                            nt += 1
                        ok += _tw_eq(sum(vs), t)
                    if tot and ok / tot >= 0.98 and nt >= 20:
                        hits.append((ok / tot, combo, tgt, ok, tot, nt))
        for ratio, combo, tgt, ok, tot, nt in sorted(hits, key=lambda h: -h[0])[:20]:
            nm = lambda i: fields[i] if fields and i < len(fields) else f'col{i}'
            print(f'     {" + ".join(f"[{c}]{nm(c)}" for c in combo)} == [{tgt}]{nm(tgt)}'
                  f' : {ok}/{tot}={ratio:.4%} 非平凡列={nt}')
        if not hits:
            print('     (無成立≥98% 且非平凡列≥20 的組合)')
    # ⑤ 欄名重複(新網站 7 組都叫「買進股數/賣出股數/買賣超股數」)→ 位置假設驗算
    if fields and sum(1 for f in fields if f.strip() == '買賣超股數') >= 2:
        _tw_positional_insti(rows)
    # ④ 樣本股完整列
    _tw_print_samples(fields, rows)


def _tw_positional_insti(rows) -> None:
    """第 2 輪新增:TPEx 新網站 fields 七組同名,無法依欄名歸類 → 以「位置」列假設並驗算。
    G1..G7 = idx[2-4],[5-7],[8-10],[11-13],[14-16],[17-19],[20-22];T = idx[23]。
    各組語意**不在此判定**(第 1 輪 log 的 FinMind 對映只是旁證);這裡只印各加總式的成立比例,
    並特別印「非平凡列」數(參與項皆非零),全 0 欄造成的恆真不算證據。"""
    G = {k: (2 + 3 * (k - 1), 3 + 3 * (k - 1), 4 + 3 * (k - 1)) for k in range(1, 8)}
    T = 23
    print('   [位置假設驗算 — G1=[2-4] G2=[5-7] G3=[8-10] G4=[11-13] G5=[14-16] G6=[17-19] G7=[20-22] T=[23]]')
    for k in range(1, 8):
        nz = sum(1 for r in rows if any((_tw_n(_tw_cell(r, i)) or 0) != 0 for i in G[k]))
        print(f'     G{k} 有任一非零值的列數: {nz}/{len(rows)}')
    for part, pi in (('買進', 0), ('賣出', 1), ('淨', 2)):
        _tw_ratio(rows, [G[1][pi], G[2][pi], G[3][pi]], lambda a, b, c: _tw_eq(a + b, c),
                  f'{part}: G1 + G2 == G3')
        _tw_ratio(rows, [G[5][pi], G[6][pi], G[7][pi]], lambda a, b, c: _tw_eq(a + b, c),
                  f'{part}: G5 + G6 == G7')
        _tw_ratio(rows, [G[1][pi], G[3][pi]], lambda a, c: _tw_eq(a, c), f'{part}: G1 == G3(逐列相等)')
    for name, gs in (('T == G1 + G4 + G7', (1, 4, 7)), ('T == G3 + G4 + G7', (3, 4, 7)),
                     ('T == G1 + G2 + G4 + G7', (1, 2, 4, 7)), ('T == G1 + G4 + G5 + G6', (1, 4, 5, 6)),
                     ('T == G3 + G4 + G5 + G6', (3, 4, 5, 6))):
        _tw_ratio(rows, [G[g][2] for g in gs] + [T], lambda *v: _tw_eq(sum(v[:-1]), v[-1]), f'淨: {name}')


def _tw_print_samples(fields, rows) -> None:
    by = {str(_tw_cell(r, 0)).strip(): r for r in rows if isinstance(r, (list, tuple)) and r}
    for code in _TW_SAMPLE_CODES:
        r = by.get(code)
        if r is None:
            print(f'   [樣本 {code}] 不在本表')
            continue
        if fields:
            print(f'   [樣本 {code}] ' + ' | '.join(
                f'{fields[i] if i < len(fields) else f"col{i}"}={r[i]!r}' for i in range(len(r))))
        else:
            print(f'   [樣本 {code}] {r!r}')


def _tw_find_idx(fields, *keys, exclude=()):
    for i, f in enumerate(fields or []):
        s = str(f)
        if all(k in s for k in keys) and not any(e in s for e in exclude):
            return i
    return None


def _tw_analyze_close(label: str, fields, rows, positional: bool = False) -> None:
    print(f'\n   ▶ 收盤驗算〔{label}〕')
    if not rows:
        print('     (無資料列,跳過)')
        return
    fields = [str(f) for f in (fields or [])]
    _tw_col_stats(fields, rows)
    if positional or not fields:
        # production docstring:[代號, 名稱, 收盤, 漲跌, 開盤, 最高, 最低, 成交股數, 成交金額, ...]
        ix = {'close': 2, 'open': 4, 'high': 5, 'low': 6, 'vol': 7, 'amt': 8}
        print(f'     (無欄名 → 依 production docstring 位置假設) {ix}')
    else:
        ix = {'close': _tw_find_idx(fields, '收盤'), 'open': _tw_find_idx(fields, '開盤'),
              'high': _tw_find_idx(fields, '最高'), 'low': _tw_find_idx(fields, '最低'),
              'vol': _tw_find_idx(fields, '成交股數') if _tw_find_idx(fields, '成交股數') is not None
              else _tw_find_idx(fields, '成交量'),
              'amt': _tw_find_idx(fields, '成交金額')}
        print(f'     欄名定位: { {k: (v, fields[v] if v is not None else None) for k, v in ix.items()} }')
        print(f'     單位線索(含 股/金額/元/仟/張 的欄名): '
              f'{[f for f in fields if any(u in f for u in ("股", "金額", "元", "仟", "張"))]}')
    c, h, lo, vol, amt = ix['close'], ix['high'], ix['low'], ix['vol'], ix['amt']
    if None in (c, h, lo):
        print('     缺 收盤/最高/最低 欄 → 跳過區間驗算')
    else:
        _tw_ratio(rows, [lo, c, h], lambda a, b, d: a - 1e-9 <= b <= d + 1e-9, '最低 <= 收盤 <= 最高')
        _tw_ratio(rows, [lo, h], lambda a, d: a <= d + 1e-9, '最低 <= 最高')
        if vol is not None and amt is not None:
            for tag, mul in (('金額/股數', 1.0), ('金額×1000/股數', 1000.0), ('金額/(股數×1000)', 0.001)):
                _tw_ratio(rows, [vol, amt, lo, h],
                          lambda v, a, l, hh, m=mul: v > 0 and (l * 0.999 - 1e-9) <= a * m / v <= (hh * 1.001 + 1e-9),
                          f'{tag} ∈ [最低,最高](±0.1%)')
    if c is not None:
        nonnum = [r[c] for r in rows if _tw_n(_tw_cell(r, c)) is None]
        print(f'     非數值收盤: {len(nonnum)} 列,distinct 樣本={sorted(set(map(str, nonnum)))[:8]}')
    _tw_print_samples(fields, rows)


def _tw_cross_cols(label: str, fa, rows_a, fb, rows_b) -> None:
    """名稱無關:A 每個數值欄找 B 中相等比例最高的欄(共同代號上)。"""
    print(f'\n   ▶ 跨端點欄位對映〔{label}〕')
    ma = {str(_tw_cell(r, 0)).strip(): r for r in rows_a if isinstance(r, (list, tuple)) and r}
    mb = {str(_tw_cell(r, 0)).strip(): r for r in rows_b if isinstance(r, (list, tuple)) and r}
    common = sorted(set(ma) & set(mb))
    print(f'     A 代號數={len(ma)} B 代號數={len(mb)} 共同={len(common)} '
          f'只在A={len(set(ma) - set(mb))} 只在B={len(set(mb) - set(ma))}')
    if not common:
        return
    na = max(len(ma[k]) for k in common)
    nb = max(len(mb[k]) for k in common)
    fa = [str(x) for x in (fa or [])]
    fb = [str(x) for x in (fb or [])]
    for i in range(1, na):
        best = (0.0, None, 0)
        ratios: dict[int, float] = {}
        for j in range(1, nb):
            ok = tot = 0
            for k in common:
                a, b = _tw_cell(ma[k], i), _tw_cell(mb[k], j)
                va, vb = _tw_n(a), _tw_n(b)
                if va is None and vb is None:
                    if i == 1 and j == 1:
                        tot += 1; ok += (str(a).strip() == str(b).strip())
                    continue
                if va is None or vb is None:
                    tot += 1
                    continue
                tot += 1
                ok += abs(va - vb) < 1e-6
            if tot:
                ratios[j] = ok / tot
            if tot and ok / tot > best[0]:
                best = (ok / tot, j, tot)
        na_ = fa[i] if i < len(fa) else f'col{i}'
        ties = [j for j, v in ratios.items() if best[1] is not None and v >= best[0] - 1e-12]
        nb_ = ' / '.join(f'B[{j}] {fb[j] if j < len(fb) else f"col{j}"}' for j in ties) or 'B[None]'
        print(f'     A[{i}] {na_}  →  {nb_} : 相等 {best[0]:.4%} (n={best[2]})')


def _tw_first_table(j):
    """回 (fields, rows):新網站 tables[0] / TWSE 頂層 / 舊 TPEx aaData。"""
    if not isinstance(j, dict):
        return [], []
    ts = _tw_tables(j)
    if ts:
        return ts[0].get('fields') or [], _tw_rows(ts[0])
    if isinstance(j.get('aaData'), list):
        return [], j['aaData']
    return [], []


def _tw_finmind(fetch_url, tpex_inst: tuple, tpex_close: tuple) -> None:
    print('\n══ ④ FinMind 匿名交叉驗證(probe workflow 無 FINMIND_TOKEN → 匿名呼叫) ══')
    fi_fields, fi_rows = tpex_inst
    fc_fields, fc_rows = tpex_close
    by_i = {str(_tw_cell(r, 0)).strip(): r for r in fi_rows if isinstance(r, (list, tuple)) and r}
    by_c = {str(_tw_cell(r, 0)).strip(): r for r in fc_rows if isinstance(r, (list, tuple)) and r}
    for code in _TW_SAMPLE_CODES:
        for ds in ('TaiwanStockInstitutionalInvestorsBuySell', 'TaiwanStockPrice'):
            j, _ = _tw_get(fetch_url, f'FinMind {ds} {code} 2026-10-08',
                           'https://api.finmindtrade.com/api/v4/data',
                           params={'dataset': ds, 'data_id': code,
                                   'start_date': '2026-10-08', 'end_date': '2026-10-08'})
            if not isinstance(j, dict):
                print('     (FinMind 失敗,跳過比對)')
                continue
            data = j.get('data') or []
            if not data:
                print(f'     FinMind 無資料 msg={j.get("msg")!r} status={j.get("status")!r}')
                continue
            if ds.startswith('TaiwanStockInst'):
                row = by_i.get(code)
                fl = [str(f) for f in (fi_fields or [])]
                for d in data:
                    nm = d.get('name')
                    buy, sell = _tw_n(d.get('buy')), _tw_n(d.get('sell'))
                    net = None if buy is None or sell is None else buy - sell
                    hit = []
                    if row is not None:
                        for tag, val in (('buy', buy), ('sell', sell), ('net', net)):
                            if val is None:
                                continue
                            idx = [i for i in range(len(row)) if i >= 2 and _tw_n(row[i]) is not None
                                   and abs(_tw_n(row[i]) - val) < 0.5]
                            hit.append(f'{tag}={val:,.0f}→TPEx新欄{[(i, fl[i] if i < len(fl) else None) for i in idx]}')
                    print(f'     FinMind {code} {nm}: buy={buy} sell={sell} net={net} | '
                          + ('; '.join(hit) if row is not None else 'TPEx 新網站 10/08 無此代號列'))
            else:
                row = by_c.get(code)
                fl = [str(f) for f in (fc_fields or [])]
                for d in data:
                    print(f'     FinMind {code} price row: {d}')
                    if row is None:
                        print('       TPEx 新網站收盤 10/08 無此代號列')
                        continue
                    for key in ('open', 'max', 'min', 'close', 'Trading_Volume', 'Trading_money', 'spread'):
                        val = _tw_n(d.get(key))
                        if val is None:
                            continue
                        idx = [i for i in range(len(row)) if i >= 2 and _tw_n(row[i]) is not None
                               and abs(_tw_n(row[i]) - val) < 1e-6]
                        print(f'       {key}={val} → TPEx新欄 {[(i, fl[i] if i < len(fl) else None) for i in idx]}')


def _tw_html_headers(text: str) -> None:
    """印 HTML/模板內的表頭(thead/th)文字與關鍵字視窗,找七組欄位的群組名。"""
    if not text:
        print('     (無 body 可解析)')
        return
    heads = re.findall(r'<thead[\s\S]*?</thead>', text, flags=re.I)
    n_th = len(re.findall(r'<th[\s>]', text, flags=re.I))
    print(f'     <thead> 區塊數={len(heads)}  <th 出現次數={n_th}')
    for hi, h in enumerate(heads[:4]):
        cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c)).strip()
                 for c in re.findall(r'<t[hd][^>]*>[\s\S]*?</t[hd]>', h, flags=re.I)]
        spans = re.findall(r'<t[hd]([^>]*)>', h, flags=re.I)
        print(f'     thead[{hi}] 儲存格({len(cells)}): {cells}')
        print(f'     thead[{hi}] 屬性: {[s.strip() for s in spans][:40]}')
    flat = re.sub(r'\s+', ' ', text)
    for kw in ('外資及陸資', '外資自營商', '不含', '自營商(自行', '自營商(避險', '投信', '三大法人'):
        idxs = [m.start() for m in re.finditer(re.escape(kw), flat)][:3]
        for n, ix in enumerate(idxs):
            print(f'     [{kw}#{n + 1}] …{flat[max(0, ix - 80):ix + 120]}…')
        if not idxs:
            print(f'     [{kw}] 未出現')


def probe_tpex_new_site() -> int:
    """預設執行段:TPEx 新/舊端點 + TWSE T86/BFI82U + FinMind 匿名交叉驗證。"""
    from src.data.proxy import fetch_url
    print('🔬 probe_tw_sources(預設段:TPEx 新網站法人/收盤 + TWSE T86/BFI82U 欄位探針)')
    print(f'   走 production fetch_url(NAS→直連→中繼降級) timeout={_TW_TIMEOUT}s attempts=1 '
          f'請求間隔 {_TW_SLEEP_S}s 上限 {_TW_MAX_REQ} 請求')
    print(f'   PROXY_URL 設定={"是" if _tw_os.environ.get("PROXY_URL") else "否"} '
          f'NAS_BASE_URL 設定={"是" if _tw_os.environ.get("NAS_BASE_URL") else "否"} '
          f'FINMIND_TOKEN 設定={"是" if _tw_os.environ.get("FINMIND_TOKEN") else "否"}(值一律不印)')

    # ── A. TPEx 舊端點(取證) ─────────────────────────────────────────
    print('\n══ A. TPEx 舊端點(production 現行參數) ══')
    old = {}
    for key, url, params, hdr in (
        ('hedge', 'https://www.tpex.org.tw/web/stock/3insti/daily_report/3itrade_hedge_result.php',
         {'l': 'zh-tw', 'se': 'EW', 't': 'D', 'd': '115/10/08', 'o': 'json'}, _TW_HDR_TPEX_INST_LEGACY),
        ('trade', 'https://www.tpex.org.tw/web/stock/3insti/daily_trade/3itrade_hedge_result.php',
         {'l': 'zh-tw', 'se': 'EW', 't': 'D', 'd': '115/10/08', 'o': 'json'}, _TW_HDR_TPEX_INST_LEGACY),
        ('close', 'https://www.tpex.org.tw/web/stock/aftertrading/otc_quotes_no1430/stk_wn1430_result.php',
         {'l': 'zh-tw', 'd': '115/10/08', 'o': 'json'}, _TW_HDR_TPEX_CLOSE_LEGACY),
    ):
        j, dup = _tw_get(fetch_url, f'A 舊端點 {key} 115/10/08', url, params, hdr)
        old[key] = _tw_first_table(j)
        if j is not None and not dup:
            f, rows = old[key]
            if key == 'close':
                _tw_analyze_close(f'A 舊 close', f, rows, positional=not f)
            else:
                _tw_analyze_insti(f'A 舊 {key}', f, rows)

    trading = ('2026-10-08', '2026-10-01', '2026-09-18')
    nontrading = ('2026-10-09', '2026-10-10')

    def _fmt(d: str, kind: str) -> str:
        y, m, dd = d.split('-')
        return f'{int(y) - 1911}/{m}/{dd}' if kind == 'roc' else f'{y}/{m}/{dd}'

    # ── B. 新網站法人 ───────────────────────────────────────────────
    print('\n══ B. TPEx 新網站法人 insti/dailyTrade ══')
    newi: dict = {}
    for d in trading + nontrading:
        for kind in (('roc',) if d == '2026-10-10' else ('roc', 'greg')):
            lab = f'B 新法人 sect=EW date={_fmt(d, kind)}({kind}) {"交易日" if d in trading else "非交易日"}'
            j, dup = _tw_get(fetch_url, lab, 'https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade',
                             {'type': 'Daily', 'sect': 'EW', 'date': _fmt(d, kind), 'id': '',
                              'response': 'json'}, _TW_HDR_TPEX_NEW)
            newi[(d, kind)] = _tw_first_table(j)
            if isinstance(j, dict):
                print(f'   ↳ 請求日 {d} vs 回傳 date={j.get("date")!r} '
                      f'tables[0].date={(_tw_tables(j)[0].get("date") if _tw_tables(j) else None)!r} '
                      f'列數={len(newi[(d, kind)][1])}')
            if j is not None and not dup and d in trading and newi[(d, kind)][1]:
                _tw_analyze_insti(lab, *newi[(d, kind)])
    fmt_ok = 'greg' if newi.get(('2026-10-08', 'greg'), ([], []))[1] else (
        'roc' if newi.get(('2026-10-08', 'roc'), ([], []))[1] else 'greg')
    lab = f'B 新法人 sect=AL date={_fmt("2026-10-08", fmt_ok)}'
    j, dup = _tw_get(fetch_url, lab, 'https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade',
                     {'type': 'Daily', 'sect': 'AL', 'date': _fmt('2026-10-08', fmt_ok), 'id': '',
                      'response': 'json'}, _TW_HDR_TPEX_NEW)
    if isinstance(j, dict):
        f_al, r_al = _tw_first_table(j)
        f_ew, r_ew = newi.get(('2026-10-08', fmt_ok), ([], []))
        print(f'   ↳ AL 列數={len(r_al)} vs EW 列數={len(r_ew)};AL 獨有代號樣本='
              f'{sorted({str(r[0]) for r in r_al if r} - {str(r[0]) for r in r_ew if r})[:15]}')
        if r_al:
            print('   ▶ AL 全表位置假設驗算(含權證等)')
            _tw_positional_insti(r_al)

    # ── C. 新網站收盤 ───────────────────────────────────────────────
    print('\n══ C. TPEx 新網站收盤 afterTrading/otc ══')
    newc: dict = {}
    for d in trading + nontrading:
        for kind in (('roc',) if d == '2026-10-10' else ('roc', 'greg')):
            lab = f'C 新收盤 type=EW date={_fmt(d, kind)}({kind}) {"交易日" if d in trading else "非交易日"}'
            j, dup = _tw_get(fetch_url, lab, 'https://www.tpex.org.tw/www/zh-tw/afterTrading/otc',
                             {'date': _fmt(d, kind), 'type': 'EW', 'id': '', 'response': 'json'},
                             _TW_HDR_TPEX_NEW)
            newc[(d, kind)] = _tw_first_table(j)
            if isinstance(j, dict):
                print(f'   ↳ 請求日 {d} vs 回傳 date={j.get("date")!r} '
                      f'tables[0].date={(_tw_tables(j)[0].get("date") if _tw_tables(j) else None)!r} '
                      f'列數={len(newc[(d, kind)][1])}')
            if j is not None and not dup and d in trading and newc[(d, kind)][1]:
                _tw_analyze_close(lab, *newc[(d, kind)])

    # 跨端點(舊 vs 新,10/08)
    ni = newi.get(('2026-10-08', 'greg'), ([], [])) if newi.get(('2026-10-08', 'greg'), ([], []))[1] \
        else newi.get(('2026-10-08', 'roc'), ([], []))
    nc = newc.get(('2026-10-08', 'greg'), ([], [])) if newc.get(('2026-10-08', 'greg'), ([], []))[1] \
        else newc.get(('2026-10-08', 'roc'), ([], []))
    for key in ('hedge', 'trade'):
        if old.get(key, ([], []))[1] and ni[1]:
            _tw_cross_cols(f'舊 {key} (A) → 新 dailyTrade (B) 10/08', old[key][0], old[key][1], ni[0], ni[1])
    if old.get('close', ([], []))[1] and nc[1]:
        _tw_cross_cols('舊 close (A) → 新 otc (B) 10/08', old['close'][0], old['close'][1], nc[0], nc[1])
    if ni[1]:
        # 全市場加總(股數)
        cls = _tw_net_classes([str(f) for f in ni[0]])
        print('\n   ▶ 全市場加總(新 dailyTrade 10/08,各淨額欄股數加總)')
        for k, i in cls.items():
            s = sum(v for v in (_tw_n(_tw_cell(r, i)) for r in ni[1]) if v is not None)
            print(f'     {k} [{i}] {ni[0][i]}: {s:,.0f}')

    # ── D. 市場合計(推測路徑) ─────────────────────────────────────────
    print('\n══ D. TPEx 三大法人市場彙總(路徑為推測,失敗即記錄) ══')
    for lab, params in (
        ('D insti/summary greg', {'type': 'Daily', 'date': '2026/10/08', 'response': 'json'}),
        ('D insti/summary roc', {'type': 'Daily', 'date': '115/10/08', 'response': 'json'}),
    ):
        _tw_get(fetch_url, lab, 'https://www.tpex.org.tw/www/zh-tw/insti/summary', params, _TW_HDR_TPEX_NEW)
    if ni[1]:
        cls_sum = [(i, f) for i, f in enumerate(ni[0]) if '買賣超' in str(f)]
        print('   ▶ 明細(股數)全市場淨額加總 — 與上方彙總(元)單位不同,只並列不比對:')
        for i, f in cls_sum:
            s = sum(v for v in (_tw_n(_tw_cell(r, i)) for r in ni[1]) if v is not None)
            print(f'     明細 idx[{i}] {f}: {s:,.0f} 股')

    # ── D2. 欄位群組標題(第 2 輪新增):新網站 JSON fields 七組同名,群組名在前端模板 ──
    print('\n══ D2. TPEx 新網站法人明細「欄位群組標題」取證(JSON template 欄 + 頁面 HTML) ══')
    for lab, url in (
        ('D2 template 根路徑', 'https://www.tpex.org.tw/template/insti/dailyTrade'),
        ('D2 template /www/zh-tw 前綴', 'https://www.tpex.org.tw/www/zh-tw/template/insti/dailyTrade'),
        ('D2 法人明細頁 HTML', 'https://www.tpex.org.tw/zh-tw/mainboard/trading/major-institutional/detail/day.html'),
    ):
        _tw_get(fetch_url, lab, url, None, {'Referer': 'https://www.tpex.org.tw/'})
        _tw_html_headers(_TW_LAST_TEXT)

    # ── E. TWSE T86 / BFI82U ──────────────────────────────────────
    print('\n══ E. TWSE T86 / BFI82U(Q-z24/Q-z25 口徑查證) ══')
    t86_done = False
    for lab, url, params in (
        ('E T86 rwd(任務指定)', 'https://www.twse.com.tw/rwd/zh/fund/T86',
         {'date': '20261008', 'selectType': 'ALL', 'response': 'json'}),
        # 第 1 輪(run 38104063605)已證 repo 現行 /fund/T86 與 rwd 回應 sha1 完全相同 → 第 2 輪不重打
    ):
        j, dup = _tw_get(fetch_url, lab, url, params, _TW_HDR_TWSE)
        f, rows = _tw_first_table(j)
        if rows and not t86_done:
            t86_done = True
            fl = [str(x) for x in f]
            print('   [T86 指定欄位索引]')
            for want in ('外陸資買賣超股數(不含外資自營商)', '外資自營商買賣超股數', '投信買賣超股數',
                         '自營商買賣超股數', '自營商買賣超股數(自行買賣)', '自營商買賣超股數(避險)',
                         '三大法人買賣超股數'):
                print(f'     「{want}」 → idx={fl.index(want) if want in fl else "（無完全相符欄名）"}')
            _tw_analyze_insti(lab, f, rows)
        elif rows and t86_done:
            print('   (已於前一個 T86 請求完整驗算;此處只比對 fields 是否相同)')

    for lab, url, params in (
        ('E BFI82U rwd type=day&dayDate(任務指定)', 'https://www.twse.com.tw/rwd/zh/fund/BFI82U',
         {'type': 'day', 'dayDate': '20261008', 'response': 'json'}),
        ('E BFI82U rwd response&date(repo daily_data_fetchers 現行)',
         'https://www.twse.com.tw/rwd/zh/fund/BFI82U?response=json&date=20261008', None),
    ):
        j, dup = _tw_get(fetch_url, lab, url, params, _TW_HDR_TWSE)
        if isinstance(j, dict):
            f, rows = _tw_first_table(j)
            print(f'   [BFI82U 全部列] fields={f!r}')
            for r in rows:
                print(f'     {r!r}')
            print(f'   [BFI82U notes 原文] {j.get("notes")!r}')
            ts = _tw_tables(j)
            if ts and ts[0] is not j:
                print(f'   [BFI82U tables[0].notes] {ts[0].get("notes")!r}')

    # ── 4. FinMind 匿名 ───────────────────────────────────────────────
    _tw_finmind(fetch_url, ni, nc)

    print(f'\n══ 請求總結(共送出 {_TW_REQ_COUNT} 個 probe 請求,不含 fetch_url 內部降級重試) ══')
    for lab, res in _TW_SUMMARY:
        print(f'   • {lab} → {res}')
    return 0


# ══════════════════════════════════════════════════════════════════════════
# 第 3 輪(2026-10-11,預設執行段):外資自營商非零日區分 G1/G3、市場金額對帳、FinMind 擴樣
# ──────────────────────────────────────────────────────────────────────────
# 紅隊指出:近期外資自營商(G2=[5-7])全 0 → G1=[2-4] 與 G3=[8-10] 資料層無法區分。
# 本段找 G2 非零的歷史日重驗;再以「股數×收盤」對 insti/summary 金額做市場層級對帳;
# FinMind 擴樣 10 檔×3 天。只印證據與比例,不下語意結論。
# 請求上限沿用 _TW_MAX_REQ(40)、間隔 _TW_SLEEP_S(1.5s)、timeout _TW_TIMEOUT(25s)。
# ══════════════════════════════════════════════════════════════════════════
_R3_G = {k: (2 + 3 * (k - 1), 3 + 3 * (k - 1), 4 + 3 * (k - 1)) for k in range(1, 8)}
_R3_T = 23
_R3_DAILY = 'https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade'
_R3_OTC = 'https://www.tpex.org.tw/www/zh-tw/afterTrading/otc'
_R3_SUMMARY = 'https://www.tpex.org.tw/www/zh-tw/insti/summary'
_R3_T86 = 'https://www.twse.com.tw/rwd/zh/fund/T86'
_R3_BFI = 'https://www.twse.com.tw/rwd/zh/fund/BFI82U'
_R3_FM = 'https://api.finmindtrade.com/api/v4/data'


def _r3_left() -> int:
    return _TW_MAX_REQ - _TW_REQ_COUNT


def _r3_daily(fetch_url, label: str, date: str, sect: str = 'EW'):
    j, _ = _tw_get(fetch_url, label, _R3_DAILY,
                   {'type': 'Daily', 'sect': sect, 'date': date, 'id': '', 'response': 'json'},
                   _TW_HDR_TPEX_NEW)
    f, rows = _tw_first_table(j)
    if isinstance(j, dict):
        ts = _tw_tables(j)
        print(f'   ↳ stat={j.get("stat")!r} date={j.get("date")!r} '
              f'tables[0].date={(ts[0].get("date") if ts else None)!r} '
              f'fields長度={len(f)} 列數={len(rows)}')
    return j, [str(x) for x in f], [r for r in rows if isinstance(r, (list, tuple)) and r]


def _r3_by_code(rows) -> dict:
    return {str(_tw_cell(r, 0)).strip(): r for r in rows if isinstance(r, (list, tuple)) and r}


def _r3_summary_row(j, *keys, exclude=()):
    """回 summary/BFI82U 中第一個 label 含全部 keys 的列(label 去全形空白)。"""
    _, rows = _tw_first_table(j)
    for r in rows:
        lab = str(_tw_cell(r, 0)).replace('　', '').strip()
        if all(k in lab for k in keys) and not any(e in lab for e in exclude):
            return lab, r
    return None, None


def _r3_nonzero(r) -> bool:
    return r is not None and any((_tw_n(_tw_cell(r, i)) or 0) != 0 for i in (1, 2, 3))


def _r3_group_checks(rows, tag: str) -> None:
    """位置假設 G1..G7/T 的加總式成立比例(非平凡=所有加數皆非零)。"""
    G, T = _R3_G, _R3_T
    print(f'   [位置驗算〔{tag}〕 列數={len(rows)}]')
    for k in range(1, 8):
        nz = sum(1 for r in rows if any((_tw_n(_tw_cell(r, i)) or 0) != 0 for i in G[k]))
        print(f'     G{k} 有任一非零值的列數: {nz}/{len(rows)}')
    for part, pi in (('買進', 0), ('賣出', 1), ('淨', 2)):
        _tw_ratio(rows, [G[1][pi], G[2][pi], G[3][pi]], lambda a, b, c: _tw_eq(a + b, c),
                  f'{part}: G1 + G2 == G3')
        _tw_ratio(rows, [G[1][pi], G[3][pi]], lambda a, c: _tw_eq(a, c),
                  f'{part}: G1 == G3(逐列相等,對照)')
        _tw_ratio(rows, [G[5][pi], G[6][pi], G[7][pi]], lambda a, b, c: _tw_eq(a + b, c),
                  f'{part}: G5 + G6 == G7')
    for name, gs in (('T == G1 + G4 + G7', (1, 4, 7)), ('T == G3 + G4 + G7', (3, 4, 7)),
                     ('T == G1 + G2 + G4 + G7', (1, 2, 4, 7))):
        _tw_ratio(rows, [G[g][2] for g in gs] + [T], lambda *v: _tw_eq(sum(v[:-1]), v[-1]), f'淨: {name}')
    for k in range(1, 8):
        _tw_ratio(rows, list(G[k]), lambda a, b, c: _tw_eq(a - b, c), f'G{k}: 買 − 賣 == 淨')


def _r3_t86_checks(rows, tag: str) -> None:
    """T86:18 == 4+10+11 與 18 == 4+7+10+11;非平凡列以 idx7 非零為準。"""
    print(f'   [T86 驗算〔{tag}〕 列數={len(rows)}]')
    for name, idxs in (('18 == 4 + 10 + 11', (4, 10, 11)), ('18 == 4 + 7 + 10 + 11', (4, 7, 10, 11))):
        n_valid = n_ok = nt_valid = nt_ok = 0
        fails = []
        for r in rows:
            vs = [_tw_n(_tw_cell(r, i)) for i in idxs]
            t = _tw_n(_tw_cell(r, 18))
            if t is None or None in vs:
                continue
            ok = _tw_eq(sum(vs), t)
            n_valid += 1
            n_ok += ok
            if (_tw_n(_tw_cell(r, 7)) or 0) != 0:
                nt_valid += 1
                nt_ok += ok
                if not ok and len(fails) < 3:
                    fails.append([_tw_cell(r, i) for i in (0, 4, 7, 10, 11, 18)])
        pct = f'{n_ok / n_valid:.4%}' if n_valid else 'n/a'
        npct = f'{nt_ok / nt_valid:.4%}' if nt_valid else 'n/a'
        print(f'     {name}: 全部 {n_ok}/{n_valid}={pct};idx7 非零列 {nt_ok}/{nt_valid}={npct}')
        for fl in fails:
            print(f'        ✗ [代號,4,7,10,11,18]={fl}')


def _r3_amount_recon(tag: str, d_rows, c_fields, c_rows, j_sum) -> None:
    """Σ(Gk 買進股數 × 收盤) ÷ summary 買進金額(元)。"""
    print(f'\n   ▶ 市場金額對帳〔{tag}〕')
    if not d_rows or not c_rows or not isinstance(j_sum, dict):
        print(f'     資料不足:dailyTrade 列={len(d_rows)} 收盤列={len(c_rows)} '
              f'summary={"有" if isinstance(j_sum, dict) else "無"} → 跳過')
        return
    ci = _tw_find_idx(c_fields, '收盤')
    if ci is None:
        ci = 2
    print(f'     收盤欄 idx={ci} 欄名={c_fields[ci] if ci < len(c_fields) else None!r}')
    close = _r3_by_code(c_rows)
    n_dash = n_missing = n_used = 0
    sums = {k: [0.0, 0.0] for k in range(1, 8)}   # [買進金額估, 賣出金額估]
    for r in d_rows:
        code = str(_tw_cell(r, 0)).strip()
        cr = close.get(code)
        if cr is None:
            n_missing += 1
            continue
        px = _tw_n(_tw_cell(cr, ci))
        if px is None:
            n_dash += 1
            continue
        n_used += 1
        for k in range(1, 8):
            b, s = _tw_n(_tw_cell(r, _R3_G[k][0])), _tw_n(_tw_cell(r, _R3_G[k][1]))
            sums[k][0] += (b or 0) * px
            sums[k][1] += (s or 0) * px
    print(f'     dailyTrade 列={len(d_rows)};用於計算={n_used};收盤非數值(如 ----)排除={n_dash};'
          f'收盤表無此代號排除={n_missing}')
    for k in range(1, 8):
        print(f'     Σ G{k} 買進股數×收盤 = {sums[k][0]:,.0f} 元;Σ G{k} 賣出股數×收盤 = {sums[k][1]:,.0f} 元')
    targets = {
        'f_excl': _r3_summary_row(j_sum, '不含'),
        'f_dealer': _r3_summary_row(j_sum, '外資自營商'),
        'trust': _r3_summary_row(j_sum, '投信'),
        'd_self': _r3_summary_row(j_sum, '自行'),
        'd_hedge': _r3_summary_row(j_sum, '避險'),
        'd_total': _r3_summary_row(j_sum, '自營商合計'),
    }
    for key, (lab, row) in targets.items():
        print(f'     summary[{key}] {lab!r}: {list(row) if row is not None else None}')

    def _ratio(k, key, side):
        lab, row = targets[key]
        den = _tw_n(_tw_cell(row, 1 + side)) if row is not None else None
        if not den:
            return f'G{k}/{key}: 分母無/0({den})'
        return f'G{k}/{lab}: {sums[k][side] / den:.6f}'
    for side, sname in ((0, '買進'), (1, '賣出')):
        print(f'     [{sname} 正確指派假設] ' + ' | '.join(_ratio(k, key, side) for k, key in (
            (1, 'f_excl'), (4, 'trust'), (5, 'd_self'), (6, 'd_hedge'), (7, 'd_total'), (2, 'f_dealer'))))
        print(f'     [{sname} 對調指派 G5↔G6] ' + ' | '.join(_ratio(k, key, side) for k, key in (
            (5, 'd_hedge'), (6, 'd_self'))))
        print(f'     [{sname} 對照 G3/外資不含] ' + _ratio(3, 'f_excl', side))


def probe_round3(fetch_url=None) -> int:
    """第 3 輪(預設執行段):① 找外資自營商非零歷史日 ② 該日 G1/G3 區分與 T86 對照
    ③ 市場金額對帳 ④ FinMind 擴樣 ⑤ 休市/日期格式。第 1/2 輪探針 → `--round2`。"""
    global _TW_REQ_COUNT
    _TW_REQ_COUNT = 0
    if fetch_url is None:
        from src.data.proxy import fetch_url
    print('🔬 probe_tw_sources 第 3 輪(外資自營商非零日 / 市場金額對帳 / FinMind 擴樣)')
    print(f'   走 production fetch_url timeout={_TW_TIMEOUT}s attempts=1 間隔 {_TW_SLEEP_S}s '
          f'上限 {_TW_MAX_REQ} 請求')
    print(f'   PROXY_URL 設定={"是" if _tw_os.environ.get("PROXY_URL") else "否"} '
          f'FINMIND_TOKEN 設定={"是" if _tw_os.environ.get("FINMIND_TOKEN") else "否"}(值一律不印)')
    concl: list[str] = []

    # ── ① 外資自營商非零歷史日 ─────────────────────────────────────
    print('\n══ ① 外資自營商非零歷史日(TWSE BFI82U + TPEx insti/summary) ══')
    hist: dict[str, dict] = {}
    found: list[str] = []
    for d in ('20230315', '20220315', '20210315', '20200316', '20190315', '20180315'):
        dg = f'{d[:4]}/{d[4:6]}/{d[6:]}'
        try:
            jb, _ = _tw_get(fetch_url, f'① BFI82U {d}', _R3_BFI,
                            {'type': 'day', 'dayDate': d, 'response': 'json'}, _TW_HDR_TWSE)
            lab, row = _r3_summary_row(jb, '外資自營商')
            print(f'   ↳ BFI82U {d} stat={(jb or {}).get("stat") if isinstance(jb, dict) else None!r} '
                  f'外資自營商列: {lab!r} {list(row) if row is not None else None}')
            js, _ = _tw_get(fetch_url, f'① TPEx summary {dg}', _R3_SUMMARY,
                            {'type': 'Daily', 'date': dg, 'response': 'json'}, _TW_HDR_TPEX_NEW)
            lab2, row2 = _r3_summary_row(js, '外資自營商')
            print(f'   ↳ TPEx summary {dg} stat={(js or {}).get("stat") if isinstance(js, dict) else None!r} '
                  f'date={(js or {}).get("date") if isinstance(js, dict) else None!r} '
                  f'外資自營商列: {lab2!r} {list(row2) if row2 is not None else None}')
            hist[dg] = {'bfi': row, 'tpex': row2, 'sum': js}
            if _r3_nonzero(row2):
                found.append(dg)
            concl.append(f'① {d}: BFI82U 外資自營商={list(row)[1:] if row is not None else None} '
                         f'TPEx 外資自營商={list(row2)[1:] if row2 is not None else None}')
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ ① {d} 處理例外 {type(e).__name__}: {scrub_secrets(str(e))}')
    if not found:
        for dg in ('2017/12/15', '2017/06/15'):
            try:
                js, _ = _tw_get(fetch_url, f'① TPEx summary {dg}(備援日)', _R3_SUMMARY,
                                {'type': 'Daily', 'date': dg, 'response': 'json'}, _TW_HDR_TPEX_NEW)
                lab2, row2 = _r3_summary_row(js, '外資自營商')
                print(f'   ↳ TPEx summary {dg} 外資自營商列: {lab2!r} {list(row2) if row2 is not None else None}')
                concl.append(f'① {dg}: TPEx 外資自營商={list(row2)[1:] if row2 is not None else None}')
                hist[dg] = {'bfi': None, 'tpex': row2, 'sum': js}
                if _r3_nonzero(row2):
                    found.append(dg)
                    break
            except Exception as e:  # noqa: BLE001
                print(f'   ❌ ① {dg} 處理例外 {type(e).__name__}: {scrub_secrets(str(e))}')
    dx = found[:2]
    print(f'\n   ▶ ① 結論統計:TPEx 外資自營商非零日 = {found or "無"};選定 Dx = {dx or "無(停止②)"}')
    concl.append(f'① TPEx 外資自營商非零日={found};Dx={dx}')

    # ── ② Dx:dailyTrade + T86 ────────────────────────────────────
    print('\n══ ② Dx 日 TPEx dailyTrade(EW)位置驗算 + TWSE T86 對照 ══')
    for dg in dx:
        try:
            _, f, rows = _r3_daily(fetch_url, f'② dailyTrade EW {dg}', dg)
            if f:
                print(f'   fields={f!r}')
            if rows:
                _r3_group_checks(rows, f'{dg} 全部列')
                g2 = [r for r in rows if any((_tw_n(_tw_cell(r, i)) or 0) != 0 for i in _R3_G[2])]
                print(f'   G2 非零列數={len(g2)};前 10 列完整內容:')
                for r in g2[:10]:
                    print(f'     {list(r)!r}')
                if g2:
                    _r3_group_checks(g2, f'{dg} 僅 G2 非零列')
                concl.append(f'② {dg} dailyTrade 列數={len(rows)} G2 非零列={len(g2)}')
            else:
                concl.append(f'② {dg} dailyTrade 無資料列')
            d8 = dg.replace('/', '')
            jt, _ = _tw_get(fetch_url, f'② T86 ALL {d8}', _R3_T86,
                            {'date': d8, 'selectType': 'ALL', 'response': 'json'}, _TW_HDR_TWSE)
            tf, trows = _tw_first_table(jt)
            print(f'   ↳ T86 stat={(jt or {}).get("stat") if isinstance(jt, dict) else None!r} '
                  f'fields長度={len(tf)} 列數={len(trows)}')
            if tf:
                print(f'   T86 fields(idx:名)= {[(i, x) for i, x in enumerate(tf)]!r}')
            if trows:
                _r3_t86_checks(trows, d8)
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ ② {dg} 處理例外 {type(e).__name__}: {scrub_secrets(str(e))}')

    # ── ③ 市場層級金額對帳 ─────────────────────────────────────────
    print('\n══ ③ 市場層級對帳(Σ 股數×收盤 ÷ summary 買進金額) ══')
    daily_cache: dict[str, list] = {}
    for dg in ('2026/10/08', '2026/10/01'):
        try:
            _, f, rows = _r3_daily(fetch_url, f'③ dailyTrade EW {dg}', dg)
            daily_cache[dg] = rows
            jc, _ = _tw_get(fetch_url, f'③ afterTrading/otc EW {dg}', _R3_OTC,
                            {'date': dg, 'type': 'EW', 'id': '', 'response': 'json'}, _TW_HDR_TPEX_NEW)
            cf, crows = _tw_first_table(jc)
            js, _ = _tw_get(fetch_url, f'③ insti/summary {dg}', _R3_SUMMARY,
                            {'type': 'Daily', 'date': dg, 'response': 'json'}, _TW_HDR_TPEX_NEW)
            _r3_amount_recon(f'EW {dg}', rows, [str(x) for x in cf], crows, js)
            hist[f'③{dg}'] = {'close': ([str(x) for x in cf], crows), 'sum': js}
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ ③ {dg} 處理例外 {type(e).__name__}: {scrub_secrets(str(e))}')

    # ── ④ FinMind 擴樣 ───────────────────────────────────────────
    print('\n══ ④ FinMind 匿名擴樣(10 檔 × 2026-10-08/10-01/09-18) ══')
    try:
        _, _, r918 = _r3_daily(fetch_url, '④ dailyTrade EW 2026/09/18', '2026/09/18')
        daily_cache['2026/09/18'] = r918
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ ④ 09/18 dailyTrade 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
    picks: list[str] = []
    try:
        cand = []
        for r in daily_cache.get('2026/10/08', []):
            g5, g6, g4, g1 = (_tw_n(_tw_cell(r, _R3_G[k][2])) for k in (5, 6, 4, 1))
            if not g5 or not g6 or g5 == g6:
                continue
            b5, b6 = _tw_n(_tw_cell(r, _R3_G[5][0])), _tw_n(_tw_cell(r, _R3_G[6][0]))
            cand.append((0 if g4 else 1, 0 if g1 else 1, 0 if (b5 and b6 and b5 != b6) else 1,
                         -(abs(g5) + abs(g6)), str(_tw_cell(r, 0)).strip()))
        cand.sort()
        picks = [c[-1] for c in cand[:10]]
        print(f'   候選數(G5淨/G6淨 皆非零且不同)={len(cand)};選出={picks}')
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ ④ 選股例外 {type(e).__name__}: {scrub_secrets(str(e))}')
    by_day = {d: _r3_by_code(daily_cache.get(d, [])) for d in ('2026/10/08', '2026/10/01', '2026/09/18')}
    # stats[name][side] = {'n': 非零比較數, 'zero': 零值數, 'hits': {idx: 次數}}
    stats: dict = {}
    fm_fail = 0
    for code in picks:
        try:
            j, _ = _tw_get(fetch_url, f'④ FinMind InstBuySell {code} 09-18~10-08', _R3_FM,
                           {'dataset': 'TaiwanStockInstitutionalInvestorsBuySell', 'data_id': code,
                            'start_date': '2026-09-18', 'end_date': '2026-10-08'})
            if not isinstance(j, dict) or not j.get('data'):
                fm_fail += 1
                print(f'   ❌ FinMind {code} 失敗/無資料 msg={(j or {}).get("msg") if isinstance(j, dict) else None!r} '
                      f'status={(j or {}).get("status") if isinstance(j, dict) else None!r}')
                continue
            for d in j['data']:
                dd = str(d.get('date', '')).replace('-', '/')
                if dd not in by_day:
                    continue
                row = by_day[dd].get(code)
                if row is None:
                    print(f'     {code} {dd}: dailyTrade 無此代號列')
                    continue
                nm = str(d.get('name'))
                for side in ('buy', 'sell'):
                    v = _tw_n(d.get(side))
                    if v is None:
                        continue
                    st = stats.setdefault(nm, {}).setdefault(side, {'n': 0, 'zero': 0, 'hits': {}})
                    if v == 0:
                        st['zero'] += 1
                        continue
                    st['n'] += 1
                    for i in range(2, len(row)):
                        rv = _tw_n(row[i])
                        if rv is not None and abs(rv - v) < 0.5:
                            st['hits'][i] = st['hits'].get(i, 0) + 1
                print(f'     {code} {dd} {nm}: buy={d.get("buy")} sell={d.get("sell")} | '
                      f'dailyTrade G1..G7(買,賣)='
                      f'{[(row[_R3_G[k][0]], row[_R3_G[k][1]]) for k in range(1, 8) if _R3_G[k][1] < len(row)]}')
        except Exception as e:  # noqa: BLE001
            fm_fail += 1
            print(f'   ❌ ④ FinMind {code} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
    print('\n   ▶ ④ 結論統計(每個 FinMind name × buy/sell:非零值比較數、命中欄位索引→次數/命中率)')
    for nm, sides in sorted(stats.items()):
        for side, st in sides.items():
            hits = sorted(st['hits'].items(), key=lambda kv: -kv[1])
            hs = ', '.join(f'idx{i}:{c}/{st["n"]}={c / st["n"]:.2%}' for i, c in hits) if st['n'] else '—'
            print(f'     {nm:<22} {side:<4} 非零比較={st["n"]} 零值={st["zero"]} 命中: {hs or "(無)"}')
    concl.append(f'④ FinMind 選股={picks} 失敗={fm_fail}')

    # ── ⑤ 休市與日期格式 ─────────────────────────────────────────
    print('\n══ ⑤ 休市與日期格式 ══')
    try:
        jt, _ = _tw_get(fetch_url, '⑤ T86 date=20261009', _R3_T86,
                        {'date': '20261009', 'selectType': 'ALL', 'response': 'json'}, _TW_HDR_TWSE)
        tf, trows = _tw_first_table(jt)
        print(f'   ↳ T86 20261009 stat={(jt or {}).get("stat") if isinstance(jt, dict) else None!r} '
              f'date={(jt or {}).get("date") if isinstance(jt, dict) else None!r} 列數={len(trows)}')
        concl.append(f'⑤ T86 20261009 stat={(jt or {}).get("stat") if isinstance(jt, dict) else None!r} 列數={len(trows)}')
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ ⑤ T86 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
    for dfmt in ('20261008', '2026-10-08', '2026/12/31'):
        try:
            j, _, rows = _r3_daily(fetch_url, f'⑤ dailyTrade EW date={dfmt}', dfmt)
            concl.append(f'⑤ dailyTrade date={dfmt} stat={(j or {}).get("stat") if isinstance(j, dict) else None!r} '
                         f'date={(j or {}).get("date") if isinstance(j, dict) else None!r} 列數={len(rows)}')
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ ⑤ dailyTrade {dfmt} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')

    # ── ③-AL(額度允許才跑) ─────────────────────────────────────
    print(f'\n══ ③-AL sect=AL 版本(剩餘額度 {_r3_left()} 請求;每日需 2 請求) ══')
    for dg in ('2026/10/08', '2026/10/01'):
        if _r3_left() < 2:
            print(f'   (額度不足,略過 AL {dg})')
            continue
        try:
            _, f, rows = _r3_daily(fetch_url, f'③-AL dailyTrade AL {dg}', dg, sect='AL')
            jc, _ = _tw_get(fetch_url, f'③-AL afterTrading/otc AL {dg}', _R3_OTC,
                            {'date': dg, 'type': 'AL', 'id': '', 'response': 'json'}, _TW_HDR_TPEX_NEW)
            cf, crows = _tw_first_table(jc)
            if not crows:
                print('   otc type=AL 無資料 → 改用 EW 收盤表(權證等將計入「收盤表無此代號」)')
                cf, crows = hist.get(f'③{dg}', {}).get('close', ([], []))
            _r3_amount_recon(f'AL {dg}', rows, [str(x) for x in cf], crows,
                             hist.get(f'③{dg}', {}).get('sum'))
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ ③-AL {dg} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')

    print(f'\n══ 第 3 輪結論統計(共送出 {_TW_REQ_COUNT} 個 probe 請求) ══')
    for c in concl:
        print(f'   • {c}')
    print('\n══ 請求總結 ══')
    for lab, res in _TW_SUMMARY:
        print(f'   • {lab} → {res}')
    return 0


# ══════════════════════════════════════════════════════════════════════════
# 第 4 輪(2026-10-11,預設執行段):TPEx 避險金額對帳依證券類別拆解(唯讀診斷)
# ──────────────────────────────────────────────────────────────────────────
# 第 3 輪:Σ(股數×收盤)/summary 金額 G1/G4/G5 ≈ 1,唯 G6(自營避險)≈1.29–1.74。
# 本段把 dailyTrade(EW)依代號分 A 普通股 / B ETF 類(債/外幣/其他)/ C 其他,
# 逐類算金額與占比,再以「僅 A」「A+C」「全部」等範圍對 summary 各類別求比值。
# 只印證據,不下結論。請求上限 _R4_MAX_REQ(15)、間隔 1.5s、timeout 25s。
# ══════════════════════════════════════════════════════════════════════════
_R4_MAX_REQ = 15
_R4_GROUPS = (1, 4, 5, 6, 7)
_R4_SUMKEY = {1: ('不含',), 4: ('投信',), 5: ('自行',), 6: ('避險',), 7: ('自營商合計',)}
_R4_CLASSES = ('A', 'B債', 'B外幣', 'B其他', 'C')
_R4_FX = set('KCMS')


def _r4_class(code: str) -> str:
    """A=4 碼純數字;B=以 00 開頭(第 6 碼 B→債、第 6 碼起含 K/C/M/S→外幣、其他);C=其餘。"""
    if re.fullmatch(r'\d{4}', code) and not code.startswith('00'):
        return 'A'
    if code.startswith('00'):
        c6 = code[5] if len(code) >= 6 else ''
        if c6 == 'B':
            return 'B債'
        if c6 in _R4_FX or (set(code[6:]) & _R4_FX):
            return 'B外幣'
        return 'B其他'
    return 'C'


def _r4_print_meta(tag: str, j) -> None:
    """全文印出頂層與各 table 的非資料鍵(title/subtitle/notes…),不截斷。"""
    print(f'\n   ▶ 全文 meta〔{tag}〕')
    if not isinstance(j, dict):
        print(f'     (無 JSON:{type(j).__name__})')
        return
    for k, v in j.items():
        if k in ('tables', 'data', 'aaData', 'fields'):
            continue
        print(f'     .{k} = {v!r}')
    for ti, t in enumerate(_tw_tables(j)):
        for k, v in t.items():
            if k in ('data', 'aaData'):
                continue
            print(f'     tables[{ti}].{k} = {v!r}')
        if 'summary' in tag or '變體' in tag:
            for r in _tw_rows(t):
                print(f'     tables[{ti}] 列: {r!r}')


def _r4_breakdown(tag: str, d_rows, c_fields, c_rows, j_sum) -> None:
    print(f'\n   ▶ 類別拆解〔{tag}〕')
    if not d_rows or not c_rows:
        print(f'     資料不足:dailyTrade 列={len(d_rows)} 收盤列={len(c_rows)} → 跳過')
        return
    ci = _tw_find_idx(c_fields, '收盤')
    if ci is None:
        ci = 2
    print(f'     收盤欄 idx={ci} 欄名={c_fields[ci] if ci < len(c_fields) else None!r}')
    close = _r3_by_code(c_rows)
    # amt[cls][g] = [買金額, 賣金額];sh[cls][g] = [買股數, 賣股數]
    amt = {c: {g: [0.0, 0.0] for g in _R4_GROUPS} for c in _R4_CLASSES}
    sh = {c: {g: [0.0, 0.0] for g in _R4_GROUPS} for c in _R4_CLASSES}
    n_cls = {c: 0 for c in _R4_CLASSES}
    dash: dict[str, list] = {c: [] for c in _R4_CLASSES}
    missing: dict[str, list] = {c: [] for c in _R4_CLASSES}
    top: dict[str, list] = {c: [] for c in _R4_CLASSES}
    samples: dict[str, list] = {c: [] for c in _R4_CLASSES}
    for r in d_rows:
        code = str(_tw_cell(r, 0)).strip()
        cls = _r4_class(code)
        if len(samples[cls]) < 12:
            samples[cls].append(code)
        cr = close.get(code)
        if cr is None:
            missing[cls].append(code)
            continue
        px = _tw_n(_tw_cell(cr, ci))
        if px is None:
            dash[cls].append(f'{code}({_tw_cell(cr, ci)!r})')
            continue
        n_cls[cls] += 1
        for g in _R4_GROUPS:
            b = _tw_n(_tw_cell(r, _R3_G[g][0])) or 0
            s = _tw_n(_tw_cell(r, _R3_G[g][1])) or 0
            sh[cls][g][0] += b
            sh[cls][g][1] += s
            amt[cls][g][0] += b * px
            amt[cls][g][1] += s * px
        b6 = _tw_n(_tw_cell(r, _R3_G[6][0])) or 0
        s6 = _tw_n(_tw_cell(r, _R3_G[6][1])) or 0
        top[cls].append((b6, code, str(_tw_cell(r, 1)).strip(), b6, s6, px, b6 * px))
    for c in _R4_CLASSES:
        print(f'     類別 {c}: 用於計算列數={n_cls[c]} 代號樣本={samples[c]}')
        print(f'        收盤非數值排除 {len(dash[c])} 檔: {dash[c]}')
        print(f'        收盤表無此代號排除 {len(missing[c])} 檔: {missing[c][:60]}'
              + (' …' if len(missing[c]) > 60 else ''))
    tot = {g: [sum(amt[c][g][i] for c in _R4_CLASSES) for i in (0, 1)] for g in _R4_GROUPS}
    print('\n     [分類金額表](元;括號內為該類占該群組全部之比例)')
    for side, sname in ((0, '買進'), (1, '賣出')):
        print(f'     ── {sname} ──')
        for g in _R4_GROUPS:
            cells = []
            for c in _R4_CLASSES:
                v = amt[c][g][side]
                pct = f'{v / tot[g][side]:.2%}' if tot[g][side] else 'n/a'
                cells.append(f'{c}={v:,.0f}({pct})')
            print(f'     G{g} 全部={tot[g][side]:,.0f} | ' + ' | '.join(cells))
        for g in _R4_GROUPS:
            print(f'     G{g} {sname}股數: ' + ' | '.join(f'{c}={sh[c][g][side]:,.0f}' for c in _R4_CLASSES))
    if not isinstance(j_sum, dict):
        print('     summary 無 JSON → 比值表跳過')
    else:
        dens = {}
        for g in _R4_GROUPS:
            lab, row = _r3_summary_row(j_sum, *_R4_SUMKEY[g])
            dens[g] = (lab, row)
            print(f'     summary 對應 G{g}: {lab!r} {list(row) if row is not None else None}')
        scopes = (('僅A', ('A',)), ('A+C', ('A', 'C')), ('全部', _R4_CLASSES),
                  ('全部−B債', ('A', 'B外幣', 'B其他', 'C')),
                  ('全部−B外幣', ('A', 'B債', 'B其他', 'C')),
                  ('A+C+B其他', ('A', 'B其他', 'C')))
        print('\n     [比值表] Σ(範圍內 股數×收盤) ÷ summary 金額')
        for side, sname in ((0, '買進'), (1, '賣出')):
            for sname2, cl in scopes:
                cells = []
                for g in _R4_GROUPS:
                    lab, row = dens[g]
                    den = _tw_n(_tw_cell(row, 1 + side)) if row is not None else None
                    num = sum(amt[c][g][side] for c in cl)
                    cells.append(f'G{g}={num / den:.6f}' if den else f'G{g}=分母無({den})')
                print(f'     {sname} {sname2:<9}: ' + ' | '.join(cells))
    print('\n     [各類別 G6 買進股數前 10 檔](代號, 名稱, G6買, G6賣, 收盤, G6買×收盤)')
    for c in _R4_CLASSES:
        lst = sorted(top[c], key=lambda x: -x[0])[:10]
        print(f'     ── 類別 {c} ──')
        for _, code, nm, b6, s6, px, prod in lst:
            print(f'       {code:<8} {nm:<14} 買={b6:,.0f} 賣={s6:,.0f} 收盤={px:g} 乘積={prod:,.0f}')


def probe_round4(fetch_url=None) -> int:
    """第 4 輪(預設執行段):TPEx 自營避險(G6)金額偏差依證券類別拆解。
    ① 2026/10/08、10/01:dailyTrade(EW)/afterTrading/otc(EW)/insti/summary,summary meta 全文
    ② 依代號分類算金額/占比/比值 ③ summary 變體(sect=EW/AL)最多 2 個 ④ 各類 G6 前 10 檔
    ⑤ (額度允許)10/08 sect=AL 版本。請求上限 15、間隔 1.5s、timeout 25s。"""
    global _TW_REQ_COUNT, _TW_MAX_REQ
    _TW_REQ_COUNT = 0
    _saved_max = _TW_MAX_REQ
    _TW_MAX_REQ = _R4_MAX_REQ
    try:
        if fetch_url is None:
            from src.data.proxy import fetch_url
        print('🔬 probe_tw_sources 第 4 輪(TPEx 避險金額對帳依證券類別拆解)')
        print(f'   走 production fetch_url timeout={_TW_TIMEOUT}s attempts=1 間隔 {_TW_SLEEP_S}s '
              f'上限 {_TW_MAX_REQ} 請求;PROXY_URL 設定={"是" if _tw_os.environ.get("PROXY_URL") else "否"}(值不印)')
        cache: dict[str, dict] = {}
        for dg in ('2026/10/08', '2026/10/01'):
            print(f'\n══ ①② {dg} EW ══')
            try:
                jd, f, rows = _r3_daily(fetch_url, f'①dailyTrade EW {dg}', dg)
                _r4_print_meta(f'dailyTrade EW {dg}', jd)
                jc, _ = _tw_get(fetch_url, f'①afterTrading/otc EW {dg}', _R3_OTC,
                                {'date': dg, 'type': 'EW', 'id': '', 'response': 'json'}, _TW_HDR_TPEX_NEW)
                cf, crows = _tw_first_table(jc)
                _r4_print_meta(f'afterTrading/otc EW {dg}', jc)
                js, _ = _tw_get(fetch_url, f'①insti/summary {dg}', _R3_SUMMARY,
                                {'type': 'Daily', 'date': dg, 'response': 'json'}, _TW_HDR_TPEX_NEW)
                _r4_print_meta(f'insti/summary {dg}', js)
                cache[dg] = {'close': ([str(x) for x in cf], crows), 'sum': js}
                _r4_breakdown(f'EW {dg}', rows, [str(x) for x in cf], crows, js)
            except Exception as e:  # noqa: BLE001
                import traceback
                print(f'   ❌ {dg} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
                print(scrub_secrets(traceback.format_exc()), file=sys.stderr)

        print('\n══ ③ insti/summary 變體(最多 2 個;2026/10/08) ══')
        for lab, extra in (('sect=EW', {'sect': 'EW'}), ('sect=AL', {'sect': 'AL'})):
            try:
                params = {'type': 'Daily', 'date': '2026/10/08', 'response': 'json'}
                params.update(extra)
                jv, dup = _tw_get(fetch_url, f'③summary 變體 {lab}', _R3_SUMMARY, params, _TW_HDR_TPEX_NEW)
                print(f'   ↳ 與先前某回應 body 完全相同={dup}')
                _r4_print_meta(f'summary 變體 {lab}', jv)
            except Exception as e:  # noqa: BLE001
                print(f'   ❌ 變體 {lab} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')

        print(f'\n══ ⑤ sect=AL 版本 2026/10/08(剩餘額度 {_TW_MAX_REQ - _TW_REQ_COUNT}) ══')
        if _TW_MAX_REQ - _TW_REQ_COUNT >= 2:
            try:
                dg = '2026/10/08'
                _, _, rows = _r3_daily(fetch_url, f'⑤dailyTrade AL {dg}', dg, sect='AL')
                jc, _ = _tw_get(fetch_url, f'⑤afterTrading/otc AL {dg}', _R3_OTC,
                                {'date': dg, 'type': 'AL', 'id': '', 'response': 'json'}, _TW_HDR_TPEX_NEW)
                cf, crows = _tw_first_table(jc)
                if not crows:
                    print('   otc type=AL 無資料 → 改用 EW 收盤表')
                    cf, crows = cache.get(dg, {}).get('close', ([], []))
                _r4_breakdown(f'AL {dg}', rows, [str(x) for x in cf], crows,
                              cache.get(dg, {}).get('sum'))
            except Exception as e:  # noqa: BLE001
                print(f'   ❌ ⑤ 例外 {type(e).__name__}: {scrub_secrets(str(e))}')

        print(f'\n══ 請求總結(共送出 {_TW_REQ_COUNT} 個 probe 請求) ══')
        for lab, res in _TW_SUMMARY:
            print(f'   • {lab} → {res}')
        return 0
    finally:
        _TW_MAX_REQ = _saved_max


# ══════════════════════════════════════════════════════════════════════════
# 第 5 輪(2026-10-11,批 Z41 正式切換前實測):以**正式碼**實打 TPEx 官方新網站
# ══════════════════════════════════════════════════════════════════════════
#: 第 5 輪請求上限(含正式碼內部 fetch_url 呼叫;Storm Shield 300s 快取命中不送出、不計)。
_R5_MAX_REQ = 45
#: 交易日 / 非交易日(預期 TPEx 非 ok 或空表,由 TWSE 同日判定休市)。
_R5_TRADING = ('20261008', '20261007', '20261001', '20260918')
_R5_NON_TRADING = ('20261009', '20261010')
#: 合理性比較日(與上面交易日重疊 → 法人/收盤吃進程快取與 Storm Shield,少打請求)。
_R5_COMPARE = ('20261008', '20261001')
_R5_RAW_DATE = '20261008'
_R5_STATE = {'n': 0, 'last': 0.0, 'refused': 0, 'cache_hit': 0}


def _r5_install_throttle():
    """把正式碼用到的 `fetch_url` 換成「計數 + ≥1.5s 間隔 + 上限」包裝(行為不變,只加延遲)。
    回傳還原函式。Storm Shield 快取命中(同 URL+params 300s 內)不送出請求 → 不計、不睡。"""
    import src.data.proxy as _px
    import src.data.proxy.proxy_helper as _ph
    import src.data.core.data_loader_inst_fetchers as _dlif
    orig = _ph.fetch_url

    def _wrapped(url, headers=None, params=None, timeout=20, attempts=3):
        key = (url, tuple(sorted((params or {}).items())))
        hit = _ph._URL_CACHE.get(key)
        if hit is not None and _tw_time.time() - hit[0] < _ph._URL_CACHE_TTL:
            _R5_STATE['cache_hit'] += 1
            return orig(url, headers=headers, params=params, timeout=timeout, attempts=attempts)
        if _R5_STATE['n'] >= _R5_MAX_REQ:
            _R5_STATE['refused'] += 1
            print(f'   [r5] 已達請求上限 {_R5_MAX_REQ} → 不送出 {url}')
            return None
        wait = _TW_SLEEP_S - (_tw_time.time() - _R5_STATE['last'])
        if _R5_STATE['n'] and wait > 0:
            _tw_time.sleep(wait)
        _R5_STATE['n'] += 1
        print(f'   [r5 請求 #{_R5_STATE["n"]:02d}] {url} params={params} timeout={timeout} attempts={attempts}')
        try:
            return orig(url, headers=headers, params=params, timeout=timeout, attempts=attempts)
        finally:
            _R5_STATE['last'] = _tw_time.time()

    had_pkg_attr = 'fetch_url' in vars(_px)
    _px.fetch_url = _wrapped
    _dlif._fetch_url_dl = _wrapped

    def _restore():
        _dlif._fetch_url_dl = orig
        if had_pkg_attr:
            _px.fetch_url = orig
        else:
            del _px.fetch_url
    return _wrapped, _restore


def _r5_manual_count(label: str) -> None:
    """正式碼直接 requests.get(不經 fetch_url)的請求,手動計數 + 間隔。"""
    wait = _TW_SLEEP_S - (_tw_time.time() - _R5_STATE['last'])
    if _R5_STATE['n'] and wait > 0:
        _tw_time.sleep(wait)
    _R5_STATE['n'] += 1
    _R5_STATE['last'] = _tw_time.time()
    print(f'   [r5 請求 #{_R5_STATE["n"]:02d}] {label}(正式碼直接 requests.get,手動計數)')


def _r5_fmt(v) -> str:
    return repr(v)


def _r5_step1() -> None:
    from src.data.core.data_loader_inst_fetchers import _get_tpex_day, get_tpex_day_status
    from src.data.stock.market_close_fetcher import fetch_tpex_close_day, get_tpex_close_status
    print('\n══ ① 正式碼狀態表(_get_tpex_day / fetch_tpex_close_day)══')
    table = []
    for ds in _R5_TRADING + _R5_NON_TRADING:
        kind = '交易日' if ds in _R5_TRADING else '非交易日'
        print(f'\n── {ds}({kind})')
        try:
            inst = _get_tpex_day(ds) or {}
        except Exception as e:  # noqa: BLE001 — 正式碼理論上不拋;拋了要看見
            print(f'   ❌ _get_tpex_day 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
            inst = {}
        try:
            close = fetch_tpex_close_day(ds) or {}
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ fetch_tpex_close_day 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
            close = {}
        ist, cst = get_tpex_day_status(ds), get_tpex_close_status(ds)
        print(f'   法人 status={ist!r} 筆數={len(inst)} | 收盤 status={cst!r} 筆數={len(close)}')
        for code in _TW_SAMPLE_CODES:
            print(f'     {code}: 法人={inst.get(code)!r} 收盤={close.get(code)!r}')
        if inst:
            import math as _m
            n_nan = sum(1 for v in inst.values()
                        if any(isinstance(x, float) and _m.isnan(x) for x in v.values()))
            print(f'   法人三分項含 NaN 的代號數={n_nan}')
        table.append((ds, kind, ist, len(inst), cst, len(close)))
    print('\n   ▶ 狀態總表')
    print('   日期      類別    法人status        法人筆數  收盤status        收盤筆數')
    for ds, kind, ist, ni, cst, nc in table:
        print(f'   {ds}  {kind:<6}  {str(ist):<16}  {ni:>7}  {str(cst):<16}  {nc:>7}')


def _r5_step2(fetch_url) -> None:
    from shared.tpex_schema import tpex_query_date
    ds = _R5_RAW_DATE
    print(f'\n══ ② 原始回應結構(fetch_url 直打新端點,{ds};同 URL+params 若 300s 內已打過 → Storm Shield 快取)══')
    hdr = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json, */*',
           'Referer': 'https://www.tpex.org.tw/'}
    for lab, url, params in (
            ('法人 insti/dailyTrade', _R3_DAILY,
             {'type': 'Daily', 'sect': 'EW', 'date': tpex_query_date(ds), 'id': '', 'response': 'json'}),
            ('收盤 afterTrading/otc', _R3_OTC,
             {'date': tpex_query_date(ds), 'type': 'EW', 'id': '', 'response': 'json'})):
        print(f'\n── {lab}')
        try:
            r = fetch_url(url, headers=hdr, params=params, timeout=20, attempts=1)
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ EXC {type(e).__name__}: {_tw_redact(scrub_secrets(str(e)))}')
            continue
        if r is None:
            print('   ❌ fetch_url 回 None')
            continue
        print(f'   HTTP {getattr(r, "status_code", None)} | r.url={_tw_redact(str(getattr(r, "url", "") or ""))!r}'
              f'(空＝Storm Shield 快取 mock)')
        try:
            j = r.json()
        except Exception as e:  # noqa: BLE001
            print(f'   ⚠️ 非 JSON {type(e).__name__}: body[:300]={_tw_redact((r.text or "")[:300])!r}')
            continue
        if not isinstance(j, dict):
            print(f'   頂層非 dict:{type(j).__name__}')
            continue
        print(f'   頂層 keys = {list(j.keys())!r}')
        print(f'   頂層 stat = {j.get("stat")!r}')
        print(f'   頂層 date 原值 = {j.get("date")!r}(型別 {type(j.get("date")).__name__})')
        if 'totalCount' in j:
            print(f'   頂層 totalCount = {j.get("totalCount")!r}(型別 {type(j.get("totalCount")).__name__})')
        tables = j.get('tables')
        if not isinstance(tables, list) or not tables or not isinstance(tables[0], dict):
            print(f'   tables 非預期:{type(tables).__name__} len={len(tables) if isinstance(tables, list) else None}')
            continue
        print(f'   len(tables) = {len(tables)}')
        t0 = tables[0]
        data = t0.get('data')
        print(f'   tables[0] keys = {list(t0.keys())!r}')
        print(f'   tables[0].title 原值 = {t0.get("title")!r}')
        print(f'   tables[0] 含 date 鍵 = {"date" in t0};原值 = {t0.get("date")!r}')
        tc = t0.get('totalCount')
        print(f'   tables[0].totalCount 原值 = {tc!r}(型別 {type(tc).__name__})')
        print(f'   len(tables[0].data) = {len(data) if isinstance(data, list) else repr(type(data))}')
        try:
            eq = (None if tc is None or not isinstance(data, list) else int(tc) == len(data))
        except (TypeError, ValueError):
            eq = f'不可轉 int({tc!r})'
        print(f'   totalCount == len(data) ? {eq}')
        print(f'   tables[0].fields 原值 = {t0.get("fields")!r}')
        for k in ('subtitle', 'notes', 'summary'):
            if k in t0:
                print(f'   tables[0].{k} = {t0.get(k)!r}')


def _r5_sector_sum(sd, col: str):
    import math as _m
    vals = [float(v) for v in sd[col].tolist()]
    n_nan = sum(1 for v in vals if _m.isnan(v))
    return sum(v for v in vals if not _m.isnan(v)), n_nan


def _r5_step3(fetch_url) -> None:
    import importlib
    import math as _m
    import pandas as _pd
    from src.compute.sector_flow import compute_sector_daily_net
    from src.data.core.data_loader_inst_fetchers import _get_t86_day, _get_tpex_day
    from src.data.stock.market_close_fetcher import fetch_industry_map_bulk, fetch_tpex_close_day
    SF = importlib.import_module('scripts.update_sector_flow')
    print('\n══ ③ 合理性比較(唯讀、記憶體內;正式碼 `scripts/update_sector_flow._collect_days` + '
          '`compute_sector_daily_net`)══')
    if not (_tw_os.environ.get('FINMIND_TOKEN') or ''):
        print('   FINMIND_TOKEN 未設 → fetch_industry_map_bulk 先匿名 FinMind,敗則 TWSE/TPEx openapi')
    _r5_manual_count('FinMind TaiwanStockInfo(fetch_industry_map_bulk 內)')
    try:
        industry_map = fetch_industry_map_bulk() or {}
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ fetch_industry_map_bulk 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
        industry_map = {}
    industry_map = SF._clean_industry_map(industry_map)
    print(f'   industry_map 筆數={len(industry_map)};樣本 '
          + ', '.join(f'{c}={industry_map.get(c)!r}' for c in _TW_SAMPLE_CODES))
    if not industry_map:
        print('   ❌ industry_map 空 → 板塊比較無法進行(全部會落「未分類」),仍照算供參')
    for ds in _R5_COMPARE:
        d = _pd.Timestamp(ds).date()
        print(f'\n── {ds}')
        try:
            inst_df, price_df, diag = SF._collect_days([d])
        except Exception as e:  # noqa: BLE001
            import traceback
            print(f'   ❌ _collect_days 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
            print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
            continue
        pdd = diag['per_day'].get(ds, {})
        print(f'   _collect_days per_day = {pdd!r}')
        t86 = _get_t86_day(ds) or {}
        tw_codes = set(map(str, t86))
        inst_tw = inst_df[inst_df['stock_id'].astype(str).isin(tw_codes)]
        price_tw = price_df[price_df['stock_id'].astype(str).isin(tw_codes)]
        if not pdd.get('tpex_ok'):
            print('   ⚠️ tpex_ok=False → 正式碼本日只寫上市;下方「上市+上櫃」與「僅上市」相同(比較無意義)')
        try:
            sd_tw, cov_tw = compute_sector_daily_net(inst_tw, price_tw, industry_map)
            sd_all, cov_all = compute_sector_daily_net(inst_df, price_df, industry_map)
        except Exception as e:  # noqa: BLE001
            import traceback
            print(f'   ❌ compute_sector_daily_net 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
            print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
            continue
        print(f'   僅上市 inst 列={len(inst_tw)} 價格列={len(price_tw)};上市+上櫃 inst 列={len(inst_df)} 價格列={len(price_df)}')
        print(f'   n_stocks 合計:僅上市={int(sd_tw["n_stocks"].sum()) if len(sd_tw) else 0} '
              f'上市+上櫃={int(sd_all["n_stocks"].sum()) if len(sd_all) else 0};'
              f'板塊數 僅上市={len(sd_tw)} 上市+上櫃={len(sd_all)}')
        print(f'   coverage 僅上市   = {cov_tw!r}')
        print(f'   coverage 上市+上櫃 = {cov_all!r}')
        for col in ('foreign_yi', 'trust_yi', 'dealer_yi', 'net_amt_yi'):
            a, na = _r5_sector_sum(sd_all, col) if len(sd_all) else (0.0, 0)
            t, nt = _r5_sector_sum(sd_tw, col) if len(sd_tw) else (0.0, 0)
            print(f'   全市場 {col} 合計(板塊加總,NaN 板塊略過):上市+上櫃={a:,.2f} 億(NaN 板塊 {na})'
                  f' | 僅上市={t:,.2f} 億(NaN 板塊 {nt}) | 差(上櫃貢獻)={a - t:,.2f} 億')
        cols = ['net_amt_yi', 'foreign_yi', 'trust_yi', 'dealer_yi', 'n_stocks']
        m = (sd_all.set_index('sector')[cols].add_suffix('_all')
             .join(sd_tw.set_index('sector')[cols].add_suffix('_tw'), how='outer'))
        m['d_net'] = m['net_amt_yi_all'] - m['net_amt_yi_tw']
        m['_k'] = m['d_net'].abs()
        only_all = sorted(set(sd_all['sector']) - set(sd_tw['sector']))
        only_tw = sorted(set(sd_tw['sector']) - set(sd_all['sector']))
        print(f'   只在合併版出現的板塊({len(only_all)}):{only_all!r}')
        if only_tw:
            print(f'   ⚠️ 只在僅上市版出現的板塊({len(only_tw)}):{only_tw!r}')
        print('   ▶ 板塊差異前 15 大(|Δnet| 由大到小;單位 億;all＝上市+上櫃 / tw＝僅上市)')
        top = m.sort_values('_k', ascending=False, na_position='last').head(15)
        for sec, r in top.iterrows():
            def _f(x):
                return 'NaN' if x is None or (isinstance(x, float) and _m.isnan(x)) else f'{x:,.2f}'
            print(f'     {sec}: Δnet={_f(r["d_net"])} | all net={_f(r["net_amt_yi_all"])} '
                  f'外={_f(r["foreign_yi_all"])} 投={_f(r["trust_yi_all"])} 自={_f(r["dealer_yi_all"])} '
                  f'n={_f(r["n_stocks_all"])} | tw net={_f(r["net_amt_yi_tw"])} '
                  f'外={_f(r["foreign_yi_tw"])} 投={_f(r["trust_yi_tw"])} 自={_f(r["dealer_yi_tw"])} '
                  f'n={_f(r["n_stocks_tw"])}')
        n_dnan = int(m['d_net'].isna().sum())
        if n_dnan:
            print(f'   (Δnet 為 NaN 的板塊 {n_dnan} 個:{list(m.index[m["d_net"].isna()])[:20]!r})')
        # TPEx 全市場外資(張×收盤→億) vs insti/summary 外資及陸資(不含外資自營商)買賣超(元→億)
        tp = _get_tpex_day(ds) or {}
        tc = fetch_tpex_close_day(ds) or {}
        sums = {'全部': [0.0, 0, 0], 'A普通股(4碼非00)': [0.0, 0, 0]}
        for code, v in tp.items():
            fl, px = v.get('外資'), tc.get(code)
            keys = ['全部'] + (['A普通股(4碼非00)'] if _r4_class(code) == 'A' else [])
            for k in keys:
                if fl is None or (isinstance(fl, float) and _m.isnan(fl)) or px is None:
                    sums[k][2] += 1
                    continue
                sums[k][0] += fl * 1000 * px / 1e8
                sums[k][1] += 1
        try:
            js = fetch_url(_R3_SUMMARY, headers=_TW_HDR_TPEX_NEW,
                           params={'type': 'Daily', 'date': f'{ds[:4]}/{ds[4:6]}/{ds[6:]}',
                                   'response': 'json'}, timeout=25, attempts=1)
            jsum = js.json() if js is not None else None
        except Exception as e:  # noqa: BLE001
            print(f'   ❌ insti/summary 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
            jsum = None
        lab, row = _r3_summary_row(jsum, '不含') if isinstance(jsum, dict) else (None, None)
        net_yuan = _tw_n(_tw_cell(row, 3)) if row is not None else None
        print(f'   insti/summary 列 {lab!r}: {list(row) if row is not None else None}')
        for k, (yi, n_used, n_skip) in sums.items():
            ratio = (yi / (net_yuan / 1e8)) if net_yuan else None
            print(f'   TPEx 外資合計〔{k}〕(張×1000×收盤/1e8)={yi:,.2f} 億(用 {n_used} 檔,缺值/無收盤略過 {n_skip})'
                  f' | summary 外資及陸資(不含外資自營商)買賣超={(net_yuan / 1e8) if net_yuan else None!r} 億'
                  f' | 比值={ratio!r}(只印不判)')


def probe_round5(fetch_url=None) -> int:
    """第 5 輪(預設執行段,2026-10-11 批 Z41 正式切換前實測):**唯讀**、不寫 repo 任何檔、不 commit。
    ① 直接呼叫正式碼 `_get_tpex_day`/`get_tpex_day_status`、`fetch_tpex_close_day`/`get_tpex_close_status`
       (交易日 20261008/20261007/20261001/20260918;非交易日 20261009/20261010),印狀態/筆數/樣本值。
    ② fetch_url 直打新法人與新收盤端點(2026/10/08),印頂層 keys/date、tables[0] keys/title/date/
       totalCount/len(data)/fields 原值 —— 驗 U1(收盤 tables[0].date)/U2(收盤頂層 date 格式)/
       U3(法人 title 逐字)/U4(totalCount 型別、是否等於 len(data))。
    ③ 20261008/20261001 以正式碼 `_collect_days` + `compute_sector_daily_net` 算「僅上市」vs「上市+上櫃」
       板塊淨額差異、coverage,並印 TPEx 外資合計 vs insti/summary 外資(不含外資自營商)比值。
    請求上限 45(含正式碼內部 fetch_url;Storm Shield 快取命中不計)、間隔 ≥1.5s。"""
    print('🔬 probe_tw_sources 第 5 輪(以正式碼實打 TPEx 新端點;唯讀診斷)')
    print(f'   PROXY_URL 設定={"是" if _tw_os.environ.get("PROXY_URL") else "否"} '
          f'NAS_BASE_URL 設定={"是" if _tw_os.environ.get("NAS_BASE_URL") else "否"} '
          f'FINMIND_TOKEN 設定={"是" if _tw_os.environ.get("FINMIND_TOKEN") else "否"}(值一律不印)')
    _R5_STATE.update(n=0, last=0.0, refused=0, cache_hit=0)
    wrapped, restore = _r5_install_throttle()
    if fetch_url is None:
        fetch_url = wrapped
    try:
        for step, fn in (('①', _r5_step1), ('②', lambda: _r5_step2(fetch_url)),
                         ('③', lambda: _r5_step3(fetch_url))):
            try:
                fn()
            except Exception as e:  # noqa: BLE001 — 一段炸了不擋下一段,但要印出來
                import traceback
                print(f'   ❌ 段 {step} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
                print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
    finally:
        restore()
    print(f'\n══ 請求總結:送出 {_R5_STATE["n"]} 個(上限 {_R5_MAX_REQ};fetch_url 每呼叫內部依 attempts '
          f'可能重試)、Storm Shield 命中 {_R5_STATE["cache_hit"]}、因上限拒送 {_R5_STATE["refused"]} ══')
    return 0


# ── 第 6 輪(2026-10-11):上櫃外資量級對帳 —— 板塊資金 🤖 7c1adf8a 首次 TPEx 回補後,
#    上櫃外資板塊合計 09-18 +230.86 億 / 09-23 −172.49 億 / 10-08 −86.15 億,極端日幾乎全來自
#    上櫃「半導體業」。以 TPEx insti/summary(官方獨立彙總)驗量級。唯讀、不寫檔。
_R6_DATES = ('20260918', '20260923', '20261008')
_R6_MAX_REQ = 20
_R6_SECTOR = '半導體業'
_R6_TOPN = 10


def _r6_ticker_sector() -> dict:
    p = _REPO_ROOT / 'data_cache' / 'sector_flow' / 'ticker_sector.json'
    try:
        d = _tw_json.loads(p.read_text(encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ 讀 {p} 失敗 {type(e).__name__}: {scrub_secrets(str(e))}')
        return {}
    print(f'   ticker_sector.json 筆數={len(d)}(路徑 {p.relative_to(_REPO_ROOT)})')
    return {str(k): str(v) for k, v in d.items()} if isinstance(d, dict) else {}


def _r6_names(fetch_url, ds: str) -> dict:
    """收盤表 cell 0/1 = 代號/名稱(同 URL+params 與正式碼一致 → 多半 Storm Shield 命中不計數)。"""
    from shared.tpex_schema import tpex_query_date
    try:
        r = fetch_url(_R3_OTC, headers=_TW_HDR_TPEX_NEW,
                      params={'date': tpex_query_date(ds), 'type': 'EW', 'id': '', 'response': 'json'},
                      timeout=20, attempts=1)
        _, rows = _tw_first_table(r.json() if r is not None else None)
    except Exception as e:  # noqa: BLE001
        print(f'   ⚠️ 名稱表取得失敗 {type(e).__name__}: {scrub_secrets(str(e))}(名稱留空)')
        return {}
    return {str(_tw_cell(x, 0)).strip(): str(_tw_cell(x, 1)).strip()
            for x in rows if isinstance(x, (list, tuple)) and len(x) > 1}


def _r6_day(fetch_url, ds: str, sector_map: dict, parquet_df) -> None:
    import math as _m
    from shared.sector_flow_thresholds import is_foreign_ccy_code
    from src.data.core.data_loader_inst_fetchers import _get_tpex_day, get_tpex_day_status
    from src.data.stock.market_close_fetcher import fetch_tpex_close_day, get_tpex_close_status
    print(f'\n══ {ds} ══')
    tp = _get_tpex_day(ds) or {}
    tc = fetch_tpex_close_day(ds) or {}
    print(f'   法人 status={get_tpex_day_status(ds)!r} 筆數={len(tp)} | '
          f'收盤 status={get_tpex_close_status(ds)!r} 筆數={len(tc)}')
    tot_yi, n_used, n_nan, n_nopx, n_fx = 0.0, 0, 0, 0, 0
    sec_rows, sec_sum = [], 0.0
    by_sector: dict = {}
    for code, v in tp.items():
        fl, px = v.get('外資'), tc.get(code)
        if fl is None or (isinstance(fl, float) and _m.isnan(fl)):
            n_nan += 1
            continue
        if px is None:
            n_nopx += 1
            continue
        if is_foreign_ccy_code(code):
            n_fx += 1
            continue
        amt = fl * 1000 * px / 1e8   # 張 × 1000 股 × 收盤(元/股) → 億
        tot_yi += amt
        n_used += 1
        sec = sector_map.get(code, '〔ticker_sector 無此代號〕')
        by_sector[sec] = by_sector.get(sec, 0.0) + amt
        if sec == _R6_SECTOR:
            sec_sum += amt
            sec_rows.append((code, fl, px, amt))
    print(f'   Σ外資淨(張×1000×收盤/1e8)={tot_yi:,.2f} 億(用 {n_used} 檔;外資NaN 略過 {n_nan};'
          f'無收盤 略過 {n_nopx};外幣 ETF 略過 {n_fx})')
    try:
        js = fetch_url(_R3_SUMMARY, headers=_TW_HDR_TPEX_NEW,
                       params={'type': 'Daily', 'date': f'{ds[:4]}/{ds[4:6]}/{ds[6:]}',
                               'response': 'json'}, timeout=25, attempts=1)
        jsum = js.json() if js is not None else None
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ insti/summary 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
        jsum = None
    if isinstance(jsum, dict):
        _, srows = _tw_first_table(jsum)
        print('   insti/summary 全部列(元):')
        for sr in srows:
            print(f'     {list(sr)!r}')
    lab, row = _r3_summary_row(jsum, '不含') if isinstance(jsum, dict) else (None, None)
    buy, sell, net = ((_tw_n(_tw_cell(row, i)) for i in (1, 2, 3)) if row is not None
                      else (None, None, None))
    yi = (lambda x: None if x is None else x / 1e8)
    print(f'   summary {lab!r}:買進={yi(buy)!r} 億 賣出={yi(sell)!r} 億 買賣差額={yi(net)!r} 億')
    ratio = (tot_yi / (net / 1e8)) if net else None
    print(f'   ▶ R6 對帳 {ds}:Σ外資金額={tot_yi:,.2f} 億 vs summary 外資差額='
          f'{(net / 1e8 if net is not None else float("nan")):,.2f} 億 → 比值={ratio!r}')
    if buy and sell:
        print(f'     差額/成交(買+賣)={(net or 0) / (buy + sell):.4%};Σ金額/買進={tot_yi * 1e8 / buy:.4%}')
    print(f'   ▶ R6 板塊「{_R6_SECTOR}」上櫃外資合計={sec_sum:,.2f} 億(檔數 {len(sec_rows)})'
          f';占上櫃Σ外資 {sec_sum / tot_yi:.1%}' if tot_yi else '')
    names = _r6_names(fetch_url, ds)
    print(f'   前 {_R6_TOPN} 大貢獻(|金額| 由大到小):代號 名稱 外資淨(張) 收盤 金額(億)')
    for code, fl, px, amt in sorted(sec_rows, key=lambda t: -abs(t[3]))[:_R6_TOPN]:
        print(f'     {code} {names.get(code, "?")} {fl:,.0f} {px:,.2f} {amt:,.2f}')
    pos = sum(a for *_, a in sec_rows if a > 0)
    neg = sum(a for *_, a in sec_rows if a < 0)
    top_sum = sum(a for *_, a in sorted(sec_rows, key=lambda t: -abs(t[3]))[:_R6_TOPN])
    print(f'     半導體 正貢獻合計={pos:,.2f} 負貢獻合計={neg:,.2f} 前{_R6_TOPN}合計={top_sum:,.2f} 億')
    print('   上櫃各板塊外資合計(|值|前 8):'
          + ' | '.join(f'{s}={a:,.2f}' for s, a in sorted(by_sector.items(), key=lambda t: -abs(t[1]))[:8]))
    if parquet_df is not None:
        import pandas as _pd
        sub = parquet_df[(parquet_df['date'] == _pd.Timestamp(ds)) & (parquet_df['sector'] == _R6_SECTOR)]
        if len(sub):
            r0 = sub.iloc[0]
            print(f'   參考:repo daily_net.parquet {ds} {_R6_SECTOR}(上市+上櫃合併)foreign_yi='
                  f'{r0["foreign_yi"]:,.2f} n_stocks={int(r0["n_stocks"])} tpex_ok={r0["tpex_ok"]!r}')
        else:
            print(f'   參考:daily_net.parquet 無 {ds} {_R6_SECTOR} 列')


def probe_round6(fetch_url=None) -> int:
    """第 6 輪(預設執行段,2026-10-11):上櫃外資量級對帳,**唯讀**、不寫檔、不 commit 資料。
    對 20260918/20260923/20261008:正式碼 `_get_tpex_day` + `fetch_tpex_close_day` 算
    Σ(外資淨張×1000×收盤)億元 vs TPEx insti/summary「外資及陸資(不含外資自營商)」買賣差額;
    以 data_cache/sector_flow/ticker_sector.json 映射板塊,印「半導體業」外資合計與前 10 大個股;
    另印 summary 外資買進/賣出總額。請求上限 20(Storm Shield 命中不計)、間隔 ≥1.5s。"""
    global _R5_MAX_REQ
    print('🔬 probe_tw_sources 第 6 輪(上櫃外資量級對帳;唯讀診斷)')
    print(f'   PROXY_URL 設定={"是" if _tw_os.environ.get("PROXY_URL") else "否"}(值一律不印)')
    saved_max = _R5_MAX_REQ
    _R5_MAX_REQ = _R6_MAX_REQ
    _R5_STATE.update(n=0, last=0.0, refused=0, cache_hit=0)
    wrapped, restore = _r5_install_throttle()
    if fetch_url is None:
        fetch_url = wrapped
    try:
        sector_map = _r6_ticker_sector()
        try:
            import pandas as _pd
            pq = _pd.read_parquet(_REPO_ROOT / 'data_cache' / 'sector_flow' / 'daily_net.parquet')
        except Exception as e:  # noqa: BLE001
            print(f'   ⚠️ 讀 daily_net.parquet 失敗 {type(e).__name__}: {scrub_secrets(str(e))}')
            pq = None
        for ds in _R6_DATES:
            try:
                _r6_day(fetch_url, ds, sector_map, pq)
            except Exception as e:  # noqa: BLE001 — 一天炸了不擋下一天,但要印出來
                import traceback
                print(f'   ❌ {ds} 例外 {type(e).__name__}: {scrub_secrets(str(e))}')
                print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
    finally:
        restore()
        _R5_MAX_REQ = saved_max
    print(f'\n══ 請求總結:送出 {_R5_STATE["n"]} 個(上限 {_R6_MAX_REQ})、Storm Shield 命中 '
          f'{_R5_STATE["cache_hit"]}、因上限拒送 {_R5_STATE["refused"]} ══')
    return 0


# ══════════════════════════════════════════════════════════════════════════
# 2026-10-12 第 7 輪(預設執行段):官方產業別欄位驗證(批 Z43 / 客戶 Q-z29,**唯讀診斷**)
# ──────────────────────────────────────────────────────────────────────────
# 目的:以 TWSE / TPEx 官方原始資料(openapi t187ap03_L / mopsfin_t187ap03_O + ISIN 公開頁
# strMode=2/4 + ISIN 產業別查詢頁 option 表)驗證 repo 現行產業別 map
# (`fetch_industry_map_bulk`:FinMind TaiwanStockInfo 整表、每檔取「第一列」)。
# 只印證據與統計,不下同義/重分類結論(判定由總管與另組獨立審查)。
# 請求上限 _R7_MAX_REQ、間隔 ≥ _TW_SLEEP_S;不寫 repo 任何檔。
# ══════════════════════════════════════════════════════════════════════════
_R7_MAX_REQ = 40
_R7_SAMPLES = ('2344', '2308', '2327', '3037', '2357', '2382', '2330', '3105', '8299', '6488',
               '0050', '00679B', '006201')
_R7_TWSE_L = 'https://openapi.twse.com.tw/v1/opendata/t187ap03_L'
_R7_TPEX_O = 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O'
_R7_TPEX_O_WRONG = 'https://openapi.twse.com.tw/v1/opendata/t187ap03_O'   # repo 現行(疑錯)URL
_R7_ISIN = 'https://isin.twse.com.tw/isin/C_public.jsp'
_R7_ISIN_CLASS = 'https://isin.twse.com.tw/isin/class_i.jsp'
_R7_ISIN_MAIN = 'https://isin.twse.com.tw/isin/class_main.jsp'
_R7_FM = 'https://api.finmindtrade.com/api/v4/data'
#: 9 組同義候選(客戶清單原樣;每組列出要比對的所有名稱)
_R7_PAIRS = (
    ('觀光', ('觀光事業', '觀光餐旅')),
    ('創新板', ('創新版股票', '創新板股票', '創新版', '創新板')),
    ('數位雲端', ('數位雲端類', '數位雲端')),
    ('綠能環保', ('綠能環保類', '綠能環保')),
    ('居家生活', ('居家生活類', '居家生活')),
    ('農業科技', ('農業科技業', '農業科技')),
    ('其他電子', ('其他電子類', '其他電子業')),
    ('金融', ('金融業', '金融保險')),
    ('ETF', ('上櫃ETF', '上櫃指數股票型基金(ETF)', 'ETF')),
    ('ETN', ('指數投資證券(ETN)', 'ETN')),
)


def _r7_norm(s: str) -> str:
    """只供「名稱對照」報表用的寬鬆正規化(去尾「業」「類」、去空白);**不是**同義判定。"""
    s = str(s or '').strip().replace(' ', '').replace('　', '')
    for suf in ('業', '類'):
        if len(s) > 2 and s.endswith(suf):
            s = s[:-1]
    return s


def _r7_get(fetch_url, label: str, url: str, params: dict | None = None,
            headers: dict | None = None, timeout: int = 40):
    """經 throttle 包裝的 fetch_url;回 (status, bytes, content_type) 或 (None, b'', '')。"""
    print(f'\n── {label}')
    try:
        r = fetch_url(url, headers=headers, params=params, timeout=timeout, attempts=2)
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ EXC {type(e).__name__}: {_tw_redact(scrub_secrets(str(e)))}')
        return None, b'', ''
    if r is None:
        print('   ❌ fetch_url 回 None(非 200 / NAS→直連→中繼皆敗;見上方 [proxy] log)')
        return None, b'', ''
    ct = ''
    try:
        ct = r.headers.get('Content-Type', '') if r.headers is not None else ''
    except Exception:  # noqa: BLE001
        pass
    raw = r.content or b''
    print(f'   HTTP {getattr(r, "status_code", "?")} | Content-Type: {ct or "(無)"} | {len(raw)} bytes')
    return getattr(r, 'status_code', None), raw, ct


def _r7_json_list(raw: bytes, label: str):
    try:
        j = _tw_json.loads(raw.decode('utf-8-sig', errors='replace'))
    except Exception as e:  # noqa: BLE001
        print(f'   ⚠️ {label} 非 JSON({type(e).__name__}: {scrub_secrets(str(e))});body[:300]='
              f'{_tw_redact(raw[:300].decode("utf-8", errors="replace"))!r}')
        return None
    if not isinstance(j, list):
        print(f'   ⚠️ {label} JSON 頂層非 list:{type(j).__name__} {str(j)[:300]!r}')
        return None
    print(f'   {label}:{len(j)} 筆;首筆 keys={list(j[0].keys()) if j and isinstance(j[0], dict) else "?"}')
    if j and isinstance(j[0], dict):
        print(f'   首筆原文={_tw_json.dumps(j[0], ensure_ascii=False)[:600]}')
    return j


def _r7_pick_key(d: dict, *needles, exclude=()) -> str | None:
    for k in d.keys():
        if any(n in k for n in needles) and not any(x in k for x in exclude):
            return k
    return None


def _r7_openapi_codes(rows, label: str) -> dict:
    """openapi 基本資料 → {代號: 產業別欄原值};欄名動態偵測並印出。"""
    if not rows or not isinstance(rows[0], dict):
        return {}
    k_code = (_r7_pick_key(rows[0], '公司代號') or _r7_pick_key(rows[0], 'SecuritiesCompanyCode')
              or _r7_pick_key(rows[0], 'Code', exclude=('Industry',)))
    k_ind = (_r7_pick_key(rows[0], '產業別') or _r7_pick_key(rows[0], 'Industry'))
    print(f'   {label} 欄位定位:代號欄={k_code!r} 產業別欄={k_ind!r}')
    if not k_code or not k_ind:
        return {}
    out = {}
    for x in rows:
        c = str(x.get(k_code, '')).strip()
        if c:
            out[c] = str(x.get(k_ind, '')).strip()
    from collections import Counter
    cnt = Counter(out.values())
    print(f'   {label} 產業別欄值分布({len(cnt)} 種):'
          + ', '.join(f'{k!r}:{v}' for k, v in sorted(cnt.items())))
    return out


def _r7_strip_tags(s: str) -> str:
    s = re.sub(r'<[^>]+>', '', s)
    return s.replace('&nbsp;', ' ').strip()


def _r7_parse_isin(raw: bytes, label: str) -> dict:
    """ISIN 公開頁(Big5/cp950)→ {代號: dict(name, isin, listed, market, industry, cfi, section)}。
    section ＝ 該列所屬「證券類別」標題列(colspan 標題,例:股票 / ETF / ETN …)。"""
    text = raw.decode('cp950', errors='replace')
    print(f'   {label}:cp950 解碼 {len(text)} 字;替換字元 � 數={text.count(chr(0xFFFD))}')
    m = re.search(r'<tr[^>]*>(.*?)</tr>', text, flags=re.S | re.I)
    out: dict = {}
    section = ''
    header_printed = False
    from collections import Counter
    sec_cnt: Counter = Counter()
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', text, flags=re.S | re.I):
        tds = [_r7_strip_tags(t) for t in re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S | re.I)]
        if len(tds) == 1 and tds[0]:
            section = tds[0].strip()
            continue
        if len(tds) < 5:
            continue
        if not header_printed and ('有價證券代號' in tds[0] or '國際證券' in ''.join(tds)):
            print(f'   {label} 表頭={tds}')
            header_printed = True
            continue
        first = tds[0].replace('　', ' ').strip()
        parts = first.split(None, 1)
        if not parts:
            continue
        code = parts[0].strip()
        out[code] = dict(name=parts[1].strip() if len(parts) > 1 else '', isin=tds[1],
                         listed=tds[2], market=tds[3], industry=tds[4],
                         cfi=tds[5] if len(tds) > 5 else '', section=section)
        sec_cnt[section] += 1
    if m is None:
        print(f'   ⚠️ {label} 找不到 <tr>;text[:300]={text[:300]!r}')
    print(f'   {label}:解析 {len(out)} 列;證券類別(標題列)分布:'
          + ', '.join(f'{k!r}:{v}' for k, v in sec_cnt.items()))
    return out


def _r7_decode(raw: bytes, ct: str) -> str:
    """依 Content-Type charset 解碼(第 1 次實跑:class_i.jsp 為 utf-8、C_public.jsp 為 MS950)。"""
    m = re.search(r'charset=([\w-]+)', ct or '', flags=re.I)
    cs = (m.group(1).lower() if m else 'cp950')
    cs = 'cp950' if cs in ('ms950', 'big5') else cs
    return raw.decode(cs, errors='replace')


def _r7_parse_class_main(raw: bytes, ct: str, label: str) -> None:
    """ISIN 依產業別查詢結果頁 → 印表頭、列數、產業別欄值分布、前 5 列。"""
    from collections import Counter
    text = _r7_decode(raw, ct)
    rows = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', text, flags=re.S | re.I):
        tds = [_r7_strip_tags(t) for t in re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S | re.I)]
        if len(tds) >= 5:
            rows.append(tds)
    if not rows:
        print(f'   ⚠️ {label} 無表格列;text[:300]={text[:300]!r}')
        return
    hdr, body = rows[0], rows[1:]
    print(f'   {label} 表頭={hdr};資料列 {len(body)}')
    k = next((i for i, h in enumerate(hdr) if '產業別' in h), None)
    if k is not None:
        print(f'   {label} 產業別欄值分布={dict(Counter(r[k] for r in body if len(r) > k))}')
    for r in body[:5]:
        print(f'      {r}')


def _r7_parse_class_options(raw: bytes, label: str, ct: str = '') -> None:
    """ISIN 產業別查詢頁的 <select> option(value ↔ 文字)原樣印出(官方代碼↔名稱)。"""
    text = _r7_decode(raw, ct)
    sels = re.findall(r'<select[^>]*name=["\']?([\w]+)["\']?[^>]*>(.*?)</select>', text, flags=re.S | re.I)
    if not sels:
        print(f'   ⚠️ {label} 無 <select>;text[:400]={text[:400]!r}')
    for name, body in sels:
        opts = re.findall(r'<option[^>]*value=["\']?([^"\'>\s]*)["\']?[^>]*>([^<]*)', body, flags=re.I)
        print(f'   {label} <select name={name}> {len(opts)} 個 option:')
        print('      ' + ' | '.join(f'{v}={t.strip()}' for v, t in opts))


def _r7_finmind_rows(token: str) -> list:
    import requests
    _r5_manual_count('FinMind TaiwanStockInfo 整表(與正式碼同:不帶 data_id;token 走 header)')
    hdr = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
    if token:
        hdr['Authorization'] = f'Bearer {token}'
    try:
        r = requests.get(_R7_FM, params={'dataset': 'TaiwanStockInfo'}, headers=hdr, timeout=60)
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ FinMind EXC {type(e).__name__}: {_tw_redact(scrub_secrets(str(e)))}')
        return []
    finally:
        _R5_STATE['last'] = _tw_time.time()
    print(f'   FinMind HTTP {r.status_code} | {len(r.content)} bytes | token={"有" if token else "無(匿名)"}')
    try:
        d = r.json()
    except Exception as e:  # noqa: BLE001
        print(f'   ❌ FinMind 非 JSON {type(e).__name__};body[:200]={_tw_redact(r.text[:200])!r}')
        return []
    print(f'   FinMind status={d.get("status")} msg={d.get("msg")!r} rows={len(d.get("data") or [])}')
    return list(d.get('data') or [])


def _r7_examples(codes, n=3) -> str:
    return ','.join(sorted(codes)[:n])


def probe_round7(fetch_url=None) -> int:
    """第 7 輪(預設執行段,2026-10-12):官方產業別欄位驗證(Q-z29),**唯讀**、不寫檔。"""
    global _R5_MAX_REQ
    from collections import Counter, defaultdict
    print('🔬 probe_tw_sources 第 7 輪(官方產業別欄位驗證;唯讀診斷)')
    print(f'   PROXY_URL 設定={"是" if _tw_os.environ.get("PROXY_URL") else "否"}(值一律不印)')
    saved_max = _R5_MAX_REQ
    _R5_MAX_REQ = _R7_MAX_REQ
    _R5_STATE.update(n=0, last=0.0, refused=0, cache_hit=0)
    wrapped, restore = _r5_install_throttle()
    if fetch_url is None:
        fetch_url = wrapped
    hdr_html = {'User-Agent': 'Mozilla/5.0', 'Accept': 'text/html,*/*'}
    hdr_json = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
    try:
        cur = _r6_ticker_sector()

        print('\n════ ① TWSE 上市:openapi t187ap03_L + ISIN strMode=2 ════')
        st, raw, _ = _r7_get(fetch_url, 'TWSE openapi t187ap03_L', _R7_TWSE_L, headers=hdr_json)
        l_rows = _r7_json_list(raw, 't187ap03_L') if st == 200 else None
        l_code = _r7_openapi_codes(l_rows, 't187ap03_L') if l_rows else {}
        st, raw, _ = _r7_get(fetch_url, 'ISIN 上市 strMode=2', _R7_ISIN, params={'strMode': '2'},
                             headers=hdr_html, timeout=60)
        isin_l = _r7_parse_isin(raw, 'ISIN strMode=2') if st == 200 else {}

        print('\n════ ② TPEx 上櫃:openapi mopsfin_t187ap03_O(正確 URL)+ repo 現行 URL + ISIN strMode=4 ════')
        st, raw, _ = _r7_get(fetch_url, 'TPEx openapi mopsfin_t187ap03_O', _R7_TPEX_O, headers=hdr_json)
        o_rows = _r7_json_list(raw, 'mopsfin_t187ap03_O') if st == 200 else None
        o_code = _r7_openapi_codes(o_rows, 'mopsfin_t187ap03_O') if o_rows else {}
        st, raw, ct = _r7_get(fetch_url, 'repo 現行 URL openapi.twse t187ap03_O(疑錯)', _R7_TPEX_O_WRONG,
                              headers=hdr_json)
        if st is not None:
            print(f'   body[:300]={_tw_redact(raw[:300].decode("utf-8", errors="replace"))!r}')
            _r7_json_list(raw, 'openapi.twse t187ap03_O')
        st, raw, _ = _r7_get(fetch_url, 'ISIN 上櫃 strMode=4', _R7_ISIN, params={'strMode': '4'},
                             headers=hdr_html, timeout=60)
        isin_o = _r7_parse_isin(raw, 'ISIN strMode=4') if st == 200 else {}

        print('\n════ ③ 官方 產業別代碼 ↔ 名稱 ════')
        # 第 1 次實跑:kind=1 HTTP 200(utf-8);kind=2 HTTP 500 → 第 2 次只打 kind=1
        st, raw, ct = _r7_get(fetch_url, 'ISIN 產業別查詢頁 class_i.jsp?kind=1', _R7_ISIN_CLASS,
                              params={'kind': '1'}, headers=hdr_html)
        if st == 200:
            _r7_parse_class_options(raw, 'class_i kind=1', ct)
        # 官方「依產業別查詢」結果頁:市場 × 產業別代碼(1=上市、2=上櫃;依 class_i market option)
        for mkt, ic in (('1', '13'), ('2', '17'), ('1', '17'), ('2', '16'), ('1', '07')):
            st, raw, ct = _r7_get(fetch_url, f'ISIN class_main market={mkt} industry_code={ic}', _R7_ISIN_MAIN,
                                  params={'market': mkt, 'issuetype': '', 'industry_code': ic,
                                          'owncode': '', 'stockname': '', 'isincode': '',
                                          'Page': '1', 'chklike': 'Y'}, headers=hdr_html)
            if st == 200:
                _r7_parse_class_main(raw, ct, f'class_main m={mkt} ic={ic}')
        for mk, codes, isin in (('上市', l_code, isin_l), ('上櫃', o_code, isin_o)):
            pairs: dict = defaultdict(Counter)
            for c, code in codes.items():
                nm = isin.get(c, {}).get('industry')
                if nm is not None:
                    pairs[code][nm] += 1
            print(f'   {mk}:openapi 代碼 × ISIN 名稱 交叉(代號 join;{len(codes)} 檔 openapi / '
                  f'{sum(1 for c in codes if c in isin)} 檔 join 成功):')
            for code in sorted(pairs, key=lambda x: (len(x), x)):
                print(f'      代碼 {code!r} → ' + ', '.join(f'{n!r}×{k}' for n, k in pairs[code].most_common()))

        print('\n════ ④ FinMind TaiwanStockInfo 原始列 ════')
        fm = _r7_finmind_rows(_tw_os.environ.get('FINMIND_TOKEN', ''))
        by_id: dict = defaultdict(list)
        for row in fm:
            by_id[str(row.get('stock_id', '')).strip()].append(row)
        if fm:
            print(f'   欄位={list(fm[0].keys())};不同 stock_id={len(by_id)};'
                  f'多列者={sum(1 for v in by_id.values() if len(v) > 1)}')
            print(f'   type 分布={dict(Counter(str(r.get("type")) for r in fm))}')
        for t in _R7_SAMPLES:
            rows = by_id.get(t, [])
            print(f'   {t}:{len(rows)} 列(API 回傳順序;正式碼取第一列非空 industry_category)')
            for r in rows:
                print(f'      industry_category={r.get("industry_category")!r} type={r.get("type")!r} '
                      f'date={r.get("date")!r} name={r.get("stock_name")!r}')
            print(f'      ↳ 現行 map={cur.get(t)!r} | ISIN 上市={isin_l.get(t, {}).get("industry")!r} '
                  f'類別={isin_l.get(t, {}).get("section")!r} | ISIN 上櫃={isin_o.get(t, {}).get("industry")!r} '
                  f'類別={isin_o.get(t, {}).get("section")!r} | openapi 代碼 上市={l_code.get(t)!r} 上櫃={o_code.get(t)!r}')
        # 重現正式碼取法(第一列非空)→ 與檔案比對;另算「最新 date 列」取法
        first_map, latest_map = {}, {}
        for sid, rows in by_id.items():
            for r in rows:
                ind = str(r.get('industry_category', '')).strip()
                if ind and sid not in first_map:
                    first_map[sid] = ind
            dated = [r for r in rows if str(r.get('industry_category', '')).strip()]
            if dated:
                latest_map[sid] = str(max(dated, key=lambda r: str(r.get('date') or ''))
                                      .get('industry_category')).strip()
        if by_id:
            same_file = sum(1 for k, v in cur.items() if first_map.get(k) == v)
            in_fm = sum(1 for k in cur if k in first_map)
            print(f'   重現正式碼「第一列」取法:現行檔 {len(cur)} 檔中 FinMind 有 {in_fm} 檔,'
                  f'其中與檔案相同 {same_file} 檔')
            diff_fl = Counter((first_map[k], latest_map[k]) for k in first_map
                              if latest_map.get(k) and latest_map[k] != first_map[k])
            print(f'   「第一列」≠「最新 date 列」:{sum(diff_fl.values())} 檔;前 20 組:')
            for (a, b), n in diff_fl.most_common(20):
                ex = [k for k in first_map if first_map[k] == a and latest_map.get(k) == b][:3]
                print(f'      第一列={a!r} → 最新列={b!r} ×{n}  例 {ex}')
            multi_ind = Counter()
            for sid, rows in by_id.items():
                cats = {str(r.get('industry_category', '')).strip() for r in rows}
                if len(cats) > 1:
                    multi_ind[tuple(sorted(cats))] += 1
            print(f'   同一 stock_id 有多個不同 industry_category:{sum(multi_ind.values())} 檔;前 20 組:')
            for cats, n in multi_ind.most_common(20):
                print(f'      {list(cats)} ×{n}')

        print('\n════ ⑤ 全量比對:現行 map vs 官方 ISIN 產業別 ════')
        official: dict = {}
        for c, d in isin_l.items():
            official[c] = ('上市', d)
        for c, d in isin_o.items():
            official.setdefault(c, ('上櫃', d))
        # ⑤-a FinMind 多列 vs 官方:哪一列(API 順序 index)與官方產業別完全相同
        pos: Counter = Counter()
        extra: Counter = Counter()
        extra_ex: dict = defaultdict(list)
        for sid, rows in by_id.items():
            cats = [str(r.get('industry_category', '')).strip() for r in rows]
            if len(set(cats)) < 2 or sid not in official or not official[sid][1]['industry']:
                continue
            oi = official[sid][1]['industry']
            hit = [i for i, c in enumerate(cats) if c == oi]
            hitn = [i for i, c in enumerate(cats) if _r7_norm(c) == _r7_norm(oi)]
            pos['完全相同在第1列' if hit and hit[0] == 0 else '完全相同在第2+列' if hit
                else '僅寬鬆相同在第1列' if hitn and hitn[0] == 0 else '僅寬鬆相同在第2+列' if hitn
                else '無任何列相同'] += 1
            for i, c in enumerate(cats):
                if i not in hitn:
                    key = (c, f'{official[sid][0]}:{oi}')
                    extra[key] += 1
                    if len(extra_ex[key]) < 3:
                        extra_ex[key].append(sid)
        print(f'   FinMind 多產業別列且官方有產業別者:與官方相同之列位置 {dict(pos)}')
        print('   多列中「與官方不符的那一列」(FinMind 該列, 市場:官方名) 前 25:')
        for k, n in extra.most_common(25):
            print(f'      {k[0]!r} | 官方 {k[1]!r} ×{n}  例 {extra_ex[k]}')
        same = norm_same = 0
        mism: Counter = Counter()
        mism_ex: dict = defaultdict(list)
        missing = []
        blank_official: Counter = Counter()
        for c, v in cur.items():
            o = official.get(c)
            if o is None:
                missing.append(c)
                continue
            oi = o[1]['industry']
            if not oi:
                blank_official[(v, o[0], o[1]['section'])] += 1
                continue
            if oi == v:
                same += 1
            else:
                if _r7_norm(oi) == _r7_norm(v):
                    norm_same += 1
                mism[(v, f'{o[0]}:{oi}')] += 1
                if len(mism_ex[(v, f'{o[0]}:{oi}')]) < 3:
                    mism_ex[(v, f'{o[0]}:{oi}')].append(c)
        print(f'   現行 map {len(cur)} 檔:官方產業別完全一致 {same};不一致 {sum(mism.values())}'
              f'(其中僅差尾字「業/類」{norm_same});官方產業別欄空白 {sum(blank_official.values())};'
              f'官方 ISIN 查無 {len(missing)}')
        print('   不一致 (現行名, 市場:官方名) 前 30:')
        for k, n in mism.most_common(30):
            print(f'      {k[0]!r} vs {k[1]!r} ×{n}  例 {mism_ex[k]}')
        print('   官方產業別空白者 (現行名, 市場, ISIN 證券類別) 前 20:')
        for k, n in blank_official.most_common(20):
            print(f'      {k} ×{n}')
        print(f'   官方查無代號例(前 20):{sorted(missing)[:20]}')
        print(f'   官方查無者 FinMind type 組合分布:'
              f'{dict(Counter(tuple(sorted({str(r.get("type")) for r in by_id.get(c, [])})) for c in missing))}')
        alt_ok = sum(1 for c, v in cur.items() if c in official and official[c][1]['industry']
                     and official[c][1]['industry'] != v
                     and any(str(r.get('industry_category', '')).strip() == official[c][1]['industry']
                             for r in by_id.get(c, [])))
        alt_n = sum(1 for c, v in cur.items() if c in official and official[c][1]['industry']
                    and official[c][1]['industry'] != v
                    and any(_r7_norm(str(r.get('industry_category', ''))) == _r7_norm(official[c][1]['industry'])
                            for r in by_id.get(c, [])))
        print(f'   不一致者中:FinMind 另有一列與官方完全相同 {alt_ok} 檔;寬鬆相同(去尾業/類){alt_n} 檔')
        print(f'   官方查無者現行名分布:{dict(Counter(cur[c] for c in missing).most_common(15))}')
        for tgt in ('電子工業', '化學生技醫療'):
            codes = [c for c, v in cur.items() if v == tgt]
            dist: Counter = Counter()
            ex: dict = defaultdict(list)
            for c in codes:
                o = official.get(c)
                key = f'{o[0]}:{o[1]["industry"] or "(空)"}' if o else '(官方查無)'
                dist[key] += 1
                if len(ex[key]) < 4:
                    ex[key].append(c)
            print(f'   現行「{tgt}」{len(codes)} 檔 → 官方產業別分布:')
            for k, n in dist.most_common():
                print(f'      {k} ×{n}  例 {ex[k]}')
        off_l = Counter(d['industry'] for d in isin_l.values() if d['section'] == '股票')
        off_o = Counter(d['industry'] for d in isin_o.values() if d['section'] == '股票')
        print(f'   官方 ISIN 上市「股票」類別 產業別名稱({len(off_l)} 種):'
              + ', '.join(f'{k!r}:{v}' for k, v in sorted(off_l.items())))
        print(f'   官方 ISIN 上櫃「股票」類別 產業別名稱({len(off_o)} 種):'
              + ', '.join(f'{k!r}:{v}' for k, v in sorted(off_o.items())))

        print('\n════ ⑥ 同義候選驗證 ════')
        for grp, names in _R7_PAIRS:
            print(f'   ◆ {grp}')
            for nm in names:
                cur_codes = [c for c, v in cur.items() if v == nm]
                fm_codes = [c for c, v in first_map.items() if v == nm]
                isl = [c for c, d in isin_l.items() if d['industry'] == nm]
                iso = [c for c, d in isin_o.items() if d['industry'] == nm]
                seclist = [d['section'] for c, d in isin_l.items() if d['section'] == nm] + \
                          [d['section'] for c, d in isin_o.items() if d['section'] == nm]
                print(f'      {nm!r}:現行map {len(cur_codes)} 檔 例[{_r7_examples(cur_codes)}] | '
                      f'FinMind第一列 {len(fm_codes)} | ISIN上市產業別 {len(isl)} 例[{_r7_examples(isl)}] | '
                      f'ISIN上櫃產業別 {len(iso)} 例[{_r7_examples(iso)}] | 作為 ISIN 證券類別標題 {len(seclist)} 列')
                nl = Counter(d['industry'] for d in isin_l.values() if d['industry'] and _r7_norm(d['industry']) == _r7_norm(nm))
                no = Counter(d['industry'] for d in isin_o.values() if d['industry'] and _r7_norm(d['industry']) == _r7_norm(nm))
                print(f'         ISIN 寬鬆同名(去尾業/類,僅供定位原文)上市{dict(nl)} 上櫃{dict(no)}')
                if cur_codes:
                    oc_l = Counter(l_code.get(c) for c in cur_codes if c in l_code)
                    oc_o = Counter(o_code.get(c) for c in cur_codes if c in o_code)
                    off = Counter(f'{official[c][0]}:{official[c][1]["industry"] or "(空)"}|'
                                  f'{official[c][1]["section"]}' for c in cur_codes if c in official)
                    print(f'         現行 map 成分股 → openapi 代碼 上市{dict(oc_l)} 上櫃{dict(oc_o)};'
                          f' 官方 ISIN(市場:產業別|證券類別){dict(off.most_common(6))};'
                          f' 官方查無 {sum(1 for c in cur_codes if c not in official)}')

        print('\n════ ⑦ ETF / ETN 官方分類(ISIN 證券類別標題 + 產業別欄 + CFI) ════')
        for mk, isin in (('上市', isin_l), ('上櫃', isin_o)):
            secs = Counter(d['section'] for d in isin.values())
            for sec in secs:
                if any(k in sec for k in ('ETF', 'ETN', '指數', '受益', '存託')):
                    rows = [(c, d) for c, d in isin.items() if d['section'] == sec]
                    ind = Counter(d['industry'] or '(空)' for _, d in rows)
                    cfi = Counter(d['cfi'][:2] for _, d in rows)
                    print(f'   {mk} 證券類別={sec!r}:{len(rows)} 檔;產業別欄={dict(ind)};CFI 前2碼={dict(cfi)};'
                          f'例 {[(c, d["name"]) for c, d in rows[:3]]}')
            for t in ('0050', '00679B', '006201'):
                if t in isin:
                    print(f'      {mk} {t}:{isin[t]}')
        etf_cur = Counter(v for c, v in cur.items() if c.startswith('00'))
        print(f'   現行 map 中代號以 00 開頭者 現行名分布:{dict(etf_cur)}')
    finally:
        restore()
        _R5_MAX_REQ = saved_max
    print(f'\n══ 請求總結:送出 {_R5_STATE["n"]} 個(上限 {_R7_MAX_REQ})、Storm Shield 命中 '
          f'{_R5_STATE["cache_hit"]}、因上限拒送 {_R5_STATE["refused"]} ══')
    return 0


_R8_MAX_REQ = 30
_R8_DAYS = ('20261007', '20261008')


def _r8_totals(df) -> dict:
    """sector_daily → {date: (Σforeign, Σtrust, Σdealer, Σnet, Σn_stocks)}(NaN 列以 min_count=1 加總)。"""
    out = {}
    if df is None or df.empty:
        return out
    for d, g in df.groupby('date'):
        out[str(d)[:10]] = tuple(round(float(g[c].sum(min_count=1)), 6)
                                 for c in ('foreign_yi', 'trust_yi', 'dealer_yi', 'net_amt_yi')) \
            + (int(g['n_stocks'].sum()),)
    return out


def probe_round8(fetch_url=None) -> int:
    """第 8 輪(預設執行段,2026-10-12):批 Z43 新產業別取法 + 板塊標準化 乾跑(**唯讀**、不寫任何檔)。

    ① 呼叫正式碼 `fetch_industry_map_bulk()`(FinMind 原始列 + 官方 openapi 代碼選列)→ 官方端點狀態 /
       規則分布 / 舊 map(repo `ticker_sector.json`)vs 新 map 差異;
    ② 別名群組官方代碼一致性(每個標準板塊的成員標籤,其成員股官方代碼是否同一)+ 同代碼多標準標籤檢查;
    ③ 印 label→官方代碼 計數(一行 JSON,供測試 fixture);
    ④ 20261007 / 20261008 以正式 `_collect_days` + `compute_sector_daily_net`(舊 map / 新 map)+
       `canonicalize_sector_daily` + `compute_bubble` 乾跑:板塊數、成分股數變化前 20、每日三分項總額。
    請求上限 30、間隔 ≥1.5s。
    """
    global _R5_MAX_REQ
    from collections import Counter, defaultdict
    import pandas as _pd
    print('🔬 probe_tw_sources 第 8 輪(批 Z43 新產業別取法 + 板塊標準化乾跑;唯讀、不寫檔)')
    saved_max = _R5_MAX_REQ
    _R5_MAX_REQ = _R8_MAX_REQ
    _R5_STATE.update(n=0, last=0.0, refused=0, cache_hit=0)
    wrapped, restore = _r5_install_throttle()
    try:
        import scripts.update_sector_flow as U
        import src.data.stock.market_close_fetcher as M
        from shared.sector_flow_thresholds import (SECTOR_ALIASES_VERSION, SECTOR_CANONICAL_ALIASES,
                                                   canonical_sector)
        from src.compute.sector_flow import (canonicalize_sector_daily, compute_bubble,
                                             compute_sector_daily_net)
        old_map = _r6_ticker_sector()

        print('\n════ ① 正式碼 fetch_industry_map_bulk()(新取法)════')
        _r5_manual_count('FinMind TaiwanStockInfo(正式碼 requests.get)')
        new_map = M.fetch_industry_map_bulk()
        raw = M.get_last_industry_raw() or {}
        print(f'   finmind_status={raw.get("finmind_status")}')
        print(f'   official_status={_tw_json.dumps(raw.get("official_status"), ensure_ascii=False)}')
        print(f'   unavailable_markets={raw.get("unavailable_markets")} warnings={raw.get("warnings")}')
        codes = raw.get('codes') or {}
        rules = Counter((r.get('chosen') or {}).get('rule') for r in codes.values())
        print(f'   新 map {len(new_map)} 檔;選列紀錄 {len(codes)} 檔;規則分布={dict(rules)}')
        _m2, _raw2, scheme = U._resolve_industry(new_map)
        print(f'   cron _resolve_industry → scheme={scheme!r};map 一致={_m2 == new_map}')
        for t in ('2344', '2308', '2330', '3105', '0050', '00679B', '2729', '6028', '2801', '2941', '6870'):
            rec = codes.get(t) or {}
            print(f'   {t}:舊={old_map.get(t)!r} 新={new_map.get(t)!r} rule={(rec.get("chosen") or {}).get("rule")} '
                  f'官方={rec.get("official")} FinMind列={[(x["industry_category"], x["type"], x["date"]) for x in rec.get("finmind") or []]}')
        flips = Counter((old_map.get(c), new_map.get(c)) for c in set(old_map) | set(new_map)
                        if old_map.get(c) != new_map.get(c))
        print(f'   舊 map vs 新 map 標籤不同:{sum(flips.values())} 檔;前 30 組 (舊→新):')
        for (a, b), n in flips.most_common(30):
            print(f'      {a!r} → {b!r} ×{n}')
        print(f'   新 map 標籤種類 {len(set(new_map.values()))}(舊 {len(set(old_map.values()))});'
              f'新 map 標籤分布={dict(Counter(new_map.values()).most_common())}')

        print('\n════ ② 別名群組官方代碼一致性 ════')
        lab_codes: dict = defaultdict(Counter)
        for c, lab in new_map.items():
            off = (codes.get(c) or {}).get('official') or {}
            lab_codes[lab][off.get('code') or '-'] += 1
        groups: dict = defaultdict(set)
        for lab in lab_codes:
            groups[canonical_sector(lab)].add(lab)
        for canon, mem in sorted(groups.items()):
            if len(mem) < 2:
                continue
            offc = Counter()
            for lab in mem:
                for k, n in lab_codes[lab].items():
                    if k != '-':
                        offc[k] += n
            mark = '✅' if len(offc) <= 1 else '❌'
            print(f'   {mark} 標準 {canon!r} ← 成員 {sorted(mem)};成員官方代碼 {dict(offc)};'
                  f'各成員 {[(lab, dict(lab_codes[lab])) for lab in sorted(mem)]}')
        code_canon: dict = defaultdict(Counter)
        for lab, cc in lab_codes.items():
            for k, n in cc.items():
                if k != '-':
                    code_canon[k][canonical_sector(lab)] += n
        split = {k: dict(v) for k, v in code_canon.items() if len(v) > 1}
        print(f'   同一官方代碼對到 >1 個標準標籤(別名候選):{_tw_json.dumps(split, ensure_ascii=False)}')
        multi = {lab: dict(cc) for lab, cc in lab_codes.items() if len([k for k in cc if k != '-']) > 1}
        print(f'   同一標籤成員官方代碼 >1 種(不得合併):{_tw_json.dumps(multi, ensure_ascii=False)}')
        print(f'   別名表版本 {SECTOR_ALIASES_VERSION};別名表={_tw_json.dumps(SECTOR_CANONICAL_ALIASES, ensure_ascii=False)}')

        print('\n════ ③ fixture:label → 官方代碼計數(新 map)════')
        print('Z43_FIXTURE_LABEL_CODES=' + _tw_json.dumps({k: dict(v) for k, v in sorted(lab_codes.items())},
                                                          ensure_ascii=False, sort_keys=True))

        print('\n════ ④ 乾跑 20261007 / 20261008(正式 _collect_days;不寫檔)════')
        import datetime as _dt
        days = [_dt.datetime.strptime(x, '%Y%m%d').date() for x in _R8_DAYS]
        inst, price, diag = U._collect_days(days)
        print(f'   per_day={_tw_json.dumps(diag.get("per_day"), ensure_ascii=False)}')
        sd_old, cov_old = compute_sector_daily_net(inst, price, old_map)
        sd_new, cov_new = compute_sector_daily_net(inst, price, new_map)
        print(f'   coverage 舊={cov_old}')
        print(f'   coverage 新={cov_new}')
        can_old, cm_old = canonicalize_sector_daily(sd_old)
        can_new, cm_new = canonicalize_sector_daily(sd_new)
        for nm, df in (('舊 map 原始軸', sd_old), ('新 map 原始軸', sd_new),
                       ('舊 map 標準軸', can_old), ('新 map 標準軸', can_new)):
            print(f'   {nm}:板塊數(每日)={dict(df.groupby("date")["sector"].nunique().rename(lambda x: str(x)[:10]))};'
                  f'總額(外資,投信,自營,合計,n_stocks)={_r8_totals(df)}')
        print(f'   標準化 members(新)={_tw_json.dumps({k: v for k, v in cm_new["members"].items() if len(v) > 1}, ensure_ascii=False)}')
        print(f'   標準化 members(舊)={_tw_json.dumps({k: v for k, v in cm_old["members"].items() if len(v) > 1}, ensure_ascii=False)}')
        for ds in _R8_DAYS:
            d = _pd.Timestamp(ds)
            a = sd_old[sd_old['date'] == d].set_index('sector')['n_stocks']
            b = sd_new[sd_new['date'] == d].set_index('sector')['n_stocks']
            ch = (b.reindex(a.index.union(b.index)).fillna(0) - a.reindex(a.index.union(b.index)).fillna(0))
            ch = ch[ch != 0].sort_values(key=lambda s: -s.abs()).head(20)
            print(f'   {ds} 原始軸成分股數變化(新−舊)前 20:{dict(ch.astype(int))}')
            a = can_old[can_old['date'] == d].set_index('sector')['n_stocks']
            b = can_new[can_new['date'] == d].set_index('sector')['n_stocks']
            ch = (b.reindex(a.index.union(b.index)).fillna(0) - a.reindex(a.index.union(b.index)).fillna(0))
            ch = ch[ch != 0].sort_values(key=lambda s: -s.abs()).head(20)
            print(f'   {ds} 標準軸成分股數變化(新−舊)前 20:{dict(ch.astype(int))}')
        # 第 8 輪補(別名表定版後重跑):乾跑兩日中仍掛「電子工業」「化學生技醫療」等官方查無標籤的實際交易個股
        _traded = set(inst['stock_id'].astype(str)) & set(price['stock_id'].astype(str))
        for _lab in ('電子工業', '化學生技醫療', '觀光事業', '金融業', '農業科技', '創新版股票', '其他'):
            _ids = sorted(c for c in _traded if new_map.get(c) == _lab)
            print(f'   乾跑兩日有法人+收盤、新 map 仍為 {_lab!r} 者 {len(_ids)} 檔:'
                  + str([(c, (codes.get(c) or {}).get('chosen', {}).get('rule'),
                          ((codes.get(c) or {}).get('official') or {}).get('code')) for c in _ids[:12]]))
        print(f'   新 map 標準化後泡泡板塊(2 日)= {sorted(can_new["sector"].unique())}')
        b_old, bm_old = compute_bubble(can_old)
        b_new, bm_new = compute_bubble(can_new)
        print(f'   泡泡(2 日窗,動能必為資料不足)舊 {bm_old} / 新 {bm_new}')
        for nm, b in (('舊', b_old), ('新', b_new)):
            print(f'   泡泡 {nm} 前 15(sector, x_yi, size_yi):'
                  + str([(r.sector, round(r.x_yi, 3), round(r.size_yi, 3)) for r in b.head(15).itertuples()]))
    finally:
        restore()
        _R5_MAX_REQ = saved_max
    print(f'\n══ 請求總結:送出 {_R5_STATE["n"]} 個(上限 {_R8_MAX_REQ})、Storm Shield 命中 '
          f'{_R5_STATE["cache_hit"]}、因上限拒送 {_R5_STATE["refused"]} ══')
    return 0


def _legacy_main() -> int:
    """舊版預設段(v19.112~2026-08-27 PMI/出口探針);現需 `--legacy` 才執行。"""
    from src.data.proxy import fetch_url

    print(f'🔬 probe_tw_sources 起跑 — {len(TARGETS)} 端點,'
          f'走 production fetch_url(NAS→直連降級)\n')
    n_ok = 0
    for label, url, keyword in TARGETS:
        try:
            r = fetch_url(url, timeout=15, attempts=1)
        except Exception as e:  # fetch_url 理論上不拋,保險起見
            print(f'❌ {label} | EXC {type(e).__name__}: {scrub_secrets(str(e))}')
            continue
        if r is None:
            print(f'❌ {label} | 無回應(NAS+直連皆敗)')
            continue
        try:
            r.encoding = r.encoding or 'utf-8'
            body = r.text or ''
        except Exception:
            body = ''
        has_kw = (keyword in body) if keyword else bool(body.strip())
        mark = '✅' if (r.status_code == 200 and has_kw) else '⚠️'
        if r.status_code == 200 and has_kw:
            n_ok += 1
        print(f'{mark} {label} | HTTP {r.status_code} | {len(body)} chars | '
              f'關鍵字「{keyword}」{"命中" if has_kw else "未命中"}')
        print(f'   ↳ {_snippet(body, keyword)}')
    print(f'\n📊 結果:{n_ok}/{len(TARGETS)} 端點回 200 且內容含關鍵字')
    _deep_dump(fetch_url)      # v19.114:內文視窗 + 正則試跑
    _deep_dump_v2(fetch_url)   # v19.114:資料端點探勘
    _deep_dump_v4_cier_raw(fetch_url)  # 2026-08-27:數字在不在 raw HTML 裡
    _deep_dump_v5_cier_where(fetch_url)   # 2026-08-27:補 v4 的截斷洞
    _deep_dump_v6_dgtw_shape(fetch_url)   # 2026-08-27:dgtw shape 差異
    _prod_smoke()             # v19.116:production fetcher 端到端(驗 v19.114/115)
    return 0  # 探針本身永遠 exit 0,存活判讀看逐行輸出


def _prod_smoke() -> None:
    """v19.116 診斷:直接跑合併後的 production fetcher,雲端+NAS 端到端驗證。

    user 部署後回報出口/PMI 仍待取得 → 三種可能:①app 跑舊 code ②新 parser
    有 bug ③dgtw 源間歇性又死。本段在 GH Actions(與 Streamlit Cloud 同視角)
    跑真 `fetch_tw_pmi()` / `fetch_export_block()`,印實際回傳 → 分辨是哪種。
    """
    print('\n══ v19.116 production fetcher 端到端 smoke（雲端+NAS）══')
    try:
        from src.data.macro.macro_core import fetch_tw_pmi
        _r = fetch_tw_pmi()
        # 2026-08-27:`is_stale` **只有走 stale fallback 那條路徑才會被寫**;命中 live 時
        # 這個 key 根本不存在 → 原本直接印 `_r.get("is_stale")` 會印出 `None`,而 `None`
        # 讀起來像「不知道」,無法回答驗收要問的那一句「這次到底走 live 還是快照」。
        # 故改為在此判定並印**明確二值 + 一行結論**(§1:不確定就講清楚,不要讓人猜)。
        _stale_flag = bool(_r.get('is_stale'))
        _verdict = ('🟡 STALE — 全段失敗,回的是 90 天內的舊快照' if _stale_flag
                    else ('🟢 LIVE — 本次命中即時來源,非快照' if _r.get('value') is not None
                          else '🔴 無值 — 既沒命中 live,也沒有可用快照'))
        print(f'🎯 fetch_tw_pmi() → value={_r.get("value")} date={_r.get("date")} '
              f'source={_r.get("source")} is_stale={_stale_flag} '
              f'_err_pmi={_r.get("_err_pmi")}')
        print(f'   ↳ 判定：{_verdict}'
              f'｜cached_at={_r.get("cached_at")}｜fetched_at={_r.get("fetched_at")}')
    except Exception as _e:
        import traceback
        print(f'❌ fetch_tw_pmi EXC {type(_e).__name__}: {scrub_secrets(str(_e))}')
        print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
    try:
        from src.data.macro.macro_snapshot import fetch_export_block
        _r = fetch_export_block(fred_api_key='', finmind_token='')
        print(f'🎯 fetch_export_block() → tw_export={_r.get("tw_export")} '
              f'_err_export={_r.get("_err_export")}')
    except Exception as _e:
        import traceback
        print(f'❌ fetch_export_block EXC {type(_e).__name__}: {scrub_secrets(str(_e))}')
        print(scrub_secrets(traceback.format_exc()), file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """CLI:無參數 → 只跑第 8 輪探針 `probe_round8()`(probe workflow 不帶參數,即此段);
    `--round7` → 只跑第 7 輪 `probe_round7()`;`--round6` → 只跑第 6 輪 `probe_round6()`;`--round5` → 只跑第 5 輪 `probe_round5()`;`--round4` → 只跑第 4 輪 `probe_round4()`;`--round3` → 只跑第 3 輪 `probe_round3()`;
    `--round2` → 只跑第 1/2 輪 TPEx/TWSE 欄位探針 `probe_tpex_new_site()`;
    `--legacy` → 只跑舊 PMI/出口探針;`--all` → 六段都跑(各段請求計數各自歸零)。"""
    global _TW_REQ_COUNT
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--legacy' in argv:
        return _legacy_main()
    if '--round2' in argv:
        return probe_tpex_new_site()
    if '--round3' in argv:
        return probe_round3()
    if '--round4' in argv:
        return probe_round4()
    if '--round5' in argv:
        return probe_round5()
    if '--round6' in argv:
        return probe_round6()
    if '--round7' in argv:
        return probe_round7()
    rc = probe_round8()
    if '--all' in argv:
        rc = probe_round7() or rc
        rc = probe_round6() or rc
        rc = probe_round5() or rc
        _TW_REQ_COUNT = 0
        rc = probe_round4() or rc
        _TW_REQ_COUNT = 0
        rc = probe_round3() or rc
        _TW_REQ_COUNT = 0
        rc = probe_tpex_new_site() or rc
        rc = _legacy_main() or rc
    return rc

if __name__ == '__main__':
    raise SystemExit(main())

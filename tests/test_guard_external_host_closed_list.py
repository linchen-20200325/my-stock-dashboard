"""tests/test_guard_external_host_closed_list.py — 外部 host 封閉清單＋權利 HOLD 來源 consumer 封閉清單（A-6 單調加嚴；tests-only）。

⛔ 鎖現況 ≠ 授權／核准：本檔把「程式裡出現哪些外部 host、哪些檔案引用權利 HOLD 來源」釘成現況等式，只為了讓**新增**必須先經裁示。
豁免清單裡的任何一列都**不是**權利核准、**不是**來源登錄、也不代表可續用；`data_registry` 登錄也**不等於**權利核准（例：goodinfo／FRED／Yahoo
仍各有 OPEN 的 `RIGHTS-PUSH-*` 列）。清單只縮不增：host 或 consumer 消失 → 必須同批從清單移除（stale＝紅）；新增 → 紅，不得為了綠而擴充。

(i) 外部 host 封閉清單（`src`／`scripts`／`shared`／`app.py`／`app_ui2.py` 的 AST 字串常數；不含 docstring／註解）：
    掃到的 `http(s)://host`（f-string 常數片段同樣計入）正規化（小寫、去 `www.`）後，
    **未被 `data_registry.DATA_REGISTRY` 的 endpoint／ping_url 登錄者** 必須恰好等於 `EXEMPT_UNREGISTERED_HOSTS`
    （逐 host 列：引用檔、類別、用途、對應 RIGHTS-* 列；無列者標「未登錄待核」），且每個 host 的引用檔集合也釘死。
(ii) 權利 HOLD 來源 consumer 封閉清單（HANDOFF:54「不擴大」）：`norway.twsthr.info`（RIGHTS-TWSTHR-CHIP）與 `news.google.com`
    （RIGHTS-PUSH-GOOGLENEWS）的「引用端點字串或入口符號之檔」＝現況等式（⚠ 不代表該檔實際取數；只是引用面）；引用＝字串常數含該 host，或 import／參照其取數／渲染入口符號
    （見 `_TWSTHR_SYMBOLS`／`_GOOGLENEWS_SYMBOLS`；只計直接引用，不追遞移呼叫鏈）。
範圍限制（據實）：只掃**有協定的** URL 字串；無協定的 host 字樣、組字串拼出的 host、設定檔／workflow／mcp_server 不在範圍（NV）；
Gemini host 由 `test_guard_ai_egress_closed_list.py` 管。
"""
from __future__ import annotations

import ast
import functools
import pathlib
import re
from typing import NamedTuple

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
_ROOTS = ("src", "scripts", "shared")
_ROOT_FILES = ("app.py", "app_ui2.py")
_URL = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})(?::\d+)?")
_REG_TOKEN = re.compile(r"(?:https?://)?((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})(?=[/\s／（(]|$)")
_BAD_TLDS = frozenset({"asp", "aspx", "csv", "xml", "json"})  # registry endpoint 內的檔名片段，不是 host
_INFRA = "基礎設施（非 registry；Auth／Sheet／通知 Gate 另管，權利不在本守衛判斷）"
_UNREG = "未登錄待核"


class Exempt(NamedTuple):
    files: frozenset
    category: str  # infra／alias／data／news／probe／diag／link
    purpose: str
    ref: str  # RIGHTS-* 列 ID，或「未登錄待核」，或 _INFRA


EXEMPT_UNREGISTERED_HOSTS: dict[str, Exempt] = {
    'accounts.google.com': Exempt(frozenset({'shared/sheet_readonly_oauth_policy.py'}), 'infra', 'Google OAuth 授權端點（唯讀 Sheet 政策常數）', _INFRA),
    'api.db.nomics.world': Exempt(frozenset({'src/data/macro/macro_core.py'}), 'data', 'DBnomics 取數（macro_core）', _UNREG),
    'api.ipify.org': Exempt(frozenset({'src/ui/pages/health_inspector.py'}), 'diag', '診斷頁查出口 IP（health_inspector）', _UNREG),
    'api.line.me': Exempt(frozenset({'src/data/notify/line_notify.py'}), 'infra', 'LINE 推播', _INFRA),
    'api.stlouisfed.org': Exempt(frozenset({'src/data/macro/macro_core.py', 'src/data/macro/macro_snapshot.py', 'src/ui/pages/api_diagnostic.py', 'src/ui/tabs/tab_edu.py'}), 'alias', 'FRED API 別名（registry 登錄的是 fred.stlouisfed.org）', 'RIGHTS-PUSH-FRED'),
    'api.telegram.org': Exempt(frozenset({'src/data/notify/telegram_notify.py'}), 'infra', 'Telegram 推播', _INFRA),
    'cdn.cboe.com': Exempt(frozenset({'src/compute/risk/risk_radar.py'}), 'data', 'CBOE 指數資料（risk_radar）', _UNREG),
    'docs.google.com': Exempt(frozenset({'app.py', 'src/data/portfolio/gsheet_portfolio.py', 'src/ui/tabs/portfolio_binder.py', 'src/ui/views/page_me.py'}), 'infra', 'Google Sheets 連結／匯出 URL（持股 Sheet 綁定）', _INFRA),
    'finmindtrade.com': Exempt(frozenset({'src/ui/tabs/tab_macro.py'}), 'link', 'FinMind 官網字樣／連結（tab_macro；API 為 api.finmindtrade.com）', 'RIGHTS-PUSH-FINMIND'),
    'iam.googleapis.com': Exempt(frozenset({'scripts/risk_cap_wif_negative.py'}), 'infra', 'Google IAM（risk_cap WIF 負控腳本）', _INFRA),
    'isin.twse.com.tw': Exempt(frozenset({'scripts/probe_tw_sources.py'}), 'probe', 'scripts/probe 探測 ISIN 公開頁', _UNREG),
    'mis.twse.com.tw': Exempt(frozenset({'src/data/etf/etf_fetch.py'}), 'data', 'TWSE MIS 即時行情（ETF 即時價 etf_fetch）', _UNREG),
    'money.udn.com': Exempt(frozenset({'src/data/news/news_fetcher.py'}), 'news', '經濟日報 RSS（news_fetcher）', _UNREG),
    'mopsov.twse.com.tw': Exempt(frozenset({'scripts/poc_mops_bulk.py', 'src/data/stock/mops_bulk_fetcher.py'}), 'data', 'MOPS 批次財報（mops_bulk_fetcher；poc）', 'RIGHTS-PUSH-MOPS'),
    'norway.twsthr.info': Exempt(frozenset({'src/data/stock/chip_concentration_fetcher.py'}), 'data', '集保戶股權分散表第三方站（籌碼集中度）', 'RIGHTS-TWSTHR-CHIP'),
    'nstatdb.dgbas.gov.tw': Exempt(frozenset({'scripts/probe_tw_sources.py'}), 'probe', 'scripts/probe 探測主計總處統計資料庫', _UNREG),
    'oauth2.googleapis.com': Exempt(frozenset({'scripts/risk_cap_wif_auth_check.py'}), 'infra', 'Google OAuth token（risk_cap WIF 驗證腳本）', _INFRA),
    'opendata.customs.gov.tw': Exempt(frozenset({'scripts/probe_tw_sources.py', 'src/data/macro/macro_snapshot.py'}), 'data', '海關開放資料（macro_snapshot；probe）', _UNREG),
    'portal.sw.nat.gov.tw': Exempt(frozenset({'scripts/probe_tw_sources.py'}), 'probe', 'scripts/probe 探測關務署／貿易單一窗口', _UNREG),
    'sheets.googleapis.com': Exempt(frozenset({'scripts/risk_cap_permission_test.py'}), 'infra', 'Google Sheets API（risk_cap 權限測試腳本）', _INFRA),
    'sts.googleapis.com': Exempt(frozenset({'scripts/risk_cap_wif_negative.py'}), 'infra', 'Google STS（risk_cap WIF 負控腳本）', _INFRA),
    'tw.stock.yahoo.com': Exempt(frozenset({'src/data/daily/daily_data_fetchers.py', 'src/data/etf/etf_fetch.py'}), 'data', 'Yahoo 奇摩股市（日線／ETF 備援）', 'RIGHTS-PUSH-YAHOO'),
    'web02.mof.gov.tw': Exempt(frozenset({'scripts/probe_tw_sources.py'}), 'probe', 'scripts/probe 探測財政部', _UNREG),
    'cbc.gov.tw': Exempt(frozenset({'src/data/macro/tw_macro.py'}), 'data', '央行網站（tw_macro；registry 登錄的是 cpx.cbc.gov.tw，不同 host）', _UNREG),
    'cna.com.tw': Exempt(frozenset({'src/data/news/news_fetcher.py'}), 'news', '中央社 RSS（news_fetcher）', _UNREG),
    'cnyes.com': Exempt(frozenset({'src/data/daily/daily_data_fetchers.py'}), 'news', '鉅亨網（news_fetcher／日線備援；registry 登錄的是 news.cnyes.com）', _UNREG),
    'googleapis.com': Exempt(frozenset({'scripts/risk_cap_permission_test.py', 'scripts/risk_cap_wif_auth_check.py', 'scripts/risk_cap_wif_negative.py', 'shared/risk_cap_history_policy.py', 'shared/sheet_readonly_oauth_policy.py', 'src/data/portfolio/gsheet_portfolio.py', 'src/data/portfolio/gsheet_sa_reader.py'}), 'infra', 'Google API scope／Sheets／Drive 常數與讀取（持股 Sheet、risk_cap）', _INFRA),
    'ismworld.org': Exempt(frozenset({'src/data/macro/macro_core.py'}), 'data', 'ISM 美國 PMI（macro_core）', _UNREG),
    'sitca.org.tw': Exempt(frozenset({'src/data/etf/etf_fetch.py'}), 'data', '投信投顧公會（ETF 費用率）', 'RIGHTS-PUSH-SITCA'),
    'stat.gov.tw': Exempt(frozenset({'scripts/probe_tw_sources.py', 'src/data/macro/macro_snapshot.py'}), 'data', '主計總處（macro_snapshot；probe）', _UNREG),
    'tpex.org.tw': Exempt(frozenset({'scripts/probe_tw_sources.py', 'src/data/core/data_loader_inst_fetchers.py', 'src/data/core/stock_names_fetcher.py', 'src/data/stock/market_close_fetcher.py', 'src/data/stock/monthly_revenue_fetcher.py', 'src/data/stock/yield_pe_fetcher.py'}), 'data', '櫃買中心（法人／名稱／月營收／殖利率）', 'RIGHTS-PUSH-TPEX'),
    'twse.com.tw': Exempt(frozenset({'scripts/probe_tw_sources.py', 'src/config/config.py', 'src/data/core/data_loader_inst_fetchers.py', 'src/data/daily/daily_data_fetchers.py', 'src/data/macro/leading_indicators.py', 'src/data/macro/tw_macro.py', 'src/data/proxy/nas_server.py', 'src/data/stock/app_stock_fetchers.py', 'src/data/stock/market_close_fetcher.py'}), 'data', '證交所主站（法人／日行情／融資券／加權指數；registry 登錄 openapi.twse.com.tw）；DEC-238 僅涵蓋 openapi，網站報表仍屬原 HOLD', _UNREG),
    'yuantaetfs.com': Exempt(frozenset({'src/data/etf/etf_fetch.py'}), 'data', '元大投信（主動 ETF 費用率）', 'RIGHTS-PUSH-YUANTAETFS'),
}

# ── (ii) 權利 HOLD 來源（現況 consumer 等式；鎖現況≠授權）──────────────────────────
_TWSTHR_HOST = "norway.twsthr.info"
_TWSTHR_SYMBOLS = frozenset({"fetch_chip_concentration", "render_chip_radar"})
_GOOGLENEWS_HOST = "news.google.com"
_GOOGLENEWS_SYMBOLS = frozenset({"fetch_stock_news", "fetch_macro_news", "_fetch_news_for", "get_news_for"})
TWSTHR_CONSUMERS: frozenset = frozenset({
    'scripts/push_daily_signals.py',
    'src/data/stock/chip_concentration_fetcher.py',
    'src/ui/tabs/chip_radar.py',
    'src/ui/tabs/tab_stock.py',
})
GOOGLENEWS_CONSUMERS: frozenset = frozenset({
    'src/data/core/data_registry.py',
    'src/data/etf/etf_fetch.py',
    'src/data/news/__init__.py',
    'src/data/news/news_fetcher.py',
    'src/services/etf_sector_service.py',
    'src/services/stock_grp_service.py',
    'src/ui/etf/etf_dashboard.py',
    'src/ui/etf/etf_tab_ai.py',
    'src/ui/etf/etf_tab_single.py',
    'src/ui/render/etf_render.py',
    'src/ui/tabs/macro/section_news_ai.py',
    'src/ui/tabs/stock_grp_sections/section_portfolio_summary.py',
    'src/ui/tabs/stock_sections/section_when_buy_sell.py',
    'src/ui/tabs/tab_macro.py',
    'src/ui/tabs/tab_stock.py',
    'src/ui/tabs/tab_stock_grp.py',
    'src/ui/tabs/tab_stock_picker.py',
})


# ── 掃描器（純函式；守衛與突變測試共用）─────────────────────────────────────
def _norm(host: str) -> str:
    h = host.lower()
    return h[4:] if h.startswith("www.") else h


def _doc_ids(tree: ast.AST) -> set[int]:
    out: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            f = n.body[0]
            if isinstance(f, ast.Expr) and isinstance(f.value, ast.Constant) and isinstance(f.value.value, str):
                out.add(id(f.value))
    return out


def hosts_in_source(src: str) -> set[str]:
    """AST 字串常數（不含 docstring）內的 http(s) host（正規化）。語法錯誤直接拋（Fail Loud）。"""
    tree = ast.parse(src)
    doc = _doc_ids(tree)
    return {
        _norm(m.group(1))
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc
        for m in _URL.finditer(n.value)
    }


def refs_in_source(src: str, host: str, symbols: frozenset) -> bool:
    """該檔是否引用 host（字串常數含）或符號（import 名／Name／Attribute）。docstring 不計。"""
    tree = ast.parse(src)
    doc = _doc_ids(tree)
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc and host in n.value.lower():
            return True
        if isinstance(n, ast.ImportFrom) and any(a.name in symbols for a in n.names):
            return True
        if isinstance(n, ast.Name) and n.id in symbols:
            return True
        if isinstance(n, ast.Attribute) and n.attr in symbols:
            return True
    return False


def host_diff(scanned: dict, registered: frozenset, exempt: dict) -> dict:
    """全空＝通過。new_unregistered＝新增未登錄 host；stale_exempt＝清單過期；files_changed＝引用檔集合不符。"""
    unreg = {h for h in scanned if h not in registered}
    return {
        "new_unregistered": sorted(unreg - set(exempt)),
        "stale_exempt": sorted(set(exempt) - unreg),
        "files_changed": sorted(h for h in unreg & set(exempt) if scanned[h] != exempt[h].files),
    }


@functools.lru_cache(maxsize=1)
def _sources() -> dict:
    files: list[pathlib.Path] = []
    for r in _ROOTS:
        files += [p for p in sorted((REPO / r).rglob("*.py")) if "__pycache__" not in p.parts]
    files += [REPO / f for f in _ROOT_FILES if (REPO / f).exists()]
    return {p.relative_to(REPO).as_posix(): p.read_text(encoding="utf-8") for p in files}


@functools.lru_cache(maxsize=1)
def scanned_hosts() -> dict:
    """{正規化 host: frozenset(引用檔)}"""
    acc: dict[str, set] = {}
    for rel, src in _sources().items():
        for h in hosts_in_source(src):
            acc.setdefault(h, set()).add(rel)
    return {h: frozenset(v) for h, v in acc.items()}


@functools.lru_cache(maxsize=1)
def registered_hosts() -> frozenset:
    """data_registry 的 endpoint／ping_url 內出現的 host（正規化；簡寫 endpoint 無協定亦計）。"""
    from src.data.core.data_registry import DATA_REGISTRY

    tok: set[str] = set()
    for e in DATA_REGISTRY:
        for f in ("endpoint", "ping_url"):
            for m in _REG_TOKEN.finditer(e.get(f) or ""):
                if m.group(1).rsplit(".", 1)[-1].lower() in _BAD_TLDS:
                    continue
                tok.add(_norm(m.group(1)))
    return frozenset(tok)


def consumers(host: str, symbols: frozenset) -> frozenset:
    return frozenset(rel for rel, src in _sources().items() if refs_in_source(src, host, symbols))


# ── (i) 外部 host 封閉清單 ──────────────────────────────────────────────────
def test_unregistered_hosts_equal_the_named_exempt_list():
    d = host_diff(scanned_hosts(), registered_hosts(), EXEMPT_UNREGISTERED_HOSTS)
    assert not d["new_unregistered"], (
        f"新增未登錄外部 host：{d['new_unregistered']} —— 須先經權利／來源裁示並登錄 data_registry；"
        "⛔ 不得為了讓測試綠而擴充豁免清單（鎖現況≠授權）"
    )
    assert not d["stale_exempt"], f"豁免清單有過期（已登錄或已不存在）條目，須同批移除：{d['stale_exempt']}"
    assert not d["files_changed"], f"豁免 host 的引用檔集合與現況不符：{d['files_changed']}"


def test_every_exempt_entry_is_documented_and_references_exist():
    backlog = (REPO / "docs" / "BACKLOG.md").read_text(encoding="utf-8")
    for host, e in EXEMPT_UNREGISTERED_HOSTS.items():
        assert e.files and e.purpose.strip() and e.ref.strip(), host
        assert all((REPO / f).exists() for f in e.files), host
        if e.ref not in (_UNREG, _INFRA):
            assert re.fullmatch(r"RIGHTS-[A-Z0-9-]+", e.ref), (host, e.ref)
            assert e.ref in backlog, f"{host} 指向的 BACKLOG 列不存在：{e.ref}"


def test_this_file_states_it_is_not_a_rights_approval():
    assert "鎖現況 ≠ 授權／核准" in (__doc__ or "")


@pytest.mark.parametrize(
    "mutation, key",
    [
        ("add_host", "new_unregistered"),
        ("remove_exempt", "new_unregistered"),
        ("stale_exempt", "stale_exempt"),
        ("new_consumer", "files_changed"),
    ],
)
def test_negative_control_mutations_turn_the_guard_red(mutation, key):
    scanned = dict(scanned_hosts())
    exempt = dict(EXEMPT_UNREGISTERED_HOSTS)
    assert not any(host_diff(scanned, registered_hosts(), exempt).values())  # 基線綠
    if mutation == "add_host":
        scanned["brand-new.example.org"] = frozenset({"src/x.py"})
    elif mutation == "remove_exempt":
        exempt.pop(next(iter(exempt)))
    elif mutation == "stale_exempt":
        exempt["gone.example.org"] = Exempt(frozenset({"src/x.py"}), "data", "x", _UNREG)
    else:
        scanned[_TWSTHR_HOST] = scanned[_TWSTHR_HOST] | {"src/new_consumer.py"}
    assert host_diff(scanned, registered_hosts(), exempt)[key]


def test_scanner_detects_injected_hosts_and_ignores_docstrings_and_comments():
    assert hosts_in_source("x = 'https://New.Example.org/a?b=1'") == {"new.example.org"}
    assert hosts_in_source("x = f'https://api.example.org/{y}/z'") == {"api.example.org"}
    assert hosts_in_source('"""說明 https://doc.example.org"""\n# https://c.example.org\nx = 1\n') == set()
    code = "def f():\n    '''https://d.example.org'''\n    return 'http://www.Www-x.example.org:8080/p'\n"
    assert hosts_in_source(code) == {"www-x.example.org"}
    with pytest.raises(SyntaxError):
        hosts_in_source("def (")


def test_registry_hosts_sanity():
    reg = registered_hosts()
    assert {"openapi.twse.com.tw", "fred.stlouisfed.org"} <= reg
    assert not any(h.rsplit(".", 1)[-1] in _BAD_TLDS for h in reg)


# ── (ii) 權利 HOLD 來源 consumer 封閉清單 ───────────────────────────────────
def test_twsthr_consumers_equal_current_state():
    got = consumers(_TWSTHR_HOST, _TWSTHR_SYMBOLS)
    assert got == TWSTHR_CONSUMERS, (
        "norway.twsthr.info（RIGHTS-TWSTHR-CHIP：不新增、不擴大）引用檔與現況不符："
        f"新增={sorted(got - TWSTHR_CONSUMERS)} 消失={sorted(TWSTHR_CONSUMERS - got)}"
        "（消失＝縮減，請同批從清單移除；新增＝擴大，須先裁示）"
    )


def test_googlenews_consumers_equal_current_state():
    got = consumers(_GOOGLENEWS_HOST, _GOOGLENEWS_SYMBOLS)
    assert got == GOOGLENEWS_CONSUMERS, (
        "news.google.com（RIGHTS-PUSH-GOOGLENEWS）引用檔與現況不符："
        f"新增={sorted(got - GOOGLENEWS_CONSUMERS)} 消失={sorted(GOOGLENEWS_CONSUMERS - got)}"
    )


@pytest.mark.parametrize(
    "host, symbols, injected",
    [
        (_TWSTHR_HOST, _TWSTHR_SYMBOLS, "from x import fetch_chip_concentration\n"),
        (_TWSTHR_HOST, _TWSTHR_SYMBOLS, "y = m.render_chip_radar('2330')\n"),
        (_TWSTHR_HOST, _TWSTHR_SYMBOLS, "u = 'https://norway.twsthr.info/StockHolders.aspx'\n"),
        (_GOOGLENEWS_HOST, _GOOGLENEWS_SYMBOLS, "from src.data.news import fetch_stock_news\n"),
        (_GOOGLENEWS_HOST, _GOOGLENEWS_SYMBOLS, "t = svc.get_news_for('台股')\n"),
        (_GOOGLENEWS_HOST, _GOOGLENEWS_SYMBOLS, "u = 'https://news.google.com/rss/search?q=x'\n"),
    ],
)
def test_negative_control_new_consumer_is_detected(host, symbols, injected):
    assert refs_in_source(injected, host, symbols)
    assert not refs_in_source("x = 1\n", host, symbols)
    assert not refs_in_source(f'"""{host} fetch_stock_news"""\nx = 1\n', host, symbols)  # docstring 不計

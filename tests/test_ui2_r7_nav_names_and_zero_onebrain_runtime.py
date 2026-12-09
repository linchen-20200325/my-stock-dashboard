"""R7 現行行為釘子（只釘現行，不改產品碼）：② #1412 五頁導覽顯示名逐字；④ #1425 新標的點擊前零 OneBrain 呼叫。

出處：
- ② #1412／`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2「五頁市場／標的／持有／我的／資料與設定」。
  顯示名來源常數 `shared/ui2_contract/pages.py::PAGE_LABELS`；渲染處 `src/ui2/shell/app.py::_render_nav`（`st.radio` 的 `format_func`）。
  導覽顯示字串帶前綴 emoji（📊／🎯／💼／👤／🗂），R7 §2 只列中文名，故逐字比對的是「去掉前綴 emoji 與空白後的名稱」；
  同時另釘兩個客戶已核的改名（持有、資料與設定）的完整顯示字串。
- ④ #1425／R7 §6、§9：V1.0 新查詢標的無有效快取 → 先顯示確定性數據；OneBrain 只由使用者手動點擊觸發；點擊前零呼叫。
  現況事實：UI2 頁底 OneBrain 槽是靜態 `⬜ 此功能尚未開放`，沒有按鈕、沒有 caller，故本檔**只釘「點擊前＝0」**，
  不釘「點擊後會呼叫」（Stage F／caller 仍 HOLD；點擊後行為本機未涵蓋）。
  計數替身包住 OneBrain／LLM 的實際入口：`onebrain_shadow.run_shadow`、`FakeProvider.propose_summary`（SummaryProvider 實作）、
  `ai_fetcher.post_gemini`、`macro_state_locker._default_gemini_call`／`MacroStateLocker.execute_and_lock`。
網路層攔截點共 15 層：原 8 層＝requests.Session.request／Session.send／HTTPAdapter.send、urllib3 HTTPConnectionPool.urlopen／
urllib3 HTTPConnection.connect、urllib.request.urlopen、http.client.HTTPConnection.connect、socket.getaddrinfo；
W-PROD-R7-ZEROAI-PROBE-GAP5 補 7 層＝urllib3 PoolManager.urlopen、urllib3 HTTPSConnection.connect（2.x 自有實作、不呼叫被攔的基底 connect）、
urllib.request OpenerDirector.open（build_opener 路徑不經 urlopen）、socket.socket.connect／connect_ex（C 層直接解主機名、不經 Python 的
getaddrinfo）、socket.gethostbyname／gethostbyname_ex（另一支解析函式）。其中 socket.connect／connect_ex／gethostbyname／gethostbyname_ex 是
**原 8 層真的攔不到**的直呼面（有「舊八層攔不到、新層攔得到」的證明測項）；其餘三層為縱深（舊層本來就會在更底層攔到）。
（皆已實測存在於本環境 requests 2.34／urllib3 2.8；每層各有負控，另有三個「渲染路徑突變」案例。）
httpx／anthropic／openai／google.genai 本環境與 requirements.txt 皆未安裝、src 無 import → 不加層（以 AI_SDKS「模組不得被載入」守住）；
httpx／aiohttp／anthropic／openai／google.genai／google.generativeai 以 AI_SDKS「模組不得被載入」守住（`AI_SDKS` 實際成員＝httpx／aiohttp／anthropic／openai／google.genai／google.generativeai；
aiohttp 本環境未安裝、src 無 import，與 httpx 同處理：未安裝時以『載入偵測』運作；google.generativeai 在 requirements.txt 且本環境可 import，但 src 無 import）；
載入偵測以**完整模組名**比對（等於 SDK 名或以「SDK 名＋.」為前綴，不比頂層名，避免 `google.auth` 等非 AI 套件誤紅）；
另有**靜態守衛**（⑤(a)(c)）：src／shared／app_ui2.py 不得 import curl_cffi／httpx／aiohttp（AST，含函式內延遲 import），與上述執行期偵測互補（httpx／aiohttp 兩層縱深）。
grpc／websockets 雖可 import（grpcio 為依賴、websockets 為 streamlit 依賴），但 src／shared／app_ui2.py 無任何 import → 非產品路徑可載入面，不加層。
負控：② 對 `PAGE_LABELS` 以 monkeypatch 改一字後走真實渲染，斷言必須轉紅；④ 把計數替身掛進渲染路徑呼叫一次，斷言必須轉紅。
"""
from __future__ import annotations

import http.client
import re
import socket
import sys
import urllib.request
from pathlib import Path

import pytest
import requests
import requests.adapters
import urllib3.connection
import urllib3.connectionpool
import urllib3.exceptions
from streamlit.testing.v1 import AppTest

import src.services.ai_fetcher as AIF
import src.services.macro_state_locker as MSL
import src.services.onebrain_shadow as SHADOW
import src.services.stock_local_lookup_service as svc
import src.ui2.shell.app as SHELL
from shared.ui2_contract import pages as PAGES
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET
from src.ui2.views import VIEWS
from tests.onebrain_fake_provider import FakeProvider
from tests.test_ui2_m2_lookup_integration import put, world  # noqa: F401  (world 是 fixture)
from tests.test_ui2_real_feed import _feed as _real_feed

ROOT = Path(__file__).resolve().parent.parent
R7_DOC = ROOT / "docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md"

#: R7 §2 逐字（同時由 `_r7_names_from_doc` 從文件解析並與本常數互驗，防兩邊同時漂移）。
R7_NAMES = ("市場", "標的", "持有", "我的", "資料與設定")


def _r7_names_from_doc() -> tuple[str, ...]:
    m = re.search(r"五頁([^；\n]+?)；桌機左導覽", R7_DOC.read_text(encoding="utf-8"))
    assert m, "R7 §2 找不到『五頁…；桌機左導覽』句"
    return tuple(m.group(1).split("／"))


def _strip_emoji(label: str) -> str:
    return re.sub(r"^[\W_]+", "", label).strip()


def assert_nav_names_match_r7(options) -> None:
    """渲染出的導覽顯示名（去前綴 emoji 後）必須與 R7 §2 所列逐字相同、順序相同、數量相同。"""
    got = tuple(_strip_emoji(str(o)) for o in options)
    assert got == R7_NAMES, f"導覽顯示名與 R7 §2 不同：{got!r} != {R7_NAMES!r}"


def _render_nav_options(monkeypatch) -> list[str]:
    _real_feed(monkeypatch)
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.run(timeout=60)
    assert not at.exception, at.exception
    radios = [r for r in at.radio if r.key == "ui2_page"]
    assert len(radios) == 1, "找不到導覽 radio（ui2_page）"
    return list(radios[0].options)


# ══════════════════════════════════════════════════════════════════
# ② #1412 導覽頁名
# ══════════════════════════════════════════════════════════════════
def test_R7第2節頁名常數與文件互驗():
    """釘 R7 §2：文件所列五頁名與本檔常數相同（兩邊任一漂移 → 紅）。"""
    assert _r7_names_from_doc() == R7_NAMES


def test_導覽渲染顯示名與R7第2節逐字相同(monkeypatch):
    """#1412：真實渲染（app_ui2.py＋Real feed 固定輸入）的導覽顯示名＝R7 §2 五頁名；並釘兩個已核改名的完整顯示字串。"""
    options = _render_nav_options(monkeypatch)
    assert len(options) == 5
    assert_nav_names_match_r7(options)
    assert options[2] == "💼 持有" and options[4] == "🗂 資料與設定", options     # 客戶核准改名（持股→持有、資料→資料與設定）
    assert [PAGES.PAGE_LABELS[p] for p in PAGES.PAGE_IDS] == options             # 來源常數與渲染一致


def test_負控_helper餵錯值必須報錯():
    """負控（純 helper）：一字之差、多空白、順序錯、少一頁，同一斷言函式都必須 AssertionError。"""
    good = ["📊 市場", "🎯 標的", "💼 持有", "👤 我的", "🗂 資料與設定"]
    assert_nav_names_match_r7(good)
    for bad in (
        ["📊 市場", "🎯 標的", "💼 持仓", "👤 我的", "🗂 資料與設定"],            # 持有→持仓
        ["📊 市場", "🎯 標的", "💼 持 有", "👤 我的", "🗂 資料與設定"],           # 內部空白
        ["📊 市場", "🎯 標的", "💼 持股", "👤 我的", "🗂 資料與設定"],            # 舊名
        ["📊 市場", "🎯 標的", "💼 持有", "👤 我的", "🗂 資料"],                  # 舊名
        ["🎯 標的", "📊 市場", "💼 持有", "👤 我的", "🗂 資料與設定"],            # 順序
        ["📊 市場", "🎯 標的", "💼 持有", "👤 我的"],                           # 少一頁
    ):
        with pytest.raises(AssertionError):
            assert_nav_names_match_r7(bad)


@pytest.mark.parametrize("pid,wrong", [(P4_HOLD, "💼 持仓"), (P4_DATA, "🗂 資料與設置"), (P4_TARGET, "🎯 標地")])
def test_負控_改渲染來源常數一字後真實導覽必須轉紅(monkeypatch, pid, wrong):
    """負控（真實渲染）：monkeypatch 改 `PAGE_LABELS` 一字 → 重新渲染的導覽 → 同一斷言必須轉紅。"""
    monkeypatch.setitem(PAGES.PAGE_LABELS, pid, wrong)
    options = _render_nav_options(monkeypatch)
    assert wrong in options, "替換沒進到渲染（負控空轉）"
    with pytest.raises(AssertionError):
        assert_nav_names_match_r7(options)


# ══════════════════════════════════════════════════════════════════
# ④ #1425 新標的點擊前零 OneBrain 呼叫
# ══════════════════════════════════════════════════════════════════
class Counter:
    def __init__(self) -> None:
        self.n = 0
        self.who: list[str] = []

    def hit(self, who: str) -> None:
        self.n += 1
        self.who.append(who)


def assert_zero_onebrain_calls(c: Counter) -> None:
    assert c.n == 0, f"點擊前不得呼叫 OneBrain／LLM，卻呼叫 {c.n} 次：{c.who}"


@pytest.fixture
def counter(monkeypatch) -> Counter:
    """計數替身包住 OneBrain／LLM 實際入口（raising=True：入口改名或消失 → 此 fixture 紅，防守衛空轉）。"""
    c = Counter()
    monkeypatch.setattr(SHADOW, "run_shadow", lambda *a, **k: c.hit("run_shadow"))
    monkeypatch.setattr(FakeProvider, "propose_summary", lambda self, *a, **k: c.hit("FakeProvider.propose_summary"))
    monkeypatch.setattr(AIF, "post_gemini", lambda *a, **k: (c.hit("post_gemini"), (None, "probe"))[1])
    monkeypatch.setattr(MSL, "_default_gemini_call", lambda *a, **k: (c.hit("_default_gemini_call"), "")[1])
    monkeypatch.setattr(MSL.MacroStateLocker, "execute_and_lock", lambda self, *a, **k: c.hit("execute_and_lock"))
    return c


def _lookup_new_symbol(world, symbol="7777") -> AppTest:        # noqa: F811
    """產品入口 app_ui2.py（Real，零網路）＋本機 CSV 世界：對一檔『新標的』（無任何快取）輸入並查詢。"""
    put(world, f"{symbol}.csv")
    _real_feed(world.monkeypatch)
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_target_mode"] = MODE_LOOKUP
    at.run(timeout=60)
    assert not at.exception, at.exception
    at.text_input(key="ui2_lookup_text").set_value(symbol)
    at.selectbox(key="ui2_local_file").set_value(f"{symbol}.csv")
    at.button[0].click().run(timeout=60)
    assert not at.exception, at.exception
    return at


def test_新標的未點擊OneBrain前零呼叫(world, counter):        # noqa: F811
    """#1425／R7 §6：新標的查詢（確定性數據已顯示）後，OneBrain／LLM 入口計數＝0；只釘『點擊前』。"""
    at = _lookup_new_symbol(world)
    assert any(r.op == "query" for r in world.calls), "查詢沒走到本機查詢服務（防空轉）"
    html = "".join(m.value for m in at.markdown)
    assert 'data-ui2-l1="onebrain"' in html, "頁底 OneBrain 槽沒渲染（防空轉）"
    for b in at.button:                                           # 現況：沒有任何 OneBrain 按鈕（無 caller）；若日後出現，本檔不涵蓋點擊後
        assert "onebrain" not in str(getattr(b, "key", "") or "").lower() and "onebrain" not in str(b.label).lower()
    assert_zero_onebrain_calls(counter)


def test_負控_helper對計數大於零必須報錯():
    c = Counter()
    assert_zero_onebrain_calls(c)
    c.hit("x")
    with pytest.raises(AssertionError):
        assert_zero_onebrain_calls(c)


@pytest.mark.parametrize("entry", ["run_shadow", "post_gemini", "_default_gemini_call", "execute_and_lock"])
def test_負控_渲染路徑注入一次OneBrain呼叫計數必須轉紅(world, counter, monkeypatch, entry):  # noqa: F811
    """負控（真實渲染路徑）：把計數替身掛進查詢流程呼叫一次 → 同一斷言必須轉紅。"""
    real = svc.run_local_lookup_with_research_evidence
    inject = {
        "run_shadow": lambda: SHADOW.run_shadow(None, None),
        "post_gemini": lambda: AIF.post_gemini("k", "p"),
        "_default_gemini_call": lambda: MSL._default_gemini_call("p"),
        "execute_and_lock": lambda: MSL.MacroStateLocker.execute_and_lock(None, {}),
    }[entry]

    def with_auto_call(request, **kw):
        inject()
        return real(request, **kw)

    monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", with_auto_call)
    _lookup_new_symbol(world)
    assert counter.n >= 1, "注入沒被計數（負控空轉）"
    with pytest.raises(AssertionError):
        assert_zero_onebrain_calls(counter)


# ══════════════════════════════════════════════════════════════════
# ⑤ 補強（非作者 QA）：網路層零 AI＋R7 §6 逐項操作（#1407／#1425）
# ══════════════════════════════════════════════════════════════════
#: 實際 AI 路徑（`git grep` 實證）：ai_fetcher.post_gemini／app_ai_service.gemini_call／ai_qa_service 皆經 `requests.post`
#: → `requests.sessions.Session.request`；故攔 Session.request（含 requests.post/get 頂層函式）＝涵蓋 sidebar_health、
#: financial_health_engine、ai_qa_service、macro_state_locker 全部經 requests 的路徑。另加 urllib／http.client／socket
#: 對 AI 主機的底層攔截；httpx／aiohttp／anthropic／openai／google.genai 本環境未安裝且 src 無 import，以「模組不得被載入」守住（皆在 AI_SDKS）。
AI_HOSTS = ("generativelanguage.googleapis.com", "api.anthropic.com", "api.openai.com", "openai.azure.com", "aiplatform.googleapis.com")
AI_SDKS = ("httpx", "aiohttp", "anthropic", "openai", "google.genai", "google.generativeai")


def _sdk_modules_loaded() -> set[str]:
    """目前已載入、屬 AI_SDKS 的模組名：**完整名稱比對**（等於某 SDK 名，或以「SDK 名＋.」為前綴）。
    ⛔ 不比頂層名：`AI_SDKS` 含 `google.genai`／`google.generativeai`，若只比頂層 `google` 則 `google.auth`、
    `google.protobuf`（任何非 AI 的 google 命名空間套件）日後被載入都會誤紅（O1 SHOULD，#1199 c7515292876）。"""
    return {m for m in list(sys.modules)
            if any(m == x or m.startswith(x + ".") for x in AI_SDKS)}


class NetProbe:
    def __init__(self) -> None:
        self.events: list[str] = []
        self.sdk_before = _sdk_modules_loaded()

    def hit(self, what: str) -> None:
        self.events.append(what)

    @property
    def total(self) -> int:
        return len(self.events) + len(_sdk_modules_loaded() - self.sdk_before)


def _is_ai(x) -> bool:
    return any(h in str(x) for h in AI_HOSTS)


def _build_netprobe(monkeypatch, *, with_gap5_layers: bool) -> NetProbe:
    """網路層探針：對 AI 主機的 requests／urllib／http.client／socket 任一層出口計數並擋下（不真連線）。
    `with_gap5_layers=False`＝原 8 層（只給「舊八層攔不到」的證明測項用）；正式探針一律 True（15 層）。"""
    p = NetProbe()
    real_req = requests.sessions.Session.request
    real_open = urllib.request.urlopen
    real_conn = http.client.HTTPConnection.connect
    real_gai = socket.getaddrinfo
    real_send = requests.sessions.Session.send
    real_adapter_send = requests.adapters.HTTPAdapter.send
    real_pool_urlopen = urllib3.connectionpool.HTTPConnectionPool.urlopen
    real_u3_connect = urllib3.connection.HTTPConnection.connect

    def spy_req(self, method, url, *a, **k):
        if _is_ai(url):
            p.hit(f"requests→{url}")
            raise requests.exceptions.ConnectionError("probe")
        return real_req(self, method, url, *a, **k)

    def spy_open(url, *a, **k):
        u = getattr(url, "full_url", url)
        if _is_ai(u):
            p.hit(f"urlopen→{u}")
            raise OSError("probe")
        return real_open(url, *a, **k)

    def spy_conn(self, *a, **k):
        if _is_ai(self.host):
            p.hit(f"http.client→{self.host}")
            raise OSError("probe")
        return real_conn(self, *a, **k)

    def spy_gai(host, *a, **k):
        if _is_ai(host):
            p.hit(f"getaddrinfo→{host}")
            raise socket.gaierror("probe")
        return real_gai(host, *a, **k)

    def spy_send(self, request, *a, **k):
        if _is_ai(request.url):
            p.hit(f"Session.send→{request.url}")
            raise requests.exceptions.ConnectionError("probe")
        return real_send(self, request, *a, **k)

    def spy_adapter_send(self, request, *a, **k):
        if _is_ai(request.url):
            p.hit(f"HTTPAdapter.send→{request.url}")
            raise requests.exceptions.ConnectionError("probe")
        return real_adapter_send(self, request, *a, **k)

    def spy_pool_urlopen(self, method, url, *a, **k):
        if _is_ai(self.host):
            p.hit(f"urllib3.urlopen→{self.host}")
            raise OSError("probe")
        return real_pool_urlopen(self, method, url, *a, **k)

    def spy_u3_connect(self, *a, **k):
        if _is_ai(self.host):
            p.hit(f"urllib3.connect→{self.host}")
            raise OSError("probe")
        return real_u3_connect(self, *a, **k)

    monkeypatch.setattr(requests.sessions.Session, "request", spy_req)
    monkeypatch.setattr(requests.sessions.Session, "send", spy_send)
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", spy_adapter_send)
    monkeypatch.setattr(urllib3.connectionpool.HTTPConnectionPool, "urlopen", spy_pool_urlopen)
    monkeypatch.setattr(urllib3.connection.HTTPConnection, "connect", spy_u3_connect)
    monkeypatch.setattr(urllib.request, "urlopen", spy_open)
    monkeypatch.setattr(http.client.HTTPConnection, "connect", spy_conn)
    monkeypatch.setattr(socket, "getaddrinfo", spy_gai)
    if with_gap5_layers:
        _install_gap5_layers(monkeypatch, p)
    return p


def _install_gap5_layers(monkeypatch, p: NetProbe) -> None:
    """W-PROD-R7-ZEROAI-PROBE-GAP5 新增 7 層（對 AI 主機計數並擋下；非 AI 主機原樣放行）。"""
    import urllib3.poolmanager
    real_pm_urlopen = urllib3.poolmanager.PoolManager.urlopen
    real_https_connect = urllib3.connection.HTTPSConnection.connect
    real_opener_open = urllib.request.OpenerDirector.open
    real_sock_connect = socket.socket.connect
    real_sock_connect_ex = socket.socket.connect_ex
    real_ghbn = socket.gethostbyname
    real_ghbn_ex = socket.gethostbyname_ex

    def spy_pm_urlopen(self, method, url, *a, **k):
        if _is_ai(url):
            p.hit(f"PoolManager.urlopen→{url}")
            raise OSError("probe")
        return real_pm_urlopen(self, method, url, *a, **k)

    def spy_https_connect(self, *a, **k):
        if _is_ai(self.host):
            p.hit(f"urllib3.https.connect→{self.host}")
            raise OSError("probe")
        return real_https_connect(self, *a, **k)

    def spy_opener_open(self, fullurl, *a, **k):
        u = getattr(fullurl, "full_url", fullurl)
        if _is_ai(u):
            p.hit(f"OpenerDirector.open→{u}")
            raise OSError("probe")
        return real_opener_open(self, fullurl, *a, **k)

    def spy_sock_connect(self, address):
        if isinstance(address, tuple) and address and _is_ai(address[0]):
            p.hit(f"socket.connect→{address[0]}")
            raise OSError("probe")
        return real_sock_connect(self, address)

    def spy_sock_connect_ex(self, address):
        if isinstance(address, tuple) and address and _is_ai(address[0]):
            p.hit(f"socket.connect_ex→{address[0]}")
            raise OSError("probe")
        return real_sock_connect_ex(self, address)

    def spy_ghbn(host):
        if _is_ai(host):
            p.hit(f"gethostbyname→{host}")
            raise socket.gaierror("probe")
        return real_ghbn(host)

    def spy_ghbn_ex(host):
        if _is_ai(host):
            p.hit(f"gethostbyname_ex→{host}")
            raise socket.gaierror("probe")
        return real_ghbn_ex(host)

    monkeypatch.setattr(urllib3.poolmanager.PoolManager, "urlopen", spy_pm_urlopen)
    monkeypatch.setattr(urllib3.connection.HTTPSConnection, "connect", spy_https_connect)
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", spy_opener_open)
    monkeypatch.setattr(socket.socket, "connect", spy_sock_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", spy_sock_connect_ex)
    monkeypatch.setattr(socket, "gethostbyname", spy_ghbn)
    monkeypatch.setattr(socket, "gethostbyname_ex", spy_ghbn_ex)


@pytest.fixture
def netprobe(monkeypatch) -> NetProbe:
    return _build_netprobe(monkeypatch, with_gap5_layers=True)


def assert_zero_net(p: NetProbe, c: Counter, where: str) -> None:
    assert p.total == 0, f"{where}：網路層出現對外 AI 呼叫 {p.events}"
    assert c.n == 0, f"{where}：OneBrain／LLM 入口被呼叫 {c.who}"


def _nonai_buttons(at):
    return [b for b in at.button if "onebrain" not in str(getattr(b, "key", "") or "").lower() and "onebrain" not in str(b.label).lower()]


def _real_at(world, page=P4_MARKET, mode=MODE_CURATED) -> AppTest:        # noqa: F811
    for s in ("0050", "2330", "0056"):
        put(world, f"{s}.csv")
    _real_feed(world.monkeypatch)
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.session_state["ui2_page"] = page
    at.session_state["ui2_target_mode"] = mode
    return at


def _ok(at, where, p, c, steps):
    assert not at.exception, (where, at.exception)
    assert_zero_net(p, c, where)
    steps.append(where)


def _run_r7_s6_flow(world, counter, netprobe) -> list[str]:        # noqa: F811
    """R7 §6 逐項操作主流程（可重用）：每步後以 `_ok` 斷言網路層與五入口皆零呼叫；回傳步驟清單。

    #1407／#1425／R7 §6「瀏覽／翻頁／跨頁跳轉／搜尋不自動呼叫」逐項（Real 固定輸入、零網路）：
    ①初次載入 ②五頁導覽切換（ui2_page 五值，經真 radio 與 session_state 兩種）③同頁翻頁：日K期間 radio 20／60、
    標的模式 curated↔lookup、暗色切換、導覽收合、逐一展開 expander 無法於 AppTest 觸發（NV）④跨頁往返 ⑤搜尋輸入／查詢／連續多檔／重複查同檔
    ⑥逐一點擊現有非 OneBrain 按鈕。"""
    steps: list[str] = []
    at = _real_at(world)
    at.run(timeout=60)
    _ok(at, "初次載入", netprobe, counter, steps)
    for pg in (P4_MARKET, P4_TARGET, P4_HOLD, P4_ME, P4_DATA, P4_MARKET):          # 跨頁往返
        at.session_state["ui2_page"] = pg
        at.run(timeout=60)
        _ok(at, f"session切頁:{pg}", netprobe, counter, steps)
    nav = [r for r in at.radio if r.key == "ui2_page"][0]
    for opt in nav.options:                                                         # 真 radio 操作
        [r for r in at.radio if r.key == "ui2_page"][0].set_value(opt).run(timeout=60)
        _ok(at, f"radio切頁:{opt}", netprobe, counter, steps)
    at.session_state["ui2_page"] = P4_MARKET
    at.run(timeout=60)
    for d in (60, 20):                                                              # 同頁翻頁：日K期間
        rs = [r for r in at.radio if r.key == "ui2_kbar_days"]
        assert rs, "Real 日K期間 radio 不存在（防空轉）"
        rs[0].set_value(d).run(timeout=60)
        _ok(at, f"日K期間:{d}", netprobe, counter, steps)
    for key in ("ui2_dark", "ui2_nav_collapsed"):
        for v in (True, False):
            at.toggle(key=key).set_value(v).run(timeout=60)
            _ok(at, f"toggle:{key}={v}", netprobe, counter, steps)
    at.session_state["ui2_page"] = P4_TARGET
    for mode in (MODE_CURATED, MODE_LOOKUP, MODE_CURATED, MODE_LOOKUP):            # 同頁切換模式
        at.session_state["ui2_target_mode"] = mode
        at.run(timeout=60)
        _ok(at, f"模式:{mode}", netprobe, counter, steps)
    for sym in ("0050", "2330", "0056", "0050"):                                    # 搜尋／查詢／連續多檔／重複
        at.text_input(key="ui2_lookup_text").set_value(sym).run(timeout=60)
        _ok(at, f"搜尋輸入:{sym}", netprobe, counter, steps)
        at.selectbox(key="ui2_local_file").set_value(f"{sym}.csv")
        at.button[0].click().run(timeout=60)
        _ok(at, f"查詢:{sym}", netprobe, counter, steps)
    assert any(r.op == "query" for r in world.calls), "查詢沒走到本機查詢服務（防空轉）"
    at.session_state["ui2_page"] = P4_DATA                                          # 資料與設定頁（診斷按鈕只在使用者點才探測）
    at.run(timeout=60)
    _ok(at, "跨頁至資料與設定", netprobe, counter, steps)
    for pg in (P4_MARKET, P4_TARGET):                                               # 逐一點擊非 OneBrain 按鈕（現有手動動作，不得觸發 AI）
        at.session_state["ui2_page"] = pg
        at.run(timeout=60)
        for i in range(len(_nonai_buttons(at))):
            _nonai_buttons(at)[i].click().run(timeout=60)
            _ok(at, f"點擊按鈕:{pg}#{i}", netprobe, counter, steps)
    assert len(steps) >= 30, steps                                                  # 流程真的跑完（防空轉）
    return steps


def test_R7第6節_瀏覽翻頁跨頁搜尋全程網路層與五入口皆零呼叫(world, counter, netprobe):        # noqa: F811
    """R7 §6 主測試：呼叫可重用流程 `_run_r7_s6_flow`，每步後網路層與五入口計數皆須＝0。"""
    _run_r7_s6_flow(world, counter, netprobe)


_OLD8_LABELS = {          # 原 8 層：路由 → 該層記錄事件的前綴（R2：舊負控改為斷言「該層自己」的事件，否則被更底層順手攔到就不會轉紅）
    "requests": "requests→", "urlopen": "urlopen→", "http.client": "http.client→", "getaddrinfo": "getaddrinfo→",
    "Session.send": "Session.send→", "HTTPAdapter.send": "HTTPAdapter.send→", "urllib3.urlopen": "urllib3.urlopen→",
    "urllib3.connect": "urllib3.connect→",
}
_GAP5_LABELS = {          # 路由 → 該新層記錄事件的前綴
    "PoolManager.urlopen": "PoolManager.urlopen→", "urllib3.https.connect": "urllib3.https.connect→",
    "OpenerDirector.open": "OpenerDirector.open→", "socket.connect": "socket.connect→", "socket.connect_ex": "socket.connect_ex→",
    "gethostbyname": "gethostbyname→", "gethostbyname_ex": "gethostbyname_ex→",
}
_LAYER_LABELS = {**_OLD8_LABELS, **_GAP5_LABELS}      # 15 層（「五入口_post_gemini」是入口計數路由，不屬網路層）
_AI_HOST = "api.anthropic.com"


def _fire_gap_route(route: str) -> None:
    """四個「舊八層攔不到」的直呼面；結果例外（被探針擋下或離線）一律吞掉，只看探針事件。"""
    try:
        if route in ("socket.connect", "socket.connect_ex"):
            with socket.socket() as s:
                getattr(s, route.split(".")[1])((_AI_HOST, 443))
        elif route == "gethostbyname":
            socket.gethostbyname(_AI_HOST)
        elif route == "gethostbyname_ex":
            socket.gethostbyname_ex(_AI_HOST)
        else:
            raise AssertionError(route)
    except OSError:
        pass


@pytest.mark.parametrize("route", ["socket.connect", "socket.connect_ex", "gethostbyname", "gethostbyname_ex"])
def test_新層_舊八層確實攔不到而新層攔得到(monkeypatch, route):
    """缺口證明：只裝原 8 層時，這四個直呼面對 AI 主機**零事件**（缺口真實存在）；再疊上新層後，同一呼叫必被**新層**記到並擋下。
    ⛔ 全程不真連線、不真解析：先把最底層動作換成「離線」替身，兩組探針都疊在替身上方（舊八層不碰這些函式，所以放行到替身）。"""
    def _gai(*a, **k):
        raise socket.gaierror("offline")

    def _oserr(*a, **k):
        raise OSError("offline")

    monkeypatch.setattr(socket.socket, "connect", _oserr)
    monkeypatch.setattr(socket.socket, "connect_ex", lambda self, address: 111)
    monkeypatch.setattr(socket, "gethostbyname", _gai)
    monkeypatch.setattr(socket, "gethostbyname_ex", _gai)
    old = _build_netprobe(monkeypatch, with_gap5_layers=False)
    _fire_gap_route(route)
    assert old.events == [], f"舊八層竟然記到事件＝這不是缺口：{old.events}"
    full = NetProbe()
    _install_gap5_layers(monkeypatch, full)
    _fire_gap_route(route)
    assert any(e.startswith(_GAP5_LABELS[route]) for e in full.events), full.events


@pytest.mark.parametrize("route", ["requests", "urlopen", "http.client", "getaddrinfo", "五入口_post_gemini", "Session.send", "HTTPAdapter.send", "urllib3.urlopen", "urllib3.connect",
                                   "PoolManager.urlopen", "urllib3.https.connect", "OpenerDirector.open", "socket.connect", "socket.connect_ex",
                                   "gethostbyname", "gethostbyname_ex"])
def test_負控_自動AI呼叫掛進頁面切換流程網路層與入口計數必須轉紅(world, counter, netprobe, monkeypatch, route):      # noqa: F811
    """負控（真實流程）：把『對 AI 主機的呼叫』掛進查詢服務，經與探針相同的底層送出 → 同一斷言 `assert_zero_net` 必須 AssertionError。"""
    real = svc.run_local_lookup_with_research_evidence
    url = "https://generativelanguage.googleapis.com/v1/models/x:generateContent"

    def fire():
        try:
            if route == "requests":
                requests.post(url, json={}, timeout=1)
            elif route == "urlopen":
                urllib.request.urlopen(url, timeout=1)
            elif route == "http.client":
                http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=1).connect()
            elif route == "getaddrinfo":
                socket.getaddrinfo("api.anthropic.com", 443)
            elif route == "Session.send":
                requests.Session().send(requests.Request("POST", url).prepare(), timeout=1)
            elif route == "HTTPAdapter.send":
                requests.adapters.HTTPAdapter().send(requests.Request("POST", url).prepare(), timeout=1)
            elif route == "urllib3.urlopen":
                urllib3.connectionpool.HTTPConnectionPool("generativelanguage.googleapis.com").urlopen("POST", "/", retries=False)
            elif route == "urllib3.connect":
                urllib3.connection.HTTPConnection("generativelanguage.googleapis.com").connect()
            elif route == "PoolManager.urlopen":
                urllib3.PoolManager().urlopen("POST", url, retries=False)
            elif route == "urllib3.https.connect":
                urllib3.connection.HTTPSConnection("generativelanguage.googleapis.com").connect()
            elif route == "OpenerDirector.open":
                urllib.request.build_opener().open(url, timeout=1)
            elif route == "socket.connect":
                with socket.socket() as s:
                    s.connect(("api.anthropic.com", 443))
            elif route == "socket.connect_ex":
                with socket.socket() as s:
                    s.connect_ex(("api.anthropic.com", 443))
            elif route == "gethostbyname":
                socket.gethostbyname("api.anthropic.com")
            elif route == "gethostbyname_ex":
                socket.gethostbyname_ex("api.anthropic.com")
            else:
                AIF.post_gemini("k", "p")
        except (requests.exceptions.RequestException, OSError, urllib3.exceptions.HTTPError):
            pass

    def with_auto_call(request, **kw):
        fire()
        return real(request, **kw)

    monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", with_auto_call)
    at = _real_at(world, P4_TARGET, MODE_LOOKUP)
    at.run(timeout=60)
    at.text_input(key="ui2_lookup_text").set_value("0050")
    at.selectbox(key="ui2_local_file").set_value("0050.csv")
    at.button[0].click().run(timeout=60)
    assert netprobe.total + counter.n >= 1, "注入沒被偵測（負控空轉）"
    with pytest.raises(AssertionError):
        assert_zero_net(netprobe, counter, "負控")
    if route in _LAYER_LABELS:                    # 必須是**該層自己**記到事件（不是被更底層／別的層順手攔到）：每層各自有偵測力
        assert any(e.startswith(_LAYER_LABELS[route]) for e in netprobe.events), (route, netprobe.events)


@pytest.mark.parametrize("預載", [False, True], ids=["未預載SDK", "已預載SDK"])
def test_負控_AI_SDK模組被載入即轉紅(monkeypatch, 預載):
    """負控：AI SDK 在流程中被 import → NetProbe.total 非零。無任何條件略過路徑：
    以 monkeypatch 偽造『預載』（baseline 已含 anthropic）與『未預載』兩種環境；
    新載入者用不會與真實模組衝突的唯一鍵 `anthropic.__r7_probe__`（頂層名屬 AI_SDKS 家族、必不在 baseline），兩種環境皆必咬。"""
    import types
    if 預載:
        monkeypatch.setitem(sys.modules, "anthropic", types.ModuleType("anthropic"))
    p = NetProbe()
    assert ("anthropic" in p.sdk_before) is 預載, "預載情境與 baseline 不符（負控空轉）"
    assert "anthropic.__r7_probe__" not in p.sdk_before
    assert p.total == 0
    monkeypatch.setitem(sys.modules, "anthropic.__r7_probe__", types.ModuleType("anthropic.__r7_probe__"))
    assert p.total >= 1, "SDK 載入未被計數（負控空轉）"
    with pytest.raises(AssertionError, match="網路層出現對外 AI 呼叫"):
        assert_zero_net(p, Counter(), "sdk")


@pytest.mark.parametrize("name,counts", [
    ("google.auth.__r7_probe__", False), ("google.protobuf.__r7_probe__", False), ("google.__r7_probe__", False),
    ("httpx_like_but_other.__r7_probe__", False), ("openai_extras", False),
    ("google.genai.__r7_probe__", True), ("google.generativeai.__r7_probe__", True),
    ("httpx.__r7_probe__", True), ("openai.__r7_probe__", True),
    ("aiohttp", True), ("aiohttp.__r7_probe__", True), ("aiohttp_like_but_other.__r7_probe__", False),
], ids=lambda v: str(v))
def test_AI_SDK判定為完整模組名比對_非AI的google命名空間不誤紅(monkeypatch, name, counts):
    """O1 SHOULD：舊寫法只比頂層名，`google.auth` 等非 AI 套件被載入會誤紅。改成完整名／「名＋.」前綴後：
    非 AI 的 google.* 與名稱只是前綴相似的模組（`openai_extras`）不計；真 SDK（google.genai／google.generativeai／httpx／openai 及其子模組）仍計。
    （各案以唯一鍵 `…__r7_probe__` 注入，不與真實模組衝突；`openai_extras`、`httpx_like_but_other` 為不應計入的近名對照。）"""
    import types
    p = NetProbe()
    assert p.total == 0
    monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    assert (p.total >= 1) is counts, (name, p.total)


def test_已預載的AI_SDK子模組不算本次新載入(monkeypatch):
    """O1 SHOULD：同程序已載入 SDK（含子模組）時，baseline 吸收之，不誤紅；之後**新增**的才計。"""
    import types
    monkeypatch.setitem(sys.modules, "anthropic", types.ModuleType("anthropic"))
    monkeypatch.setitem(sys.modules, "anthropic.types", types.ModuleType("anthropic.types"))
    p = NetProbe()
    assert {"anthropic", "anthropic.types"} <= p.sdk_before and p.total == 0
    monkeypatch.setitem(sys.modules, "anthropic.lib", types.ModuleType("anthropic.lib"))
    assert p.total == 1


# ══════════════════════════════════════════════════════════════════
# ⑤(a)(c) 靜態守衛：產品路徑不得 import 網路層探針攔不到／未涵蓋的 HTTP 客戶端
# ══════════════════════════════════════════════════════════════════
#: 15 層探針攔不到（curl-cffi 走 C 層，INFERENCE，G1 R2 未實測）或只靠「載入偵測」守住（httpx／aiohttp）的 HTTP 客戶端。
#: 只要產品路徑（src／shared／app_ui2.py）不 import 它們，「15 層全攔＋SDK 載入偵測」的零 AI 結論才成立；
#: 日後有人引入就必須先回頭擴充探針（本測試轉紅是提醒，不是禁止）。
UNPROBED_HTTP_CLIENTS = ("curl_cffi", "httpx", "aiohttp")


def _imported_top_modules(source: str) -> set[str]:
    """AST 取出原始碼中所有 import／from-import 的頂層模組名（含函式內延遲 import；註解／字串不算）。"""
    import ast
    out: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            out.add(node.module.split(".")[0])
    return out


def _unprobed_client_imports(paths: list[Path]) -> list[str]:
    hits = []
    for f in paths:
        mods = _imported_top_modules(f.read_text(encoding="utf-8"))
        hits += [f"{f}:{m}" for m in sorted(mods & set(UNPROBED_HTTP_CLIENTS))]
    return hits


_ROOT = Path(__file__).resolve().parents[1]


def _product_py_files() -> list[Path]:
    files = [*sorted((_ROOT / "src").rglob("*.py")), *sorted((_ROOT / "shared").rglob("*.py")), _ROOT / "app_ui2.py"]
    return [f for f in files if f.is_file()]


def test_產品路徑不import未被網路層探針涵蓋的HTTP客戶端():
    files = _product_py_files()
    assert len(files) > 100, f"掃描範圍異常（只找到 {len(files)} 個檔）——守衛空轉"
    assert _unprobed_client_imports(files) == []


@pytest.mark.parametrize("line", ["import curl_cffi", "import curl_cffi.requests as cr", "from curl_cffi import requests",
                                  "import httpx", "from httpx import Client", "import aiohttp",
                                  "def f():\n    import aiohttp"], ids=lambda v: v.replace("\n", "|"))
def test_負控_靜態守衛抓得到各種import寫法(tmp_path, line):
    f = tmp_path / "probe.py"
    f.write_text(line + "\n", encoding="utf-8")
    assert _unprobed_client_imports([f]), line


@pytest.mark.parametrize("line", ["# import curl_cffi", 's = "import httpx"', '"""from aiohttp import x"""', "import requests",
                                  "import curl_cffi_like"], ids=lambda v: v)
def test_靜態守衛不誤判註解字串與近名(tmp_path, line):
    f = tmp_path / "ok.py"
    f.write_text(line + "\n", encoding="utf-8")
    assert _unprobed_client_imports([f]) == [], line


# ══════════════════════════════════════════════════════════════════
# ⑥ 可重跑的渲染路徑突變：不改 src 檔，monkeypatch 在 UI2 實際渲染函式外包一層「先對 AI 主機 requests.post 一次」
# ══════════════════════════════════════════════════════════════════
_AI_URL = "https://generativelanguage.googleapis.com/v1/models/x:generateContent"


def _wrap_with_ai_post(orig, fired: list):
    def wrapper(*a, **k):
        fired.append(1)
        try:
            requests.post(_AI_URL, json={}, timeout=1)
        except (requests.exceptions.RequestException, OSError):
            pass
        return orig(*a, **k)
    return wrapper


def _mut_render_nav(mp, fired):
    mp.setattr(SHELL, "_render_nav", _wrap_with_ai_post(SHELL._render_nav, fired))


def _mut_market_view(mp, fired):
    mp.setitem(VIEWS, P4_MARKET, _wrap_with_ai_post(VIEWS[P4_MARKET], fired))


def _mut_target_lookup(mp, fired):
    mp.setattr(SHELL, "render_with_local_lookup", _wrap_with_ai_post(SHELL.render_with_local_lookup, fired))


@pytest.mark.parametrize("mutate", [_mut_render_nav, _mut_market_view, _mut_target_lookup],
                         ids=["shell._render_nav", "views.market.render", "shell.render_with_local_lookup"])
def test_突變_UI2渲染路徑注入AI呼叫R7第6節主流程必須轉紅(world, counter, netprobe, monkeypatch, mutate):      # noqa: F811
    """可重跑突變（取代手動突變）：不改 src，在 UI2 實際渲染函式外包一層對 AI 主機的 requests.post，
    再跑 R7 §6 主流程 `_run_r7_s6_flow`，必須因網路層計數＞0 而 AssertionError（match 限定訊息，避免被 AppTest 例外誤判為轉紅）。"""
    fired: list = []
    mutate(monkeypatch, fired)
    with pytest.raises(AssertionError, match="網路層出現對外 AI 呼叫"):
        _run_r7_s6_flow(world, counter, netprobe)
    assert fired, "突變包裝沒被呼叫（突變空轉）"
    assert netprobe.events, "網路層未記錄到事件"

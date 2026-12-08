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
負控：② 對 `PAGE_LABELS` 以 monkeypatch 改一字後走真實渲染，斷言必須轉紅；④ 把計數替身掛進渲染路徑呼叫一次，斷言必須轉紅。
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.services.ai_fetcher as AIF
import src.services.macro_state_locker as MSL
import src.services.onebrain_shadow as SHADOW
import src.services.stock_local_lookup_service as svc
from shared.ui2_contract import pages as PAGES
from shared.ui2_contract.pages import MODE_LOOKUP, P4_DATA, P4_HOLD, P4_TARGET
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

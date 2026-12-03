"""【測試專用】用 FAKE 夾具驅動**真的** `src.ui2` 殼／views 的 harness（No-Fake R23.177：產品零假資料；夾具只在 tests/fixtures/）。

⛔ 這不是產品入口，也不是產品可達路徑：`src/**`、`shared/**`、`scripts/**`、`app.py`、`app_ui2.py` 不得 import／讀取本檔
（守衛 `tests/test_no_fake_in_product.py`）。產品殼 `src/ui2/shell/app.py::run()` 只有 Real 一條路徑，沒有 FAKE 分支、沒有開發面。

做法（與 `tests/ui2_viewport/degraded_launcher.py` 同一範式）：**不改產品檔**，在 launcher 啟動時把產品殼模組全域的
`read_real_snapshot`／`get_real_page_vm` 換成「由夾具產 VM」的版本，並把 `run` 包一層，在頁面內容之後畫出**測試用**場景／帳戶切換
（舊「開發面」的測試版；container key 仍為 `ui2_dev_surface` 供瀏覽器量測排除）。畫面仍由真 shell／真 VM／真 view 渲染。
"""
from __future__ import annotations

import contextlib
from pathlib import Path

#: launcher（`streamlit run` ／ `AppTest.from_file` 的目標）。
LAUNCHER = Path(__file__).with_name("ui2_fake_launcher.py")

KEY_SCENARIO = "ui2_scenario"
KEY_ACCOUNT = "ui2_account"
DEV_FLAG_PARAM = "ui2_dev"                   # 只對本 harness 有意義（產品殼不讀它）
KEY_DEV_SURFACE = "ui2_dev_surface"          # container key（`.st-key-ui2_dev_surface`；瀏覽器量測以它排除本區塊）
HARNESS_TITLE = "🧪 測試夾具 launcher（FAKE 夾具驅動；非產品內容）"

SCENARIO_LABELS = {
    "cold": "冷啟動（未載入）", "loaded": "已載入", "missing": "Missing（資料未取得／未備）",
    "stale": "Stale（過期）", "unavailable": "Unavailable（來源不可用）",
    "not_evaluated": "Not evaluated／無法判定（兩者不同態）",
}
ACCOUNT_LABELS = {
    "signed_in": "signed-in（已登入）", "signed_out": "signed-out（尚未登入）",
    "unavailable": "unavailable（Sheet 讀取失敗）",
}

_NO_MOBILE_NOTE = "<!--ui2-fixture:no-mobile-note-->"

_CSS = """<style>
.st-key-ui2_dev_surface{border:2px dashed currentColor;border-radius:8px;padding:8px 12px;margin:24px 0 8px 0;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:rgba(128,128,128,.08)}
.ui2-dev__head{font-weight:700;font-size:.85rem;margin:0 0 4px 0}
</style>"""


def render_fake_controls() -> None:
    """測試用場景／帳戶切換（舊開發面的測試版；沒有「資料來源」選項——本 harness 恆為夾具來源）。"""
    import streamlit as st

    from tests.fixtures.ui2_fake_contract import ACCOUNT_IDS, SCENARIO_IDS
    st.markdown(_CSS, unsafe_allow_html=True)
    with st.container(key=KEY_DEV_SURFACE):
        st.markdown(f'<div class="ui2-dev__head" data-ui2-dev="1">{HARNESS_TITLE}</div>', unsafe_allow_html=True)
        st.selectbox("場景", SCENARIO_IDS, key=KEY_SCENARIO, format_func=lambda s: SCENARIO_LABELS[s])
        st.selectbox("帳戶狀態（👤 我的頁，示意場景）", ACCOUNT_IDS, key=KEY_ACCOUNT,
                     format_func=lambda a: ACCOUNT_LABELS[a])


@contextlib.contextmanager
def installed(*, controls: bool = True):
    """把 FAKE 夾具接到**已載入的產品殼模組**上，離開時**一律還原**（AppTest 在 pytest 行程內執行 script：
    不還原會讓後續所有 Real 測試被污染）。`controls=False`＝不畫場景／帳戶切換（給純 `run()` 呼叫的測試腳本）。"""
    import streamlit as st

    import src.ui2.shell as shell_pkg
    import src.ui2.shell.app as shell
    from tests.fixtures.ui2_fake_contract import ACCOUNT_SIGNED_IN
    from tests.fixtures.ui2_preview_feed import DEFAULT_SCENARIO, get_preview_page_vm

    def _fake_vm(page_id, _snapshot, mode=None):
        ss = st.session_state
        ss.setdefault(KEY_SCENARIO, DEFAULT_SCENARIO)
        ss.setdefault(KEY_ACCOUNT, ACCOUNT_SIGNED_IN)
        return get_preview_page_vm(page_id, ss[KEY_SCENARIO], mode=mode, account=ss[KEY_ACCOUNT])

    # 夾具軸要維持**舊 FAKE 殼的外觀**（橫幅旁註＝FAKE 旁註、手機不畫 Real 註腳），這樣 FAKE 場景的版面量測（首屏餘裕等）仍有意義；
    # 這些差異過去由產品殼的 `vm.is_fake` 分支負責，現在殼沒有 FAKE 分支，改由 harness 在殼的呼叫點換掉（只在 launcher／測試內）。
    from tests.fixtures.ui2_fake_contract import PREVIEW_BANNER_NOTE
    orig_status_row = shell.top_status_row_html

    def _fake_status_row(banner_text, note, note_hidden_on_mobile=True):
        return orig_status_row(banner_text, PREVIEW_BANNER_NOTE if banner_text else "", note_hidden_on_mobile=False)

    class _StDropMobileNote:
        """代理 `shell.st`：吞掉『手機 Real 註腳』那一個 markdown（夾具軸原本就不畫它）；其餘一律透傳。"""
        def __getattr__(self, name):
            return getattr(st, name)

        def markdown(self, body, *a, **kw):
            if body == _NO_MOBILE_NOTE:
                return None
            return st.markdown(body, *a, **kw)

    from shared.ui2_contract.pages import P4_ME
    from tests.fixtures import ui2_fake_views as FV
    saved = (shell.read_real_snapshot, shell.get_real_page_vm, shell.run, shell_pkg.run,
             shell.top_status_row_html, shell.real_mobile_note_html, shell.st, shell.CSS, shell.VIEWS[P4_ME])
    orig_run = shell_pkg.run     # 取套件層（`app_ui2.py` 實際 import 的那個）：測試若在套件層放 spy，必須仍被呼叫到

    def run(*args, **kwargs):
        st.session_state.setdefault(KEY_SCENARIO, DEFAULT_SCENARIO)
        st.session_state.setdefault(KEY_ACCOUNT, ACCOUNT_SIGNED_IN)
        orig_run(*args, **kwargs)
        if controls and st.query_params.get(DEV_FLAG_PARAM) == "1":     # 舊開發面的測試版：同樣只在 `?ui2_dev=1` 才畫（測試 harness 專用；產品沒有）
            render_fake_controls()

    shell.read_real_snapshot = lambda **_kw: None        # 夾具來源：不讀任何真資料
    shell.get_real_page_vm = _fake_vm
    shell.run = run
    shell_pkg.run = run
    shell.top_status_row_html = _fake_status_row
    shell.real_mobile_note_html = lambda _text: _NO_MOBILE_NOTE
    shell.st = _StDropMobileNote()
    shell.CSS = shell.CSS.replace(FV.CSS_ANCHOR, FV.CSS_ANCHOR + FV.ACCOUNT_CSS, 1)       # FAKE 專用 `.ui2-account*` 規則（產品 CSS 已無）
    shell.VIEWS[P4_ME] = FV.render_me                                                        # FAKE 專用 👤 帳戶動作列（產品 me view 已無）
    try:
        yield
    finally:
        (shell.read_real_snapshot, shell.get_real_page_vm, shell.run, shell_pkg.run,
         shell.top_status_row_html, shell.real_mobile_note_html, shell.st, shell.CSS, shell.VIEWS[P4_ME]) = saved


def run_fake(*args, controls: bool = False, **kwargs) -> None:
    """（給 `AppTest.from_function` 的測試腳本）以 FAKE 夾具跑一次真殼 `run()`。"""
    import src.ui2.shell.app as shell
    with installed(controls=controls):
        shell.run(*args, **kwargs)

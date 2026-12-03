"""FAKE 夾具的專用 streamlit 入口（僅供證據截圖腳本／真瀏覽器 regression 使用；⛔ 不是產品入口，⛔ 產品碼不得 import 本檔）。

R23.177 No-Fake：產品端已無任何 FAKE 路徑。需要 FAKE 場景畫面時，本 launcher 在**測試行程**內把
`src.ui2.shell.app.read_real_snapshot`／`get_real_page_vm` 換成 FAKE 夾具（同 tests/fixtures/ui2/inject.py 的做法），再執行 `app_ui2.py`。
shell 的 `run()` 從模組全域查這兩個名稱，monkeypatch 在 streamlit 每次 rerun 皆有效（模組已快取）。
場景／帳戶由 query `fx_scenario`／`fx_account` 於**每次 rerun** 讀取（只有本 launcher 讀；產品端沒有這兩個參數）。
"""
import os
import runpy
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, _ROOT)
os.chdir(_ROOT)

import streamlit as st  # noqa: E402

import src.ui2.shell.app as _shell  # noqa: E402
from shared.ui2_contract.pages import ACCOUNT_SIGNED_IN  # noqa: E402
from src.services.ui2.preview_feed import DEFAULT_SCENARIO, get_preview_page_vm  # noqa: E402
from src.services.ui2.real_canonical import RealFeedSnapshot  # noqa: E402


def _read(days=None):
    return RealFeedSnapshot.of(None, "Exception", None, "Exception")     # 無事實；內容不會被夾具 VM 使用


def _vm(page_id, snap, *, mode=None):
    q = st.query_params
    return get_preview_page_vm(page_id, q.get("fx_scenario", DEFAULT_SCENARIO), mode=mode,
                               account=q.get("fx_account", ACCOUNT_SIGNED_IN))


_shell.read_real_snapshot = _read
_shell.get_real_page_vm = _vm
runpy.run_path(os.path.join(_ROOT, "app_ui2.py"), run_name="__main__")

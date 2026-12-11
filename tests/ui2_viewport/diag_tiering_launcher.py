"""🔌 連線診斷分級草稿（Q29(b)）真瀏覽器測試用的 streamlit 入口（僅供 `test_ui2_diag_tiering_browser.py`；⛔ 不是產品入口）。

在**不改 `app_ui2.py`／`src/ui2/**`** 的前提下：開啟 `DIAG_TIERING_DRAFT`、預設落在資料頁、注入**假的** `diag_check`
（零網路；NAS 兩列狀態由環境變數 `UI2_DIAG_FAKE_NAS` 指定 DiagStatus 名稱，外部三源固定 SUCCESS）。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("UI2_REPO_ROOT") or Path(__file__).resolve().parents[2])
sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from shared.ui2_contract import diag as D  # noqa: E402
from shared.ui2_contract.pages import P4_DATA  # noqa: E402
from src.ui2.shell import app as SHELL  # noqa: E402
from src.ui2.views import data as V  # noqa: E402

V.DIAG_TIERING_DRAFT = True
_NAS = D.DiagStatus[os.environ.get("UI2_DIAG_FAKE_NAS", "SUCCESS")]


def _fake_check() -> D.DiagReport:
    nas = D.ProbeResult(_NAS)
    ok = D.ProbeResult(D.DiagStatus.SUCCESS)
    return D.DiagReport(nas, nas, ok, ok, ok)


st.session_state.setdefault(SHELL.KEY_PAGE, P4_DATA)
SHELL.run(diag_check=_fake_check)

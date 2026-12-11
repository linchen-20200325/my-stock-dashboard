"""R7 §2 缺口空槽草稿（👤／💼）真瀏覽器測試用 streamlit 入口（僅供 `test_ui2_hold_me_skeleton_browser.py`；⛔ 不是產品入口）。
不改 `app_ui2.py`／`src/ui2/**`：只在本進程打開兩個草稿旗標；起始頁由環境變數 `UI2_SKEL_PAGE` 指定。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("UI2_REPO_ROOT") or Path(__file__).resolve().parents[2])
sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from src.ui2.shell import app as SHELL  # noqa: E402
from src.ui2.views import hold as H, market as K, me as M  # noqa: E402

H.HOLD_ME_SKELETON_DRAFT = True
M.HOLD_ME_SKELETON_DRAFT = True
K.MARKET_SKELETON_DRAFT = True
st.session_state.setdefault(SHELL.KEY_PAGE, os.environ["UI2_SKEL_PAGE"])
SHELL.run()

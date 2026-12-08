"""R7-RETURN-FILTER（#1438）真瀏覽器測試用 streamlit 入口（僅供 `tests/test_ui2_drawer_browser.py` 的 R7 區段使用；⛔ 不是產品入口）。

與 `holdings_operable_launcher.py` 不同：這裡**不替換**持股服務，而是包住**真的** `run_holdings_readonly`，
注入：有效 `section`（假設定）、無網路的 `transport`（任何請求都回 200 空字串；本檔零網路）、以及第一次 rerun 才種進 session 的
假 token＋已讀取結果。因此「登出」按鈕走的是產品的真 `on_logout → _discard_tokens → _drop_keep_state`。
⛔ 零網路、不讀 secrets；token／Sheet ID 都是字面假值，不是任何真實憑證或持股。

環境變數 `UI2_RK_MODE`（**只給測試做 negative control；產品路徑沒有此開關**）：
    （空）            不破壞
    logout_no_clear   把 `_drop_keep_state` 換成 no-op → 登出後保留鍵應「沒被清」（測試必須因此失敗）
    leak_url          每輪把 kbar 保留值寫進網址列 query → 「不得出現在網址列」判準必須因此失敗
    persist_reload    把保留值存進伺服器行程全域、新 session 時還原 → 「刷新後回預設」判準必須因此失敗
    drop_each_run     每輪都清保留鍵 → 「離開再返回後保留」判準必須因此失敗
檔名不以 `test_` 開頭、不在 `measure_viewport.source_files()` 內。
"""
from __future__ import annotations

import os
import runpy
import sys

#: 假設定（值皆為字面假值；Sheet ID 符合 `[A-Za-z0-9_-]{10,128}`、redirect 為 https）
FAKE_SECTION = {
    "enabled": "true", "client_id": "fake-client-id.example", "client_secret": "fake-secret-not-real",
    "redirect_uri": "https://example.invalid/", "owner_email": "owner@example.invalid", "sheet_id": "FAKE_SHEET_ID_0000",
}
KEEP_KEYS = ("ui2_ret_origin", "ui2_keep_kbar_days", "ui2_keep_target_mode", "ui2_keep_lookup_text")


class _NoNetTransport:
    """不連網：`send` 只回 200＋空字串（revoke 之類的盡力請求會被它吞掉）。"""

    def send(self, method, url, *, headers=None, form=None, timeout=None):
        from src.data.portfolio.sheet_readonly_client import HttpResponse
        return HttpResponse(200, "")


def _main() -> None:
    root = os.environ.get("UI2_REPO_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, root)
    os.chdir(root)
    mode = os.environ.get("UI2_RK_MODE", "")

    import streamlit as st
    from shared import sheet_readonly_oauth_policy as P
    from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState, HoldingsAuthView, HoldingsReadView
    from src.data.portfolio import sheet_readonly_client as C
    from src.services import ui2_holdings_readonly_service as S

    if mode == "logout_no_clear":
        S._drop_keep_state = lambda sess: None   # 冪等（重跑只是再設一次 no-op）
    # Streamlit 每個 rerun 都會重跑本檔：只在第一次保存「真」入口，之後沿用（否則會把 wrapper 再包一層）
    real = getattr(S, "_rk_real", None) or S.run_holdings_readonly
    S._rk_real = real

    def wrapped(**kwargs):
        sess = st.session_state
        if not sess.get("_rk_seeded"):
            sess["_rk_seeded"] = True
            sess[P.SESSION_KEY_TOKENS] = C.HoldingsReadonlyTokens("fake-access-token", 4102444800.0)   # 2100-01-01
            sess[S._KEY_READ] = HoldingsReadView(HoldingsAuthView(HoldingsAuthState.AUTHORIZED),
                                                 rows=(HoldingRowView("9001", 1.0, 10.0),), rows_seen=1,
                                                 read_at="2026-01-01T00:00:00+00:00")
        if mode == "drop_each_run":
            for k in KEEP_KEYS:
                sess.pop(k, None)
        if mode == "persist_reload":
            store = S.__dict__.setdefault("_rk_store", {})
            for k in KEEP_KEYS:
                if k in sess:
                    store[k] = sess[k]
                elif k in store:
                    sess[k] = store[k]
        if mode == "leak_url" and "ui2_keep_kbar_days" in sess:
            st.query_params["kd"] = str(sess["ui2_keep_kbar_days"])
        return real(section=FAKE_SECTION, transport=_NoNetTransport(), now=lambda: 1_800_000_000.0, **kwargs)

    S.run_holdings_readonly = wrapped
    runpy.run_path(os.path.join(root, "app_ui2.py"), run_name="__main__")


if __name__ == "__main__":
    _main()

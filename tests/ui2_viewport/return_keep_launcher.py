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
    keep_unsubmitted  關掉 st.form（輸入框改成一般 widget）並把輸入框當下值寫進保留鍵 → 「未提交文字不保留」判準必須因此失敗
    stale_result      `_forget_stale_query_on_entry` 換成 no-op → 返回後舊查詢結果自動重現，「結果不顯示舊值」判準必須因此失敗
    form_cb_error     在頁上放一個 form 內帶 on_change 的輸入框 → 頁面出現 StreamlitInvalidFormCallbackError，「無 form callback 錯誤」判準必須因此失敗
    stale_origin      每輪把 `ui2_ret_origin` 寫成頁 id 並在頁上放一個「← 返回」鈕 → M4「直接導覽後不留過期返回鈕／來源鍵」判準必須因此失敗
    autocall          每輪透過 transport 送一個外部請求 → 「零自動呼叫」計數判準必須因此失敗
    autoconnect       每輪對非 loopback IP 發 socket 連線 → 同上（socket.connect 層）
    autodns           每輪對**不存在的主機名**做 DNS 解析（離線自動請求死在 DNS 的情境）→ 同上（getaddrinfo 層；只數 connect 會漏）
    autorequests      每輪經 requests 打不存在主機名 → 同上（requests 層）
狀態快照（M4）：若設了 `UI2_RK_STATE_FILE`，每輪把四把保留鍵**當下存在的鍵與值**以 JSON 覆寫到該檔（只含四把具名鍵；不含任何其他 session 內容）。
零自動呼叫計數（M12）：若設了 `UI2_RK_COUNT_FILE`，launcher 會把「transport.send」與各網路層（getaddrinfo／socket connect／requests／urllib／http.client）對非 loopback 主機的呼叫各記一行到該檔
（只計數、不攔截；另每輪記一行 `run`＝腳本重跑次數；正常路徑除 `run` 外應為 0 行）。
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
        _count(f"transport.send {method}")
        return HttpResponse(200, "")


def _count(event: str) -> None:
    """把一個「外部呼叫」事件記進計數檔（沒設環境變數＝不記）。"""
    path = os.environ.get("UI2_RK_COUNT_FILE")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(event + "\n")


_LOCAL_HOSTS = ("127.0.0.1", "::1", "localhost", "0.0.0.0", "")


def _remote_host(target) -> "str | None":
    """connect 的 (host, port) 或 getaddrinfo／urlopen 的 host／url → 非 loopback 主機名（loopback／取不出＝None）。"""
    import urllib.parse
    host = target[0] if isinstance(target, tuple) and target else target
    if hasattr(host, "full_url"):
        host = host.full_url
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if not isinstance(host, str):
        return None
    if "://" in host:
        host = urllib.parse.urlsplit(host).hostname or ""
    return None if host in _LOCAL_HOSTS else host


def _write_state(sess) -> None:
    """把四把保留鍵目前存在的鍵與值寫進狀態檔（沒設環境變數＝不寫）。"""
    path = os.environ.get("UI2_RK_STATE_FILE")
    if path:
        import json
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({k: sess[k] for k in KEEP_KEYS if k in sess}, fh, ensure_ascii=False)


def _install_net_counter() -> None:
    """對**非 loopback** 主機的外部呼叫計數（只計數、不攔截；重跑只裝一次）。DNS 解析、socket 連線、requests／urllib／http.client
    各層都計：離線時請求死在 DNS（getaddrinfo）也要算一次——只數 connect 會讓「打不存在主機名」的自動請求被誤判為 0（假綠）。
    攔截層與 tests/test_ui2_r7_nav_names_and_zero_onebrain_runtime.py 的網路層探針同一組（另加 socket.connect／connect_ex）。"""
    import http.client
    import socket
    import urllib.request
    if getattr(socket, "_rk_counter_installed", False):
        return
    socket._rk_counter_installed = True

    def wrap(owner, name, label, pick):
        real = getattr(owner, name)

        def spy(*args, **kwargs):
            host = _remote_host(pick(args, kwargs))
            if host is not None:
                _count(f"{label} {host}")
            return real(*args, **kwargs)

        setattr(owner, name, spy)

    wrap(socket, "getaddrinfo", "socket.getaddrinfo", lambda a, k: a[0] if a else k.get("host"))
    wrap(socket.socket, "connect", "socket.connect", lambda a, k: a[1] if len(a) > 1 else None)
    wrap(socket.socket, "connect_ex", "socket.connect_ex", lambda a, k: a[1] if len(a) > 1 else None)
    wrap(urllib.request, "urlopen", "urllib.request.urlopen", lambda a, k: a[0] if a else k.get("url"))
    wrap(http.client.HTTPConnection, "connect", "http.client.connect", lambda a, k: getattr(a[0], "host", None))
    try:
        import requests.sessions as rs
        wrap(rs.Session, "request", "requests.Session.request", lambda a, k: a[2] if len(a) > 2 else k.get("url"))
        wrap(rs.Session, "send", "requests.Session.send", lambda a, k: getattr(a[1], "url", None) if len(a) > 1 else None)
    except ImportError:
        pass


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

    _install_net_counter()
    from src.ui2.views import target as TG
    if mode == "stale_result":
        TG._forget_stale_query_on_entry = lambda: None
    if mode == "keep_unsubmitted":
        import contextlib
        st.form = lambda *a, **k: contextlib.nullcontext()
        st.form_submit_button = st.button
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
        if mode == "keep_unsubmitted" and isinstance(sess.get("ui2_lookup_text"), str) and sess["ui2_lookup_text"]:
            sess["ui2_keep_lookup_text"] = sess["ui2_lookup_text"]
        if mode == "form_cb_error":
            try:   # 例外會中止腳本、頁面不再渲染；接住後以 st.exception 顯示（與 Streamlit 的錯誤元素同型），讓其餘頁面照常
                with st.form("rk_bad_form"):
                    st.text_input("rk_bad", key="rk_bad", on_change=lambda: None)
                    st.form_submit_button("rk_bad_submit")
            except Exception as exc:  # noqa: BLE001 — 這就是要被判準偵測到的 StreamlitInvalidFormCallbackError
                st.exception(exc)
        if mode == "autocall":
            _NoNetTransport().send("GET", "https://example.invalid/")
        if mode == "stale_origin":
            sess["ui2_ret_origin"] = "p4_market"
            st.button("← 返回", key="rk_stale_back")
        _write_state(sess)
        _count("run")                  # 每次腳本重跑記一行（測試用它確認「最後一輪確實跑過」，不靠固定等待或 UI 忙碌指示）
        import socket
        if mode == "autoconnect":     # 非 loopback IP：在 socket.connect 層計數
            try:
                socket.create_connection(("192.0.2.1", 9), timeout=0.2)
            except OSError:
                pass
        if mode == "autodns":         # 不存在的主機名：離線時死在 DNS，只有 getaddrinfo 層會計到
            try:
                socket.getaddrinfo("rk-nonexistent-host.invalid", 443)
            except OSError:
                pass
        if mode == "autorequests":    # 經 requests 打不存在主機名：Session.request 層計到
            try:
                import requests
                requests.get("https://rk-nonexistent-host.invalid/", timeout=0.2)
            except Exception:  # noqa: BLE001 — 只要「發出過」就夠；結果不重要
                pass
        if mode == "leak_url" and "ui2_keep_kbar_days" in sess:
            st.query_params["kd"] = str(sess["ui2_keep_kbar_days"])
        return real(section=FAKE_SECTION, transport=_NoNetTransport(), now=lambda: 1_800_000_000.0, **kwargs)

    S.run_holdings_readonly = wrapped
    runpy.run_path(os.path.join(root, "app_ui2.py"), run_name="__main__")


if __name__ == "__main__":
    _main()

"""個人持股唯讀接入 —— 殼層注入物（L0 契約；Phase 2）。

L3 `run_holdings_readonly()` 每個 rerun 回傳**一個** `HoldingsPanel`，由 L6 `app_ui2.py` 原樣交給殼的 `run(..., holdings=)`；
殼把 `read` 交給 L3 純 VM（`holdings_vm`），把整個 panel 交給兩個 view 畫按鈕。

⛔ 零 I/O、零 streamlit、不依賴 L1+、**沒有 token／secret 欄位**（型別層面放不進去）。
`login_url` 是授權網址（含一次性 CSRF nonce 與 client_id，**不含**任何 secret、不含擁有者 email、不含 Sheet ID）；
`on_reload`／`on_logout` 是 L3 閉包（只動 L3 私有 session key），L5 只把它們當 `on_click` 交給原生按鈕、⛔ 不呼叫、不讀 session。

不變量（`__post_init__` 強制）：
- 授權軸 `UNCONFIGURED`（旗標關／secret 缺／設定不合法）→ 三個動作欄位一律 None（⛔ 產生登入連結、⛔ 畫按鈕）；
- 已授權（`AUTHORIZED`）→ 沒有登入連結（已登入不再給登入鈕）；
- 沒有任何動作欄位（None）＝ view 不畫該按鈕。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from shared.ui2_contract.holdings_auth import HoldingsAuthState, HoldingsReadView


@dataclass(frozen=True)
class HoldingsPanel:
    read: HoldingsReadView
    login_url: "str | None" = None
    on_reload: "Callable[[], None] | None" = None
    on_logout: "Callable[[], None] | None" = None

    def __post_init__(self) -> None:
        if not isinstance(self.read, HoldingsReadView):
            raise TypeError("HoldingsPanel.read 必須是 HoldingsReadView")
        if self.login_url is not None and (not isinstance(self.login_url, str) or not self.login_url.startswith("https://")):
            raise ValueError("HoldingsPanel.login_url 必須是 https 網址或 None")
        for label, fn in (("on_reload", self.on_reload), ("on_logout", self.on_logout)):
            if fn is not None and not callable(fn):
                raise TypeError(f"HoldingsPanel.{label} 必須是 callable 或 None")
        state = self.read.auth.state
        if state is HoldingsAuthState.UNCONFIGURED and (
                self.login_url is not None or self.on_reload is not None or self.on_logout is not None):
            raise ValueError("UNCONFIGURED 態不得帶登入連結或任何動作（旗標關／secret 缺＝不畫任何東西）")
        if state is HoldingsAuthState.AUTHORIZED and self.login_url is not None:
            raise ValueError("AUTHORIZED 態不得帶登入連結")

    @property
    def configured(self) -> bool:
        return self.read.auth.state is not HoldingsAuthState.UNCONFIGURED

    @property
    def operable(self) -> bool:
        """功能實際可操作＝已設定，且畫面上真的有可按的入口（登入連結或重新讀取鈕）。

        只有此時，畫面才可拿掉與「可登入／可重新讀取」互相矛盾的「尚未開放」原因句；
        已設定但沒有任何入口（例：讀不到瀏覽器綁定值的 fail-closed 錯誤）＝不可操作，原狀態文字維持。
        （`on_logout` 單獨存在不算：登出不是讀取入口。）"""
        return self.configured and (self.login_url is not None or self.on_reload is not None)

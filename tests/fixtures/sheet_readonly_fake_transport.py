"""測試夾具：個人持股唯讀客戶端的**假 transport**與合成 token（⛔ 只准在 tests/；產品碼不得 import `tests.`）。

全部是測試內現編的合成值（`*.invalid` 網域、`SYNTHETIC_*` 字串）：沒有真帳號、沒有真 Sheet、沒有真 secrets、零網路。
`FakeTransport` 對「沒有事先劇本」的請求一律 `AssertionError`——所以「讀不到任何劇本」也代表「沒有多打任何請求」。
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import Any, Callable, Mapping

from src.data.portfolio.sheet_readonly_client import HttpResponse, HoldingsReadonlyConfig

SYNTH_CLIENT_ID = "synthetic-client-id.apps.invalid"
SYNTH_CLIENT_SECRET = "SYNTHETIC_CLIENT_SECRET_DO_NOT_USE"
SYNTH_REDIRECT_URI = "https://holdings-app.invalid/"
SYNTH_OWNER_EMAIL = "owner@example.invalid"
SYNTH_SHEET_ID = "SYNTHETIC_SHEET_ID_0123456789abcdef"
SYNTH_ACCESS_TOKEN = "SYNTHETIC_ACCESS_TOKEN_aaaaaaaaaaaa"
SYNTH_CODE = "SYNTHETIC_AUTH_CODE_bbbbbbbbbbbb"
SYNTH_NOW = 1_800_000_000.0

SECRETS_SECTION_OK = {
    "client_id": SYNTH_CLIENT_ID, "client_secret": SYNTH_CLIENT_SECRET, "redirect_uri": SYNTH_REDIRECT_URI,
    "owner_email": SYNTH_OWNER_EMAIL, "sheet_id": SYNTH_SHEET_ID, "enabled": True,
}

HEADER_ROW = ["name", "ticker", "lots", "avg_price", "updated_at"]


def make_config(**overrides: Any) -> HoldingsReadonlyConfig:
    base = dict(client_id=SYNTH_CLIENT_ID, client_secret=SYNTH_CLIENT_SECRET, redirect_uri=SYNTH_REDIRECT_URI,
                owner_email=SYNTH_OWNER_EMAIL, sheet_id=SYNTH_SHEET_ID)
    base.update(overrides)
    return HoldingsReadonlyConfig(**base)


def make_id_token(**claims: Any) -> str:
    """未簽章的合成 JWT（header／payload／空簽章）。claims 預設是「全部合格」；傳 `key=None` 代表**移除**該欄。"""
    payload: dict[str, Any] = {
        "iss": "https://accounts.google.com", "aud": SYNTH_CLIENT_ID, "email": SYNTH_OWNER_EMAIL,
        "email_verified": True, "exp": int(SYNTH_NOW) + 3600, "sub": "synthetic-sub-0001",
    }
    for key, value in claims.items():
        if value is None:
            payload.pop(key, None)
        else:
            payload[key] = value

    def b64(obj: Any) -> str:
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")

    return f"{b64({'alg': 'none'})}.{b64(payload)}."


def token_body(*, scope: str = "https://www.googleapis.com/auth/spreadsheets.readonly openid "
                               "https://www.googleapis.com/auth/userinfo.email",
               id_token: "str | None" = None, **extra: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"access_token": SYNTH_ACCESS_TOKEN, "expires_in": 3599, "token_type": "Bearer",
                            "scope": scope, "id_token": make_id_token() if id_token is None else id_token}
    for key, value in extra.items():
        if value is None:
            body.pop(key, None)
        else:
            body[key] = value
    return body


def ok(body: Any) -> HttpResponse:
    return HttpResponse(200, json.dumps(body))


@dataclass
class Call:
    method: str
    url: str
    headers: dict
    form: dict


class FakeTransport:
    """依 `(method, url 前綴)` 配劇本；劇本可為單一回應、回應 list（依序消耗）或 callable(call)->回應。"""

    def __init__(self) -> None:
        self.calls: list[Call] = []
        self._routes: list[tuple[str, str, Any]] = []

    def route(self, method: str, url_prefix: str, response: "HttpResponse | list | Callable[[Call], HttpResponse]") -> "FakeTransport":
        self._routes = self._routes + [(method, url_prefix, response)]
        return self

    def send(self, method: str, url: str, *, headers: "Mapping[str, str] | None" = None,
             form: "Mapping[str, str] | None" = None, timeout: float = 15.0) -> HttpResponse:
        call = Call(method, url, dict(headers or {}), dict(form or {}))
        self.calls = self.calls + [call]
        for m, prefix, response in self._routes:
            if m == method and url.startswith(prefix):
                if callable(response):
                    return response(call)
                if isinstance(response, list):
                    if not response:
                        raise AssertionError(f"劇本已用完：{method} {prefix}")
                    head, rest = response[0], response[1:]
                    response[:] = rest
                    if isinstance(head, BaseException):
                        raise head
                    return head
                return response
        raise AssertionError(f"沒有劇本的請求（假 transport 不連真網路）：{method} {url}")

    def urls(self, method: "str | None" = None) -> list[str]:
        return [c.url for c in self.calls if method is None or c.method == method]

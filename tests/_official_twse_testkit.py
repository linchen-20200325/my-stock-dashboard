"""tests/_official_twse_testkit.py — P1 S1（官方 FMTQIK 取得→存檔→讀取）測試共用工具。

⚠️ **零真實網路**：所有取數都走假 transport；`block_network`（autouse，於各測試檔 import）把 socket 層全攔，任何真連線嘗試＝測試紅。
⚠️ **測試資料全為假造**（遠期的合成日期與整數樣的合成數值）；不含、也不得貼入任何真實官方回應。
"""
from __future__ import annotations

import json
import socket
from datetime import datetime, timezone

import pytest

from shared.fail_cooldown import FailCooldown
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK
from src.data.stock.twse_openapi_client import fetch_endpoint

#: 假造的「現在」：台北 2030-03-05（週二）18:00，已過 17:00。
NOW_UTC = datetime(2030, 3, 5, 10, 0, tzinfo=timezone.utc)
#: 同一台北日的其他時刻／其他日（皆為假造）。
NOW_BEFORE_1700_UTC = datetime(2030, 3, 5, 8, 59, tzinfo=timezone.utc)      # 台北 16:59
NOW_AT_1700_UTC = datetime(2030, 3, 5, 9, 0, tzinfo=timezone.utc)           # 台北 17:00
NOW_SATURDAY_UTC = datetime(2030, 3, 2, 10, 0, tzinfo=timezone.utc)         # 台北 2030-03-02（週六）18:00
NOW_NEXT_DAY_UTC = datetime(2030, 3, 6, 10, 0, tzinfo=timezone.utc)         # 台北 2030-03-06（週三）18:00


def row(roc_date: str, *, vol="1000", value="2000", trans="30", taiex="40000.5", change="10.25") -> dict:
    return {"Date": roc_date, "TradeVolume": vol, "TradeValue": value, "Transaction": trans, "TAIEX": taiex, "Change": change}


def body_of(rows: list[dict]) -> bytes:
    return json.dumps(rows, ensure_ascii=False).encode("utf-8")


#: 預設合成回應：兩個連續平日（民國 119 年＝西元 2030）。
DEFAULT_ROWS = [row("1190304"), row("1190305", taiex="40010.75", change="10.25")]
DEFAULT_BODY = body_of(DEFAULT_ROWS)


class FakeResponse:
    def __init__(self, status: int, body: bytes, content_type: str = "application/json"):
        self.status_code = status
        self.headers = {"Content-Type": content_type, "Content-Length": str(len(body))}
        self._body = body
        self.closed = False

    def iter_content(self, chunk_size: int = 8192):
        for i in range(0, len(self._body), chunk_size):
            yield self._body[i:i + chunk_size]

    def close(self) -> None:
        self.closed = True


class FakeTransport:
    """假 transport：記錄呼叫次數（＝實際 GET 次數）。`script` 是依序回傳的 (status, body) 或要丟的例外。"""

    def __init__(self, status: int = 200, body: bytes = DEFAULT_BODY, content_type: str = "application/json"):
        self.status, self.body, self.content_type = status, body, content_type
        self.calls: list[str] = []

    def __call__(self, url, *, headers, timeout):
        self.calls.append(url)
        return FakeResponse(self.status, self.body, self.content_type)

    @property
    def gets(self) -> int:
        return len(self.calls)


class RaisingTransport(FakeTransport):
    def __call__(self, url, *, headers, timeout):
        self.calls.append(url)
        raise OSError("connection reset (fake)")


def client_fetch(transport, *, now_utc: datetime = NOW_UTC):
    """用**真的 L1 client**（假 transport、獨立冷卻狀態）包成 producer 的 `fetch` 注入點。"""
    cooldown = FailCooldown()

    def _fetch(endpoint_id):
        return fetch_endpoint(endpoint_id, transport=transport, now_utc=now_utc, cooldown=cooldown)
    return _fetch


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    """socket 層全攔：任何真連線／DNS 解析嘗試都會讓測試失敗。"""
    def _boom(*a, **k):
        raise AssertionError("real network access attempted in a test")
    monkeypatch.setattr(socket.socket, "connect", _boom)
    monkeypatch.setattr(socket.socket, "connect_ex", _boom)
    monkeypatch.setattr(socket, "create_connection", _boom)
    monkeypatch.setattr(socket, "getaddrinfo", _boom)
    monkeypatch.setattr(socket, "gethostbyname", _boom)
    yield


# ── 突變測試工具 ───────────────────────────────────────────────────────
import sys as _sys
import types as _types
from pathlib import Path as _Path

REPO_ROOT = _Path(__file__).resolve().parent.parent


def load_mutant(rel: str, old: str, new: str, *, name: str = "official_mutant"):
    """讀 production 檔原始碼、把 `old` 換成 `new`（錨點必須存在）、在乾淨的模組命名空間執行並回傳該模組。
    只用於「拿掉防線，測試必須轉紅」的突變驗證；不改任何真檔。"""
    path = REPO_ROOT / rel
    src = path.read_text(encoding="utf-8")
    assert src.count(old) >= 1, (rel, "突變錨點已不存在", old)
    mutated = src.replace(old, new, 1)
    assert mutated != src
    mod = _types.ModuleType(name)
    mod.__file__ = str(path)
    _sys.modules[name] = mod           # dataclass 解析 `from __future__ import annotations` 需要模組登記在 sys.modules
    try:
        exec(compile(mutated, str(path), "exec"), mod.__dict__)
    except BaseException:
        _sys.modules.pop(name, None)
        raise
    return mod


def drop_mutant(name: str = "official_mutant") -> None:
    _sys.modules.pop(name, None)


@pytest.fixture(autouse=True)
def isolate_default_cache_dir(monkeypatch, tmp_path_factory):
    """任何忘了注入 cache_dir 的呼叫都會落到這個拋棄式目錄，而不是 repo 的 data_cache/official/；
    同日 claim 檔也改放拋棄式目錄（否則跨次測試殘留在系統暫存目錄的 claim 檔會讓同一路徑、同一假造日的測試誤判為「已被認領」）。"""
    import src.data.stock.official_cache_store as store
    monkeypatch.setattr(store, "DEFAULT_CACHE_DIR", tmp_path_factory.mktemp("default_official_cache"))
    monkeypatch.setattr(store, "CLAIM_DIR", tmp_path_factory.mktemp("official_claims"))
    yield

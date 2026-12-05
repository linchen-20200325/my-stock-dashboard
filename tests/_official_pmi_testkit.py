"""tests/_official_pmi_testkit.py — 6100 PMI（解析→存檔→讀取）測試共用工具。

⚠️ **零真實網路**：全部走假 bytes／假 transport；`block_network`（autouse，於各測試檔 import）把 socket 層全攔，任何真連線嘗試＝測試紅。
⚠️ **測試資料全為假造**（遠期的合成月份與合成數值）；不含、也不得貼入任何真實官方回應。
"""
from __future__ import annotations

import socket
import sys as _sys
import types as _types
from datetime import date, datetime, timezone
from pathlib import Path as _Path

import pytest

#: 假造的「現在」：台北 2030-03-05（週二）18:00。
NOW_UTC = datetime(2030, 3, 5, 10, 0, tzinfo=timezone.utc)
TODAY = date(2030, 3, 5)
NOW_NEXT_DAY_UTC = datetime(2030, 3, 6, 10, 0, tzinfo=timezone.utc)
TODAY_NEXT = date(2030, 3, 6)

REPO_ROOT = _Path(__file__).resolve().parent.parent

DEFAULT_ROWS = (("203001", "51.2", "-"), ("203002", "52.4", "48.1"))


def csv_body(rows=DEFAULT_ROWS, *, header: str = "Date,PMI,NMI", eol: str = "\n", bom: bool = False, trailing: bool = True) -> bytes:
    """組一份合成的 6100 形狀 CSV 位元組。"""
    lines = [header] + [",".join(r) for r in rows]
    text = eol.join(lines) + (eol if trailing else "")
    return ((b"\xef\xbb\xbf") if bom else b"") + text.encode("utf-8")


#: 預設合成資料（兩個月；最新 2030-02）。
DEFAULT_BODY = csv_body()
#: 較新的一份（多一個月；最新 2030-03，≤ 台北今天 2030-03-05）。
NEWER_BODY = csv_body(DEFAULT_ROWS + (("203003", "53.6", "-"),))
#: 較舊的一份（少一個月）。
OLDER_BODY = csv_body(DEFAULT_ROWS[:1])


class CountingTransport:
    """假 transport：記錄呼叫次數（＝實際取得次數）。回傳 `(bytes, source_description)`。"""

    def __init__(self, body: bytes = DEFAULT_BODY, source: str = "fake-transport"):
        self.body, self.source = body, source
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return self.body, self.source


class RaisingTransport(CountingTransport):
    def __call__(self):
        self.calls += 1
        raise OSError("connection reset (fake)")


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


@pytest.fixture(autouse=True)
def isolate_default_dirs(monkeypatch, tmp_path_factory):
    """任何忘了注入 cache_dir 的呼叫都落到拋棄式目錄；claim 檔也改放拋棄式目錄（兩個資料集的 store 都隔離）。"""
    import src.data.macro.official_pmi_store as pmi_store
    import src.data.stock.official_cache_store as twse_store
    monkeypatch.setattr(pmi_store, "DEFAULT_CACHE_DIR", tmp_path_factory.mktemp("default_pmi_cache"))
    monkeypatch.setattr(pmi_store, "CLAIM_DIR", tmp_path_factory.mktemp("pmi_claims"))
    monkeypatch.setattr(twse_store, "DEFAULT_CACHE_DIR", tmp_path_factory.mktemp("default_official_cache"))
    monkeypatch.setattr(twse_store, "CLAIM_DIR", tmp_path_factory.mktemp("official_claims"))
    yield


# ── 突變測試工具：讀 production 原始碼、換掉一個錨點、在乾淨模組命名空間執行 ─────────────────────
def load_mutant(rel: str, old: str, new: str, *, name: str = "official_pmi_mutant"):
    """只用於「拿掉防線，測試必須轉紅」的突變驗證；不改任何真檔。"""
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


def drop_mutant(name: str = "official_pmi_mutant") -> None:
    _sys.modules.pop(name, None)

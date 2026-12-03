"""測試專用：在**測試行程內**把 UI2 殼的 Real 取數點換成 FAKE 場景夾具，讓既有 AppTest／直接呼叫測試仍能驗證 view／VM 契約。

⛔ 只能在測試載入；產品碼不得 import 本檔或 `tests.*`（`tests/test_no_fake_in_product_guard.py`）。
原理：`src.ui2.shell.app.run()` 從模組全域查 `read_real_snapshot`／`get_real_page_vm`；AppTest 與被測腳本同行程，
monkeypatch 模組屬性即在每次 rerun 生效（產品端沒有任何 FAKE 分支或開關）。
場景／帳戶以 `FakeFeed.set(...)` 切換（取代已移除的開發面 selectbox）。
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass

import pytest

from shared.ui2_contract.pages import ACCOUNT_SIGNED_IN
from src.services.ui2.preview_feed import DEFAULT_SCENARIO, get_preview_page_vm
from src.services.ui2.real_canonical import RealFeedSnapshot


@dataclass
class FakeFeed:
    scenario: str = DEFAULT_SCENARIO
    account: str = ACCOUNT_SIGNED_IN
    reads: int = 0

    def set(self, scenario: str | None = None, account: str | None = None) -> "FakeFeed":
        if scenario is not None:
            self.scenario = scenario
        if account is not None:
            self.account = account
        return self

    # 取代 `src.ui2.shell.app.read_real_snapshot`：不做任何 I/O，回傳一份無事實的 snapshot（內容不會被使用）。
    def read(self, days: int | None = None) -> RealFeedSnapshot:
        self.reads += 1
        return RealFeedSnapshot.of(None, "Exception", None, "Exception")

    # 取代 `src.ui2.shell.app.get_real_page_vm`：回傳 FAKE 場景 VM（與舊產品 FAKE 分支同一呼叫）。
    def page_vm(self, page_id, snap, *, mode=None):
        return get_preview_page_vm(page_id, self.scenario, mode=mode, account=self.account)

    def install(self, mp: "pytest.MonkeyPatch") -> "FakeFeed":
        import src.ui2.shell.app as shell
        mp.setattr(shell, "read_real_snapshot", self.read)
        mp.setattr(shell, "get_real_page_vm", self.page_vm)
        return self


def install_fake_feed(monkeypatch: "pytest.MonkeyPatch", scenario: str = DEFAULT_SCENARIO,
                      account: str = ACCOUNT_SIGNED_IN) -> FakeFeed:
    return FakeFeed(scenario, account).install(monkeypatch)


@contextlib.contextmanager
def fake_feed(scenario: str = DEFAULT_SCENARIO, account: str = ACCOUNT_SIGNED_IN):
    """module／session scope fixture 用（沒有函式級 monkeypatch 時）。"""
    with pytest.MonkeyPatch.context() as mp:
        yield install_fake_feed(mp, scenario, account)


def set_scenario(at, ff: FakeFeed, scenario: str, account: str | None = None, timeout: int = 60):
    """取代 `at.selectbox(key="ui2_scenario").set_value(...).run()`。"""
    ff.set(scenario, account)
    return at.run(timeout=timeout)


# ── 免逐一傳遞 monkeypatch 的便利層（供含大量 `_app(...)` helper 的測試檔；以 autouse fixture 綁定當前測試的 monkeypatch）──
_BOUND: "pytest.MonkeyPatch | None" = None


@pytest.fixture(autouse=True)
def bound_monkeypatch(monkeypatch):
    """autouse：把當前測試的 monkeypatch 綁到本模組，讓 helper 內的 `use_fake(...)` 能在測試結束時自動還原。
    使用方式：`from tests.fixtures.ui2.inject import bound_monkeypatch, use_fake  # noqa: F401`。"""
    global _BOUND
    _BOUND = monkeypatch
    yield monkeypatch
    _BOUND = None


def use_fake(scenario: str = DEFAULT_SCENARIO, account: str = ACCOUNT_SIGNED_IN) -> FakeFeed:
    """在當前測試內注入 FAKE 夾具（取代舊的 `session_state["ui2_feed"]="fake"`＋`["ui2_scenario"]=...`）。"""
    assert _BOUND is not None, "需先 import 並啟用 `bound_monkeypatch` autouse fixture"
    return install_fake_feed(_BOUND, scenario, account)

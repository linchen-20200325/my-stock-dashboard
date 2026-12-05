"""💼 持股頁「operable（已授權、有列）」量測用的 streamlit 入口（僅供 `holdings_operable_shots.py` 使用；⛔ 不是產品入口、不是測試）。

為何需要它
    產品入口 `app_ui2.py` 末段是 `run(..., holdings=run_holdings_readonly())`，而 `run_holdings_readonly` 預設旗標關＝「未設定」panel，
    正式量測（`measure_viewport.py`）因此量不到 operable（已授權＋有列）的持股版面。本檔在**不改 `app_ui2.py`／`src/ui2/**`／
    `measure_viewport.py`** 的前提下，於 `runpy` 執行 `app_ui2.py` 之前，把 `src.services.ui2_holdings_readonly_service` 以一個只有
    `run_holdings_readonly` 的**替身模組**預先放進 `sys.modules`；`app_ui2.py` 的 `from ... import run_holdings_readonly` 就會拿到替身，
    回傳**合成** `HoldingsPanel`（AUTHORIZED、N 列、重新讀取／登出為 no-op）。畫面仍由真 shell／真 VM／真 view 產生。

⛔ 零網路、不讀 secrets、不 import 任何 fetcher／OAuth／真 L3 持股服務（真模組根本不會被載入，旗標與 secret 判斷因此不參與）。
⛔ 資料是合成的：代號為虛構 9001…、數量與均價為固定公式產生的假數字，**不是**任何真實持股。

環境變數
    UI2_HOLD_FIXTURE_ROWS  合成列數 N（整數 0…99；預設 6；N=0 即「已授權、0 列」）
    UI2_REPO_ROOT          要啟動的 checkout 根（預設為本檔所在 repo；供對 base worktree 跑同一組態）

檔名不以 `test_` 開頭、不在 `measure_viewport.source_files()` 內，不影響 DEC-137 JSON 的 `source_hash`。
本檔頂層只用標準函式庫；`build_fixture_panel`／`build_fixture_rows` 為純函式，可被測試直接 import（測試不需啟動 streamlit）。
"""
from __future__ import annotations

import os
import runpy
import sys
import types

MAX_ROWS = 99                      # 代號 9001…9099（虛構）；上限 99 讓代號不超出 90xx 區間
DEFAULT_ROWS = 6
FIXTURE_NOTE = "合成持股，非真實資料"
#: 固定的假讀取時間（測試／量測可重現；不是現在時鐘）
FIXTURE_READ_AT = "2026-01-01T00:00:00+00:00"


def parse_rows(raw: "str | None") -> int:
    """環境變數 → 列數。缺／空＝預設；非整數或超出 0…MAX_ROWS ＝ raise（⛔ 不靜默改成預設值）。"""
    if raw is None or raw.strip() == "":
        return DEFAULT_ROWS
    try:
        n = int(raw.strip())
    except ValueError:
        raise SystemExit(f"UI2_HOLD_FIXTURE_ROWS 必須是整數，收到 {raw!r}") from None
    if not 0 <= n <= MAX_ROWS:
        raise SystemExit(f"UI2_HOLD_FIXTURE_ROWS 必須在 0…{MAX_ROWS}，收到 {n}")
    return n


def build_fixture_rows(n: int):
    """N 列合成持股（`HoldingRowView`）：代號 9001…（虛構）；每第 3 列缺 lots、每第 5 列缺 avg_price（走 ⬜ 缺值路徑；第 15 列起兩者重合而同列皆缺）。"""
    from shared.ui2_contract.holdings_auth import HoldingRowView

    rows = []
    for i in range(n):
        lots = None if i % 3 == 2 else float(1 + (i * 7) % 20)
        avg = None if i % 5 == 4 else round(10.0 + (i * 13.7) % 480, 1)
        rows.append(HoldingRowView(str(9001 + i), lots, avg))
    return tuple(rows)


def _noop() -> None:
    return None


def build_fixture_panel(n: int = DEFAULT_ROWS):
    """AUTHORIZED、N 列、`on_reload`／`on_logout` 為 no-op 的合成 `HoldingsPanel`（`operable` 為 True；與 `tests/test_p3_holdings_slot_escape.py` 同一種建構）。"""
    from shared.ui2_contract.holdings_auth import HoldingsAuthState, HoldingsAuthView, HoldingsReadView
    from shared.ui2_contract.holdings_panel import HoldingsPanel

    rows = build_fixture_rows(n)
    read = HoldingsReadView(HoldingsAuthView(HoldingsAuthState.AUTHORIZED), rows=rows, rows_seen=len(rows), read_at=FIXTURE_READ_AT)
    return HoldingsPanel(read, on_reload=_noop, on_logout=_noop)


def _main() -> None:
    root = os.environ.get("UI2_REPO_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, root)
    os.chdir(root)
    n = parse_rows(os.environ.get("UI2_HOLD_FIXTURE_ROWS"))

    stub = types.ModuleType("src.services.ui2_holdings_readonly_service")
    stub.run_holdings_readonly = lambda *a, **k: build_fixture_panel(n)      # 與真入口同簽名相容（只收參數、不使用）
    sys.modules["src.services.ui2_holdings_readonly_service"] = stub
    runpy.run_path(os.path.join(root, "app_ui2.py"), run_name="__main__")


if __name__ == "__main__":
    _main()

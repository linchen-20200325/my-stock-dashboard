"""tests/test_station_vix_revert_chain.py — NUI2-VIX-TWO-PATHS（F 路徑 `_latest_vix_close` 有限壞值 ≤0／>100 → None）的還原鏈新頭節。

本批改 `src/services/dividend_station_service.py::_latest_vix_close`。該檔被舊鏈（XV-ASOF `asof_only_revert` → DEC-102／XV 客戶裁示批 → …）
以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內 ⇒ 在鏈頭**往前再接一節**：`asof_only_revert` 開頭先呼叫本節
`station_vix_revert_for`（比照 TXO-FILL0／MM／TWII 接鏈作法；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。
有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main `a34d380b`（可重跑：`git show a34d380b:src/services/dividend_station_service.py | sha256sum`）。
測試不依賴 git（sha 與還原組皆寫死）。還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_REL = "src/services/dividend_station_service.py"
STATION_VIX_BASE_SHA = "74eab6891596dc0548fee60d8c2dba2444f5dfffc8ec4b7ad5c471a123d9596c"
STATION_VIX_REVERT_PAIRS = (('    """`fetch_vix()` 的本體（**不吞例外**）。上游沒回任何可用收盤 → `None`。\n\n    有限但無效的末筆（≤0 含 -0.0、> `VIX_FETCH_MAX`）→ `None`（取數層當抓取失敗；客戶批 Z13 Q-r8b ②\n    在同一事實另一取數層的延伸，規則同 `macro_snapshot.fetch_vix_block`）。\n    ⛔ 非有限值（±inf）**不**在此轉 None：照舊原樣外流，交既有 Z51／Z52 判「資料異常，不下結論」\n    （資料異常 ≠ 抓不到；轉 None 會放寬已裁的 fail-closed）。正常值不 round。\n    """\n    import math\n    from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none\n    from src.data.macro.macro_core import fetch_yf_close\n    _s = fetch_yf_close("^VIX", range_="6mo")\n    if _s is not None and len(_s):\n        import pandas as pd\n        _v = pd.Series(_s).dropna()\n        if len(_v):\n            _last = float(_v.iloc[-1])\n            if math.isfinite(_last) and vix_value_or_none(_last, upper=VIX_FETCH_MAX) is None:\n                return None\n            return _last\n',
  '    """`fetch_vix()` 的本體（**不吞例外**）。上游沒回任何可用收盤 → `None`。"""\n    from src.data.macro.macro_core import fetch_yf_close\n    _s = fetch_yf_close("^VIX", range_="6mo")\n    if _s is not None and len(_s):\n        import pandas as pd\n        _v = pd.Series(_s).dropna()\n        if len(_v):\n            return float(_v.iloc[-1])\n'),)


def station_vix_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本檔或已換回則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    # 📌 DH-MACRO-FETCH-BREAKER（有意識的接鏈）：本批最新，先換回；⛔ 不動本表與基底 sha。
    from tests.test_pmi_range_revert_chain import pmi_range_revert_for
    code = pmi_range_revert_for(file_path, code)
    from tests.test_macro_breaker_revert_chain import macro_breaker_revert_for
    code = macro_breaker_revert_for(file_path, code)
    # 📌 Q6 Phase 1（有意識的接鏈）：F 路徑委派 canonical 最新一批，先換回；⛔ 不動本表與基底 sha。
    from tests.test_station_vix_canonical_p1_revert_chain import vix_p1_revert_for
    code = vix_p1_revert_for(file_path, code)
    # 📌 Q11 重複代號（有意識的接鏈，⛔ 不是漏改）：更新的一批先換回；⛔ 不動本節還原組與基底 sha。
    from tests.test_q11_revert_chain import q11_revert_for
    code = q11_revert_for(file_path, code)
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != _REL:
        return code
    counts = [code.count(new) for new, _old in STATION_VIX_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} STATION-VIX 還原組錨點漂移 {counts}"
    for new, old in STATION_VIX_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_station_vix_revert_is_exact_base_source():
    code = station_vix_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8"))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == STATION_VIX_BASE_SHA
    assert station_vix_revert_for(_REL, code) == code


def test_station_vix_anchors_present_once_and_never_in_base():
    # Q6 Phase 1 接鏈：更新的一批（vix_p1）先換回，才是本節「自己那一批完成時」的檔案狀態（斷言本身不變）。
    from tests.test_station_vix_canonical_p1_revert_chain import vix_p1_revert_for
    cur = vix_p1_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8"))
    base = station_vix_revert_for(_REL, cur)
    for new, old in STATION_VIX_REVERT_PAIRS:
        assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1


def test_station_vix_revert_ignores_other_files():
    assert station_vix_revert_for("src/services/other.py", "x") == "x"


def test_chain_head_calls_station_vix_first():
    """`asof_only_revert` 必須先呼叫本節（再處理自己的表）。"""
    import inspect

    from tests.test_asof_revert_chain import asof_only_revert
    src = inspect.getsource(asof_only_revert)
    assert src.index("station_vix_revert_for(file_path, code)") < src.index("ASOF_REVERT_PAIRS.get(rel")

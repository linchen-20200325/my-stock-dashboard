"""tests/test_station_vix_canonical_p1_revert_chain.py — Q6 Phase 1（F 路徑 `_latest_vix_close` 委派 canonical）的還原鏈新頭節。

本批改 `src/services/dividend_station_service.py::_latest_vix_close`。該檔被舊鏈（STATION-VIX → XV-ASOF → DEC-102／XV …）
以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內 ⇒ 在鏈頭**往前再接一節**：
`asof_only_revert`、`station_vix_revert_for` 開頭先呼叫本節 `vix_p1_revert_for`
（比照 #1614 `station_vix_revert_for`；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批前該檔內容（merge main 45eaa30 後重算；可重跑：`git show 45eaa30:src/services/dividend_station_service.py | sha256sum`）。測試不依賴 git。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_REL = "src/services/dividend_station_service.py"
VIX_P1_BASE_SHA = "081861999f1f9c0b3127c34145c3200f42437ec2dc16785004409e7fc4b6bf9c"
VIX_P1_REVERT_PAIRS = (('    """`fetch_vix()` 的本體（**不吞例外**）。上游沒回任何可用收盤 → `None`。\n'
  '\n'
  '    Q6 Phase 1：判定**委派** L0 '
  '`shared.vix_canonical.canonicalize_vix`（`inprogress_policy="keep"`＝不丟盤中棒，\n'
  '    保持現行比較結果；盤中未定稿值仍被採用＝DH-INTRADAY 的 VIX 部分未解，另案）。映射：\n'
  '      · OK → 全精度 float（不 round）；MISSING（無任何棒）→ `None`；\n'
  '      · INVALID_RANGE（≤0 含 -0.0、> `VIX_FETCH_MAX`）→ `None`（＝#1614／客戶批 Z13 Q-r8b ②，規則同 '
  '`macro_snapshot.fetch_vix_block`）；\n'
  '      · INVALID_FUTURE（棒日期 > 美東今日，前視）／INVALID_DUPLICATE（同日多筆值不同）→ `None`（新增 fail-closed，單調加嚴；\n'
  '        修前這兩種「照用末值」。LINE 只走既有缺值路徑，不新增文案）；\n'
  '      · INVALID_NONFINITE（±inf）→ **原值外流**（維持：交既有 Z51／Z52 判「資料異常，不下結論」；資料異常 ≠ 抓不到，轉 None 會放寬已裁 '
  'fail-closed）；\n'
  '      · NaN 末筆：`dropna` 後回退前值（現行語意，已知殘留，另案觀察）。\n'
  '    index 非日期（無日期資訊）→ 以遞增的合成舊日期餵 canonical（不做 PIT／重複判定，只取末筆做範圍檢查；等同修前行為）。\n'
  '    """\n'
  '    from datetime import datetime, timezone\n'
  '    import pandas as pd\n'
  '    from shared import vix_canonical as VC\n'
  '    from src.data.macro.macro_core import fetch_yf_close\n'
  '    _s = fetch_yf_close("^VIX", range_="6mo")\n'
  '    if _s is None or not len(_s):\n'
  '        return None\n'
  '    _v = pd.Series(_s).dropna()\n'
  '    if not len(_v):\n'
  '        return None\n'
  '    if isinstance(_v.index, pd.DatetimeIndex):\n'
  '        _dates = [pd.Timestamp(_i).date() for _i in _v.index]\n'
  '    else:\n'
  '        import datetime as _dt0\n'
  '        _base = _dt0.date(2000, 1, 3)\n'
  '        _dates = [_base + _dt0.timedelta(days=_n) for _n in range(len(_v))]\n'
  '    _bars = [(_d, float(_x)) for _d, _x in zip(_dates, _v.to_numpy())]\n'
  '    _obs = VC.canonicalize_vix(_bars, datetime.now(timezone.utc), source="Yahoo:^VIX",\n'
  '                               inprogress_policy="keep")\n'
  '    if _obs.status == VC.STATUS_OK:\n'
  '        return _obs.value\n'
  '    if _obs.status == VC.STATUS_INVALID_NONFINITE:\n'
  '        return sorted(_bars, key=lambda _t: _t[0])[-1][1]      # ±inf 原值外流（Z51／Z52）\n'
  '    return None                                                  # '
  'MISSING／RANGE／FUTURE／DUPLICATE\n'
  '\n'
  '\n',
  '    """`fetch_vix()` 的本體（**不吞例外**）。上游沒回任何可用收盤 → `None`。\n'
  '\n'
  '    有限但無效的末筆（≤0 含 -0.0、> `VIX_FETCH_MAX`）→ `None`（取數層當抓取失敗；客戶批 Z13 Q-r8b ②\n'
  '    在同一事實另一取數層的延伸，規則同 `macro_snapshot.fetch_vix_block`）。\n'
  '    ⛔ 非有限值（±inf）**不**在此轉 None：照舊原樣外流，交既有 Z51／Z52 判「資料異常，不下結論」\n'
  '    （資料異常 ≠ 抓不到；轉 None 會放寬已裁的 fail-closed）。正常值不 round。\n'
  '    """\n'
  '    import math\n'
  '    from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none\n'
  '    from src.data.macro.macro_core import fetch_yf_close\n'
  '    _s = fetch_yf_close("^VIX", range_="6mo")\n'
  '    if _s is not None and len(_s):\n'
  '        import pandas as pd\n'
  '        _v = pd.Series(_s).dropna()\n'
  '        if len(_v):\n'
  '            _last = float(_v.iloc[-1])\n'
  '            if math.isfinite(_last) and vix_value_or_none(_last, upper=VIX_FETCH_MAX) is None:\n'
  '                return None\n'
  '            return _last\n'
  '    return None\n'
  '\n'
  '\n'),)


def vix_p1_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本檔或已換回則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != _REL:
        return code
    counts = [code.count(new) for new, _old in VIX_P1_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} VIX-P1 還原組錨點漂移 {counts}"
    for new, old in VIX_P1_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_vix_p1_revert_is_exact_base_source():
    # 📌 DH-MACRO-FETCH-BREAKER 較新（有意識的接鏈）：先換回 macro 才是 P1 當時的檔；斷言與基底 sha 一字未動。
    from tests.test_macro_breaker_revert_chain import macro_breaker_revert_for
    from tests.test_pmi_range_revert_chain import pmi_range_revert_for
    code = vix_p1_revert_for(_REL, macro_breaker_revert_for(_REL, pmi_range_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8"))))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == VIX_P1_BASE_SHA
    assert vix_p1_revert_for(_REL, code) == code


def test_vix_p1_anchors_present_once_and_never_in_base():
    from tests.test_macro_breaker_revert_chain import macro_breaker_revert_for
    from tests.test_pmi_range_revert_chain import pmi_range_revert_for
    cur = macro_breaker_revert_for(_REL, pmi_range_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8")))   # macro 較新，先換回
    base = vix_p1_revert_for(_REL, cur)
    for new, old in VIX_P1_REVERT_PAIRS:
        assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1


def test_vix_p1_revert_ignores_other_files():
    assert vix_p1_revert_for("src/services/other.py", "x") == "x"


def test_chain_heads_call_vix_p1_first():
    import inspect

    from tests.test_asof_revert_chain import asof_only_revert
    from tests.test_station_vix_revert_chain import station_vix_revert_for
    a = inspect.getsource(asof_only_revert)
    assert a.index("vix_p1_revert_for") < a.index("station_vix_revert_for")
    assert "vix_p1_revert_for" in inspect.getsource(station_vix_revert_for)

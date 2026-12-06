"""STK-DEDUP-CODE S2(A-05):前進式驗證凍結紀錄 6 欄表頭 L0 單一來源守衛。

唯一來源:`shared.forward_test_thresholds.FT_PICK_SNAPSHOT_HEADERS`(tuple)。
三個消費者各自維持原型別、值逐字不變:
  L2 `PICK_SNAPSHOT_HEADERS`(tuple)/ L1 `gsheet_portfolio._FT_HEADERS`(list)/ L3 `_FROZEN_COLS`(list);
L1 `forward_test_store` 直接取 L0,不得再 import L2(V-FT-STORE-1)。
"""
from __future__ import annotations

import ast
from pathlib import Path

from shared.forward_test_thresholds import FT_PICK_SNAPSHOT_HEADERS as L0

_ROOT = Path(__file__).resolve().parents[1]
_EXPECTED = ("cohort", "stock_id", "name", "entry_price", "factors", "frozen_at")  # Sheet 表頭契約,獨立釘死
_CONSUMER_FILES = (
    "src/compute/screener/forward_test.py",
    "src/data/portfolio/gsheet_portfolio.py",
    "src/services/forward_test_service.py",
    "src/data/portfolio/forward_test_store.py",
)


def _check_consistent(l0, l2, l1_sheet, l3, store_l0):
    """集中的一致性斷言(供真測與突變式負控共用)。"""
    assert l0 == _EXPECTED and isinstance(l0, tuple)
    assert isinstance(l2, tuple) and l2 == l0
    assert isinstance(l1_sheet, list) and l1_sheet == list(l0)
    assert isinstance(l3, list) and l3 == list(l0)
    assert tuple(store_l0) == l0


def _literal_header_lists(source: str) -> list[int]:
    """回傳含 'cohort' 與 'frozen_at' 兩個字串常數的 list/tuple 字面值所在行(= 複本)。"""
    hits = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.List, ast.Tuple)):
            vals = {e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
            if {"cohort", "frozen_at"} <= vals:
                hits.append(node.lineno)
    return hits


def test_l0_constant_exact():
    assert L0 == _EXPECTED
    assert isinstance(L0, tuple)


def test_consumers_consistent_and_types_preserved():
    from src.compute.screener import forward_test as l2
    from src.data.portfolio import forward_test_store as store
    from src.data.portfolio import gsheet_portfolio as gsp
    from src.services import forward_test_service as svc

    _check_consistent(L0, l2.PICK_SNAPSHOT_HEADERS, gsp._FT_HEADERS, svc._FROZEN_COLS,
                      store.FT_PICK_SNAPSHOT_HEADERS)
    assert store.FT_PICK_SNAPSHOT_HEADERS is L0
    # 舊 import 路徑仍可用
    from src.compute.screener.forward_test import PICK_SNAPSHOT_HEADERS
    assert PICK_SNAPSHOT_HEADERS == _EXPECTED


def test_sheet_header_is_independent_list():
    """_FT_HEADERS 是 list 且不與 _FROZEN_COLS / L0 共用同一個可變物件(避免一處 mutate 汙染另一處)。"""
    from src.data.portfolio import gsheet_portfolio as gsp
    from src.services import forward_test_service as svc
    assert gsp._FT_HEADERS is not svc._FROZEN_COLS


def test_no_literal_header_copy_in_consumers():
    for rel in _CONSUMER_FILES:
        src = (_ROOT / rel).read_text(encoding="utf-8")
        assert _literal_header_lists(src) == [], f"{rel} 仍含 6 欄表頭字面複本;須改引用 L0 FT_PICK_SNAPSHOT_HEADERS"


def test_store_does_not_import_l2():
    tree = ast.parse((_ROOT / "src/data/portfolio/forward_test_store.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith("src.compute"), "L1 不得 import L2(V-FT-STORE-1)"


# ── 突變式負控:被守的東西真的會紅 ──────────────────────────────────
def test_negctl_changed_column_detected():
    import pytest
    bad = ("cohort", "stock_id", "name", "entry_price", "factors", "frozen_on")
    with pytest.raises(AssertionError):
        _check_consistent(bad, bad, list(bad), list(bad), bad)


def test_negctl_wrong_type_detected():
    """_FT_HEADERS 若變 tuple(list != tuple 比較會悄悄永遠不等)必須紅。"""
    import pytest
    with pytest.raises(AssertionError):
        _check_consistent(L0, tuple(L0), tuple(L0), list(L0), L0)


def test_negctl_order_detected():
    import pytest
    swapped = list(L0)
    swapped[0], swapped[1] = swapped[1], swapped[0]
    with pytest.raises(AssertionError):
        _check_consistent(L0, L0, swapped, list(L0), L0)


def test_negctl_literal_copy_detected():
    assert _literal_header_lists(
        "X = ['cohort', 'stock_id', 'name', 'entry_price', 'factors', 'frozen_at']\n") == [1]
    assert _literal_header_lists("X = list(FT_PICK_SNAPSHOT_HEADERS)\n") == []

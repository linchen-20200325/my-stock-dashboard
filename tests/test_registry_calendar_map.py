"""R2-REGISTRY-CALENDAR-MAP：registry identifier → FRESHNESS_POLICY key 對照（僅 FACT 的 ^VIX）。"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from shared.freshness_policy import FRESHNESS_POLICY
from src.compute.health import registry_calendar_map as rm
from src.compute.health.registry_calendar_map import (
    REGISTRY_IDENTIFIER_TO_POLICY_KEYS, calendar_kind_for_registry_identifier,
)


def _registry():
    t = ast.parse(Path("src/data/core/data_registry.py").read_text(encoding="utf-8"))
    return next(ast.literal_eval(n.value) for n in t.body
                if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "DATA_REGISTRY")


def test_every_policy_key_exists_in_freshness_policy():
    for ident, keys in REGISTRY_IDENTIFIER_TO_POLICY_KEYS.items():
        assert keys
        for k in keys:
            assert k in FRESHNESS_POLICY, (ident, k)


def test_every_identifier_exists_in_data_registry():
    ids = {e.get("identifier") for e in _registry()}
    assert set(REGISTRY_IDENTIFIER_TO_POLICY_KEYS) <= ids


def test_only_fact_vix_registered():
    assert dict(REGISTRY_IDENTIFIER_TO_POLICY_KEYS) == {"^VIX": ("VIX_Index",)}


def test_vix_is_weekday_via_policy():
    assert calendar_kind_for_registry_identifier("^VIX") == "weekday"


def test_state_key_consistency_vix():
    e = next(e for e in _registry() if e.get("identifier") == "^VIX")
    assert e["state_key"] == "macro_info.vix.current"
    src = Path("src/compute/macro/dated_inputs.py").read_text(encoding="utf-8")
    assert 'KEY_VIX = "VIX_Index"' in src and '"vix"' in src and '"current"' in src


def test_all_other_daily_registry_identifiers_return_none():
    daily = [e["identifier"] for e in _registry() if e["frequency"] == "daily"]
    assert len(daily) == 39
    others = [i for i in daily if i != "^VIX"]
    assert len(others) == 38
    for i in others:
        assert calendar_kind_for_registry_identifier(i) is None, i
    for i in ("^TWII", "pcRatio", "largeTraderFutQry"):
        assert calendar_kind_for_registry_identifier(i) is None


def test_bad_inputs_none():
    for v in (None, 1, "", "^vix", ("^VIX",)):
        assert calendar_kind_for_registry_identifier(v) is None


def test_map_holds_no_calendar_rights_values():
    code = ast.parse(Path(rm.__file__).read_text(encoding="utf-8"))
    # 排除 docstring 後，檔內所有字串常數
    skip = set()
    for n in ast.walk(code):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            skip.add(id(n.body[0].value))
    consts = [n.value for n in ast.walk(code) if isinstance(n, ast.Constant)
              and isinstance(n.value, str) and id(n) not in skip]
    for c in consts:
        assert c not in ("weekday", "twse"), c
        assert not re.search(r"calendar|right|licen", c, re.I) or c.startswith("src."), c
    for keys in REGISTRY_IDENTIFIER_TO_POLICY_KEYS.values():
        for k in keys:
            assert k not in ("weekday", "twse")


def test_registry_field_lock_still_holds():
    keys = set().union(*(set(e) for e in _registry()))
    assert not {k for k in keys if "calendar" in k.lower() or "right" in k.lower() or "licen" in k.lower()}


# --- D-QA-1405 SHOULD（AI2 採納）：多 policy key 分支負控（fail closed）---
def _patch_map(monkeypatch, keys):
    monkeypatch.setattr(rm, "REGISTRY_IDENTIFIER_TO_POLICY_KEYS", {"X_ID": tuple(keys)})


def test_multi_key_same_calendar_returns_calendar(monkeypatch):
    _patch_map(monkeypatch, ("PCR", "Futures_Net_Short"))  # 兩者皆 twse
    assert calendar_kind_for_registry_identifier("X_ID") == "twse"


def test_multi_key_inconsistent_calendar_returns_none(monkeypatch):
    _patch_map(monkeypatch, ("VIX_Index", "PCR"))  # weekday vs twse
    assert calendar_kind_for_registry_identifier("X_ID") is None


def test_multi_key_with_missing_policy_key_returns_none(monkeypatch):
    assert "NO_SUCH_POLICY_KEY" not in FRESHNESS_POLICY
    _patch_map(monkeypatch, ("PCR", "NO_SUCH_POLICY_KEY"))
    assert calendar_kind_for_registry_identifier("X_ID") is None
    _patch_map(monkeypatch, ("NO_SUCH_POLICY_KEY", "PCR"))
    assert calendar_kind_for_registry_identifier("X_ID") is None

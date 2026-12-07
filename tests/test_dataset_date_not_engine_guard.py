"""tests/test_dataset_date_not_engine_guard.py — B-DS-FRESH-B＋NEG：官方資料集日期不得流入引擎 as_of／新鮮度規則的負控守衛。

純新增（A-6 純加嚴；不改任何既有測試、守衛、src、FRESHNESS_POLICY、registry、RIGHTS_VERIFIED_SOURCE_AVAILABLE）。鎖兩個缺口：
1. 11755（MI_5MINS_HIST）沒有 data registry 條目、沒有 reader：另一份守衛 `test_twse_openapi_no_production_caller.py` 以 import／`MI_5MINS_HIST` 字樣
   限制 caller，但**不**檢查 `DATA_REGISTRY` 是否多出 11755／mi5mins 條目，也不擋小寫 `mi5mins`／`11755` 出現在其他 src／shared 檔（部分重疊、非完全空白）。
2. 資料集日期不得當引擎 as_of：引擎側模組（FRESHNESS_POLICY、dated_inputs、compute/health）不得 import 官方資料集模組，
   FRESHNESS_POLICY 鍵集不得含資料集鍵。
這些是「結構性不變量」，不判定任何新鮮度門檻，也不是資料集正式新鮮度契約（候選 C 須客戶裁示）。
每個檢查都有「對合成違規輸入必紅」的負控。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Iterable, Mapping

ROOT = Path(__file__).resolve().parent.parent

DATASET_TOKENS = ("fmtqik", "11672", "11755", "mi_5mins", "mi5mins")
FORBIDDEN_IMPORT_FRAGMENTS = (
    "official_twse", "twse_market_day", "twse_openapi_client", "official_cache_store",
    "official_market_day", "twse_holiday_fetcher",
)
#: 引擎側（新鮮度規則／日期輸入）模組：不得 import 官方資料集模組。
ENGINE_SIDE_RELS = (
    "shared/freshness_policy.py",
    "shared/dated_value.py",
    "src/compute/macro/dated_inputs.py",
)
ENGINE_SIDE_GLOBS = ("src/compute/health/*.py",)
#: 提及 11755／mi5mins 的 src／shared 檔（精確集合；新增第四個＝紅，須經審查）。
MI5MINS_MENTION_ALLOWED = frozenset({
    "src/services/official_twse_mi5mins_cache_producer.py",
    "src/data/stock/twse_market_day.py",
    "src/data/stock/twse_openapi_client.py",
})


def policy_keys_with_dataset_tokens(keys: Iterable[str]) -> list[str]:
    return [k for k in keys if any(t in k.lower() for t in DATASET_TOKENS)]


def registry_entries_mentioning_11755(registry: Iterable[Mapping]) -> list[str]:
    bad: list[str] = []
    for e in registry:
        blob = " ".join(str(v) for v in e.values()).lower()
        if "11755" in blob or "mi_5mins" in blob or "mi5mins" in blob:
            bad.append(str(e.get("identifier", e)))
    return bad


def forbidden_imports(source: str) -> list[str]:
    hits: list[str] = []
    for node in ast.walk(ast.parse(source)):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""] + [a.name for a in node.names]
        for n in names:
            if any(f in n for f in FORBIDDEN_IMPORT_FRAGMENTS):
                hits.append(n)
    return hits


def engine_side_files() -> list[Path]:
    files = [ROOT / r for r in ENGINE_SIDE_RELS]
    for g in ENGINE_SIDE_GLOBS:
        files += sorted(ROOT.glob(g))
    return files


def mi5mins_mentions() -> set[str]:
    found: set[str] = set()
    pat = re.compile(r"11755|mi_?5mins", re.IGNORECASE)
    for base in ("src", "shared"):
        for p in (ROOT / base).rglob("*.py"):
            if pat.search(p.read_text(encoding="utf-8")):
                found.add(p.relative_to(ROOT).as_posix())
    return found


# ── 真實倉庫不變量 ─────────────────────────────────────────────────────
def test_freshness_policy_has_no_dataset_keys():
    from shared.freshness_policy import FRESHNESS_POLICY
    assert policy_keys_with_dataset_tokens(FRESHNESS_POLICY.keys()) == []


def test_data_registry_has_no_11755_entry():
    from src.data.core.data_registry import DATA_REGISTRY
    assert registry_entries_mentioning_11755(DATA_REGISTRY) == []


def test_engine_side_files_exist_and_import_no_dataset_modules():
    files = engine_side_files()
    assert len(files) >= 4, "引擎側檔案清單不得悄悄變空"
    for p in files:
        assert p.is_file(), p
        assert forbidden_imports(p.read_text(encoding="utf-8")) == [], p.as_posix()


def test_mi5mins_mentioned_only_in_exact_allowlist():
    assert mi5mins_mentions() == set(MI5MINS_MENTION_ALLOWED)


# ── 負控：對合成違規輸入必紅 ───────────────────────────────────────────
def test_negctl_policy_key_detector_flags_dataset_key():
    assert policy_keys_with_dataset_tokens(["VIX_Index", "FMTQIK_Close"]) == ["FMTQIK_Close"]
    assert policy_keys_with_dataset_tokens(["x_11755_date"]) == ["x_11755_date"]
    assert policy_keys_with_dataset_tokens(["VIX_Index", "PCR"]) == []


def test_negctl_registry_detector_flags_11755_entry():
    synth = [{"identifier": "MI_5MINS_HIST", "endpoint": "/v1/indicesReport/MI_5MINS_HIST"},
             {"identifier": "X", "name": "dataset 11755"},
             {"identifier": "^VIX", "endpoint": "query1.finance.yahoo.com"}]
    assert registry_entries_mentioning_11755(synth) == ["MI_5MINS_HIST", "X"]


def test_negctl_import_detector_flags_engine_importing_dataset_module():
    assert forbidden_imports("from src.data.stock.twse_market_day import parse_fmtqik") != []
    assert forbidden_imports("import src.services.official_twse_freshness as f") != []
    assert forbidden_imports("from src.data.stock import official_cache_store") != []
    assert forbidden_imports("from shared.dated_value import DatedValue\nimport math") == []

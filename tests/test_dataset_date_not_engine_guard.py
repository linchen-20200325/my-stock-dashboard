"""tests/test_dataset_date_not_engine_guard.py — B-DS-FRESH-B＋NEG：官方資料集日期不得流入引擎 as_of／新鮮度規則的負控守衛。

純新增（A-6 純加嚴；不改任何既有測試、守衛、src、FRESHNESS_POLICY、registry、RIGHTS_VERIFIED_SOURCE_AVAILABLE）。鎖兩個缺口：
1. 資料集編號 `11672`／`11755` 形式的 registry／reader 條目：`test_twse_openapi_no_production_caller.py`（EXTRA_TOKENS 含 `MI_5MINS_HIST`）已覆蓋「以端點名／import 出現」
   的情形（D1 #1199 c7485640056 實測），**本檔不重複**；真缺口是「只以資料集數字 11672／11755 出現」的 registry 條目或 src／shared 檔（D1 實測該情形原守衛 GREEN）。
2. 資料集日期不得當引擎 as_of：引擎側模組（FRESHNESS_POLICY、dated_inputs、compute/health）不得 import 官方資料集模組，
   FRESHNESS_POLICY 鍵集不得含資料集鍵。
這些是「結構性不變量」，不判定任何新鮮度門檻，也不是資料集正式新鮮度契約（候選 C 須客戶裁示）。
每個檢查都有「對合成違規輸入必紅」的負控。
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Iterable, Mapping

ROOT = Path(__file__).resolve().parent.parent

DATASET_TOKENS = ("fmtqik", "11672", "11755", "mi_5mins", "mi5mins")
DATASET_NUMBERS = ("11672", "11755")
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
#: 以資料集數字出現的 src／shared 檔（精確集合；新增＝紅，須經審查；量測 main c422c0b0）。
NUMBER_MENTION_ALLOWED = {
    "11755": frozenset({"src/services/official_twse_mi5mins_cache_producer.py"}),
    "11672": frozenset({
        "src/services/official_twse_mi5mins_cache_producer.py",
        "src/services/official_twse_cache_fact_service.py",
        "src/services/official_twse_cache_producer.py",
        "src/data/stock/official_cache_store.py",
        "shared/ui2_contract/official_market_day.py",
    }),
}


def policy_keys_with_dataset_tokens(keys: Iterable[str]) -> list[str]:
    return [k for k in keys if any(t in k.lower() for t in DATASET_TOKENS)]


def registry_entries_with_dataset_numbers(registry: Iterable[Mapping]) -> list[str]:
    bad: list[str] = []
    for e in registry:
        blob = " ".join(str(v) for v in e.values())
        if any(n in blob for n in DATASET_NUMBERS):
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


def number_mentions(number: str) -> set[str]:
    found: set[str] = set()
    for base in ("src", "shared"):
        for p in (ROOT / base).rglob("*.py"):
            if number in p.read_text(encoding="utf-8"):
                found.add(p.relative_to(ROOT).as_posix())
    return found


# ── 真實倉庫不變量 ─────────────────────────────────────────────────────
def test_freshness_policy_has_no_dataset_keys():
    from shared.freshness_policy import FRESHNESS_POLICY
    assert policy_keys_with_dataset_tokens(FRESHNESS_POLICY.keys()) == []


def test_data_registry_has_no_dataset_number_entry():
    from src.data.core.data_registry import DATA_REGISTRY
    assert registry_entries_with_dataset_numbers(DATA_REGISTRY) == []


def test_engine_side_files_exist_and_import_no_dataset_modules():
    files = engine_side_files()
    assert len(files) >= 4, "引擎側檔案清單不得悄悄變空"
    for p in files:
        assert p.is_file(), p
        assert forbidden_imports(p.read_text(encoding="utf-8")) == [], p.as_posix()


def test_dataset_numbers_mentioned_only_in_exact_allowlist():
    for number, allowed in NUMBER_MENTION_ALLOWED.items():
        assert number_mentions(number) == set(allowed), number


# ── 負控：對合成違規輸入必紅 ───────────────────────────────────────────
def test_negctl_policy_key_detector_flags_dataset_key():
    assert policy_keys_with_dataset_tokens(["VIX_Index", "FMTQIK_Close"]) == ["FMTQIK_Close"]
    assert policy_keys_with_dataset_tokens(["x_11755_date"]) == ["x_11755_date"]
    assert policy_keys_with_dataset_tokens(["VIX_Index", "PCR"]) == []


def test_negctl_registry_detector_flags_numeric_only_entry():
    synth = [{"identifier": "X", "name": "dataset 11755"},
             {"identifier": "Y", "endpoint": "data.gov.tw/dataset/11672"},
             {"identifier": "^VIX", "endpoint": "query1.finance.yahoo.com"}]
    assert registry_entries_with_dataset_numbers(synth) == ["X", "Y"]


def test_negctl_import_detector_flags_engine_importing_dataset_module():
    assert forbidden_imports("from src.data.stock.twse_market_day import parse_fmtqik") != []
    assert forbidden_imports("import src.services.official_twse_freshness as f") != []
    assert forbidden_imports("from src.data.stock import official_cache_store") != []
    assert forbidden_imports("from shared.dated_value import DatedValue\nimport math") == []

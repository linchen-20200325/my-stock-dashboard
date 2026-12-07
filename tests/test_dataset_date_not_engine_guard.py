"""tests/test_dataset_date_not_engine_guard.py — B-DS-FRESH-B＋NEG：官方資料集日期不得流入引擎 as_of／新鮮度規則的負控守衛。

純新增（A-6 純加嚴；不改任何既有測試、守衛、src、FRESHNESS_POLICY、registry、RIGHTS_VERIFIED_SOURCE_AVAILABLE）。鎖兩個缺口：
1. 資料集編號 `11672`／`11755` 形式的 registry／reader 條目：`test_twse_openapi_no_production_caller.py`（EXTRA_TOKENS 含 `MI_5MINS_HIST`）已覆蓋「以端點名／import 出現」
   的情形（D1 #1199 c7485640056 實測），**本檔不重複**；真缺口是「只以資料集數字 11672／11755 出現」的 registry 條目或 src／shared 檔（D1 實測該情形原守衛 GREEN）。
2. 資料集日期不得當引擎 as_of：引擎側模組（FRESHNESS_POLICY、dated_inputs、compute/health）的**傳遞 import 閉包**
   （AST import 圖，含 `import`／`from … import`／相對匯入）不得含官方資料集模組；FRESHNESS_POLICY 鍵集不得含資料集鍵。
   動態匯入點：本守衛看不到執行期組字串的 `importlib`／`__import__`；僅以「引擎側檔案不得含資料集模組名字串常數」補強（D1 c7485640056 方法）。
   `twse_holiday_fetcher` 是休市日曆而非資料集日期，不列入禁止（D1 N1）。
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
DATASET_NUMBERS = ("11672", "11755")
FORBIDDEN_IMPORT_FRAGMENTS = (
    "official_twse", "twse_market_day", "twse_openapi_client", "official_cache_store",
    "official_market_day",
)
#: 引擎側（新鮮度規則／日期輸入）根模組；以 AST import 圖取其傳遞閉包。
ENGINE_SIDE_RELS = (
    "shared/freshness_policy.py",
    "shared/dated_value.py",
    "shared/data_freshness.py",
    "src/compute/macro/dated_inputs.py",
)
ENGINE_SIDE_GLOBS = ("src/compute/health/*.py", "src/compute/macro/*.py")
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


def _imports_of(source: str, module: str, is_pkg: bool) -> set[str]:
    """回傳該檔 import 的所有候選模組名（絕對化；`from a import b` 同時列 a 與 a.b）。"""
    out: set[str] = set()
    pkg = module if is_pkg else module.rpartition(".")[0]
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = pkg.split(".") if pkg else []
                parts = parts[: len(parts) - (node.level - 1)] if node.level > 1 else parts
                base = ".".join(parts + ([base] if base else []))
            out.add(base)
            out.update(f"{base}.{a.name}" for a in node.names if a.name != "*")
    return {m for m in out if m}


def module_file(root: Path, module: str) -> Path | None:
    rel = Path(*module.split("."))
    for cand in (root / rel.with_suffix(".py"), root / rel / "__init__.py"):
        if cand.is_file():
            return cand
    return None


def import_closure(root: Path, start_files: Iterable[Path]) -> set[str]:
    """從起點檔出發的傳遞 import 閉包（僅 repo 內模組；回傳模組名集合，含起點）。"""
    seen: set[str] = set()
    stack: list[tuple[str, Path]] = []
    for f in start_files:
        rel = f.relative_to(root).with_suffix("")
        mod = ".".join(rel.parts[:-1] if rel.name == "__init__" else rel.parts)
        stack.append((mod, f))
    while stack:
        mod, f = stack.pop()
        if mod in seen:
            continue
        seen.add(mod)
        is_pkg = f.name == "__init__.py"
        for dep in _imports_of(f.read_text(encoding="utf-8"), mod, is_pkg):
            df = module_file(root, dep)
            if df is not None and dep not in seen:
                stack.append((dep, df))
    return seen


def forbidden_in_closure(root: Path, start_files: Iterable[Path]) -> list[str]:
    return sorted(m for m in import_closure(root, start_files)
                  if any(f in m for f in FORBIDDEN_IMPORT_FRAGMENTS))


def dataset_module_name_literals(source: str) -> list[str]:
    """字串常數若含資料集模組名（動態匯入的字面形態）→ 回報。"""
    hits: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if any(f in node.value for f in FORBIDDEN_IMPORT_FRAGMENTS):
                hits.append(node.value)
    return hits


def engine_side_files(root: Path = ROOT) -> list[Path]:
    files = [root / r for r in ENGINE_SIDE_RELS]
    for g in ENGINE_SIDE_GLOBS:
        files += sorted(root.glob(g))
    return files


def number_mentions(number: str) -> set[str]:
    found: set[str] = set()
    pat = re.compile(rf"(?<!\d){number}(?!\d)")
    for base in ("src", "shared"):
        for p in (ROOT / base).rglob("*.py"):
            if pat.search(p.read_text(encoding="utf-8")):
                found.add(p.relative_to(ROOT).as_posix())
    return found


# ── 真實倉庫不變量 ─────────────────────────────────────────────────────
def test_freshness_policy_has_no_dataset_keys():
    from shared.freshness_policy import FRESHNESS_POLICY
    assert policy_keys_with_dataset_tokens(FRESHNESS_POLICY.keys()) == []


def test_data_registry_has_no_dataset_number_entry():
    from src.data.core.data_registry import DATA_REGISTRY
    assert registry_entries_with_dataset_numbers(DATA_REGISTRY) == []


def test_engine_side_import_closure_has_no_dataset_modules():
    files = engine_side_files()
    assert len(files) >= 8, "引擎側起點清單不得悄悄變空"
    for p in files:
        assert p.is_file(), p
        assert dataset_module_name_literals(p.read_text(encoding="utf-8")) == [], p.as_posix()
    closure = import_closure(ROOT, files)
    assert len(closure) >= 15, "閉包不得悄悄變空（import 圖解析失效＝假綠）"
    assert forbidden_in_closure(ROOT, files) == []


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


def _mk(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def test_negctl_closure_flags_direct_import(tmp_path):
    _mk(tmp_path, "src/data/stock/twse_market_day.py", "X = 1\n")
    h = _mk(tmp_path, "src/compute/health/a.py", "from src.data.stock.twse_market_day import X\n")
    assert forbidden_in_closure(tmp_path, [h]) == ["src.data.stock.twse_market_day"]


def test_negctl_closure_flags_indirect_import_via_middleman(tmp_path):
    """health → middleman → twse_market_day：單跳守衛會漏，傳遞閉包必紅（D1 S2）。"""
    _mk(tmp_path, "src/data/stock/twse_market_day.py", "X = 1\n")
    _mk(tmp_path, "shared/zz_mid.py", "from src.data.stock import twse_market_day\n")
    h = _mk(tmp_path, "src/compute/health/a.py", "import shared.zz_mid\n")
    assert forbidden_in_closure(tmp_path, [h]) != []
    assert "src.data.stock.twse_market_day" in forbidden_in_closure(tmp_path, [h])


def test_negctl_closure_flags_relative_import_chain(tmp_path):
    _mk(tmp_path, "src/data/stock/official_cache_store.py", "X = 1\n")
    _mk(tmp_path, "src/compute/health/mid.py", "from ...data.stock import official_cache_store\n")
    _mk(tmp_path, "src/__init__.py", "")
    _mk(tmp_path, "src/compute/__init__.py", "")
    _mk(tmp_path, "src/compute/health/__init__.py", "")
    h = _mk(tmp_path, "src/compute/health/a.py", "from . import mid\n")
    assert "src.data.stock.official_cache_store" in forbidden_in_closure(tmp_path, [h])


def test_negctl_closure_clean_when_no_dataset_module(tmp_path):
    _mk(tmp_path, "shared/zz_mid.py", "import math\n")
    h = _mk(tmp_path, "src/compute/health/a.py", "import shared.zz_mid\n")
    assert forbidden_in_closure(tmp_path, [h]) == []


def test_negctl_dynamic_import_literal_detector():
    assert dataset_module_name_literals('importlib.import_module("src.data.stock.twse_market_day")') != []
    assert dataset_module_name_literals('import math\nX = "abc"') == []

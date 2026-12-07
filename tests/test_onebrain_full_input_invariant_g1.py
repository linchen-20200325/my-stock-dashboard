"""OB-ASSEMBLER-G1-TESTS — 「完整 eligible 輸入」不變量 I1／I2／I4 的離線契約快照（fast lane；tests-only）。

**離線測試護欄；不修復截斷、不使 OneBrain 可用、不放行 Stage F、不接任何 caller。**
授權：Issue #1199 AI2 工程指派 https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471393443
（依 A1 報告 c7471388872 ③；原候選文 `docs/vnext/ONEBRAIN_FULL_ELIGIBLE_EVIDENCE_ACCEPTANCE_CRITERIA_CANDIDATE_2026-11-20.md`
§2 反例表與 §3 I1／I2／I4＝G1）。與 `tests/test_onebrain_evidence_unknown_contract.py`（#1238）互補、不重複：
該檔已釘「對稱截斷（Top-N 回灌）使 is_complete 轉 True」與「assemble_digest 簽章無截斷宣告參數」；
本檔只補其未釘的缺口——

- **I2（兩通道各自由母集導出）**：單側／巢狀／不相交縮減 **會被**雙向對帳擋下（`is_complete=False`，
  並釘實際計數）；對稱縮減（含分組各 Top1）**擋不住**且 `digest.holdings` 筆數與完整輸入不同；
  分組各 Top-k（k=2／3）的 `False` **不是**偵測到截斷（`total` 低報，只因展示上限 `MAX_ACTIONS`）。
- **I4（禁止預過濾）**：builder 對**收到**的 invalid／unkeyed 列如實計數；**兩通道同時預濾**且濾後 eligible
  ≤ `MAX_ACTIONS` 時計數歸零、`is_complete=True`（KNOWN_UNFIXED_RISK）；只預濾單一通道、或濾後 eligible
  超過上限時仍為 False（各自的原因不同，逐一釘住）。
- **I1（不由 UI Top-N 反推）**：assembler／builder 原始碼不 import UI 層、不引用 `DEFAULT_TOP_N`／`top_n`
  （資料流結構快照；執行期仍無強制）。

═══ ⚠️ 必讀：這些是「目前契約快照」，不是「永久禁止演進」════════════════════════════
- 標 `KNOWN_UNFIXED_RISK` 者釘的是**已知的錯誤行為**（被截掉的列自所有通道同時消失 ⇒ coverage 沒有獨立
  「應有多少」參照，見候選文 I3）。它**不是**產品契約。日後若經批准（例如 expected 欄位／Digest v2 的 Gate）
  使 assembler 可偵測截斷，這些測試**會轉紅 —— 屆時須顯式改寫為修復後的行為，這是預期的測試更新，不是回歸**。
- 綠燈**不得**被引用為放行 Stage F／G、production caller、Provider、持股或任何 Gate 的依據。
- I3／I5／I6／I7（G2：schema／簽章／Digest v2）本檔**不碰**。

═══ 邊界 ═══════════════════════════════════════════════════════════════
確定性、匿名合成（重用 `tests/onebrain_anon_demo._kwargs`，只讀）、0 外部 IO、不呼叫時鐘；本檔 AST 不直接
import streamlit／網路客戶端／LLM SDK。不修改任何 src／shared／守衛／既有測試。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

from shared.decision_digest import MAX_ACTIONS
from src.services import decision_digest_assembly as _assembly
from src.services import decision_digest_builder as _builder
from src.services.decision_digest_assembly import assemble_digest
from tests import onebrain_anon_demo as demo

THIS_FILE = pathlib.Path(__file__).resolve()
N = 10                      # 完整母集（合成 10 筆合格、皆 held；與候選文 §2 同輸入形狀）
ALL = [f"T{i}" for i in range(N)]


def _sub(kw: dict, station: list, holdings: list) -> dict:
    """由完整輸入導出子集：station_rows／holdings_rows／holding_keys 各取指定代號（保持輸入順序）。"""
    out = dict(kw)
    out["station_rows"] = [r for r in kw["station_rows"] if r["代號"] in station]
    out["holdings_rows"] = [r for r in kw["holdings_rows"] if r["ticker"] in holdings]
    out["holding_keys"] = {t: v for t, v in kw["holding_keys"].items() if t in holdings}
    return out


def _cov(kw: dict):
    a = assemble_digest(**kw)
    return a, a.coverage


def _shape(c) -> tuple:
    """(total_eligible, omitted, holdings_without_station_row, station_rows_unmatched, excluded_invalid,
    unkeyed_held)。"""
    return (c.actions_total_eligible, c.actions_omitted_count, c.holdings_without_station_row,
            c.station_rows_unmatched, c.excluded_invalid_rows, c.unkeyed_held_count)


def _holdings_n(a) -> int:
    return len(a.digest.holdings.entries)


# ════════════════════════════════════════════════════════════════════
# I2：兩通道各自由母集導出——單側／巢狀／不相交縮減會被雙向對帳擋下
# ════════════════════════════════════════════════════════════════════
def test_baseline_full_population_shape():
    """基準：10 筆合格 ⇒ total=10／omitted=7（展示上限 3），對帳計數 0，holdings 10 筆，不完整。"""
    a, c = _cov(demo._kwargs(N))
    assert MAX_ACTIONS == 3
    assert _shape(c) == (10, 7, 0, 0, 0, 0)
    assert _holdings_n(a) == 10 and c.is_complete is False


@pytest.mark.parametrize("name,station,holdings,expect_shape,expect_holdings_n", [
    # 只截 station：持有列 7 筆找不到站內列
    ("station_only_3", ["T0", "T1", "T2"], ALL, (3, 0, 7, 0, 0, 0), 10),
    # 只截 holdings：站內 7 筆 held 列對不上持有列
    ("holdings_only_3", ALL, ["T0", "T1", "T2"], (3, 0, 0, 7, 0, 0), 3),
    # 巢狀：station 3 ⊂ holdings 5
    ("nested_3_in_5", ["T0", "T1", "T2"], ["T0", "T1", "T2", "T3", "T4"], (3, 0, 2, 0, 0, 0), 5),
    # 不相交：station 3／holdings 3 無交集 ⇒ 無任何可配對行動（total=0）
    ("disjoint_3_3", ["T0", "T1", "T2"], ["T5", "T6", "T7"], (0, 0, 3, 3, 0, 0), 3),
])
def test_I2_single_side_or_asymmetric_truncation_is_caught_by_reconciliation(
        name, station, holdings, expect_shape, expect_holdings_n):
    a, c = _cov(_sub(demo._kwargs(N), station, holdings))
    assert _shape(c) == expect_shape, name
    assert _holdings_n(a) == expect_holdings_n, name
    assert c.is_complete is False, name


# ════════════════════════════════════════════════════════════════════
# I2：對稱縮減擋不住（KNOWN_UNFIXED_RISK）；分組各 Top-k 的 False 不是偵測到截斷
# ════════════════════════════════════════════════════════════════════
def _builder_shown_top(kw: dict) -> list:
    return [it.target.symbol for it in assemble_digest(**kw).digest.actions.items]


def test_KNOWN_UNFIXED_RISK_I2_symmetric_truncation_to_displayed_top3_looks_complete_and_shrinks_holdings():
    """兩通道同取 builder 實際顯示的 Top3：coverage 變 3／0／complete（錯判；母集其實 10 筆）。
    補 #1238 未斷言者：`digest.holdings` 筆數由 10 變 3（#1238 只比 actions 與摘要）。"""
    kw = demo._kwargs(N)
    full = assemble_digest(**kw)
    shown = _builder_shown_top(kw)
    assert len(shown) == MAX_ACTIONS
    fed = assemble_digest(**_sub(kw, shown, shown))
    assert fed.coverage.is_complete is True                              # 現行錯誤行為快照（非產品契約）
    assert _shape(fed.coverage) == (3, 0, 0, 0, 0, 0)
    assert full.coverage.is_complete is False and full.coverage.actions_total_eligible == 10
    assert _holdings_n(full) == 10 and _holdings_n(fed) == 3             # 可見差異只在 holdings 筆數
    assert fed.digest.actions == full.digest.actions                     # 與 #1238 一致：actions 看不出


def test_KNOWN_UNFIXED_RISK_I2_group_top1_union_looks_complete():
    """分組（加碼組／減碼組）各取輸入順序前 1 列、聯集 2 筆、兩通道同縮：total=2／omitted=0／complete（錯判）。
    此處「分組」≠「雙側」（雙側＝station_rows／holdings_rows 兩通道）。"""
    kw = demo._kwargs(N)
    keep = ["T0", "T2"]            # T0=add（加碼組首筆）、T2=cut（減碼組首筆）
    a, c = _cov(_sub(kw, keep, keep))
    assert _shape(c) == (2, 0, 0, 0, 0, 0) and c.is_complete is True
    assert _holdings_n(a) == 2
    # 只看其中一個分組單獨組裝也各是 complete —— 單看任一分組的檢查看不出問題
    for single in (["T0"], ["T2"]):
        assert _cov(_sub(kw, single, single))[1].is_complete is True


@pytest.mark.parametrize("keep,expect_total,expect_omitted", [
    (["T0", "T1", "T2", "T3"], 4, 1),                    # 分組各 Top2（聯集 4 筆）
    (["T0", "T1", "T5", "T2", "T3", "T4"], 6, 3),        # 分組各 Top3（聯集 6 筆）
])
def test_I2_group_topk_false_is_display_cap_not_truncation_detection(keep, expect_total, expect_omitted):
    """`is_complete=False` 只因展示上限造成 omitted>0；`total` 仍低報（真值 10）。偵測到截斷的結論**不成立**。"""
    a, c = _cov(_sub(demo._kwargs(N), keep, keep))
    assert (c.actions_total_eligible, c.actions_omitted_count) == (expect_total, expect_omitted)
    assert c.actions_total_eligible < N                  # 低報
    assert (c.holdings_without_station_row, c.station_rows_unmatched) == (0, 0)   # 對帳計數沒有任何訊號
    assert c.is_complete is False and c.actions_omitted_count > 0


# ════════════════════════════════════════════════════════════════════
# I4：禁止預過濾——builder 對「收到」的列如實計數；兩通道同預濾則歸零（KNOWN_UNFIXED_RISK）
# ════════════════════════════════════════════════════════════════════
def _with_invalid(n: int, bad: list) -> dict:
    """n 筆合成輸入；bad＝要帶非空 `_invalid_lights` 的站內列索引。"""
    kw = demo._kwargs(n)
    for i in bad:
        kw["station_rows"][i]["_invalid_lights"] = ["x"]
    return kw


@pytest.mark.parametrize("n,bad", [(4, [3]), (5, [3, 4]), (6, [2, 5])])
def test_I4_received_invalid_rows_are_counted_exactly(n, bad):
    """builder 對收到的 invalid 列計數等於母集中 invalid 數；invalid 列不計入 eligible；is_complete=False。"""
    a, c = _cov(_with_invalid(n, bad))
    assert c.excluded_invalid_rows == len(bad)
    assert c.actions_total_eligible == n - len(bad)
    assert c.is_complete is False


def _prefilter_both(kw: dict, drop: str) -> dict:
    return _sub(kw, [t for t in (r["代號"] for r in kw["station_rows"]) if t != drop],
                [t for t in (r["ticker"] for r in kw["holdings_rows"]) if t != drop])


def test_KNOWN_UNFIXED_RISK_I4_both_channels_prefilter_invalid_row_resets_count_to_complete():
    """4 列（3 eligible＋1 invalid）：收到時 excluded=1／False；兩通道同時預濾該列 ⇒ excluded=0／True（錯判）。"""
    kw = _with_invalid(4, [3])
    assert _cov(kw)[1].excluded_invalid_rows == 1 and _cov(kw)[1].is_complete is False
    pre = _prefilter_both(kw, "T3")
    c = _cov(pre)[1]
    assert (c.excluded_invalid_rows, c.actions_total_eligible, c.actions_omitted_count) == (0, 3, 0)
    assert c.is_complete is True                          # 現行錯誤行為快照（非產品契約）


def test_I4_prefilter_only_station_channel_is_caught_by_reconciliation():
    """只從 station 預濾 invalid 列、holdings 保留 ⇒ holdings_without_station_row=1，is_complete 仍 False。"""
    kw = _with_invalid(4, [3])
    pre = _sub(kw, ["T0", "T1", "T2"], ["T0", "T1", "T2", "T3"])
    c = _cov(pre)[1]
    assert c.holdings_without_station_row == 1 and c.excluded_invalid_rows == 0
    assert c.is_complete is False


def test_I4_prefilter_both_channels_but_eligible_exceeds_cap_still_false_via_omitted():
    """6 列（5 eligible＋1 invalid）兩通道預濾後 eligible=5>MAX_ACTIONS ⇒ omitted=2，仍 False（原因是展示上限，
    **不是**偵測到預濾）；excluded 歸零。"""
    kw = _with_invalid(6, [5])
    assert _cov(kw)[1].excluded_invalid_rows == 1
    c = _cov(_prefilter_both(kw, "T5"))[1]
    assert (c.excluded_invalid_rows, c.actions_total_eligible, c.actions_omitted_count) == (0, 5, 2)
    assert c.is_complete is False


def test_I4_received_unkeyed_held_is_counted_and_both_channel_prefilter_resets_it():
    """無鍵持股（3 列把 T2 自 `holding_keys` 拿掉）：收到時 unkeyed=1／False；兩通道同預濾該列 ⇒ unkeyed=0／True
    （KNOWN_UNFIXED_RISK，同型於 invalid）。"""
    kw = demo._kwargs(3)
    kw["holding_keys"] = {t: v for t, v in kw["holding_keys"].items() if t != "T2"}
    c = _cov(kw)[1]
    assert c.unkeyed_held_count == 1 and c.is_complete is False
    base = demo._kwargs(3)
    pre = _sub(base, ["T0", "T1"], ["T0", "T1"])
    c2 = _cov(pre)[1]
    assert (c2.unkeyed_held_count, c2.actions_total_eligible) == (0, 2)
    assert c2.is_complete is True                         # 現行錯誤行為快照（非產品契約）


# ════════════════════════════════════════════════════════════════════
# I1：assembler／builder 不由 UI Top-N 反推（資料流結構快照）
# ════════════════════════════════════════════════════════════════════
def _names_and_imports(module) -> tuple[set, set]:
    tree = ast.parse(pathlib.Path(module.__file__).read_text(encoding="utf-8"))
    names: set = set()
    imports: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Import):
            imports |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
    return names, imports


@pytest.mark.parametrize("module", [_assembly, _builder], ids=["assembly", "builder"])
def test_I1_assembler_and_builder_have_no_ui_or_top_n_dependency(module):
    """CURRENT STRUCTURE SNAPSHOT：兩模組不 import UI 層（`src.ui*`／`app_ui2`／`streamlit`），也不引用
    `DEFAULT_TOP_N`／`top_n`。⚠️ 這只證明「這兩個模組自身」沒有 Top-N 依賴；呼叫端（未來 headless evidence
    builder）仍可傳入被截斷的輸入——執行期無強制（BACKLOG `OB-ASSEMBLER-FULL-INPUT-INVARIANT`，待 Gate）。"""
    names, imports = _names_and_imports(module)
    assert not {n for n in names if n.lower() in {"default_top_n", "top_n", "topn"}}
    bad = {m for m in imports if m.startswith(("src.ui", "app_ui2", "streamlit"))}
    assert not bad, bad


def test_this_file_is_offline_and_clockless_by_ast():
    """本檔自身：不直接 import streamlit／網路客戶端／LLM SDK，不呼叫時鐘。"""
    tree = ast.parse(THIS_FILE.read_text(encoding="utf-8"))
    forbidden = ("streamlit", "requests", "urllib", "httpx", "socket", "openai", "anthropic", "google.generativeai")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert not a.name.startswith(forbidden), a.name
        elif isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith(forbidden), node.module
        elif isinstance(node, ast.Attribute) and node.attr in {"now", "today", "utcnow", "time", "sleep"}:
            raise AssertionError(f"clock call: {node.attr}")

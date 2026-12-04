"""P3 讀取結局 ↔ `onebrain_holdings_adapter.HoldingsReadSnapshot`／`adapt_holdings_read` 對照（**僅測試**）。

#1312 契約 §4：未來持股健檢 Lens 必須經 `HoldingsReadSnapshot` 取輸入。P3 現在不留的資訊日後拿不回來，所以這裡
用「測試專用轉換器」證明：P3 保留的資訊足以對出 adapter 的**全部 14 個結局**，且每個非 ok 結局 adapter 都回 None（不冒稱零持股）。

⛔ 邊界（硬限制，皆由本檔 AST 守衛強制）：
- 產品碼（`src/`、`shared/`、`app*.py`）**不得 import adapter**；轉換只存在於本測試檔。
- 「整張空表」不對到 `status_empty` 也不對到 `zero_rows`（契約 §C-1 待裁示）：測試只**記錄兩個候選都不會冒稱零持股**，
  轉換器遇到 empty 一律 raise `UndecidedMapping`。
- 無 `portfolio_id`、無組合名概念：快照用 `blank_values_retained=True`（P3 一律保留空白值模式）。
- ⚠️ **P3 來源到不了的結局（撤回 tally 層後）**：`ok` 且**有資料列**的快照需要逐代號清單、分原因的丟列數、重複數、非有限／空白值計數——
  P3 現在只有 `rows_seen`／`rows_dropped`／組合名數（簡單計數、不分原因），**建構不出來**，轉換器遇到就 raise `NotAvailableFromP3`
  （⛔ 不猜、⛔ 不用 0 填）。只有 `ok` 且 `rows_seen == 0`（只有表頭）時證據全為 0，才能對出 `ok` 快照（adapter 回 `zero_rows`）。
全部假 transport、零網路。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import dataclasses
import pathlib
import socket

import pytest

import src.data.portfolio.gsheet_portfolio as GSP
import src.services.onebrain_holdings_adapter as A
from shared.ui2_contract import holdings_read_outcome as OUT
from shared.ui2_contract import holdings_reasons as R
from src.services import ui2_holdings_readonly_service as SVC
from tests.sheet_safety_rw_fakes import api_error
from tests.test_onebrain_holdings_adapter_dormant import snapshot_from_exception
from tests.test_p3_holdings_outcome import SCENARIOS

REPO = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    def _boom(*_a, **_k):
        raise AssertionError("測試不得連網")
    monkeypatch.setattr(socket.socket, "connect", _boom)


#: L0 詞彙 → 資料層／adapter 字串：整份詞彙裡**唯一**字面不同的一項（其餘全部逐字相同；`test_drift_p3_vocab_values_equal…` 釘死）。
L0_TO_L1_RENAMED = {OUT.OUTCOME_TAB_MISSING: GSP.READ_WORKSHEET_MISSING}


class UndecidedMapping(Exception):
    """契約 §C-1 待裁示：『整張空表』對 `status_empty` 還是 `zero_rows` —— 本批不決定。"""


class NotAvailableFromP3(Exception):
    """P3 來源到不了：`ok` 且有資料列的快照需要逐代號與分原因證據，P3 只有簡單計數。"""


# ══════════════════════════════════════════════════════════════════════
# 測試專用轉換器：P3 讀取紀錄 → HoldingsReadSnapshot（⛔ 不得進 production）
# ══════════════════════════════════════════════════════════════════════
#: P3 非資料讀取結局 → adapter 結局。（資料讀取的 ok 只有 0 列能轉；empty 不決定。）
P3_NON_DATA_TO_ADAPTER = {
    OUT.OUTCOME_SCHEMA_MISMATCH: A.OUTCOME_STATUS_SCHEMA_MISMATCH,           # P3 與資料層的狀態路徑一致：走「狀態」
    OUT.OUTCOME_NOT_CONFIGURED: A.OUTCOME_STATUS_OTHER,                      # adapter 無 not_configured：落 status_other（資料層 READ_NOT_CONFIGURED 亦如此，見 dormant 轉換表）
    OUT.OUTCOME_LOGIN_REQUIRED: A.OUTCOME_EXCEPTION_LOGIN_REQUIRED,
    OUT.OUTCOME_PERMISSION_DENIED: A.OUTCOME_EXCEPTION_PERMISSION_DENIED,
    OUT.OUTCOME_SHEET_NOT_FOUND: A.OUTCOME_EXCEPTION_SHEET_NOT_FOUND,
    OUT.OUTCOME_QUOTA_EXCEEDED: A.OUTCOME_EXCEPTION_QUOTA_EXCEEDED,
    OUT.OUTCOME_NETWORK: A.OUTCOME_EXCEPTION_NETWORK,
    OUT.OUTCOME_OTHER: A.OUTCOME_EXCEPTION_OTHER,
    OUT.OUTCOME_AUTH_FAILED: A.OUTCOME_EXCEPTION_OTHER,                      # 授權階段失敗：資料層沒有此類，保守落 other（沒有發生資料讀取）
    OUT.OUTCOME_NOT_OWNER: A.OUTCOME_EXCEPTION_OTHER,
}
#: P3 **不產生**、但 adapter 有的結局（資訊不足以產生，⛔ 不猜）。
ADAPTER_OUTCOMES_P3_CANNOT_PRODUCE = {
    A.OUTCOME_NOT_SELECTED: "P3 沒有選定組合名的概念",
    A.OUTCOME_STATUS_WORKSHEET_MISSING: "Sheets values API 的 400 與分頁不存在無從區分",
    A.OUTCOME_EXCEPTION_WORKSHEET_MISSING: "同上（讀取例外路徑）",
    A.OUTCOME_EXCEPTION_SCHEMA_MISMATCH: "P3 表頭不符走狀態路徑（同資料層的狀態路徑），不走例外路徑",
}


def _zero_rows_snapshot() -> A.HoldingsReadSnapshot:
    """只有表頭（0 資料列）：所有證據必然為 0／空，不需要逐列資訊。"""
    return A.HoldingsReadSnapshot(
        A.OUTCOME_OK, True, kept_tickers=(), source_row_count=0, dropped_blank_ticker=0, dropped_non_numeric=0,
        dropped_non_finite=0, dropped_non_positive=0, dropped_blank_value=0, kept_blank_value_count=0,
        kept_non_finite_count=0, duplicate_ticker_count=0)


def snapshot_from_record(rec: SVC.HoldingsReadRecord) -> A.HoldingsReadSnapshot:
    if rec.outcome == OUT.OUTCOME_OK:
        if rec.rows_seen == 0:
            return _zero_rows_snapshot()
        raise NotAvailableFromP3("ok 且有資料列：P3 沒有逐代號／分原因證據")
    if rec.outcome == OUT.OUTCOME_EMPTY:
        raise UndecidedMapping("§C-1")
    return A.HoldingsReadSnapshot(P3_NON_DATA_TO_ADAPTER[rec.outcome], True)


def _record(name):
    b, _panel, _t = SCENARIOS[name][0]()
    return SVC.read_record(b.session)


# ══════════════════════════════════════════════════════════════════════
# 14 結局逐一驗證
# ══════════════════════════════════════════════════════════════════════
def test_the_conversion_table_accounts_for_every_one_of_the_14_adapter_outcomes():
    produced = {A.OUTCOME_OK, A.OUTCOME_STATUS_EMPTY, *P3_NON_DATA_TO_ADAPTER.values()}
    assert produced | set(ADAPTER_OUTCOMES_P3_CANNOT_PRODUCE) == set(A.ALL_OUTCOMES) and len(A.ALL_OUTCOMES) == 14
    assert not (set(ADAPTER_OUTCOMES_P3_CANNOT_PRODUCE) & produced)
    assert set(P3_NON_DATA_TO_ADAPTER) == set(OUT.ALL_OUTCOMES) - {OUT.OUTCOME_OK, OUT.OUTCOME_EMPTY, *OUT.OUTCOMES_NOT_PRODUCED}


NON_DATA_NAMES = [n for n, v in SCENARIOS.items() if v[1] in P3_NON_DATA_TO_ADAPTER]


@pytest.mark.parametrize("name", NON_DATA_NAMES)
def test_every_p3_non_ok_scenario_converts_and_the_adapter_returns_none_with_the_exact_reason(name):
    rec = _record(name)
    snap = snapshot_from_record(rec)
    assert snap.outcome == P3_NON_DATA_TO_ADAPTER[rec.outcome]
    res = A.adapt_holdings_read(snap)
    assert res.holdings_rows is None                                                       # 絕不 []、絕不冒稱零持股
    assert res.reasons == (A._OUTCOME_REASON[snap.outcome],)
    assert res.kept_positions is None and res.in_u_positions is None
    assert snap.kept_tickers is None and snap.source_row_count is None                    # 計數是未知，不是 0


def test_all_14_adapter_outcomes_are_exercised_end_to_end_or_declared_unproducible():
    seen = set()
    for name in NON_DATA_NAMES:
        seen.add(snapshot_from_record(_record(name)).outcome)
    seen.add(snapshot_from_record(_record("ok_header_only_zero_rows")).outcome)               # ok 只有 0 列能轉
    seen.add(P3_NON_DATA_TO_ADAPTER[OUT.OUTCOME_NOT_CONFIGURED])                          # 設定層：沒有 session 紀錄，由原因碼直接對映（見下一測試）
    seen.add(A.OUTCOME_STATUS_EMPTY)                                                       # 候選（見 §C-1 測試）
    assert seen | set(ADAPTER_OUTCOMES_P3_CANNOT_PRODUCE) == set(A.ALL_OUTCOMES)


def test_not_configured_has_no_session_record_but_converts_from_its_reason_code():
    from src.data.portfolio import sheet_readonly_client as C
    for section in (None, {}, {"enabled": False}):
        cfg, why = C.parse_config(section)
        assert cfg is None
        snap = A.HoldingsReadSnapshot(P3_NON_DATA_TO_ADAPTER[OUT.outcome_for_reason(why)], True)
        res = A.adapt_holdings_read(snap)
        assert res.holdings_rows is None and res.reasons == (A.REASON_READ_STATUS_OTHER,)


def test_ok_with_rows_cannot_be_converted_because_p3_has_no_per_row_evidence():
    rec = _record("ok_rows")
    assert rec.outcome == OUT.OUTCOME_OK and rec.rows_seen == 3
    with pytest.raises(NotAvailableFromP3):
        snapshot_from_record(rec)                                                             # ⛔ 不猜、⛔ 不用 0 填
    names = {f.name for f in dataclasses.fields(rec)}
    assert names == {"outcome", "reason_code", "rows_seen", "rows_dropped", "portfolio_name_count"}
    assert not ({"tally", "kept_tickers", "dropped_by_reason", "duplicate_tickers", "unnamed_rows"} & names)


def test_ok_with_zero_rows_converts_and_the_adapter_still_returns_none_not_zero_holdings():
    rec = _record("ok_header_only_zero_rows")
    snap = snapshot_from_record(rec)
    assert snap.outcome == A.OUTCOME_OK and snap.blank_values_retained is True and snap.source_row_count == 0
    res = A.adapt_holdings_read(snap)
    assert res.holdings_rows is None and res.reasons == (A.REASON_ZERO_ROWS,)               # 0 列 ≠ 零持股


# ══════════════════════════════════════════════════════════════════════
# 契約 §C-1：整張空表 vs ok 但 0 列 —— 分開記錄、不決定
# ══════════════════════════════════════════════════════════════════════
def test_c1_empty_sheet_is_not_mapped_by_p3_and_both_candidates_are_none_never_zero_holdings():
    rec_empty, rec_zero = _record("empty_whole_sheet"), _record("ok_header_only_zero_rows")
    assert (rec_empty.outcome, rec_zero.outcome) == (OUT.OUTCOME_EMPTY, OUT.OUTCOME_OK)
    with pytest.raises(UndecidedMapping):
        snapshot_from_record(rec_empty)                                                      # P3 不替契約決定
    cand_a = A.adapt_holdings_read(A.HoldingsReadSnapshot(A.OUTCOME_STATUS_EMPTY, True))      # 候選 A：status_empty
    cand_b = A.adapt_holdings_read(_zero_rows_snapshot())                                    # 候選 B：ok 計數 0 → zero_rows
    zero = A.adapt_holdings_read(snapshot_from_record(rec_zero))                             # 已決定：ok 0 列 → zero_rows
    assert cand_a.holdings_rows is None and cand_a.reasons == (A.REASON_READ_STATUS_EMPTY,)
    assert cand_b.holdings_rows is None and cand_b.reasons == (A.REASON_ZERO_ROWS,)
    assert zero.holdings_rows is None and zero.reasons == (A.REASON_ZERO_ROWS,)
    assert rec_empty.rows_seen == 0 == rec_zero.rows_seen                                    # 計數相同 ⇒ 沒有結局欄位就分不出來（P3 因此保留 outcome）


def test_empty_is_never_one_of_the_two_adapter_outcome_strings_by_accident():
    assert OUT.OUTCOME_EMPTY == A.OUTCOME_STATUS_EMPTY                                       # 字串值鏡像（漂移守衛）；但 P3 不據此自動映射
    assert OUT.OUTCOME_EMPTY not in P3_NON_DATA_TO_ADAPTER


# ══════════════════════════════════════════════════════════════════════
# 與資料層 classify_read_error 交叉驗證；補 401／未設定
# ══════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("exc,p3_reason", [
    (api_error(403, "PERMISSION_DENIED"), R.REASON_HTTP_403),
    (api_error(404, "NOT_FOUND"), R.REASON_HTTP_404),
    (api_error(429, "RESOURCE_EXHAUSTED"), R.REASON_HTTP_429),
    (ConnectionError("x"), R.REASON_NETWORK),
    (GSP.LoginRequiredError("x"), R.REASON_LOGGED_OUT),
])
def test_p3_outcome_equals_the_legacy_classification_where_the_legacy_one_exists(exc, p3_reason):
    legacy = GSP.classify_read_error(exc)
    assert OUT.outcome_for_reason(p3_reason) == legacy                                       # 字串值逐一相等（login_required／permission_denied／…）
    snap = snapshot_from_exception(exc)
    assert snap.outcome == P3_NON_DATA_TO_ADAPTER[OUT.outcome_for_reason(p3_reason)]


def test_deliberate_differences_from_the_legacy_classifier_are_pinned():
    # 401：資料層 classify_read_error 沒有專屬分類（落 error:APIError）；P3 歸 login_required（規格需求 3）
    assert GSP.classify_read_error(api_error(401, "UNAUTHENTICATED")).startswith(GSP.READ_ERROR_OTHER_PREFIX)
    assert OUT.outcome_for_reason(R.REASON_HTTP_401) == OUT.OUTCOME_LOGIN_REQUIRED == GSP.READ_ERROR_LOGIN_REQUIRED
    # 未設 Sheet ID：資料層 READ_NOT_CONFIGURED 與其他錯誤並列；P3 獨立一類，且不等於 other
    assert OUT.OUTCOME_NOT_CONFIGURED == GSP.READ_NOT_CONFIGURED != OUT.OUTCOME_OTHER
    # 5xx／其他 HTTP：資料層 error:<型別>；P3 other
    assert GSP.classify_read_error(api_error(500, "INTERNAL")).startswith(GSP.READ_ERROR_OTHER_PREFIX)
    assert OUT.outcome_for_reason(R.REASON_HTTP_5XX) == OUT.OUTCOME_OTHER


# ══════════════════════════════════════════════════════════════════════
# 詞彙漂移守衛：P3 詞彙必須涵蓋資料層全部 READ_* ／ READ_ERROR_*
# ══════════════════════════════════════════════════════════════════════
def _l1_status_values():
    vals = {v for k, v in vars(GSP).items() if k.startswith("READ_") and not k.startswith("READ_ERROR_") and isinstance(v, str)}
    return vals | {GSP.TALLY_NOT_SELECTED}


def _l1_error_values():
    return {v for k, v in vars(GSP).items() if k.startswith("READ_ERROR_") and k != "READ_ERROR_OTHER_PREFIX" and isinstance(v, str)}


def test_drift_p3_vocab_covers_every_l1_read_status_and_error_class():
    l0_in_l1_names = {L0_TO_L1_RENAMED.get(v, v) for v in OUT.ALL_OUTCOMES}                # 唯一改名項先翻回資料層字串再比
    assert _l1_status_values() <= l0_in_l1_names, "資料層新增 READ_* ⇒ P3 結局詞彙須跟上"
    assert _l1_error_values() <= l0_in_l1_names, "資料層新增 READ_ERROR_* ⇒ P3 結局詞彙須跟上"
    assert GSP.READ_ERROR_OTHER_PREFIX.rstrip(":") == "error" and OUT.OUTCOME_OTHER == "other"      # error:<型別> 一律收 other


def test_drift_p3_vocab_values_equal_the_l1_and_adapter_strings():
    # 唯一的字面差異：L0 詞彙 `tab_missing`（既有 L0 守衛 test_ui2_batch3 不准該目錄識別字帶資料層字樣）↔ 資料層／adapter 的 `worksheet_missing`。
    # 對映只存在於測試；語意一對一、不更粗。
    assert OUT.OUTCOME_TAB_MISSING == "tab_missing" != GSP.READ_WORKSHEET_MISSING == "worksheet_missing"
    assert L0_TO_L1_RENAMED == {OUT.OUTCOME_TAB_MISSING: GSP.READ_WORKSHEET_MISSING}
    assert (OUT.OUTCOME_OK, OUT.OUTCOME_EMPTY, OUT.OUTCOME_SCHEMA_MISMATCH,
            OUT.OUTCOME_NOT_CONFIGURED, OUT.OUTCOME_NOT_SELECTED) == (
        GSP.READ_OK, GSP.READ_EMPTY, GSP.READ_SCHEMA_MISMATCH,
        GSP.READ_NOT_CONFIGURED, GSP.TALLY_NOT_SELECTED)
    assert (OUT.OUTCOME_LOGIN_REQUIRED, OUT.OUTCOME_PERMISSION_DENIED, OUT.OUTCOME_SHEET_NOT_FOUND,
            OUT.OUTCOME_QUOTA_EXCEEDED, OUT.OUTCOME_NETWORK) == (
        GSP.READ_ERROR_LOGIN_REQUIRED, GSP.READ_ERROR_PERMISSION_DENIED, GSP.READ_ERROR_SHEET_NOT_FOUND,
        GSP.READ_ERROR_QUOTA_EXCEEDED, GSP.READ_ERROR_NETWORK)
    for adapter_outcome in A.ALL_OUTCOMES:                                                  # adapter 的每個 exception_* 都能在 P3 詞彙找到字串對應（或明列不產生）
        if adapter_outcome.startswith("exception_"):
            base = adapter_outcome[len("exception_"):]
            base = {v: k for k, v in L0_TO_L1_RENAMED.items()}.get(base, base)      # 唯一改名：資料層名 → L0 詞彙名
            assert base in OUT.ALL_OUTCOMES, adapter_outcome
    assert OUT.OUTCOME_TAB_MISSING in OUT.OUTCOMES_NOT_PRODUCED
    assert L0_TO_L1_RENAMED[OUT.OUTCOME_TAB_MISSING] == A.OUTCOME_EXCEPTION_WORKSHEET_MISSING.replace("exception_", "") == A.OUTCOME_STATUS_WORKSHEET_MISSING


def test_drift_every_p3_outcome_is_accounted_for_in_the_conversion_or_declared_data_read():
    accounted = set(P3_NON_DATA_TO_ADAPTER) | {OUT.OUTCOME_OK, OUT.OUTCOME_EMPTY} | set(OUT.OUTCOMES_NOT_PRODUCED)
    assert accounted == set(OUT.ALL_OUTCOMES), "新增 P3 結局卻沒在轉換表／不產生清單登記"


def test_drift_the_converter_rejects_a_status_it_does_not_know():
    import types
    with pytest.raises(KeyError):
        snapshot_from_record(types.SimpleNamespace(outcome="brand_new_outcome"))          # 未知結局不得被默默轉成某個結局


# ══════════════════════════════════════════════════════════════════════
# 單向依賴：產品碼不得 import adapter（轉換只存在於測試）
# ══════════════════════════════════════════════════════════════════════
def _imports_adapter(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any("onebrain_holdings_adapter" in a.name for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if "onebrain_holdings_adapter" in mod or any(a.name == "onebrain_holdings_adapter" for a in node.names):
                return True
    return False


def test_no_product_module_imports_the_adapter():
    offenders = []
    for root in ("src", "shared", "scripts"):
        for p in (REPO / root).rglob("*.py"):
            if p.name == "onebrain_holdings_adapter.py":
                continue
            if _imports_adapter(p):
                offenders.append(str(p.relative_to(REPO)))
    for p in REPO.glob("app*.py"):
        if _imports_adapter(p):
            offenders.append(p.name)
    assert offenders == [], offenders


@pytest.mark.parametrize("rel", [
    "shared/ui2_contract/holdings_read_outcome.py", "src/data/portfolio/sheet_readonly_client.py",
    "src/services/ui2_holdings_readonly_service.py", "src/services/ui2/holdings_vm.py",
])
def test_p3_product_files_do_not_import_the_adapter_even_by_attribute(rel):
    path = REPO / rel
    assert not _imports_adapter(path)
    tree = ast.parse(path.read_text(encoding="utf-8"))                                      # 只看程式碼節點；docstring 提到名字不算
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not ({"HoldingsReadSnapshot", "adapt_holdings_read", "HoldingsAdapterResult"} & used)


def test_the_converter_stays_in_tests_only():
    assert not hasattr(SVC, "snapshot_from_record") and not hasattr(OUT, "snapshot_from_record")

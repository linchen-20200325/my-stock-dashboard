"""FUI-ADHOC-ISOLATION-GUARDS（Freeze §3.2「查一檔＝session-only」七項；tests-only，不改 src，無豁免／白名單）。

七項：⛔ 自動 加入持股／加入觀察／加入 candidate pool／改 strategy／寫 Sheet／改 Risk Cap／改 ranking。
  (i)  靜態：`tests/test_ui2_batch3.py::_ISOLATION_BANNED` 只加詞（`_ISOLATION_BANNED_WRITE_SURFACE`）；本檔把這批新詞的掃描範圍
       擴到 src/ui2 全部（含 views／shell／components）、src/services/ui2、app_ui2.py；每個新詞各一個負控。
  (ii) 行為：同一個 fixture，查一檔前後的持股／排名·候選池／allocation／Risk Cap 輸入物件必須相等（純函式層），
       寫入點（Sheet／持股／watchlist／Risk Cap 鎖）以 monkeypatch 換成「被呼叫即失敗」，執行查一檔流程斷言零呼叫。
詞表定義：holdings 只配 add_／append_／save_／write_／set_／update_／remove_（不配 apply_：`apply_holdings` 是純函式疊加、
不寫入——其「不就地修改輸入」由 (ii) 覆蓋）；apply_ 只配 risk_cap／strategy／ranking；不加 watch 類詞。
"""
from __future__ import annotations

import copy
import pathlib

import pytest

from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState, HoldingsAuthView, HoldingsReadView
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_HOLD, P4_TARGET
from src.services.ui2.holdings_vm import apply_holdings
from src.services.ui2.real_canonical import RealFeedSnapshot, real_canonical
from tests.fixtures.ui2_preview_feed import get_preview_page_vm
from tests.fixtures.ui2_scenarios import SCENARIO_IDS, fake_canonical
from tests.test_ui2_batch3 import (
    _ISOLATION_BANNED, _ISOLATION_BANNED_V1, _ISOLATION_BANNED_WRITE_SURFACE, _ISOLATION_EXTRA_WRITE_VERBS, check_adhoc_isolation,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _scope() -> list[pathlib.Path]:
    files = [p for d in ("src/ui2", "src/services/ui2") for p in (ROOT / d).rglob("*.py") if "__pycache__" not in p.parts]
    return sorted(files + [ROOT / "app_ui2.py"])


_SCOPE = _scope()


# ════════════════════════════════════════════════════════════════════
# (i) 靜態：新詞掃整個 UI2 寫入面
# ════════════════════════════════════════════════════════════════════
def test_scope_covers_all_views_and_services_and_entry():
    rel = {p.relative_to(ROOT).as_posix() for p in _SCOPE}
    for must in ("app_ui2.py", "src/ui2/views/target.py", "src/ui2/views/hold.py", "src/ui2/views/me.py",
                 "src/ui2/views/_holdings_controls.py", "src/ui2/shell/app.py", "src/ui2/components/html.py",
                 "src/services/ui2/holdings_vm.py", "src/services/ui2/real_feed.py"):
        assert must in rel, f"掃描範圍漏了 {must}"
    assert len(rel) >= 25


def test_word_list_is_add_only_and_keeps_every_v1_word():
    assert _ISOLATION_BANNED[:len(_ISOLATION_BANNED_V1)] == _ISOLATION_BANNED_V1          # 只加詞：舊詞原序保留
    assert set(_ISOLATION_BANNED_V1) <= set(_ISOLATION_BANNED)


def test_word_list_boundaries_holdings_never_with_apply_and_no_watch_words():
    ws = set(_ISOLATION_BANNED_WRITE_SURFACE)
    assert not ({"apply_holding", "apply_holdings"} & ws)                                  # 持股唯讀疊加不誤傷
    assert not any("watch" in w for w in ws)                                               # 不新增 watch 類詞
    for n in ("strategy", "risk_cap", "ranking"):
        assert f"apply_{n}" in ws
    for v in ("add", "append", "save", "write", "set", "update", "remove"):
        assert f"{v}_holdings" in ws and f"{v}_holding" in ws


@pytest.mark.parametrize("path", _SCOPE, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_ui2_write_surface_has_no_isolation_violations_for_the_new_words(path):
    assert check_adhoc_isolation(path.read_text(encoding="utf-8"), _ISOLATION_BANNED_WRITE_SURFACE) == []


#: 七項各對應的負控：每個新詞各一個（缺詞＝缺負控 ⇒ 下方完整性測試轉紅）。
_PROJECTIONS = {w: f"def x(s):\n    {w}(s)\n" for w in _ISOLATION_BANNED_WRITE_SURFACE}
_PROJECTIONS["add_to_holdings"] = "add_to_holdings(s)\n"
_PROJECTIONS["candidate_pool"] = "candidate_pool.append(s)\n"
_PROJECTIONS["write_sheet"] = "ws.write_sheet(s)\n"


@pytest.mark.parametrize("word", _ISOLATION_BANNED_WRITE_SURFACE)
def test_every_new_word_has_a_negative_control_that_turns_red(word):
    clean = "def x(s):\n    return s\n"
    assert check_adhoc_isolation(clean, _ISOLATION_BANNED_WRITE_SURFACE) == []
    assert check_adhoc_isolation(_PROJECTIONS[word] + clean, _ISOLATION_BANNED_WRITE_SURFACE), word
    assert check_adhoc_isolation(_PROJECTIONS[word] + clean), word                         # 合併詞表（batch3 同一判準）亦紅


@pytest.mark.parametrize("injected", [
    "add_to_holdings(t)\n", "candidate_pool.append(t)\n", "set_strategy('x')\n", "write_sheet(ws)\n",
    "apply_risk_cap(v)\n", "update_ranking(r)\n", "from m import save_holdings\n", "obj.append_holding(t)\n",
])
def test_seven_item_examples_from_the_gap_report_are_now_caught(injected):
    """G1 缺口逐項（加入持股／candidate pool／改 strategy／寫 Sheet／改 Risk Cap／改 ranking）的實際寫法。"""
    assert check_adhoc_isolation(injected, _ISOLATION_BANNED_WRITE_SURFACE)


def test_read_only_holdings_page_naming_is_not_hit():
    ok = "def apply_holdings(c, r):\n    return c\nx = holdings_table\nadd_watch_cta = None\nrisk_cap_text = 1\n"
    assert check_adhoc_isolation(ok, _ISOLATION_BANNED_WRITE_SURFACE) == []


def test_scanner_acts_on_real_files(tmp_path):
    real = (ROOT / "src/ui2/views/hold.py").read_text(encoding="utf-8")
    assert check_adhoc_isolation(real, _ISOLATION_BANNED_WRITE_SURFACE) == []
    assert check_adhoc_isolation("add_to_holdings(1)\n" + real, _ISOLATION_BANNED_WRITE_SURFACE)


# ════════════════════════════════════════════════════════════════════
# (ii) 行為：查一檔前後，持股／排名·候選池／allocation／Risk Cap 輸入相等；寫入點零呼叫
# ════════════════════════════════════════════════════════════════════
SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)
_ROWS = (HoldingRowView("2330", 3, 600.5), HoldingRowView("0050", None, 150))
_READ = HoldingsReadView(HoldingsAuthView(HoldingsAuthState.AUTHORIZED), rows=_ROWS, rows_seen=2,
                         read_at="2026-01-01T00:00:00+00:00")
_RAWS = ("2330", "0050", " 2330 ", "", "abc", "99999999", "<script>", "2330;DROP")


def _snapshot_state(scenario: str):
    """查一檔會「不得改變」的物件：持股 canonical（套用後）、排名／候選池（標的頁 curated VM）、allocation 與 Risk Cap 輸入（市場／標的 canonical）。"""
    hold = apply_holdings(real_canonical(P4_HOLD, SNAP), _READ, operable=True)
    curated = get_preview_page_vm(P4_TARGET, scenario, mode=MODE_CURATED)
    return {"holdings": copy.deepcopy(dict(hold)), "ranking_pool": copy.deepcopy(curated),
            "target_canonical": copy.deepcopy(fake_canonical(P4_TARGET, scenario)),
            "read_view": copy.deepcopy(_READ)}


class _Tripwire(AssertionError):
    pass


def _arm_write_tripwires(monkeypatch) -> list[str]:
    """把所有寫入點換成「被呼叫即記錄並失敗」。回傳被呼叫清單（斷言為空）。"""
    calls: list[str] = []

    def mk(name):
        def boom(*a, **k):
            calls.append(name)
            raise _Tripwire(name)
        return boom

    from src.data.portfolio import gsheet_portfolio as G
    for name in ("_write_whole_sheet", "_ws_for_write", "_ft_worksheet_for_write", "save_portfolio",
                 "save_stock_watchlist", "add_to_stock_watchlist", "delete_portfolio", "delete_stock_watchlist",
                 "append_forward_test_picks", "create_new_sheet", "rename_sheet"):
        monkeypatch.setattr(G, name, mk(f"gsheet_portfolio.{name}"))
    from src.services import risk_cap_apply as RA
    monkeypatch.setattr(RA, "compute_and_lock_risk_cap", mk("risk_cap_apply.compute_and_lock_risk_cap"))
    from src.services import macro_state_locker as ML
    monkeypatch.setattr(ML.MacroStateLocker, "_write_state_lock", mk("MacroStateLocker._write_state_lock"))
    return calls


def _run_lookup_flow(scenario: str):
    from src.ui2.views.target import lookup_submission_view
    views = [lookup_submission_view(r) for r in _RAWS]
    vms = [get_preview_page_vm(P4_TARGET, scenario, mode=MODE_LOOKUP),
           get_preview_page_vm(P4_TARGET, scenario, mode=MODE_CURATED)]
    return views, vms


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_lookup_flow_leaves_holdings_ranking_allocation_riskcap_inputs_equal_and_writes_nothing(monkeypatch, scenario):
    calls = _arm_write_tripwires(monkeypatch)
    before = _snapshot_state(scenario)
    held_read = _READ
    held_canonical = real_canonical(P4_HOLD, SNAP)
    held_canonical_before = copy.deepcopy(dict(held_canonical))
    _run_lookup_flow(scenario)
    # apply_holdings 本身也在流程中被呼叫：不就地修改輸入（docs：不就地修改輸入）
    out = apply_holdings(held_canonical, held_read, operable=True)
    assert dict(held_canonical) == held_canonical_before and out is not held_canonical
    after = _snapshot_state(scenario)
    assert after == before, [k for k in before if before[k] != after[k]]
    assert calls == [], f"查一檔流程碰到寫入點：{calls}"


def test_apply_holdings_does_not_mutate_its_inputs_and_returns_a_new_mapping():
    """持股唯讀疊加的證據斷言（取代字面名稱守衛）：apply_holdings 前後輸入物件相等；AUTHORIZED 有列時回傳新物件。"""
    canonical = real_canonical(P4_HOLD, SNAP)
    c_before, r_before = copy.deepcopy(dict(canonical)), copy.deepcopy(_READ)
    out = apply_holdings(canonical, _READ, operable=True)
    assert dict(canonical) == c_before and _READ == r_before
    assert out is not canonical and out != canonical                    # 有套用結果，但輸入沒被動到
    assert apply_holdings(canonical, None) is canonical                  # 無資料：原樣回傳同一物件


def test_tripwires_really_fire_on_write_calls_so_zero_calls_is_meaningful(monkeypatch):
    calls = _arm_write_tripwires(monkeypatch)
    from src.data.portfolio import gsheet_portfolio as G
    from src.services import risk_cap_apply as RA
    with pytest.raises(_Tripwire):
        G.save_portfolio("x", [])
    with pytest.raises(_Tripwire):
        RA.compute_and_lock_risk_cap(None)
    assert calls == ["gsheet_portfolio.save_portfolio", "risk_cap_apply.compute_and_lock_risk_cap"]


def test_state_equality_check_bites_when_a_lookup_mutates_the_holdings_or_ranking(monkeypatch):
    """負控：模擬「查一檔」偷改持股／排名 ⇒ 相等斷言必須紅。"""
    before = _snapshot_state(SCENARIO_IDS[0])
    tampered = copy.deepcopy(before)
    tampered["holdings"]["extra"] = "2330"
    assert tampered != before
    tampered2 = copy.deepcopy(before)
    tampered2["target_canonical"] = {**tampered2["target_canonical"], "rank": ["X"]}
    assert tampered2 != before


# ════════════════════════════════════════════════════════════════════
# (iii) O1 非作者缺口（#1608 QA）：寫入動詞前綴補齊（單調加嚴；無豁免）
# ════════════════════════════════════════════════════════════════════
_O1_VERBS = ("insert", "push", "upsert", "create", "delete", "replace", "persist", "store", "commit", "sync",
             "submit", "patch", "merge", "drop")


def test_put_is_deliberately_excluded_so_benign_input_output_names_are_not_hit():
    """AI2 裁示：put_ 不收（input_holdings／output_holdings 為良性唯讀識別字）。"""
    assert not any(w.startswith("put_") for w in _ISOLATION_BANNED_WRITE_SURFACE)
    assert check_adhoc_isolation("def f(input_holdings):\n    return output_holdings\n", _ISOLATION_BANNED_WRITE_SURFACE) == []


def test_extra_verbs_are_exactly_the_o1_list_and_cover_every_noun():
    assert set(_ISOLATION_EXTRA_WRITE_VERBS) == set(_O1_VERBS)
    ws = set(_ISOLATION_BANNED_WRITE_SURFACE)
    for n in ("holding", "holdings", "strategy", "risk_cap", "ranking"):
        for v in _O1_VERBS:
            assert f"{v}_{n}" in ws, f"{v}_{n}"
    assert {"create_sheet", "rename_sheet", "delete_sheet", "insert_sheet", "save_portfolio", "delete_portfolio"} <= ws


@pytest.mark.parametrize("injected", [
    "delete_holdings(t)\n", "create_holdings(t)\n", "upsert_ranking(r)\n", "obj.persist_risk_cap(x)\n",
    "from m import replace_strategy\n", "store_holding(t)\n", "drop_ranking(r)\n", "sync_holdings(t)\n",
    "gs.delete_portfolio(n)\n", "gs.create_sheet(n)\n", "candidate_pool.insert(0, t)\n",
])
def test_o1_missed_verbs_are_now_caught(injected):
    assert check_adhoc_isolation(injected, _ISOLATION_BANNED_WRITE_SURFACE)
    assert check_adhoc_isolation(injected)                                                 # 合併詞表亦紅


def test_apply_holdings_boundary_unchanged_after_verb_additions():
    ws = set(_ISOLATION_BANNED_WRITE_SURFACE)
    assert not ({"apply_holding", "apply_holdings"} & ws)
    assert not any("watch" in w for w in ws)
    assert check_adhoc_isolation("def apply_holdings(c, r):\n    return c\n", _ISOLATION_BANNED_WRITE_SURFACE) == []


def test_new_verbs_have_no_waiver_or_scope_narrowing():
    """單調加嚴：掃描範圍仍是整個 UI2（≥25 檔），舊詞原序保留，且新詞表沒有重複詞。"""
    assert len(_SCOPE) >= 25
    assert len(set(_ISOLATION_BANNED_WRITE_SURFACE)) == len(_ISOLATION_BANNED_WRITE_SURFACE)
    assert _ISOLATION_BANNED[:len(_ISOLATION_BANNED_V1)] == _ISOLATION_BANNED_V1


# ════════════════════════════════════════════════════════════════════
# (iv) O1 追補（#1623 SHOULD／NIT）：動詞補齊＋易撞字動詞改左邊界比對（單調加嚴，無豁免）
# ════════════════════════════════════════════════════════════════════
from tests.test_ui2_batch3 import (  # noqa: E402
    _ISOLATION_BOUNDARY_VERBS, _ISOLATION_COLLECTION_VERBS, _ISOLATION_HOLDINGS_EXTRA_VERBS,
    _ISOLATION_PORTFOLIO_EXTRA_VERBS, _ISOLATION_SHEET_EXTRA_VERBS)


def test_o1_followup_verbs_cover_every_noun():
    ws = set(_ISOLATION_BANNED_WRITE_SURFACE)
    assert set(_ISOLATION_COLLECTION_VERBS) == {"add", "append", "remove"}
    assert set(_ISOLATION_HOLDINGS_EXTRA_VERBS) == {"clear", "assign", "upload", "post", "send"}
    for n in ("strategy", "risk_cap", "ranking"):
        for v in _ISOLATION_COLLECTION_VERBS:
            assert f"{v}_{n}" in ws, f"{v}_{n}"
    for n in ("holding", "holdings"):
        for v in _ISOLATION_HOLDINGS_EXTRA_VERBS:
            assert f"{v}_{n}" in ws, f"{v}_{n}"
    for v in _ISOLATION_SHEET_EXTRA_VERBS:
        assert f"{v}_sheet" in ws
    for v in _ISOLATION_PORTFOLIO_EXTRA_VERBS:
        assert f"{v}_portfolio" in ws
    assert not ({"apply_holding", "apply_holdings"} & ws)               # 持股唯讀疊加邊界不變
    assert not any("watch" in w for w in ws)


@pytest.mark.parametrize("injected", [
    "add_strategy(x)\n", "obj.append_ranking(r)\n", "remove_risk_cap(c)\n", "clear_holdings(t)\n",
    "assign_holding(t)\n", "upload_holdings(f)\n", "post_holdings(t)\n", "send_holding(t)\n",
    "gs.add_sheet(n)\n", "gs.clear_sheet(n)\n", "gs.set_sheet(n)\n", "write_portfolio(p)\n",
    "update_portfolio(p)\n", "gs.create_portfolio(n)\n", "rename_portfolio(a, b)\n", "from m import append_portfolio\n",
])
def test_o1_followup_verbs_are_caught(injected):
    assert check_adhoc_isolation(injected, _ISOLATION_BANNED_WRITE_SURFACE)
    assert check_adhoc_isolation(injected)


@pytest.mark.parametrize("benign", [
    "dispatch_holdings", "restore_holdings", "async_holdings", "recreate_ranking", "backdrop_ranking",
    "repost_holdings", "resend_holdings", "reassign_holdings", "reupload_holdings",
])
def test_boundary_matching_does_not_hit_benign_english_prefixes(benign):
    assert check_adhoc_isolation(f"def f(s):\n    {benign}(s)\n", _ISOLATION_BANNED_WRITE_SURFACE) == []


@pytest.mark.parametrize("word", [w for w in _ISOLATION_BANNED_WRITE_SURFACE
                                  if w.split("_", 1)[0] in _ISOLATION_BOUNDARY_VERBS and "_" in w])
@pytest.mark.parametrize("shape", ["_{w}", "do_{w}", "self.{w}", "x.do_{w}_now", "{w}_v2"])
def test_boundary_matching_never_loosens_separated_names(word, shape):
    """不放寬：識別字開頭、`_` 之後、屬性呼叫、帶尾綴者，邊界比對與修前子字串比對結論相同（仍紅）。"""
    name = shape.format(w=word)
    src = f"def f(s):\n    {name}(s)\n"          # 守衛看「識別字被引用」（Name／Attribute），不看 def 名稱
    assert check_adhoc_isolation(src, _ISOLATION_BANNED_WRITE_SURFACE), name


def test_boundary_verbs_are_exactly_the_known_false_positive_prone_set():
    assert _ISOLATION_BOUNDARY_VERBS == {"patch", "store", "sync", "create", "drop", "push", "post", "send",
                                         "assign", "upload"}
    assert not any(v in {"add", "append", "write", "save", "set", "update", "remove", "delete", "insert"}
                   for v in _ISOLATION_BOUNDARY_VERBS)                 # 核心寫入動詞維持原子字串比對
    assert check_adhoc_isolation("def f(s):\n    xadd_holdings(s)\n", _ISOLATION_BANNED_WRITE_SURFACE)

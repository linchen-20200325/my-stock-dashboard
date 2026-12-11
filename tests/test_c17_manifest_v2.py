"""Q34：C17 隔離 manifest schema_version=2（版本／生效當期／證據欄）＋反向覆蓋 fail-closed。

規格：G1 Q34 草案（01:59Z）＋AI2 定案（02:01Z S-1…S-5／N-1；覆蓋 G1 全文相關處）。
  S-1 effective_quarters 只能恰含一季＝當期（人工宣告；不由程式導出）；S-2 generated_at＝UTC aware 且 ≤ 執行當下；
  S-3 manifest_version type is int 且 ≥ C17_MIN_MANIFEST_VERSION（程式常數）；S-4 reviewed_by 只存角色碼、公開 log 不含 reviewed_by／basis；
  S-5 v2「entries:[]＋effective=[當期]＋欄位齊」＝已審空名單（合法 no-op）；無 effective 或 v1 → 拒收；N-1 只接受 schema_version==2。
旗標預設關＝完全不讀 manifest（與 main 位元相同）。換季後首次凍結在人工更新 manifest 前必 exit 1（刻意 fail-closed）。離線。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

import scripts.update_forward_test_freeze as S
import shared.c17_quarantine as Q

REPO = Path(__file__).resolve().parents[1]
META = {"roc_year": 115, "season": 2, "prev_roc_year": 114}
NOW = dt.datetime(2026, 12, 11, 3, 0, tzinfo=dt.timezone.utc)


def _entry(sid="1599", season="115Q2"):
    return {"stock_id": sid, "season": season, "reason": "r", "data_version": "dv", "release_condition": "rc"}


def _m(**over):
    d = {"schema_version": 2, "manifest_version": Q.C17_MIN_MANIFEST_VERSION, "effective_quarters": ["115Q2"],
         "covered_quarters": ["114Q2", "115Q2"],
         "snapshot_source": "MOPS:t163sb04", "snapshot_updated_at": "2026-12-01",
         "generated_at": "2026-12-01T00:00:00Z", "basis": "PR#1700", "reviewed_by": "G1", "entries": [_entry()]}
    d.update(over)
    return {k: v for k, v in d.items() if v is not _DEL}


_DEL = object()


def _write(tmp_path, d):
    p = tmp_path / "m.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return p


def _apply(tmp_path, d, codes=("2330", "1599"), meta=META, monkeypatch=None, loaded=("114Q2", "115Q2")):
    p = _write(tmp_path, d)
    orig = Q.load_manifest_v2
    monkeypatch.setattr(Q, "load_manifest_v2", lambda *a, **k: orig(p, now=NOW))
    return S._apply_c17_quarantine(list(codes), meta, requested_n=len(codes), loaded_seasons=loaded)


# ── A 覆蓋 ──
def test_a1_current_in_effective_blocks_hit_keeps_order(tmp_path, monkeypatch):
    kept, note, ok = _apply(tmp_path, _m(), codes=("2330", "1599", "2454"), monkeypatch=monkeypatch)
    assert kept == ["2330", "2454"] and ok and "actual_n=2" in note


def test_a2_reviewed_empty_list_is_legal_noop(tmp_path, monkeypatch):                 # S-5
    kept, note, ok = _apply(tmp_path, _m(entries=[]), monkeypatch=monkeypatch)
    assert kept == ["2330", "1599"] and ok


# ── B 缺季（反向覆蓋）──
def test_b4_current_not_in_effective_raises_even_with_empty_entries(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="未涵蓋當期"):
        _apply(tmp_path, _m(effective_quarters=["115Q1"], covered_quarters=["114Q1", "115Q1", "114Q2", "115Q2"], entries=[]), monkeypatch=monkeypatch)


def test_b5_current_not_in_effective_with_old_rows_raises_uncovered(tmp_path, monkeypatch):
    with pytest.raises(ValueError):
        _apply(tmp_path, _m(effective_quarters=["114Q4"], covered_quarters=["113Q4", "114Q4", "114Q2"], entries=[_entry("1776", "114Q2")]), monkeypatch=monkeypatch)


def test_b6_entry_season_outside_current_and_prior_year_rejected_at_load(tmp_path):
    with pytest.raises(Q.ManifestError, match="outside"):
        Q.validate_manifest_v2(_m(entries=[_entry("1599", "115Q3")]), now=NOW)


def test_season_roll_without_manifest_update_fails_closed_main_exit1(tmp_path, monkeypatch, capsys):
    """換季後首次凍結（meta 滾到 115Q3）而 manifest 仍宣告 115Q2 → 例外（main 回 1）；不得因『刪光舊列』變成靜默放行。"""
    with pytest.raises(ValueError):
        _apply(tmp_path, _m(), meta={"roc_year": 115, "season": 3, "prev_roc_year": 114}, monkeypatch=monkeypatch)
    with pytest.raises(ValueError):
        _apply(tmp_path, _m(entries=[]), meta={"roc_year": 115, "season": 3, "prev_roc_year": 114}, monkeypatch=monkeypatch)


# ── C 版本 ──
@pytest.mark.parametrize("mv", [Q.C17_MIN_MANIFEST_VERSION - 1, 0, -1, True, False, 1.0, "1", None])
def test_c7_c9_manifest_version_floor_and_type(mv):
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(manifest_version=mv), now=NOW)


def test_c_floor_and_above_pass():
    Q.validate_manifest_v2(_m(manifest_version=Q.C17_MIN_MANIFEST_VERSION), now=NOW)
    Q.validate_manifest_v2(_m(manifest_version=Q.C17_MIN_MANIFEST_VERSION + 5), now=NOW)


def test_c_missing_manifest_version_rejected():
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(manifest_version=_DEL), now=NOW)


def test_c8_v1_legacy_rejected_by_v2_path_and_main_returns_1(tmp_path, monkeypatch):           # N-1／S-5
    v1 = {"_comment": "x", "version": 1, "entries": [_entry()]}
    with pytest.raises(Q.ManifestError, match="schema_version"):
        Q.validate_manifest_v2(v1, now=NOW)
    p = _write(tmp_path, v1)
    monkeypatch.setattr(Q, "MANIFEST_PATH", p)
    monkeypatch.setattr(Q, "load_manifest_v2", lambda path=p, **k: Q.validate_manifest_v2(json.loads(Path(path).read_text(encoding="utf-8")), now=NOW))
    with pytest.raises(Q.ManifestError):
        S._apply_c17_quarantine(["2330"], META, requested_n=1)


@pytest.mark.parametrize("sv", [None, 1, 3, 2.0, True, "2"])
def test_n1_only_schema_version_2(sv):
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(schema_version=sv), now=NOW)


def test_n1_legacy_version_key_may_coexist_but_not_decide():
    Q.validate_manifest_v2(_m(version=1), now=NOW)
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2({**_m(schema_version=_DEL), "version": 2}, now=NOW)


# ── D 畸形 ──
@pytest.mark.parametrize("eq", [[], ["115Q1", "115Q2"], ["115Q2", "115Q2"], ["115q2"], ["115Q5"], ["15Q2"], "115Q2", None, [115], [None]])
def test_d10_effective_must_be_exactly_one_wellformed_quarter(eq):                 # S-1
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(effective_quarters=eq), now=NOW)


@pytest.mark.parametrize("ga", [None, "", "  ", "not-a-date", "2026-12-01T00:00:00", "2026-12-01", "2026-12-01T08:00:00+08:00",
                                "2026-12-01T00:00:00-05:00", 20261201, "2026-12-12T00:00:00Z",
                                "20261201T0500Z", "2026-12-01T00:00:00.123456Z", "2026-12-01 00:00:00Z", "2026-12-01T00:00:00-00:00"])
def test_d11_generated_at_must_be_utc_aware_and_not_in_future(ga):                  # S-2
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(generated_at=ga), now=NOW)


@pytest.mark.parametrize("ga", ["2026-12-01T00:00:00Z", "2026-12-01T00:00:00+00:00", "2026-12-11T03:00:00Z", "2026-12-11T03:00Z"])
def test_generated_at_utc_forms_accepted(ga):
    Q.validate_manifest_v2(_m(generated_at=ga), now=NOW)


@pytest.mark.parametrize("k,v", [("basis", _DEL), ("basis", ""), ("basis", "pr1700"), ("basis", "PR#"), ("basis", "abcdef"), ("basis", "a" * 41), ("basis", "PR#0x"), ("basis", 1700),
                                 ("reviewed_by", _DEL), ("reviewed_by", ""), ("reviewed_by", "  "), ("reviewed_by", "chen"), ("reviewed_by", 5)])
def test_d11_basis_and_reviewed_by_required_and_shaped(k, v):
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(**{k: v}), now=NOW)


def test_d12_unknown_top_level_key_rejected():
    with pytest.raises(Q.ManifestError, match="unexpected"):
        Q.validate_manifest_v2({**_m(), "extra": 1}, now=NOW)


def test_entries_row_rules_not_relaxed():
    bad = _entry()
    del bad["reason"]
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(entries=[bad]), now=NOW)
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(entries=[_entry(), _entry()]), now=NOW)              # 重複鍵


def test_valid_manifest_returns_entries_and_meta():
    entries, meta = Q.validate_manifest_v2(_m(), now=NOW)
    assert len(entries) == 1 and meta.effective_quarters == ("115Q2",) and meta.reviewed_by == "G1" and meta.manifest_version == Q.C17_MIN_MANIFEST_VERSION


def test_prior_year_row_allowed():
    Q.validate_manifest_v2(_m(entries=[_entry("1776", "114Q2")]), now=NOW)


# ── F 回歸：旗標預設關不讀 manifest；公開 log 通用碼 ──
@pytest.fixture
def env(monkeypatch):
    calls = {"freeze": []}
    cands = pd.DataFrame({"代碼": ["2330", "1599", "2317", "2454"], "名稱": ["a", "b", "c", "d"]})
    import src.data.stock.fundamentals_snapshot_loader as L
    import src.services.forward_test_service as F
    import src.services.fundamental_screener_service as SS
    monkeypatch.setattr(S, "_build_pe_name_maps", lambda: ({}, {}))
    monkeypatch.setattr(SS, "get_ranked_picks", lambda *a, **k: (cands, ""))
    monkeypatch.setattr(L, "load_fundamentals_snapshot", lambda: (None, None, dict(META)))
    monkeypatch.setattr(S, "_loaded_snapshot_seasons", lambda: ("114Q2", "115Q2"))

    def _freeze(codes, **kw):
        calls["freeze"].append(list(codes))
        return len(codes), 0
    monkeypatch.setattr(F, "freeze_current_picks_local", _freeze)
    return calls, L


def _use_manifest(monkeypatch, tmp_path, d):
    p = _write(tmp_path, d)
    orig = Q.load_manifest_v2
    monkeypatch.setattr(Q, "load_manifest_v2", lambda *a, **k: orig(p, now=NOW))


def test_main_flag_on_season_rolled_without_manifest_update_exits_1_no_freeze(env, monkeypatch, tmp_path, capsys):
    calls, L = env
    _use_manifest(monkeypatch, tmp_path, _m(entries=[]))                       # 已審空名單但只宣告 115Q2
    monkeypatch.setattr(L, "load_fundamentals_snapshot", lambda: (None, None, {"roc_year": 115, "season": 3, "prev_roc_year": 114}))
    monkeypatch.setattr(S, "_loaded_snapshot_seasons", lambda: ("114Q3", "115Q3"))
    assert S.main(["--cohort", "2026-12-10", "--top-n", "3", "--c17-quarantine"]) == 1
    out = capsys.readouterr().out
    assert calls["freeze"] == [] and "未涵蓋當期" in out and "reviewed_by" not in out


def test_main_flag_on_legacy_shipped_manifest_exits_1(env, capsys):
    calls, _ = env
    assert S.main(["--cohort", "2026-12-10", "--top-n", "3", "--c17-quarantine"]) == 1      # 出貨檔 v1（尚未人工宣告）→ 刻意 fail-closed
    assert calls["freeze"] == []


def test_main_flag_on_v2_reviewed_empty_list_freezes_all(env, monkeypatch, tmp_path, capsys):
    calls, _ = env
    _use_manifest(monkeypatch, tmp_path, _m(entries=[]))
    assert S.main(["--cohort", "2026-12-10", "--top-n", "3", "--c17-quarantine"]) == 0
    assert calls["freeze"][0] == ["2330", "1599", "2317"]


def test_main_flag_on_v2_blocks_hit_never_backfills(env, monkeypatch, tmp_path, capsys):
    calls, _ = env
    _use_manifest(monkeypatch, tmp_path, _m())
    assert S.main(["--cohort", "2026-12-10", "--top-n", "3", "--c17-quarantine"]) == 0
    assert calls["freeze"][0] == ["2330", "2317"]


def test_main_flag_off_ignores_broken_manifest_entirely(env, monkeypatch):
    calls, _ = env
    monkeypatch.setattr(Q, "load_manifest_v2", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not load")))
    monkeypatch.setattr(Q, "load_manifest", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not load")))
    assert S.main(["--cohort", "2026-12-10", "--top-n", "3"]) == 0
    assert calls["freeze"][0] == ["2330", "1599", "2317"]


def test_f_public_log_has_no_reviewed_by_or_basis(tmp_path, monkeypatch):
    d = _m(reviewed_by="SECRETROLE", basis="PR#98765")
    kept, note, ok = _apply(tmp_path, d, monkeypatch=monkeypatch)
    assert "SECRETROLE" not in note and "98765" not in note and "C17_UNVERIFIED_SNAPSHOT" in note
    with pytest.raises(ValueError) as ei:
        _apply(tmp_path, _m(effective_quarters=["115Q1"], reviewed_by="SECRETROLE", basis="PR#98765"), monkeypatch=monkeypatch)
    assert "SECRETROLE" not in str(ei.value) and "98765" not in str(ei.value)


def test_f_shipped_manifest_is_legacy_and_rejected_until_human_update():
    """出貨檔仍為 v1（未經人工宣告）→ 旗標開啟必 exit 1＝刻意 fail-closed（runbook：換季／啟用前由 G1／OWNER 人工更新）。"""
    data = json.loads((REPO / "shared" / "c17_quarantine_manifest.json").read_text(encoding="utf-8"))
    assert "schema_version" not in data
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(data, now=NOW)


# ── E 突變（原始碼替換後重跑）──
def _mutated_module(tmp_path, path, old, new, name):
    src = (REPO / path).read_text(encoding="utf-8")
    assert src.count(old) == 1, old
    p = tmp_path / (name + ".py")
    p.write_text(src.replace(old, new), encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_mutation_a_drop_current_in_effective_check_turns_red(tmp_path, monkeypatch):
    old = '''    if _eff is not None and _cands and _cands[0]["seasons"][0] not in _eff:'''
    mod = _mutated_module(tmp_path, "scripts/update_forward_test_freeze.py", old, "    if False:", "mut_a")
    p = _write(tmp_path, _m(effective_quarters=["115Q1"], covered_quarters=["114Q1", "115Q1", "114Q2", "115Q2"], entries=[]))
    orig = Q.load_manifest_v2
    monkeypatch.setattr(Q, "load_manifest_v2", lambda *a, **k: orig(p, now=NOW))
    assert mod._apply_c17_quarantine(["2330"], META, requested_n=1, loaded_seasons=("114Q2", "115Q2"))[2] is True     # 突變：缺當期卻靜默放行（正常碼必 raise，見 test_b4）


def test_mutation_b_drop_floor_comparison_turns_red(tmp_path):
    mod = _mutated_module(tmp_path, "shared/c17_quarantine.py", "if mv < C17_MIN_MANIFEST_VERSION:", "if False:", "mut_b")
    mod.validate_manifest_v2(_m(manifest_version=Q.C17_MIN_MANIFEST_VERSION - 1), now=NOW)     # 突變：低於 floor 通過（正常碼必 raise）


def test_mutation_b2_floor_lt_to_le_turns_red(tmp_path):
    mod = _mutated_module(tmp_path, "shared/c17_quarantine.py", "if mv < C17_MIN_MANIFEST_VERSION:", "if mv <= C17_MIN_MANIFEST_VERSION:", "mut_b2")
    with pytest.raises(mod.ManifestError):
        mod.validate_manifest_v2(_m(manifest_version=Q.C17_MIN_MANIFEST_VERSION), now=NOW)    # 突變：floor 本身被拒（正常碼必通過）


def test_mutation_c_v1_accepted_turns_red(tmp_path):
    old = 'if type(sv) is not int or sv != MANIFEST_SCHEMA_VERSION:'
    mod = _mutated_module(tmp_path, "shared/c17_quarantine.py", old, "if False:", "mut_c")
    mod.validate_manifest_v2({**_m(), "schema_version": None}, now=NOW)                         # 突變：缺 schema_version 通過（正常碼必 raise）


def test_mutation_d_drop_existing_outside_check_turns_red(tmp_path, monkeypatch):
    old = '''    if _outside:
        # manifest 含候選所帶季別以外的季別'''
    mod = _mutated_module(tmp_path, "scripts/update_forward_test_freeze.py", old, '''    if False:
        # manifest 含候選所帶季別以外的季別''', "mut_d")
    meta = {"roc_year": 115, "season": 2, "prev_roc_year": 114}
    ent = [_entry("1599", "113Q1")]
    kept, _n, _ok = mod._apply_c17_quarantine(["1599"], meta, requested_n=1, manifest=ent)       # 突變：季別外列不再 fail-closed（正常碼必 raise）
    assert kept == ["1599"]


def test_mutation_e_utc_offset_check_dropped_turns_red(tmp_path):
    src = (REPO / "shared/c17_quarantine.py").read_text(encoding="utf-8")
    assert src.count("or d.utcoffset() != _dt.timedelta(0)") == 1 and src.count("(Z|\\+00:00)$") == 1
    p = tmp_path / "mut_e.py"
    p.write_text(src.replace("or d.utcoffset() != _dt.timedelta(0)", "").replace("(Z|\\+00:00)$", "(Z|[+-]\\d{2}:\\d{2})$"), encoding="utf-8")   # 同時放寬格式閘與 offset 閘
    spec = importlib.util.spec_from_file_location("mut_e", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mut_e"] = mod
    spec.loader.exec_module(mod)
    mod.validate_manifest_v2(_m(generated_at="2026-12-01T08:00:00+08:00"), now=NOW)               # 突變：非 UTC 通過（正常碼必 raise）


def test_nit1_basis_hex_bounds_are_7_to_40():
    for ok in ("abcdef1", "a" * 40, "PR#1700"):
        Q.validate_manifest_v2(_m(basis=ok), now=NOW)
    for bad in ("abcdef", "a" * 41, "ABCDEF1"):
        with pytest.raises(Q.ManifestError):
            Q.validate_manifest_v2(_m(basis=bad), now=NOW)


def test_nit3_injected_manifest_path_is_test_only_no_production_caller():
    """注入路徑（manifest=...）略過反向覆蓋，僅供單測：production 不得傳 manifest（呼叫端只有 main 的 `_apply_c17_quarantine(..., manifest=None)` 預設）。"""
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parent.parent
    hits = []
    for p in list((root / "src").rglob("*.py")) + list((root / "scripts").rglob("*.py")) + list((root / "shared").rglob("*.py")):
        for m in re.finditer(r"_apply_c17_quarantine\([^)]*manifest\s*=\s*(?!None)", p.read_text(encoding="utf-8")):
            hits.append(str(p.relative_to(root)))
    assert hits == [], hits


# ── Q34 承重補強（P1 c7617783502）：manifest 須涵蓋「實際依賴」全部季別（R3 趨勢讀快照內全部已載入季別）──
SIX = ("114Q1", "114Q2", "114Q3", "114Q4", "115Q1", "115Q2")      # 現況：快照已載入 6 季
FOUR_MISSING = ["114Q1", "114Q3", "114Q4", "115Q1"]


def test_c1_loaded_six_seasons_all_covered_passes(tmp_path, monkeypatch):
    kept, _n, ok = _apply(tmp_path, _m(covered_quarters=list(SIX)), loaded=SIX, monkeypatch=monkeypatch)
    assert kept == ["2330"] and ok


def test_c2_only_current_and_prior_year_covered_but_six_loaded_fails_closed_naming_the_four(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as ei:
        _apply(tmp_path, _m(), loaded=SIX, monkeypatch=monkeypatch)      # manifest 只涵蓋 {114Q2,115Q2}
    for q in FOUR_MISSING:
        assert q in str(ei.value)
    assert "114Q2" not in str(ei.value).split("[")[1]


@pytest.mark.parametrize("missing", FOUR_MISSING)
def test_c3_each_single_missing_dependent_season_fails_closed(tmp_path, monkeypatch, missing):
    cov = [q for q in SIX if q != missing]
    with pytest.raises(ValueError, match=missing):
        _apply(tmp_path, _m(covered_quarters=cov), loaded=SIX, monkeypatch=monkeypatch)


def test_c4_new_quarter_loaded_but_manifest_not_rolled_fails_closed(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="115Q3"):
        _apply(tmp_path, _m(covered_quarters=list(SIX)), loaded=SIX + ("115Q3",), monkeypatch=monkeypatch)


def test_c5_production_path_without_loaded_seasons_fails_closed(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="loaded_seasons"):
        _apply(tmp_path, _m(), loaded=None, monkeypatch=monkeypatch)


@pytest.mark.parametrize("bad", [_DEL, [], "115Q2", ["115Q2", "115Q2"], ["115Q5"], [115], ["114Q2"], ["115Q2"], ["１１５Q2", "114Q2"]])
def test_c6_covered_quarters_schema_rejected(bad):
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(covered_quarters=bad), now=NOW)


def test_c7_entry_season_must_be_inside_covered_quarters():
    with pytest.raises(Q.ManifestError, match="covered_quarters"):
        Q.validate_manifest_v2(_m(entries=[_entry("1776", "114Q3")]), now=NOW)
    Q.validate_manifest_v2(_m(covered_quarters=["114Q2", "114Q3", "115Q2"], entries=[_entry("1776", "114Q3")]), now=NOW)


@pytest.mark.parametrize("basis", ["PR#0", "PR#00", "PR#01", "PR#１２", "PR#", "pr#12"])
def test_c8_basis_rejects_zero_leading_zero_and_fullwidth_digits(basis):
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(basis=basis), now=NOW)


@pytest.mark.parametrize("basis", ["PR#1", "PR#1700", "PR#1693"])
def test_c9_basis_accepts_positive_pr_numbers(basis):
    Q.validate_manifest_v2(_m(basis=basis), now=NOW)


def test_c10_fullwidth_digits_rejected_in_season_and_generated_at():
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(effective_quarters=["１１５Q2"]), now=NOW)
    with pytest.raises(Q.ManifestError):
        Q.validate_manifest_v2(_m(generated_at="２０２６-12-01T00:00:00Z"), now=NOW)


def test_c11_loaded_snapshot_seasons_reads_real_frame_and_fails_closed_on_bad(monkeypatch):
    import pandas as pd
    import src.data.stock.fundamentals_snapshot_loader as L
    df = pd.DataFrame({"roc_year": [114, 114, 114, 114, 115, 115, 115, 115], "season": [3, 3, 4, 4, 1, 1, 2, 2], "market": ["sii", "otc"] * 4})
    monkeypatch.setattr(L, "load_all_fundamentals_quarters", lambda: df)
    assert S._loaded_snapshot_seasons() == ("114Q3", "114Q4", "115Q1", "115Q2")
    for bad in (pd.DataFrame(), None, pd.DataFrame({"roc_year": [115]}), pd.DataFrame({"roc_year": [115], "season": [5], "market": ["sii"]}),
                pd.DataFrame({"roc_year": [0], "season": [2], "market": ["sii"]}), pd.DataFrame({"roc_year": [115.5], "season": [2], "market": ["sii"]}),
                pd.DataFrame({"roc_year": [115], "season": [2], "market": ["sii"]})):
        monkeypatch.setattr(L, "load_all_fundamentals_quarters", lambda b=bad: b)
        with pytest.raises(ValueError):
            S._loaded_snapshot_seasons()


def test_c12_candidates_union_is_ordered_current_first_and_dedup():
    c = S._c17_candidates(["2330"], META, SIX)
    assert c[0]["seasons"][:2] == ["115Q2", "114Q2"] and sorted(c[0]["seasons"]) == sorted(SIX)
    with pytest.raises(ValueError):
        S._c17_candidates(["2330"], META, "115Q2")
    with pytest.raises(ValueError):
        S._c17_candidates(["2330"], META, ("115Q9",))


def test_c13_mutation_drop_dependency_coverage_check_turns_red(tmp_path, monkeypatch):
    old = '    if covered_quarters is not None and _cands:'
    mod = _mutated_module(tmp_path, "scripts/update_forward_test_freeze.py", old, "    if False:", "mut_cov")
    p = _write(tmp_path, _m())
    orig = Q.load_manifest_v2
    monkeypatch.setattr(Q, "load_manifest_v2", lambda *a, **k: orig(p, now=NOW))
    # 突變：未涵蓋 4 季卻放行（正常碼必 raise，見 test_c2）
    assert mod._apply_c17_quarantine(["2330"], META, requested_n=1, loaded_seasons=SIX)[2] is True


# ── 本輪 AI2／P1／G1 裁示（#1693）──
def test_d1_generated_at_before_current_quarter_start_rejected():
    # 當期 115Q2 起日＝2026-04-01：早一秒拒收；當日 00:00Z 通過
    with pytest.raises(Q.ManifestError, match="earlier than the declared current quarter"):
        Q.validate_manifest_v2(_m(generated_at="2026-03-31T23:59:59Z"), now=NOW)
    Q.validate_manifest_v2(_m(generated_at="2026-04-01T00:00:00Z"), now=NOW)


@pytest.mark.parametrize("q,start", [("115Q1", "2026-01-01"), ("115Q2", "2026-04-01"), ("115Q3", "2026-07-01"), ("115Q4", "2026-10-01")])
def test_d2_quarter_start_table(q, start):
    assert Q._quarter_start_utc(q).date().isoformat() == start


@pytest.mark.parametrize("bad", [_DEL, "", "  ", " x", "x ", None, 5, "x" * 201])
def test_d3_snapshot_source_required_trimmed_str(bad):
    with pytest.raises(Q.ManifestError, match="snapshot_source"):
        Q.validate_manifest_v2(_m(snapshot_source=bad), now=NOW)


@pytest.mark.parametrize("bad", [_DEL, "", "2026/12/01", "2026-12-1", "20261201", "２０２６-12-01", None, "2026-12-01T00:00:00+08:00", "2026-12-01 00:00"])
def test_d4_snapshot_updated_at_shape(bad):
    with pytest.raises(Q.ManifestError, match="snapshot_updated_at"):
        Q.validate_manifest_v2(_m(snapshot_updated_at=bad), now=NOW)


def test_d5_snapshot_evidence_is_recorded_not_compared():
    _e, meta = Q.validate_manifest_v2(_m(snapshot_source="MOPS:t163sb04", snapshot_updated_at="2026-12-01T03:00:00Z"), now=NOW)
    assert (meta.snapshot_source, meta.snapshot_updated_at) == ("MOPS:t163sb04", "2026-12-01T03:00:00Z")
    # 隔離比對只看 (stock, season)：與快照實際 updated_at 無關（多擋不漏擋）
    for upd in ("2020-01-01", "2026-12-01"):
        e, _m2 = Q.validate_manifest_v2(_m(snapshot_updated_at=upd), now=NOW)
        assert [x["stock_id"] for x in e] == ["1599"]


def test_d6_required_markets_equal_loader_markets():
    import src.data.stock.fundamentals_snapshot_loader as L
    assert tuple(S._REQUIRED_MARKETS) == tuple(L._MARKETS)


def test_d7_season_missing_one_market_fails_closed(monkeypatch):
    import pandas as pd
    import src.data.stock.fundamentals_snapshot_loader as L
    df = pd.DataFrame({"roc_year": [115, 115, 115], "season": [2, 2, 1], "market": ["sii", "otc", "sii"]})   # 115Q1 缺 otc
    monkeypatch.setattr(L, "load_all_fundamentals_quarters", lambda: df)
    with pytest.raises(ValueError, match="115Q1"):
        S._loaded_snapshot_seasons()


def test_d8_empty_candidates_path_still_checks_coverage_and_returns_not_ok(tmp_path, monkeypatch):
    kept, note, ok = _apply(tmp_path, _m(entries=[]), codes=(), loaded=("114Q2", "115Q2"), monkeypatch=monkeypatch)
    assert kept == [] and ok is False and "actual_n=0" in note

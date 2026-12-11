"""AUD-C17 C3 接入批：`scripts/update_forward_test_freeze.py` 以旗標（預設關）套用離線隔離名單。

約束（池列 AUD-C17／GPT Q13 a–e）：seasons 由 caller 依快照 meta 組（本期＋去年同季）、不遞補、揭露樣本數、
只自下一合格 cohort 生效；旗標預設關＝正式產出不變；不動 workflow／cron。fail-closed：meta／manifest／候選形狀任一不合 → 不凍結。
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

import scripts.update_forward_test_freeze as M

REPO = Path(__file__).resolve().parents[1]
META = {"roc_year": 115, "season": 2, "prev_roc_year": 114}


@pytest.fixture(autouse=True)
def _v2_manifest_stub(monkeypatch):
    """Q34：旗標開啟路徑改讀 schema_version=2 manifest。既有接線測試的關注點是「隔離行為」，故以『現行 entries＋人工宣告當期 115Q2 的合成 meta』
    取代載入（不改任何斷言）；v2 驗證／覆蓋／回退本身見 tests/test_c17_manifest_v2.py。"""
    import shared.c17_quarantine as Q
    meta = Q.ManifestMeta(2, Q.C17_MIN_MANIFEST_VERSION, ("115Q2",), "2026-12-01T00:00:00+00:00", "PR#1693", "G1", ("114Q2", "115Q2"))
    monkeypatch.setattr(Q, "load_manifest_v2", lambda *a, **k: (Q.load_manifest(), meta))


# ── 候選組裝（caller 責任）──
def test_candidates_carry_current_and_prev_year_season():
    c = M._c17_candidates(["2330", "1599"], META)
    assert c == [{"stock_id": "2330", "seasons": ["115Q2", "114Q2"]}, {"stock_id": "1599", "seasons": ["115Q2", "114Q2"]}]


@pytest.mark.parametrize("meta", [
    {}, {"roc_year": 115, "season": 2}, {"roc_year": 115, "season": 2, "prev_roc_year": None},
    {"roc_year": "x", "season": 2, "prev_roc_year": 114}, {"roc_year": 115, "season": 5, "prev_roc_year": 114},
    {"roc_year": 115, "season": 0, "prev_roc_year": 114}, {"roc_year": 0, "season": 2, "prev_roc_year": 114},
    {"roc_year": 115, "season": 2, "prev_roc_year": 113}, {"roc_year": 115, "season": 2, "prev_roc_year": 115},   # S2：prev≠roc−1
    # O1 NIT：嚴格 int（不強轉；bool／float／str 一律拒）
    {"roc_year": 115, "season": 2, "prev_roc_year": "114"}, {"roc_year": 115, "season": 2, "prev_roc_year": 114.0},
    {"roc_year": 115, "season": 2, "prev_roc_year": True}, {"roc_year": "115", "season": 2, "prev_roc_year": 114},
    {"roc_year": 115.0, "season": 2, "prev_roc_year": 114}, {"roc_year": 115, "season": "2", "prev_roc_year": 114},
    {"roc_year": 115, "season": True, "prev_roc_year": 114},
    None,
])
def test_bad_meta_fails_closed_no_guessing(meta):
    with pytest.raises(ValueError):
        M._c17_candidates(["2330"], meta)


# ── 套用：只擋命中、不遞補、揭露 ──
def test_current_season_hit_excluded_no_backfill():
    codes = ["2330", "1599", "2317"]
    kept, note, ok = M._apply_c17_quarantine(codes, META, requested_n=3, loaded_seasons=("114Q2", "115Q2"))
    assert kept == ["2330", "2317"] and ok is True              # 保序、不遞補（不補第 4 檔）
    assert "requested_n=3 actual_n=2 excluded=1" in note and "1599@115Q2：C17_UNVERIFIED_SNAPSHOT" in note
    assert "排序母體有效性無法證明" in note                      # 母體聲明必揭露


def test_prev_year_season_hit_excluded():
    kept, note, _ = M._apply_c17_quarantine(["1776", "2401", "8050", "2330"], META, requested_n=4, loaded_seasons=("114Q2", "115Q2"))
    assert kept == ["2330"] and "1776@114Q2" in note and "2401@114Q2" in note and "8050@114Q2" in note


def test_negative_controls_not_blocked():
    # 未在名單的股號不擋；15990 嚴格相等不命中
    assert M._apply_c17_quarantine(["2330", "2317"], META, requested_n=2, loaded_seasons=("114Q2", "115Q2"))[0] == ["2330", "2317"]
    assert M._apply_c17_quarantine(["15990"], META, requested_n=1, loaded_seasons=("114Q2", "115Q2"))[0] == ["15990"]


def test_manifest_season_outside_candidate_seasons_fails_closed():
    """P1 S1：meta 換季後（候選 seasons 不再涵蓋 manifest 季別）不得默默放行 → ValueError（main 回 1）。"""
    m = {"roc_year": 116, "season": 1, "prev_roc_year": 115}
    with pytest.raises(ValueError, match="未涵蓋"):
        M._apply_c17_quarantine(["1776", "1599"], m, requested_n=2, loaded_seasons=("114Q2", "115Q2"))


def test_injected_out_of_scope_manifest_row_turns_red():
    """負控（注入 114Q1 列→紅）：manifest 含候選 seasons 以外的季別即 fail-closed；移除該列則通過。"""
    base = [{"stock_id": "1599", "season": "115Q2"}, {"stock_id": "1776", "season": "114Q2"}]
    inj = base + [{"stock_id": "2330", "season": "114Q1"}]
    assert M._apply_c17_quarantine(["2330", "1599"], META, requested_n=2, manifest=[
        {**e, "reason": "x", "data_version": "x", "release_condition": "x"} for e in base])[0] == ["2330"]
    with pytest.raises(ValueError, match="114Q1"):
        M._apply_c17_quarantine(["2330", "1599"], META, requested_n=2, manifest=[
            {**e, "reason": "x", "data_version": "x", "release_condition": "x"} for e in inj])


def test_all_blocked_is_not_success():
    kept, note, ok = M._apply_c17_quarantine(["1599"], META, requested_n=1, loaded_seasons=("114Q2", "115Q2"))
    assert kept == [] and ok is False and "無樣本" in note


def test_code_with_dot_suffix_fails_closed():
    with pytest.raises(ValueError):
        M._apply_c17_quarantine(["2330.TW"], META, requested_n=1, loaded_seasons=("114Q2", "115Q2"))


# ── main 端到端（全以 monkeypatch，零網路零檔案）──
@pytest.fixture
def env(monkeypatch):
    calls = {"freeze": []}
    cands = pd.DataFrame({"代碼": ["2330", "1599", "2317", "2454"], "名稱": ["a", "b", "c", "d"]})
    import src.data.stock.fundamentals_snapshot_loader as L
    import src.services.forward_test_service as F
    import src.services.fundamental_screener_service as S
    monkeypatch.setattr(M, "_build_pe_name_maps", lambda: ({}, {}))
    monkeypatch.setattr(S, "get_ranked_picks", lambda *a, **k: (cands, ""))
    monkeypatch.setattr(L, "load_fundamentals_snapshot", lambda: (None, None, dict(META)))
    monkeypatch.setattr(M, "_loaded_snapshot_seasons", lambda: ("114Q2", "115Q2"))

    def _freeze(codes, **kw):
        calls["freeze"].append((list(codes), dict(kw.get("names") or {})))
        return len(codes), 0
    monkeypatch.setattr(F, "freeze_current_picks_local", _freeze)
    return calls, L


def test_flag_default_off_output_unchanged(env, capsys):
    calls, _ = env
    assert M.main(["--cohort", "2026-12-10", "--top-n", "3"]) == 0
    assert calls["freeze"][0][0] == ["2330", "1599", "2317"]       # 預設：與接入前逐字相同（含名單內的 1599）
    assert "C17" not in capsys.readouterr().out


def test_flag_off_never_touches_manifest_or_loaded_seasons_even_if_they_would_fail(env, monkeypatch):
    """P1／G1：新 manifest 校驗只在 `--c17-quarantine` 開時強制；旗標關＝行為與 main 相同（manifest／快照季別壞掉也不影響）。"""
    calls, _ = env
    import shared.c17_quarantine as Q2

    def _boom(*a, **k):
        raise AssertionError("flag off must not load the manifest or the loaded seasons")
    monkeypatch.setattr(Q2, "load_manifest_v2", _boom)
    monkeypatch.setattr(Q2, "load_manifest", _boom)
    monkeypatch.setattr(M, "_loaded_snapshot_seasons", _boom)
    assert M.main(["--cohort", "2026-12-10", "--top-n", "3"]) == 0
    assert calls["freeze"][0][0] == ["2330", "1599", "2317"]


def test_flag_on_quarantines_and_never_backfills(env, capsys):
    calls, _ = env
    assert M.main(["--cohort", "2026-12-10", "--top-n", "3", "--c17-quarantine"]) == 0
    assert calls["freeze"][0][0] == ["2330", "2317"]               # 1599 被擋；第 4 檔 2454 不遞補
    assert "C17 quarantine: requested_n=3 actual_n=2" in capsys.readouterr().out


def test_flag_on_meta_unusable_blocks_freeze_exit1(env, monkeypatch, capsys):
    calls, L = env
    monkeypatch.setattr(L, "load_fundamentals_snapshot", lambda: (None, None, {"roc_year": 115}))
    monkeypatch.setattr(M, "_loaded_snapshot_seasons", lambda: ("114Q2", "115Q2"))
    assert M.main(["--top-n", "3", "--c17-quarantine"]) == 1
    assert calls["freeze"] == [] and "本次不凍結" in capsys.readouterr().out


def test_flag_on_snapshot_missing_blocks_freeze_exit1(env, monkeypatch):
    calls, L = env

    def _boom():
        raise FileNotFoundError("snapshot missing")
    monkeypatch.setattr(L, "load_fundamentals_snapshot", _boom)
    assert M.main(["--top-n", "3", "--c17-quarantine"]) == 1 and calls["freeze"] == []


def test_flag_on_manifest_broken_blocks_freeze_exit1(env, monkeypatch):
    calls, _ = env
    import shared.c17_quarantine as Q
    monkeypatch.setattr(Q, "load_manifest", lambda *a, **k: (_ for _ in ()).throw(Q.ManifestError("bad")))
    assert M.main(["--top-n", "3", "--c17-quarantine"]) == 1 and calls["freeze"] == []


def test_flag_on_all_blocked_no_freeze_exit0(env, monkeypatch, capsys):
    calls, _ = env
    import src.services.fundamental_screener_service as S
    monkeypatch.setattr(S, "get_ranked_picks", lambda *a, **k: (pd.DataFrame({"代碼": ["1599"], "名稱": ["b"]}), ""))
    assert M.main(["--top-n", "1", "--c17-quarantine"]) == 0
    out = capsys.readouterr().out
    assert calls["freeze"] == [] and "無樣本" in out
    assert "::warning::" in out and "非成功" in out                  # P1 NIT：全擋時可見訊號（不改 exit 0 語意）


# ── 邊界：workflow／cron 不動；旗標預設關 ──
def test_workflows_do_not_reference_flag_or_module():
    wf = REPO / ".github" / "workflows"
    for p in wf.glob("*"):
        t = p.read_text(encoding="utf-8", errors="ignore")
        assert "c17-quarantine" not in t and "c17_quarantine" not in t, p.name


def test_flag_declared_store_true_default_false():
    src = (REPO / "scripts" / "update_forward_test_freeze.py").read_text(encoding="utf-8")
    m = re.search(r'add_argument\("--c17-quarantine"[^)]*\)', src, re.S)
    assert m and 'action="store_true"' in m.group(0) and "default=False" in m.group(0)


def test_public_log_shows_only_generic_reason_code_never_internal_details():
    """G1 SHOULD-1：公開 Actions log 不得含內部函式名／PR 編號／取數版本／機制描述（manifest 細節留在 manifest）。"""
    import json
    m = json.loads((REPO / "shared" / "c17_quarantine_manifest.json").read_text(encoding="utf-8"))
    _kept, note, _ok = M._apply_c17_quarantine(["1599", "1776", "2401", "8050"], META, requested_n=4, loaded_seasons=("114Q2", "115Q2"))
    for e in m["entries"]:
        assert e["reason"] not in note and e["data_version"] not in note
    for bad in ("_find_col", "#1591", "MOPS", "t163sb04", "子字串", "誤配", "fetched", "REFETCH"):
        assert bad not in note, bad


def test_flag_on_manifest_season_outside_blocks_freeze_exit1(env, monkeypatch):
    calls, L = env
    monkeypatch.setattr(L, "load_fundamentals_snapshot", lambda: (None, None, {"roc_year": 116, "season": 1, "prev_roc_year": 115}))
    monkeypatch.setattr(M, "_loaded_snapshot_seasons", lambda: ("114Q2", "115Q2"))
    assert M.main(["--top-n", "3", "--c17-quarantine"]) == 1 and calls["freeze"] == []


def test_requested_n_is_actual_cut_size_when_pool_shorter_than_top_n(env, monkeypatch, capsys):
    """D1 NIT-1：候選池只有 2 檔、--top-n 20 → requested_n 取實際截取數 2（缺口非隔離所致，不得誤報成排除）。"""
    calls, _ = env
    import src.services.fundamental_screener_service as S
    monkeypatch.setattr(S, "get_ranked_picks", lambda *a, **k: (pd.DataFrame({"代碼": ["2330", "1599"], "名稱": ["a", "b"]}), ""))
    assert M.main(["--top-n", "20", "--c17-quarantine"]) == 0
    out = capsys.readouterr().out
    assert "requested_n=2 actual_n=1 excluded=1" in out and "requested_n=20" not in out
    assert calls["freeze"][0][0] == ["2330"]

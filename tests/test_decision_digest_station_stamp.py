"""tests/test_decision_digest_station_stamp.py — AB1B 候選 B：`station_stamp_from_rows`（L3 純函式；零 production caller）。

Q7（GPT #1199 c7574516879）逐條對應：
  Q7-1 不以產生時間代 as_of      → test_never_uses_today_or_other_dates／test_empty_required_returns_none_not_today
  Q7-2 逐指標保留各自日期        → test_row_dates_keep_each_rows_own_date
  Q7-3 最舊必要輸入日＝保守覆蓋  → test_overall_as_of_is_oldest_required_date
  Q7-4 缺必要日→整體不可判       → test_missing_required_date_makes_whole_undeterminable（含 error 列／型別不嚴格）
  Q7-5 ffilled 用 ffilled_from   → test_ffilled_row_uses_ffilled_from
  Q7-6 SourceStamp 單一權威      → test_returns_source_stamp_type_and_no_new_stamp_type
  不碰：Digest／ActionSourceStamp／station／digest／既有 caller → test_no_production_caller／test_pure_function_no_io_or_clock
⚠️ 「必要列」母集屬 R7-S10 未決：本檔只測述詞介面，不宣稱任何 Required 範圍。
"""
from __future__ import annotations

import ast
import pathlib
import sys
import types
from datetime import date, datetime, timezone

import pytest

from src.services import decision_digest_station_stamp as SM
from src.services.decision_digest_builder import SourceStamp
from src.services.decision_digest_station_stamp import StationStampResult, station_stamp_from_rows

REPO = pathlib.Path(__file__).resolve().parents[1]
D1, D2, D3 = date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)


def row(tk, as_of=D2, src="yahoo_adj", ffilled=False, ffrom=None, **extra):
    r = {"代號": tk, "price_as_of": as_of, "price_src": src, "ffilled_last": ffilled, "ffilled_from": ffrom}
    r.update(extra)
    return r


# ── Q7-3／Q7-2 ──────────────────────────────────────────────────────────────
def test_overall_as_of_is_oldest_required_date():
    res = station_stamp_from_rows([row("2330", D3), row("0050", D1), row("2317", D2)])
    assert res.stamp is not None and res.stamp.as_of == D1 and res.undeterminable == () and res.reason is None


def test_row_dates_keep_each_rows_own_date():
    res = station_stamp_from_rows([row("2330", D3), row("0050", D1)])
    assert res.row_dates == (("2330", D3), ("0050", D1))          # 逐列各自日期＋輸入順序


def test_non_required_rows_dont_affect_overall_but_keep_their_dates():
    rows = [row("2330", D3), row("0050", D1)]
    res = station_stamp_from_rows(rows, required=lambda r: r["代號"] == "2330")
    assert res.stamp.as_of == D3 and dict(res.row_dates)["0050"] == D1


def test_non_required_row_missing_date_does_not_block():
    rows = [row("2330", D3), row("0050", None)]
    res = station_stamp_from_rows(rows, required=lambda r: r["代號"] == "2330")
    assert res.stamp is not None and res.stamp.as_of == D3 and res.undeterminable == ()
    assert dict(res.row_dates)["0050"] is None


# ── Q7-4 缺必要日 → 整體不可判 ──────────────────────────────────────────────
@pytest.mark.parametrize("bad", [None, "2026-12-09", datetime(2026, 12, 9, 10, 0), 20261209, True, 1.5])
def test_missing_required_date_makes_whole_undeterminable(bad):
    res = station_stamp_from_rows([row("2330", D3), row("0050", bad)])
    assert res.stamp is None and res.undeterminable == ("0050",) and "0050" in res.reason
    assert dict(res.row_dates)["2330"] == D3 and dict(res.row_dates)["0050"] is None   # 其餘列日期仍如實保留，但不頂替整體


def test_datetime_subclass_and_date_subclass_rejected():
    class MyDate(date):
        pass
    res = station_stamp_from_rows([row("2330", MyDate(2026, 12, 9))])
    assert res.stamp is None                                     # 嚴格：恰為 datetime.date，子類不算
    res2 = station_stamp_from_rows([row("2330", datetime(2026, 12, 9, tzinfo=timezone.utc))])
    assert res2.stamp is None


def test_error_row_is_missing_date():
    res = station_stamp_from_rows([row("2330", D3), row("0050", D2, _detail={"error": "抓取失敗"})])
    assert res.stamp is None and res.undeterminable == ("0050",)
    ok = station_stamp_from_rows([row("0050", D2, _detail={"error": ""})])
    assert ok.stamp is not None and ok.stamp.as_of == D2          # 無 error（空字串）＝正常


def test_two_missing_lists_all_in_order():
    res = station_stamp_from_rows([row("A", None), row("B", D2), row("C", None)])
    assert res.undeterminable == ("A", "C")


# ── Q7-5 ffilled 用 ffilled_from ───────────────────────────────────────────
def test_ffilled_row_uses_ffilled_from():
    res = station_stamp_from_rows([row("0050", as_of=D3, ffilled=True, ffrom=D1), row("2330", D3)])
    assert res.stamp.as_of == D1 and dict(res.row_dates)["0050"] == D1   # 不是 price_as_of(D3)


def test_ffilled_without_valid_ffilled_from_is_missing():
    res = station_stamp_from_rows([row("0050", as_of=D3, ffilled=True, ffrom=None)])
    assert res.stamp is None and res.undeterminable == ("0050",)    # 不退回 price_as_of（那會高估新鮮度）


@pytest.mark.parametrize("flag", ["yes", 1, 0, None])
def test_ffilled_flag_wrong_type_is_missing(flag):
    r = row("0050", as_of=D3)
    r["ffilled_last"] = flag
    assert station_stamp_from_rows([r]).stamp is None


def test_non_ffilled_row_ignores_ffilled_from():
    res = station_stamp_from_rows([row("0050", as_of=D3, ffilled=False, ffrom=D1)])
    assert res.stamp.as_of == D3


def test_absent_ffilled_keys_means_not_ffilled():
    res = station_stamp_from_rows([{"代號": "2330", "price_as_of": D2}])
    assert res.stamp.as_of == D2


# ── Q7-1 不以產生時間代 as_of ───────────────────────────────────────────────
def test_empty_required_returns_none_not_today():
    for rows in ([], [row("2330", D3)]):
        res = station_stamp_from_rows(rows, required=lambda r: False)
        assert res.stamp is None and res.undeterminable == () and "沒有必要列" in res.reason
    assert station_stamp_from_rows([]).stamp is None


def test_never_uses_today_or_other_dates():
    r = row("2330", D1, price_evaluated_on=D3, generated_at=D3, read_at=D3, price_expected_day=D3)
    assert station_stamp_from_rows([r]).stamp.as_of == D1


def test_fetched_at_is_always_none():
    assert station_stamp_from_rows([row("2330")]).stamp.fetched_at is None


# ── 來源字串 ────────────────────────────────────────────────────────────────
def test_source_lists_actual_price_sources_only_from_required_rows():
    res = station_stamp_from_rows([row("A", src="yahoo_adj"), row("B", src="finmind_sdk"), row("C", src="finmind_raw")])
    assert res.stamp.source == "station_rows(FinMind+Yahoo)"
    res2 = station_stamp_from_rows([row("A", src="yahoo_adj"), row("B", src="finmind_sdk")],
                                   required=lambda r: r["代號"] == "A")
    assert res2.stamp.source == "station_rows(Yahoo)"


@pytest.mark.parametrize("src", [None, "unknown_leg", 5])
def test_missing_or_unknown_src_does_not_block_nor_invent(src):
    res = station_stamp_from_rows([row("A", D2, src=src)])
    assert res.stamp.as_of == D2 and res.stamp.source == "station_rows"


# ── 輸入驗證（Fail Loud）────────────────────────────────────────────────────
@pytest.mark.parametrize("rows", ["abc", b"x", 5, None, {"代號": "A"}])
def test_rows_must_be_iterable_of_mappings(rows):
    with pytest.raises(TypeError):
        station_stamp_from_rows(rows)


def test_non_mapping_row_typeerror():
    with pytest.raises(TypeError):
        station_stamp_from_rows([row("A"), ["代號", "B"]])


@pytest.mark.parametrize("tk", [None, "", "  ", 2330])
def test_bad_ticker_valueerror(tk):
    with pytest.raises(ValueError):
        station_stamp_from_rows([row(tk)])


def test_duplicate_ticker_valueerror():
    with pytest.raises(ValueError):
        station_stamp_from_rows([row("A", D1), row("A ", D3)])


def test_required_must_be_callable_and_return_bool():
    with pytest.raises(TypeError):
        station_stamp_from_rows([row("A")], required="x")
    with pytest.raises(TypeError):
        station_stamp_from_rows([row("A")], required=lambda r: 1)


def test_generator_input_ok_and_consumed_once():
    res = station_stamp_from_rows(r for r in [row("A", D1), row("B", D3)])
    assert res.stamp.as_of == D1 and len(res.row_dates) == 2


def test_input_rows_not_mutated():
    rows = [row("A", D1)]
    import copy
    snap = copy.deepcopy(rows)
    station_stamp_from_rows(rows)
    assert rows == snap


# ── Q7-6 單一權威型別 ──────────────────────────────────────────────────────
def test_returns_source_stamp_type_and_no_new_stamp_type():
    res = station_stamp_from_rows([row("A")])
    assert isinstance(res, StationStampResult) and type(res.stamp) is SourceStamp
    src = (REPO / "src/services/decision_digest_station_stamp.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.ClassDef):
            assert n.name == "StationStampResult", n.name      # 只有結果 envelope，沒有新日戳型別
    assert "ActionSourceStamp" not in src.split('"""', 2)[2]


def test_result_is_frozen():
    res = station_stamp_from_rows([row("A")])
    with pytest.raises(Exception):
        res.stamp = None                                       # noqa: B010


# ── 零 production caller／純函式 ───────────────────────────────────────────
_NAMES = {"station_stamp_from_rows", "StationStampResult"}
_MOD = "src.services.decision_digest_station_stamp"


def _production_files():
    for root in ("src", "shared", "scripts", "mcp_server"):
        yield from (REPO / root).rglob("*.py")
    for f in ("app.py", "app_ui2.py"):
        if (REPO / f).exists():
            yield REPO / f


def test_no_production_caller():
    offenders = []
    for p in _production_files():
        rel = p.relative_to(REPO).as_posix()
        if rel == "src/services/decision_digest_station_stamp.py":
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = set()
            if isinstance(n, ast.Name):
                names.add(n.id)
            elif isinstance(n, ast.Attribute):
                names.add(n.attr)
            elif isinstance(n, ast.alias):
                names.add(n.name.split(".")[-1])
            if isinstance(n, ast.ImportFrom) and (n.module == _MOD or (
                    n.module == "src.services" and any(a.name == "station_stamp" for a in n.names))):
                names.add("station_stamp_from_rows")
            if isinstance(n, ast.Import) and any(a.name == _MOD for a in n.names):
                names.add("station_stamp_from_rows")
            if names & _NAMES:
                offenders.append((rel, getattr(n, "lineno", 0)))
    assert not offenders, offenders


def test_pure_function_no_io_or_clock():
    tree = ast.parse((REPO / "src/services/decision_digest_station_stamp.py").read_text(encoding="utf-8"))
    called = {getattr(c.func, "attr", getattr(c.func, "id", "")) for c in ast.walk(tree) if isinstance(c, ast.Call)}
    assert not (called & {"now", "today", "utcnow", "open", "time", "read_text", "get", "fetch_url"} - {"get"}), called
    imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
              {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not any(m and m.split(".")[0] in {"streamlit", "requests", "yfinance"} for m in imports), imports


# ── 突變 ────────────────────────────────────────────────────────────────────
def _mutant(old: str, new: str):
    path = REPO / "src/services/decision_digest_station_stamp.py"
    src = path.read_text(encoding="utf-8")
    assert src.count(old) == 1, (old[:50], src.count(old))
    mod = types.ModuleType("_mut_station_stamp")
    mod.__file__, mod.__package__ = str(path), "src.services"
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(src.replace(old, new), mod.__name__, "exec"), mod.__dict__)   # noqa: S102
    finally:
        sys.modules.pop(mod.__name__, None)
    return mod


def test_mutation_oldest_becomes_newest():
    m = _mutant("    as_of = conservative_as_of({tk: SourceStamp(source, d) for tk, d in req_dates.items()})",
                "    as_of = max(req_dates.values())")
    rows = [row("A", D1), row("B", D3)]
    assert m.station_stamp_from_rows(rows).stamp.as_of == D3 and station_stamp_from_rows(rows).stamp.as_of == D1


def test_mutation_ffilled_uses_price_as_of():
    m = _mutant("        return _strict_date(row.get(KEY_FFILLED_FROM))    # 補值列：用補值沿用的那一天",
                "        return _strict_date(row.get(KEY_PRICE_AS_OF))")
    rows = [row("0050", as_of=D3, ffilled=True, ffrom=D1)]
    assert m.station_stamp_from_rows(rows).stamp.as_of == D3 and station_stamp_from_rows(rows).stamp.as_of == D1


def test_mutation_missing_required_substituted_by_others():
    m = _mutant("    if undeterminable:\n        return StationStampResult(None, rd, tuple(undeterminable),",
                "    if False:\n        return StationStampResult(None, rd, tuple(undeterminable),")
    rows = [row("A", D3), row("B", None)]
    assert m.station_stamp_from_rows(rows).stamp is not None and station_stamp_from_rows(rows).stamp is None


def test_mutation_empty_required_returns_today():
    """負控（AI2）：必要列空→回 None 被改成回今天 → 被偵測。"""
    m = _mutant('        return StationStampResult(None, rd, (), "沒有必要列：無從宣稱覆蓋日（不以今天或讀取時刻代）")',
                '        return StationStampResult(SourceStamp(SOURCE_PREFIX, date.today()), rd, (), None)')
    assert m.station_stamp_from_rows([]).stamp is not None and station_stamp_from_rows([]).stamp is None


def test_mutation_loose_date_type_accepts_datetime():
    m = _mutant("    return v if type(v) is date else None", "    return v if isinstance(v, date) else None")
    rows = [row("A", datetime(2026, 12, 9, 10, 0))]
    with pytest.raises(ValueError):
        m.station_stamp_from_rows(rows)
    assert station_stamp_from_rows(rows).stamp is None


def test_mutation_bool_flag_loosened():
    m = _mutant("    if type(flag) is not bool:\n        return None", "    if False:\n        return None")
    r = row("0050", as_of=D3)
    r["ffilled_last"] = 0                                        # 型別不是 bool：正式版→缺；突變體當 False 用 price_as_of
    assert m.station_stamp_from_rows([r]).stamp is not None and station_stamp_from_rows([r]).stamp is None


def test_only_conservative_as_of_imported_from_assembly():
    """_DEFINERS（test_onebrain_q7_stamps）對本檔的放寬只為 `conservative_as_of`：
    本檔自 decision_digest_assembly 只可 import 這一個名字、自 builder 只可 import SourceStamp。"""
    tree = ast.parse((pathlib.Path(__file__).resolve().parent.parent
                      / "src/services/decision_digest_station_stamp.py").read_text(encoding="utf-8"))
    got: dict[str, set[str]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and "decision_digest" in n.module:
            got.setdefault(n.module, set()).update(a.name for a in n.names)
        elif isinstance(n, ast.Import):
            assert not any("decision_digest" in a.name for a in n.names), "不得 bare import 家族模組"
    assert got == {"src.services.decision_digest_assembly": {"conservative_as_of"},
                   "src.services.decision_digest_builder": {"SourceStamp"}}, got

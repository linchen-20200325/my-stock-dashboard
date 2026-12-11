"""資料發布時效顯示層 → 🗂「各項明細」接線（草稿；`RELEASE_AXIS_DRAFT` 預設關）。
鎖定：旗標關／now=None 逐位元不變；旗標開時只有已接入兩列附加發布時效句，其餘六項與首屏計數不動；
twii 不對應 source_key（無證據→無法判定）；09:00／16:59:59／17:00 注入；時鐘只在殼一處讀取。"""
from __future__ import annotations

import ast
import dataclasses
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from shared.ui2_contract.pages import P4_DATA
from src.services.ui2 import release_display as RD
from src.services.ui2.holdings_vm import get_holdings_page_vm
from src.services.ui2.real_canonical import RealFeedSnapshot, freshness_item_specs, get_real_page_vm
from tests.test_ui2_data_freshness_overview import regime, snap, twii

TP = ZoneInfo("Asia/Taipei")
ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 11, 13, 17, 0, 0, tzinfo=TP)
SNAP = snap(twii(), "", regime("bull"), "")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(RD, "RELEASE_AXIS_DRAFT", True)


def _items(s=SNAP, now=NOW):
    return freshness_item_specs(s, now)


def test_default_off_and_now_none_are_byte_identical(monkeypatch):
    assert RD.RELEASE_AXIS_DRAFT is False
    base = repr(get_real_page_vm(P4_DATA, SNAP))
    assert repr(get_real_page_vm(P4_DATA, SNAP, now=NOW)) == base          # 旗標關：給 now 也不影響
    assert freshness_item_specs(SNAP, NOW) == freshness_item_specs(SNAP)
    monkeypatch.setattr(RD, "RELEASE_AXIS_DRAFT", True)
    assert repr(get_real_page_vm(P4_DATA, SNAP, now=None)) == base         # 旗標開但沒有 now：不顯示、不推估
    assert repr(get_real_page_vm(P4_DATA, SNAP)) == base


def test_flag_on_only_wired_rows_get_release_lines_unwired_and_counts_unchanged(on):
    off = [dict(x) for x in freshness_item_specs(SNAP)]
    got = _items()
    assert len(got) == 8
    for i in (1, 2, 3, 4, 5, 7):
        assert got[i] == off[i]                                            # 其餘六項仍「尚未提供」
    for i in (0, 6):
        assert {k: v for k, v in got[i].items() if k != "reason"} == {k: v for k, v in off[i].items() if k != "reason"}
        assert (got[i]["reason"] or "").startswith(off[i]["reason"] or "")
    a = get_real_page_vm(P4_DATA, SNAP).context.first_screen.context_rows
    # 首屏四列計數不因發布軸而變
    import tests.test_ui2_data_freshness_overview as OV
    assert OV.rows(SNAP) == list(a)


@pytest.mark.parametrize("hms", [(9, 0, 0), (16, 59, 59), (17, 0, 0)])
def test_twii_has_no_release_rule_so_release_axis_is_undetermined_at_every_boundary(on, hms):
    now = datetime(2026, 11, 13, *hms, tzinfo=TP)
    r = _items(now=now)[0]["reason"]
    assert "發布時效：無法判定" in r                                         # 無已證規則→不推估下一個發布時點（M2）
    assert "下一期尚未發布" not in r and "已到預期發布時間" not in r
    assert "資料日距今 0 天" in r                                            # 距今曆日＝已證日期算術；as_of=2026-11-13、同日
    for q in ("發布至取得延遲：尚未提供", "已錯過預期發布：尚未提供", "快取保存期限：尚未提供"):
        assert q in r


def test_twii_fetch_failed_is_an_independent_source_state(on):
    s = snap(twii(upstream_state="FETCH_FAILED", has_upstream_error=True), "", regime("bull"), "")
    r = _items(s)[0]["reason"]
    assert "發布狀態：上游最近一次抓取失敗" in r and "發布時效：無法判定" in r
    assert "過期" not in r.replace("上游最近一次抓取失敗", "")                  # 取數失敗不蘊含資料新舊


def test_twii_no_value_is_missing_and_never_fabricates_a_date(on):
    s = snap(None, "OSError", regime("bull"), "")
    row = _items(s)[0]
    assert row["as_of"] is None and "資料日距今：尚未提供" in (row["reason"] or "")


def test_regime_has_no_date_all_quantities_not_provided(on):
    r = _items(snap(twii(), "", regime("unloaded"), ""))[6]["reason"]
    assert "發布狀態：尚未評估" in r                                          # 只用在真的尚未載入
    assert "資料日距今：尚未提供" in r and "快取保存期限：尚未提供" in r
    assert not any(ch.isdigit() for ch in r.replace("⬜", ""))                # ⛔ 補日期／補 0


# ── O1 c7614174537：S2（讀取失敗＝無法判定，⛔ 與「資料未備」同字）／S1（位階有值無資料日）／NIT ──────────────────
_FAILED = twii(ok=False, close=(), as_of=None, failed=True, error_type="OSError", is_stale=None)
_MISSING = twii(ok=False, close=(), as_of=None, is_stale=None)


@pytest.mark.parametrize("label,s,idx", [
    ("twii 讀取失敗（failed）", snap(_FAILED, "", regime("bull"), ""), 0),
    ("twii 例外（t=None＋錯誤碼）", snap(None, "OSError", regime("bull"), ""), 0),
    ("twii 契約違反", snap(None, "RealFeedContractError", regime("bull"), ""), 0),
    ("位階例外", snap(twii(), "", None, "OSError"), 6),
    ("位階契約違反", snap(twii(), "", None, "RealFeedContractError"), 6),
])
def test_s2_unavailable_rows_say_undetermined_never_missing(on, label, s, idx):
    r = _items(s)[idx]["reason"]
    assert "發布時效：無法判定" in r, (label, r)
    assert "資料未備" not in r, (label, r)                   # 讀取失敗≠已證缺值：不得與 unloaded「資料未備」同字


def test_s2_missing_row_is_the_only_one_that_says_data_not_ready(on):
    r = _items(snap(_MISSING, "", regime("bull"), ""))[0]["reason"]
    assert "發布時效：資料未備" in r                           # 已證無值（讀到了但沒有資料）才是「資料未備」
    assert "發布時效：無法判定" not in r


def test_s2_fetch_failed_source_state_is_kept_when_unreadable(on):
    s = snap(_FAILED._replace(upstream_state="FETCH_FAILED") if hasattr(_FAILED, "_replace")
             else dataclasses.replace(_FAILED, upstream_state="FETCH_FAILED"), "", regime("bull"), "")
    r = _items(s)[0]["reason"]
    assert "發布狀態：上游最近一次抓取失敗" in r and "發布時效：無法判定" in r


def test_s1_regime_loaded_with_value_but_no_as_of_is_undetermined(on):
    """GPT「資料日期未核則無法判定」：位階已載入有值但契約無資料日 ⇒ 發布時效軸「無法判定」（⛔ 資料未備）。
    判定在 #1695 契約單一入口（P1 修正；顯示層不另行改判）。"""
    r = _items(snap(twii(), "", regime("bull"), ""))[6]["reason"]
    assert "發布時效：無法判定" in r and "資料未備" not in r


def test_nit_stale_fixture_is_self_consistent_age_matches_as_of(on):
    s = snap(twii(is_stale=True, age_days=5, as_of="2026-11-08"), "", regime("bull"), "")
    r = _items(s)[0]["reason"]
    assert "資料日距今 5 天" in r                              # 距今（曆日）與既有 age_days=5 一致，不再並排「距今 0 天」與過期


def test_nit_has_value_drives_the_release_axis_for_a_dated_row(on):
    """有值且有資料日（無已證規則）→ 無法判定；若 has_value 被誤設 False 且 as_of 有值 → 會變「資料未備」（本測鎖住此差異）。"""
    r = _items(snap(twii(), "", regime("bull"), ""))[0]["reason"]
    assert "發布時效：無法判定" in r and "發布時效：資料未備" not in r


# ── G1 c7614909551：release 計算例外 → 該列降級，不整頁中斷（負控）────────────────────────────────
def test_g1_release_exception_degrades_the_row_not_the_page(on, monkeypatch, capsys):
    from src.services.ui2 import real_canonical as RCN

    def boom(**kw):
        raise TypeError("SECRET-conflict-object-detail")

    monkeypatch.setattr(RCN.RC, "classify_release_state", boom)
    items = _items()
    for i in (0, 6):                                         # 兩個已接入列：降級句
        r = items[i]["reason"]
        assert "發布狀態：無法判定" in r and "資料日距今：尚未提供" in r and "快取保存期限：尚未提供" in r
    base = freshness_item_specs(SNAP)
    for i in (1, 2, 3, 4, 5, 7):
        assert items[i] == base[i]                           # 其餘六項不受影響
    vm = get_real_page_vm(P4_DATA, SNAP, now=NOW)            # 整頁 VM 仍可建（不中斷）
    assert vm.page_id == P4_DATA
    out = capsys.readouterr()
    assert "SECRET-conflict-object-detail" not in out.out + out.err + repr(vm)    # ⛔ 不轉述例外原文


def test_g1_other_pages_unaffected_by_release_exception(on, monkeypatch):
    from shared.ui2_contract.pages import PAGE_IDS
    from src.services.ui2 import real_canonical as RCN
    monkeypatch.setattr(RCN.RC, "classify_release_state", lambda **kw: (_ for _ in ()).throw(RuntimeError("x")))
    for pid in PAGE_IDS:
        get_real_page_vm(pid, SNAP, now=NOW)                 # 五頁皆不得拋


def test_holdings_entry_threads_now_through_to_the_data_page(on):
    vm_a = get_holdings_page_vm(P4_DATA, SNAP, None, now=NOW)
    vm_b = get_real_page_vm(P4_DATA, SNAP, now=NOW)
    assert repr(vm_a) == repr(vm_b)
    assert "發布時效" in repr(vm_a)


# ── 時鐘只在殼一處讀取（G2／G2F 不放寬）────────────────────────────────
_CLOCK = {"now", "utcnow", "today", "time", "monotonic", "perf_counter", "time_ns"}
_ROOTS = ("src/ui2", "src/services/ui2", "shared/ui2_contract")


def _clock_sites() -> list[str]:
    out = []
    for root in _ROOTS:
        for p in sorted((ROOT / root).rglob("*.py")):
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in _CLOCK:
                    out.append(f"{p.relative_to(ROOT).as_posix()}:{n.func.attr}")
    return out


def test_only_the_shell_reads_the_clock_exactly_once():
    assert _clock_sites() == ["src/ui2/shell/app.py:now"]


def test_shell_does_not_touch_the_clock_when_flag_is_off(monkeypatch):
    """旗標關＝不讀時鐘。以**記錄呼叫**斷言（不靠拋例外：降級 except 會吞掉例外絆線，O1 c7618038657 S1）。"""
    from src.ui2.shell import app

    calls: list[object] = []

    class Rec:
        @staticmethod
        def now(*a, **k):
            calls.append((a, k))
            return NOW

    monkeypatch.setattr(app, "datetime", Rec)
    assert RD.RELEASE_AXIS_DRAFT is False and app._release_now() is None
    assert calls == []                                    # 旗標關：時鐘 0 次被讀
    monkeypatch.setattr(RD, "RELEASE_AXIS_DRAFT", True)
    monkeypatch.setattr(app, "datetime", dataclasses.make_dataclass("D", [], namespace={"now": staticmethod(lambda tz=None: NOW)}))
    assert app._release_now() == NOW


# ── O1 c7617375780 退修：S1（未載入位階／廣度＝未證明無值→無法判定）／S2（twii has_value 依事實）／G1 `_release_now` 降級 ──
@pytest.mark.parametrize("kind", ["unloaded", "breadth"])
def test_s1_unloaded_regime_and_breadth_say_undetermined_not_data_not_ready(on, kind):
    r = _items(snap(twii(), "", regime(kind), ""))[6]["reason"]
    assert "發布時效：無法判定" in r and "資料未備" not in r, r


def test_s1_regime_has_value_comes_from_is_loaded_negative_control(on, monkeypatch):
    """突變守衛：`has_value` 必須取自 `is_loaded`（未載入＝False、已載入＝True），否則本測試紅。"""
    seen: list[bool] = []
    from shared import release_contract as RC
    real = RC.classify_release_state

    def spy(**kw):
        if kw.get("as_of") is None and "upstream_state" not in kw:     # 位階列的呼叫形狀
            seen.append(kw["has_value"])
        return real(**kw)

    monkeypatch.setattr(RC, "classify_release_state", spy)
    for kind in ("unloaded", "breadth", "bull"):
        _items(snap(twii(), "", regime(kind), ""))
    assert seen == [False, False, True], seen


def test_s2_twii_value_without_as_of_is_undetermined_by_fact(on):
    """有值無日＝契約 UNDETERMINED（#1698）：has_value 由「值是否存在」判，⛔ 由卡片狀態（missing）反推。"""
    r = _items(snap(twii(as_of=None), "", regime("bull"), ""))[0]["reason"]
    assert "發布時效：無法判定" in r and "資料未備" not in r, r


def test_s2_twii_no_value_is_data_not_ready_negative_control(on):
    r = _items(snap(_MISSING, "", regime("bull"), ""))[0]["reason"]
    assert "發布時效：資料未備" in r and "無法判定" not in r, r


def test_s2_twii_ambiguous_is_undetermined(on):
    s = snap(dataclasses.replace(twii(), as_of_ambiguous=True), "", regime("bull"), "")
    r = _items(s)[0]["reason"]
    assert "發布時效：無法判定" in r and "資料未備" not in r, r


def test_g1_release_now_degrades_when_tzdata_missing(on, monkeypatch):
    from zoneinfo import ZoneInfoNotFoundError
    from src.ui2.shell import app

    def boom(key):
        raise ZoneInfoNotFoundError(key)

    monkeypatch.setattr(app, "ZoneInfo", boom)
    assert app._release_now() is None                      # 不整頁拋；不顯示發布時效句
    assert freshness_item_specs(SNAP, None) == freshness_item_specs(SNAP)   # now=None＝既有路徑


def test_flag_off_guard_mutation_is_red(monkeypatch):
    """突變守衛：移除 `_release_now` 的旗標關早退，旗標關時就會讀時鐘＝上一個測試必紅（此處直接重現突變行為）。"""
    import inspect
    from src.ui2.shell import app
    src = inspect.getsource(app._release_now)
    assert "if not _RD.RELEASE_AXIS_DRAFT:" in src and "return None" in src.split("try:")[0]


def test_g1_release_now_degrades_on_truncated_tzif(on, monkeypatch, tmp_path):
    """G1 c7618578738 SHOULD：TZif 檔存在但標頭截斷（`struct.error`）也只降級、不整頁拋；真實 ZoneInfo 讀截斷檔。"""
    import struct
    import zoneinfo
    from src.ui2.shell import app

    (tmp_path / "Asia").mkdir()
    (tmp_path / "Asia" / "Taipei").write_bytes(b"TZif2\x00\x00")           # 標頭不足 44 byte
    old = zoneinfo.TZPATH
    zoneinfo.reset_tzpath(to=[str(tmp_path)])
    zoneinfo.ZoneInfo.clear_cache()
    monkeypatch.setattr(app, "ZoneInfo", zoneinfo.ZoneInfo)
    try:
        with pytest.raises((struct.error, ValueError, OSError)):          # 確認樣本真的會拋（負控的前提）
            zoneinfo.ZoneInfo("Asia/Taipei")
        zoneinfo.ZoneInfo.clear_cache()
        assert app._release_now() is None
    finally:
        zoneinfo.reset_tzpath(to=list(old))
        zoneinfo.ZoneInfo.clear_cache()

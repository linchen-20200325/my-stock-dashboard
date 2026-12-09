"""AUD-C24／AUD-C25 行為測試（資料層寫檔安全；40·§1 Fail Loud）。

AUD-C24：`MacroStateLocker._write_state_lock`（暫存檔＋`os.replace`）在寫入或 `os.replace` 失敗時，
         ⇒ 清掉本次留下的 `.tmp`，**原例外原樣上拋**（不吞、不被清理的例外蓋過）；成功路徑寫檔語意不變。
AUD-C25：雙寫（`compute_and_lock_risk_cap`）第二檔寫失敗後的還原路徑：
         只有「原例外與還原失敗都是 `Exception`」才包成 `RiskCapRestoreFailed`（RuntimeError）；
         原例外是 KeyboardInterrupt／SystemExit 等非 `Exception` 的 `BaseException` ⇒ 原樣上拋，不包裝；
         `macro_refresh_service` 的步驟報告改 isinstance（不比型別名）。
負控＝把本批改動換回修前（還原組 `AUD_C24_C25_REVERT_PAIRS`）後，同一組斷言必須紅。
"""
from __future__ import annotations

import json
import os
import sys

import pytest

from src.services import macro_refresh_service as RS
from src.services import macro_state_locker as MSL
from src.services import risk_cap_apply as RC
from tests.test_aud_c24_c25_revert_chain import AUD_C24_C25_REVERT_PAIRS
from tests.test_batch_c21 import _NEW, _OLD, _put, _snapshot
from tests.test_batch_z64 import NOW, _inputs, _session_from
from tests.test_batch_z65 import _run_refresh, _step, l1  # noqa: F401
from tests.test_p01_macro_refresh import _mutated_module

_MSL_REL = "src/services/macro_state_locker.py"
_RC_REL = "src/services/risk_cap_apply.py"


def _pre_change(rel: str):
    """本批之前（修前）的那一版模組（把本批改動逐組換回）。"""
    return _mutated_module(rel, *AUD_C24_C25_REVERT_PAIRS[rel])


# ── AUD-C24 ───────────────────────────────────────────────────────────────────────────────────
def _locker(mod, tmp_path):
    p = tmp_path / "macro_state.json"
    return mod.MacroStateLocker(state_file_path=str(p)), p


def _replace_boom(exc):
    def _boom(src, dst):
        raise exc
    return _boom


def test_c24_replace_failure_cleans_tmp_and_reraises_original(tmp_path, monkeypatch):
    loc, p = _locker(MSL, tmp_path)
    p.write_text('{"keep": 1}', encoding="utf-8")
    monkeypatch.setattr(os, "replace", _replace_boom(OSError("replace 壞了")))
    with pytest.raises(OSError, match="replace 壞了"):
        loc._write_state_lock({"a": 1})
    assert not (tmp_path / "macro_state.json.tmp").exists()
    assert p.read_text(encoding="utf-8") == '{"keep": 1}'          # 既有檔不動


def test_c24_dump_failure_cleans_tmp_and_reraises_original(tmp_path):
    loc, p = _locker(MSL, tmp_path)
    with pytest.raises(TypeError):
        loc._write_state_lock({"bad": object()})                   # json.dump 寫到一半炸（.tmp 已被建立）
    assert not (tmp_path / "macro_state.json.tmp").exists() and not p.exists()


@pytest.mark.parametrize("exc", [KeyboardInterrupt(), SystemExit(3)])
def test_c24_base_exception_also_cleans_tmp_and_propagates_as_is(tmp_path, monkeypatch, exc):
    loc, _ = _locker(MSL, tmp_path)
    monkeypatch.setattr(os, "replace", _replace_boom(exc))
    with pytest.raises(type(exc)):
        loc._write_state_lock({"a": 1})
    assert not (tmp_path / "macro_state.json.tmp").exists()


def test_c24_cleanup_failure_never_masks_the_original_exception(tmp_path, monkeypatch):
    loc, _ = _locker(MSL, tmp_path)
    monkeypatch.setattr(os, "replace", _replace_boom(OSError("原例外")))

    def _rm_boom(path, *a, **k):
        raise PermissionError("清不掉")
    monkeypatch.setattr(os, "remove", _rm_boom)
    with pytest.raises(OSError, match="原例外") as ei:
        loc._write_state_lock({"a": 1})
    assert not isinstance(ei.value, PermissionError)


def test_c24_success_path_semantics_unchanged(tmp_path):
    loc, p = _locker(MSL, tmp_path)
    state = {"market_regime": "多頭", "exposure_limit_pct": 80, "中文": "值"}
    loc._write_state_lock(state)
    assert p.read_bytes() == json.dumps(state, ensure_ascii=False, indent=4).encode("utf-8")   # 位元組級不變
    assert not (tmp_path / "macro_state.json.tmp").exists()


def test_c24_negative_control_pre_change_module_leaves_tmp(tmp_path, monkeypatch):
    old = _pre_change(_MSL_REL)
    loc, _ = _locker(old, tmp_path)
    monkeypatch.setattr(os, "replace", _replace_boom(OSError("replace 壞了")))
    with pytest.raises(OSError):
        loc._write_state_lock({"a": 1})
    assert (tmp_path / "macro_state.json.tmp").exists(), "修前版沒有留下 .tmp＝負控失效（C24 測試不會咬）"


# ── AUD-C24（同類）：risk_cap_apply._restore_file 的 .tmp ─────────────────────────────────────────
def test_c24_restore_file_replace_failure_cleans_tmp_and_reraises_original(tmp_path, monkeypatch):
    target = tmp_path / "risk_cap_state.json"
    target.write_bytes(b'{"keep": 1}')
    monkeypatch.setattr(os, "replace", _replace_boom(OSError("replace 壞了")))
    with pytest.raises(OSError, match="replace 壞了"):
        RC._restore_file(str(target), b'{"prev": 2}')
    assert not (tmp_path / "risk_cap_state.json.tmp").exists()
    assert target.read_bytes() == b'{"keep": 1}'


def test_c24_restore_file_write_failure_cleans_tmp_and_cleanup_failure_never_masks(tmp_path, monkeypatch):
    target = tmp_path / "risk_cap_state.json"
    with pytest.raises(TypeError):
        RC._restore_file(str(target), "不是 bytes")                 # f.write 對 str 丟 TypeError（.tmp 已建立）
    assert not (tmp_path / "risk_cap_state.json.tmp").exists()
    monkeypatch.setattr(os, "replace", _replace_boom(OSError("原例外")))

    def _rm_boom(path, *a, **k):
        raise PermissionError("清不掉")
    monkeypatch.setattr(os, "remove", _rm_boom)
    with pytest.raises(OSError, match="原例外") as ei:
        RC._restore_file(str(target), b"x")
    assert not isinstance(ei.value, PermissionError)


def test_c24_restore_file_success_and_none_previous_unchanged(tmp_path):
    target = tmp_path / "risk_cap_state.json"
    RC._restore_file(str(target), b'{"prev": 2}')
    assert target.read_bytes() == b'{"prev": 2}' and not (tmp_path / "risk_cap_state.json.tmp").exists()
    RC._restore_file(str(target), None)                            # None ⇒ 原本不存在 ⇒ 刪掉
    assert not target.exists()


def test_c24_negative_control_pre_change_restore_file_leaves_tmp(tmp_path, monkeypatch):
    old = _pre_change(_RC_REL)
    target = tmp_path / "risk_cap_state.json"
    monkeypatch.setattr(os, "replace", _replace_boom(OSError("replace 壞了")))
    with pytest.raises(OSError):
        old._restore_file(str(target), b"x")
    assert (tmp_path / "risk_cap_state.json.tmp").exists(), "修前版沒有留下 .tmp＝負控失效"


# ── AUD-C25 ───────────────────────────────────────────────────────────────────────────────────
def _run_dual_write(mod, l1, tmp_path, monkeypatch, *, original, restore):
    """第二檔（macro_state.json）寫入丟出 `original`；還原丟出 `restore`（None＝還原成功）。回傳 (例外 or None)。"""
    kw = _inputs()
    l1(kw["pmi_history"])
    _put(tmp_path / _OLD, _snapshot(cap=30))

    def _w(self, state):
        raise original
    monkeypatch.setattr(MSL.MacroStateLocker, "write_state_snapshot", _w)
    restored = []
    if restore is not None:
        def _r(path, previous):
            raise restore
        monkeypatch.setattr(mod, "_restore_file", _r)
    else:
        real = mod._restore_file

        def _r_ok(path, previous):
            restored.append(path)
            return real(path, previous)
        monkeypatch.setattr(mod, "_restore_file", _r_ok)
    try:
        mod.compute_and_lock_risk_cap(_session_from(kw), now=NOW, state_file_path=str(tmp_path / _OLD))
    except BaseException as e:  # noqa: BLE001 — 測試要看「到底丟出什麼」
        return e, restored
    return None, restored


@pytest.mark.parametrize("orig", [KeyboardInterrupt(), SystemExit(2)], ids=["KeyboardInterrupt", "SystemExit"])
def test_c25_non_exception_baseexception_with_failed_restore_propagates_unwrapped(l1, tmp_path, monkeypatch, orig):
    e, _ = _run_dual_write(RC, l1, tmp_path, monkeypatch, original=orig, restore=PermissionError("還原也寫不進去"))
    assert e is orig                                               # 原樣（同一物件），不是 RiskCapRestoreFailed／RuntimeError
    assert not isinstance(e, (RC.RiskCapRestoreFailed, RuntimeError))


def test_c25_non_exception_baseexception_with_ok_restore_propagates_and_restores(l1, tmp_path, monkeypatch):
    orig = KeyboardInterrupt()
    e, restored = _run_dual_write(RC, l1, tmp_path, monkeypatch, original=orig, restore=None)
    assert e is orig and len(restored) == 1                        # 仍嘗試還原（全有或全無），原例外照常上拋


def test_c25_exception_with_failed_restore_still_wrapped_as_restore_failed(l1, tmp_path, monkeypatch):
    orig, rest = OSError("第二個檔寫壞了"), PermissionError("還原也寫不進去")
    e, _ = _run_dual_write(RC, l1, tmp_path, monkeypatch, original=orig, restore=rest)
    assert isinstance(e, RC.RiskCapRestoreFailed) and e.__cause__ is orig and e.restore_error is rest   # 行為不變


def test_c25_interrupt_during_restore_propagates_as_is(l1, tmp_path, monkeypatch):
    rest = KeyboardInterrupt()
    e, _ = _run_dual_write(RC, l1, tmp_path, monkeypatch, original=OSError("第二個檔寫壞了"), restore=rest)
    assert e is rest                                               # 還原途中被打斷：不包裝


def test_c25_negative_control_pre_change_module_wraps_keyboard_interrupt(l1, tmp_path, monkeypatch):
    old = _pre_change(_RC_REL)
    e, _ = _run_dual_write(old, l1, tmp_path, monkeypatch, original=KeyboardInterrupt(), restore=PermissionError("x"))
    assert type(e).__name__ == "RiskCapRestoreFailed" and isinstance(e, RuntimeError), "修前版沒有把 KeyboardInterrupt 包起來＝負控失效"


# ── AUD-C25：報告改 isinstance ─────────────────────────────────────────────────────────────────
def test_c25_report_uses_isinstance_subclass_counts(monkeypatch, tmp_path):
    class _Sub(RC.RiskCapRestoreFailed):                           # 型別名不同，但 isinstance 成立
        pass

    def raiser(session, *, now):
        orig = OSError("第二個檔寫壞了")
        raise _Sub(_NEW, orig, PermissionError("還原也寫不進去")) from orig
    r, _, _ = _run_refresh(monkeypatch, tmp_path, session={}, risk_cap=raiser)
    s = _step(r, RS.STEP_RISK_CAP)
    assert not s.ok and "還原也失敗" in s.detail and "已還原成寫入前的內容" not in s.detail


def test_c25_report_same_name_but_not_subclass_is_not_treated_as_restore_failed(monkeypatch, tmp_path):
    fake = type("RiskCapRestoreFailed", (RuntimeError,), {})        # 同名、不是子類：舊的型別名比對會誤判

    def raiser(session, *, now):
        raise fake("我只是同名")
    r, _, _ = _run_refresh(monkeypatch, tmp_path, session={}, risk_cap=raiser)
    s = _step(r, RS.STEP_RISK_CAP)
    assert not s.ok and "還原也失敗" not in s.detail and "不會因此被清除" in s.detail


def test_c25_helper_is_false_when_risk_cap_apply_cannot_be_imported(monkeypatch):
    monkeypatch.setitem(sys.modules, "src.services.risk_cap_apply", None)   # import 會丟 ImportError
    assert RS._is_risk_cap_restore_failed(RuntimeError("x")) is False       # 報告路徑自己不得再拋


def test_c25_negative_control_pre_change_report_compared_type_names():
    """負控：修前版的報告用型別名比對（會把『同名非子類』誤判）；現行版不再含該比對。"""
    from pathlib import Path
    rel = "src/services/macro_refresh_service.py"
    cur = (Path(__file__).resolve().parents[1] / rel).read_text(encoding="utf-8")
    old_src = cur
    for new, o in AUD_C24_C25_REVERT_PAIRS[rel]:
        old_src = old_src.replace(new, o)
    name_cmp = 'type(_e).__name__ == "RiskCapRestoreFailed"'
    assert name_cmp in old_src and name_cmp not in cur

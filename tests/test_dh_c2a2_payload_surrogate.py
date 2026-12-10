"""DH-C2A2-PAYLOAD-SURROGATE：`compute_and_lock_risk_cap` 寫檔前預檢加 `.encode("utf-8")`。

判斷（#1595 之後）：
  * 「留 .tmp 孤兒」已由 AUD-C24 解掉（含 lone surrogate 的 payload 實測：寫檔當下 UnicodeEncodeError、無 .tmp 殘留、兩檔不動）。
  * 本修只改**失敗時點**：lone surrogate 由「第一個檔寫到一半才炸」提前成「尚未開任何檔就炸」；
    同一個例外型別（UnicodeEncodeError）、仍整輪失敗往上拋、兩個檔位元組不動；成功語意不變
    （寫得出去的 payload 一定 encode 得過：`_write_state_lock` 用 utf-8 嚴格編碼，與 `.encode("utf-8")` 同一條路徑）。
負控＝把本批改動換回修前的模組：lone surrogate 仍會走進 `_write_state_lock`（失敗點在寫檔當下），本檔的「寫檔前就失敗」斷言必紅。
"""
from __future__ import annotations

import glob
import os

import pytest

from src.services import macro_state_locker as MSL
from src.services import risk_cap_apply as RC
from tests.test_batch_c21 import _NEW, _OLD, _put, _snapshot
from tests.test_batch_z64 import NOW, _inputs, _session_from
from tests.test_batch_z65 import l1  # noqa: F401
from tests.test_dh_c2a2_surrogate_revert_chain import DH_C2A2_SURR_REVERT_PAIRS
from tests.test_p01_macro_refresh import _mutated_module

_RC_REL = "src/services/risk_cap_apply.py"


def _setup(l1, tmp_path, monkeypatch, *, bad: bool):
    kw = _inputs()
    l1(kw["pmi_history"])
    a = _put(tmp_path / _OLD, _snapshot(cap=30))
    b = _put(tmp_path / _NEW, _snapshot(cap=50))
    if bad:   # shadow 觀測欄自己已做 utf-8 自驗；這裡走 payload 的其他欄位（input_detail）塞 lone surrogate
        monkeypatch.setattr(RC, "_input_detail", lambda bundle: {"x": "bad\ud800"})
    return kw, a, b


def _run(mod, kw, tmp_path):
    return mod.compute_and_lock_risk_cap(_session_from(kw), now=NOW, state_file_path=str(tmp_path / _OLD))


def test_lone_surrogate_payload_fails_before_any_file_is_opened_same_exception_files_untouched(l1, tmp_path, monkeypatch):
    kw, a, b = _setup(l1, tmp_path, monkeypatch, bad=True)
    reached = []
    real = MSL.MacroStateLocker._write_state_lock

    def _spy(self, state):
        reached.append(self.state_file_path)
        return real(self, state)
    monkeypatch.setattr(MSL.MacroStateLocker, "_write_state_lock", _spy)
    with pytest.raises(UnicodeEncodeError):
        _run(RC, kw, tmp_path)
    assert reached == [], "預檢應在任何寫檔之前就失敗"
    assert (tmp_path / _OLD).read_bytes() == a and (tmp_path / _NEW).read_bytes() == b       # 兩個檔位元組不動
    assert not glob.glob(str(tmp_path / "*.tmp"))                                              # 沒有 .tmp（連建都沒建）


def test_success_path_unchanged_for_encodable_payload(l1, tmp_path, monkeypatch):
    kw, a, b = _setup(l1, tmp_path, monkeypatch, bad=False)
    r = _run(RC, kw, tmp_path)
    assert r.written and set(r.files_written) == {_NEW, _OLD}
    assert (tmp_path / _OLD).read_bytes() == (tmp_path / _NEW).read_bytes()                    # 雙寫逐位元組相同（AUD-C21）
    assert not glob.glob(str(tmp_path / "*.tmp"))


def test_negative_control_pre_change_module_reaches_write_before_failing(l1, tmp_path, monkeypatch):
    kw, a, b = _setup(l1, tmp_path, monkeypatch, bad=True)
    old = _mutated_module(_RC_REL, *DH_C2A2_SURR_REVERT_PAIRS[_RC_REL])
    monkeypatch.setattr(old, "_input_detail", lambda bundle: {"x": "bad\ud800"})
    reached = []
    real = MSL.MacroStateLocker._write_state_lock

    def _spy(self, state):
        reached.append(self.state_file_path)
        return real(self, state)
    monkeypatch.setattr(MSL.MacroStateLocker, "_write_state_lock", _spy)
    with pytest.raises(UnicodeEncodeError):                                                   # 同一個例外型別（只改時點）
        _run(old, kw, tmp_path)
    assert reached, "修前版應走進 _write_state_lock 才失敗＝負控失效（本批測試不會咬）"
    assert (tmp_path / _OLD).read_bytes() == a and (tmp_path / _NEW).read_bytes() == b       # 修前版（#1595 之後）也不留孤兒、不動檔
    assert not glob.glob(str(tmp_path / "*.tmp"))

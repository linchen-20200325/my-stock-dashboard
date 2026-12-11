"""AUD-C24／AUD-C25（2026-12-09，有意識的接鏈，⛔ 不是漏改）—— `macro_state_locker.py`／`risk_cap_apply.py`／`macro_refresh_service.py` 的還原鏈節。

本 repo 慣例（見 `tests/test_dec074_revert_chain.py`）：每批改到被舊批次 sha 守衛管的檔，就在鏈頭接一節，
把本批改動換回基底（`origin/main`，本批開工前）的寫法，舊批次守衛才仍比對各自的基底 sha256。
本批改動：C24＝`_write_state_lock` 失敗清 .tmp 並原例外上拋；C25＝雙寫回滾路徑對非 `Exception` 的 `BaseException`
不包裝、原樣上拋，`macro_refresh_service` 的報告改 isinstance（新增 `_is_risk_cap_restore_failed`）。

還原組由 `difflib` 對 `git show <基底>:<檔>` 與工作樹逐 hunk 產生；只套一次（idempotent：每組 `新寫法` 全 1 次 ⇒ 換回；
全 0 次 ⇒ 已被前一掛點換回）。基底 sha 寫死以免測試依賴 git。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

AUD_C24_C25_BASE_SHA = {'src/services/macro_refresh_service.py': '5b281fd7b975ea3b70315a426bcad9b3db862f11298f267227aa866773695435',
 'src/services/macro_state_locker.py': 'a74cde3c12702ac7e494c7e28e30f1bcbd9aa6ec0ec01805cbfb8e46aca1b134',
 'src/services/risk_cap_apply.py': '98420956a093e70f2e5fd9e0a9506919bd0d8336dd817cba9e7559eff9bfda42'}

#: (修後逐字, 修前逐字)；每組在現行檔恰一處。
AUD_C24_C25_REVERT_PAIRS = {'src/services/macro_refresh_service.py': [('def _is_risk_cap_restore_failed(exc: BaseException) -> bool:\n'
                                            '    """AUD-C25：`exc` 是不是 `risk_cap_apply.RiskCapRestoreFailed`（isinstance，不比型別名）。\n'
                                            '    匯入失敗（連 `risk_cap_apply` 都載不進來）⇒ 不可能是它 ⇒ False，⛔ 不讓報告路徑自己再拋例外。"""\n'
                                            '    try:\n'
                                            '        from src.services.risk_cap_apply import RiskCapRestoreFailed\n'
                                            '    except Exception:  # noqa: BLE001\n'
                                            '        return False\n'
                                            '    return isinstance(exc, RiskCapRestoreFailed)\n'
                                            '\n'
                                            '\n',
                                            ''),
                                           ('        if _is_risk_cap_restore_failed(_e):     # AUD-C25：isinstance（不比型別名；子類別也算）\n', '        if type(_e).__name__ == "RiskCapRestoreFailed":\n')],
 'src/services/macro_state_locker.py': [('        try:\n'
                                         '            with open(temp_path, "w", encoding="utf-8") as f:\n'
                                         '                json.dump(state_dict, f, ensure_ascii=False, indent=4)\n'
                                         '            os.replace(temp_path, self.state_file_path)\n'
                                         '        except BaseException:\n'
                                         '            # AUD-C24：寫入或 os.replace 失敗（含 KeyboardInterrupt）⇒ 清掉本次留下的 .tmp，原例外原樣上拋（⛔ 不吞）。\n'
                                         '            #   清理本身失敗（OSError）只放棄清理，⛔ 不蓋過原例外。成功路徑的寫檔語意（暫存檔＋os.replace）一個字不變。\n'
                                         '            try:\n'
                                         '                os.remove(temp_path)\n'
                                         '            except OSError:\n'
                                         '                pass\n'
                                         '            raise\n',
                                         '        with open(temp_path, "w", encoding="utf-8") as f:\n'
                                         '            json.dump(state_dict, f, ensure_ascii=False, indent=4)\n'
                                         '        os.replace(temp_path, self.state_file_path)\n')],
 'src/services/risk_cap_apply.py': [('    try:\n'
                                     '        with open(_tmp, "wb") as f:\n'
                                     '            f.write(previous)\n'
                                     '        os.replace(_tmp, path)\n'
                                     '    except BaseException:\n'
                                     '        # AUD-C24（同類）：還原寫入或 os.replace 失敗 ⇒ 清掉本次留下的 .tmp，原例外原樣上拋；清理失敗不蓋過原例外。\n'
                                     '        try:\n'
                                     '            os.remove(_tmp)\n'
                                     '        except OSError:\n'
                                     '            pass\n'
                                     '        raise\n',
                                     '    with open(_tmp, "wb") as f:\n        f.write(previous)\n    os.replace(_tmp, path)\n'),
                                    ('        except Exception as _restore_exc:\n'
                                     '            # 📌 AUD-C25：只有「原例外與還原失敗都是 `Exception`」才包成 `RiskCapRestoreFailed`；\n'
                                     '            #   原例外是 KeyboardInterrupt／SystemExit 等非 `Exception` 的 `BaseException` ⇒ 原樣上拋（⛔ 不包成 RuntimeError、不吞）；\n'
                                     '            #   還原途中又被 KeyboardInterrupt 打斷（非 `Exception`）⇒ 不在此攔，照常往外拋。\n'
                                     '            if not isinstance(_orig, Exception):\n'
                                     '                raise _orig\n',
                                     '        except BaseException as _restore_exc:\n')]}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def aud_c24_c25_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回本批（AUD-C24／C25）之前的寫法（無 pair 則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    rel = _rel(file_path)
    # DH-C2A2-PAYLOAD-SURROGATE（2026-12-10，有意識的接鏈，⛔ 不是漏改）：更新的那一批先換回（idempotent；只套一次）。
    from tests.test_dh_c2a2_surrogate_revert_chain import dh_c2a2_surrogate_revert_for
    code = dh_c2a2_surrogate_revert_for(rel, code)
    pairs = AUD_C24_C25_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code            # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_aud_c24_c25_revert_is_exact_base_source():
    for rel in sorted(AUD_C24_C25_REVERT_PAIRS):
        code = aud_c24_c25_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == AUD_C24_C25_BASE_SHA[rel], rel


def test_aud_c24_c25_revert_is_idempotent():
    for rel in sorted(AUD_C24_C25_REVERT_PAIRS):
        once = aud_c24_c25_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert aud_c24_c25_revert_for(rel, once) == once, rel

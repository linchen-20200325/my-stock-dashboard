"""P3 個人持股唯讀接入 —— L3 兜底路徑（`_fail_closed`）「某一步自己失敗」不得再靜默吞掉（CLAUDE.md §1／§3.3）。

原本 `_fail_closed` 內三處 `except Exception: pass`（寫 log／撤銷 token／碰 session）。現在每一處改記一筆 log：
**只含固定步驟碼＋例外類別名**，⛔ 不含例外訊息／traceback／token／code／email／Sheet ID／client_secret；
行為不變：照樣不往外丟，最後仍回「錯誤」面板。log 由 L1 `report_failsafe_step_failure` 寫（L3 守衛禁 import logging）。

注入方式：每個假例外的**訊息與 args** 都塞滿秘密字串，session 內也放著合成 access token；
再用 caplog 逐 record 檢查 message／msg／args／exc_info／exc_text／stack_info／整個 `__dict__` 都不含任何秘密。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import logging

import pytest

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import HoldingsAuthState as S
from src.data.portfolio import sheet_readonly_client as C
from src.services import ui2_holdings_readonly_service as SVC
from tests.fixtures.sheet_readonly_fake_transport import SYNTH_ACCESS_TOKEN
from tests.test_p3_holdings_service import Browser, login, transport

SECRETS = (
    "SECRET-IN-MESSAGE", "SYNTH-CLIENT-SECRET-XYZ", "owner.secret@example.invalid", "SHEET-ID-1AbCdEfGhIjKlMnOp",
    "auth-code-4/0AXYZ", "Bearer ya29.SECRETTOKEN", SYNTH_ACCESS_TOKEN,
)
_POISON = " | ".join(SECRETS)


class _Boom(RuntimeError):
    """觸發兜底用的原始例外。"""


class _StepBoom(RuntimeError):
    """兜底某一步自己失敗時丟的例外（訊息與 args 全是秘密）。"""


def _poisoned() -> _StepBoom:
    return _StepBoom(_POISON, *SECRETS)


def _all_text(record: logging.LogRecord) -> str:
    parts = [record.getMessage(), str(record.msg), repr(record.args), repr(record.exc_info), str(record.exc_text),
             str(record.stack_info), repr(sorted(record.__dict__.items(), key=lambda kv: kv[0]))]
    return "\n".join(parts)


def _assert_no_secret(caplog, capsys) -> None:
    for rec in caplog.records:
        text = _all_text(rec)
        assert rec.exc_info is None and rec.exc_text is None and rec.stack_info is None
        for s in SECRETS:
            assert s not in text, (s, rec.getMessage())
    out = capsys.readouterr()
    for s in SECRETS:
        assert s not in out.out and s not in out.err


def _trigger(monkeypatch):
    """登入成功 → 讓下一次讀取丟 `_Boom`（原始例外）→ 走 `_fail_closed`。回 (browser, transport, panel)。"""
    b = Browser()
    t = transport()
    panel = login(b, t)
    assert panel.read.auth.state is S.AUTHORIZED

    def explode(*_a, **_k):
        raise _Boom(_POISON)

    monkeypatch.setattr(C, "read_portfolio_sheet", explode)
    return b, t, panel


def _failsafe_records(caplog):
    return [r for r in caplog.records if "step=" in r.getMessage()]


def _assert_step_logged(caplog, step: str):
    recs = _failsafe_records(caplog)
    assert len(recs) == 1, [r.getMessage() for r in caplog.records]
    msg = recs[0].getMessage()
    assert f"reason={P.REASON_UNEXPECTED_ERROR}" in msg and f"step={step}" in msg and "exc=_StepBoom" in msg, msg
    assert recs[0].levelno == logging.WARNING


# ════════════════════════════════════════════════════════════════════
# 三個站點：各自失敗 → 有 log（步驟碼＋類別名）、無秘密、行為不變
# ════════════════════════════════════════════════════════════════════
def test_site1_the_unexpected_failure_report_itself_failing_is_logged_with_step_code_only(monkeypatch, caplog, capsys):
    b, t, panel = _trigger(monkeypatch)
    monkeypatch.setattr(C, "report_unexpected_failure", lambda exc: (_ for _ in ()).throw(_poisoned()))
    panel.on_reload()
    with caplog.at_level(logging.DEBUG):
        after = b.run(t)                                                  # 不上拋
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    assert P.SESSION_KEY_TOKENS not in b.session                          # 行為不變：照樣丟 token
    _assert_step_logged(caplog, P.FAILSAFE_STEP_REPORT)
    _assert_no_secret(caplog, capsys)


def test_site2_best_effort_revoke_failing_is_logged_with_step_code_only(monkeypatch, caplog, capsys):
    b, t, panel = _trigger(monkeypatch)
    monkeypatch.setattr(C, "revoke_token", lambda *a, **k: (_ for _ in ()).throw(_poisoned()))
    panel.on_reload()
    with caplog.at_level(logging.DEBUG):
        after = b.run(t)
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    assert P.SESSION_KEY_TOKENS not in b.session                          # 撤銷失敗不阻擋丟棄
    _assert_step_logged(caplog, P.FAILSAFE_STEP_REVOKE)
    assert any(f"reason={P.REASON_UNEXPECTED_ERROR} exc=_Boom" in r.getMessage() for r in caplog.records)   # 原本那筆仍在
    _assert_no_secret(caplog, capsys)


def test_site3_session_being_untouchable_is_logged_with_step_code_only(monkeypatch, caplog, capsys):
    b, t, panel = _trigger(monkeypatch)
    monkeypatch.setattr(SVC, "_drop_private_state", lambda sess: (_ for _ in ()).throw(_poisoned()))
    panel.on_reload()
    with caplog.at_level(logging.DEBUG):
        after = b.run(t)
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR   # 仍回錯誤面板
    _assert_step_logged(caplog, P.FAILSAFE_STEP_SESSION)
    _assert_no_secret(caplog, capsys)


def test_all_three_steps_failing_at_once_logs_three_distinct_codes_and_still_returns_the_error_panel(monkeypatch, caplog, capsys):
    b, t, panel = _trigger(monkeypatch)
    monkeypatch.setattr(C, "report_unexpected_failure", lambda exc: (_ for _ in ()).throw(_poisoned()))
    monkeypatch.setattr(C, "revoke_token", lambda *a, **k: (_ for _ in ()).throw(_poisoned()))
    monkeypatch.setattr(SVC, "_drop_private_state", lambda sess: (_ for _ in ()).throw(_poisoned()))
    panel.on_reload()
    with caplog.at_level(logging.DEBUG):
        after = b.run(t)
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    steps = sorted(r.getMessage().split("step=")[1].split()[0] for r in _failsafe_records(caplog))
    assert steps == sorted([P.FAILSAFE_STEP_REPORT, P.FAILSAFE_STEP_REVOKE, P.FAILSAFE_STEP_SESSION])
    _assert_no_secret(caplog, capsys)


def test_normal_fail_closed_writes_no_failsafe_step_log(monkeypatch, caplog):
    b, t, panel = _trigger(monkeypatch)
    panel.on_reload()
    with caplog.at_level(logging.DEBUG):
        after = b.run(t)
    assert after.read.auth.state is S.ERROR
    assert _failsafe_records(caplog) == []                                # 沒有一步失敗 → 不多記


# ════════════════════════════════════════════════════════════════════
# L1 helper 本身：固定碼、防呆、不丟、終點不洩密
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("step", sorted(P.FAILSAFE_STEPS))
def test_helper_logs_only_fixed_step_code_and_exception_class_name(step, caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        C.report_failsafe_step_failure(step, _poisoned())
    assert [r.getMessage() for r in caplog.records] == [
        f"holdings_readonly reason={P.REASON_UNEXPECTED_ERROR} step={step} exc=_StepBoom"]
    _assert_no_secret(caplog, capsys)


@pytest.mark.parametrize("bad_step", ["SECRET-IN-MESSAGE", "", None, 123, ["x"], {"a": 1}, b"bytes"])
def test_helper_never_writes_a_caller_supplied_string_into_the_log(bad_step, caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        C.report_failsafe_step_failure(bad_step, _poisoned())             # 不丟（含 unhashable）
    assert [r.getMessage() for r in caplog.records] == [
        f"holdings_readonly reason={P.REASON_UNEXPECTED_ERROR} step={P.FAILSAFE_STEP_UNKNOWN} exc=_StepBoom"]
    _assert_no_secret(caplog, capsys)


def test_step_codes_are_snake_case_free_of_banned_words_and_not_user_facing_reasons():
    import re
    from shared.ui2_contract import holdings_reasons as R
    assert P.FAILSAFE_STEPS == R.FAILSAFE_STEPS and len(P.FAILSAFE_STEPS) == 4
    for code in P.FAILSAFE_STEPS:
        assert re.fullmatch(r"[a-z_]+", code) and "oauth" not in code and "worksheet" not in code
        assert code not in R.ALL_REASONS                                   # 只用於 log，不是畫面原因碼


def test_logging_subsystem_failing_is_the_terminal_point_it_does_not_raise_or_leak(capsys):
    class Breaking(logging.Filter):
        def filter(self, record):                                         # 訊息裡塞秘密，確認它不會被別處印出
            raise _StepBoom(_POISON)

    logger = logging.getLogger("sheet_readonly_client")
    flt = Breaking()
    logger.addFilter(flt)
    try:
        assert C.report_failsafe_step_failure(P.FAILSAFE_STEP_REVOKE, _poisoned()) is None   # 不丟
    finally:
        logger.removeFilter(flt)
    out = capsys.readouterr()
    for s in SECRETS:
        assert s not in out.out and s not in out.err


def test_failsafe_path_survives_a_broken_logging_subsystem_and_still_returns_the_error_panel(monkeypatch, capsys):
    class Breaking(logging.Filter):
        def filter(self, record):
            raise _StepBoom(_POISON)

    b, t, panel = _trigger(monkeypatch)
    monkeypatch.setattr(C, "revoke_token", lambda *a, **k: (_ for _ in ()).throw(_poisoned()))
    logger = logging.getLogger("sheet_readonly_client")
    flt = Breaking()
    logger.addFilter(flt)
    try:
        panel.on_reload()
        after = b.run(t)                                                  # 兜底三步 + log 全壞也不上拋
    finally:
        logger.removeFilter(flt)
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    out = capsys.readouterr()
    for s in SECRETS:
        assert s not in out.out and s not in out.err


# ════════════════════════════════════════════════════════════════════
# 靜態：L3 `_fail_closed` 內不再有「except Exception: pass」
# ════════════════════════════════════════════════════════════════════
def _bare_swallow_handlers(source: str, fn_name: str) -> list[int]:
    """回傳指定函式內「except Exception 且本體只有 pass」的行號。"""
    import ast
    out: list[int] = []
    for fn in [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == fn_name]:
        for h in [n for n in ast.walk(fn) if isinstance(n, ast.ExceptHandler)]:
            if all(isinstance(stmt, ast.Pass) for stmt in h.body):
                out.append(h.lineno)
    return out


def test_fail_closed_has_no_silent_pass_handlers():
    import pathlib
    src = pathlib.Path(SVC.__file__).read_text(encoding="utf-8")
    assert _bare_swallow_handlers(src, "_fail_closed") == []


def test_silent_pass_guard_has_teeth():
    import pathlib
    src = pathlib.Path(SVC.__file__).read_text(encoding="utf-8")
    mutated = src.replace("C.report_failsafe_step_failure(P.FAILSAFE_STEP_REVOKE, revoke_exc)", "pass", 1)
    assert mutated != src and _bare_swallow_handlers(mutated, "_fail_closed")


# ════════════════════════════════════════════════════════════════════
# L1 helper「絕不外丟」補強：怪異的 step／exc（str 子類覆寫 __hash__／__eq__／__str__、類別 __name__ 會丟、exc 不是例外）
# ════════════════════════════════════════════════════════════════════
class _HashBoomStr(str):
    def __hash__(self):
        raise RuntimeError("SECRET-IN-MESSAGE hash")


class _EqBoomStr(str):
    __hash__ = str.__hash__

    def __eq__(self, other):
        raise RuntimeError("SECRET-IN-MESSAGE eq")


class _EvilStrStep(str):
    """值等於合法步驟碼，但 __str__／__format__／__repr__ 想把秘密帶進 log。"""

    def __str__(self):
        return "SECRET-IN-MESSAGE"

    __repr__ = __format__ = __str__


class _NameBoomMeta(type):
    @property
    def __name__(cls):
        raise RuntimeError("SECRET-IN-MESSAGE name")


class _NameBoomExc(Exception, metaclass=_NameBoomMeta):
    pass


def _unknown_step_message(exc_name: str) -> str:
    return f"holdings_readonly reason={P.REASON_UNEXPECTED_ERROR} step={P.FAILSAFE_STEP_UNKNOWN} exc={exc_name}"


@pytest.mark.parametrize("bad_step", [
    _HashBoomStr(P.FAILSAFE_STEP_REVOKE), _EqBoomStr(P.FAILSAFE_STEP_REVOKE), _EvilStrStep(P.FAILSAFE_STEP_REVOKE),
], ids=["hash_boom_str", "eq_boom_str", "evil_str_subclass_equal_to_valid_step"])
def test_helper_never_raises_and_never_logs_str_subclass_step(bad_step, caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        assert C.report_failsafe_step_failure(bad_step, _poisoned()) is None            # 不丟
    assert [r.getMessage() for r in caplog.records] == [_unknown_step_message("_StepBoom")]   # 子類一律當未知步驟，其內容不進 log
    _assert_no_secret(caplog, capsys)


def test_helper_survives_exception_class_whose___name___raises(caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        assert C.report_failsafe_step_failure(P.FAILSAFE_STEP_REVOKE, _NameBoomExc("SECRET-IN-MESSAGE")) is None
    assert caplog.records == []                                                         # 記不了（終點）；但不丟、不洩密
    _assert_no_secret(caplog, capsys)


@pytest.mark.parametrize("weird_exc", [None, "SECRET-IN-MESSAGE", 42, object()], ids=["none", "str", "int", "object"])
def test_helper_accepts_non_exception_exc_without_raising_or_leaking(weird_exc, caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        assert C.report_failsafe_step_failure(P.FAILSAFE_STEP_REVOKE, weird_exc) is None
    assert [r.getMessage() for r in caplog.records] == [
        f"holdings_readonly reason={P.REASON_UNEXPECTED_ERROR} step={P.FAILSAFE_STEP_REVOKE} exc={type(weird_exc).__name__}"]
    _assert_no_secret(caplog, capsys)

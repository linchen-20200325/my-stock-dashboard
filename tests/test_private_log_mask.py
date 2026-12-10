"""tests/test_private_log_mask.py — 公開 repo Actions 日誌不得外洩持股／觀察清單成員（A-6 單調加嚴）。

實證（AI2 親核 push_holdings_daily run 48247936194，public）：日誌含逐檔代碼／名稱（`[FinMind/zhname] …`、`[Proxy] … 2330.TW`）。
修法＝入口層遮罩（`shared/private_log_mask.py`）：`scripts/push_holdings_daily.py`、`scripts/push_weekly_report.py` 全程包 `run_masked`。

斷言重點：① 注入假清單 → stdout／stderr 無任何代碼／名稱 ② 錯誤列／類別名／計數仍在（Fail-Loud 不得因遮罩消失）、退出碼不變
③ 名稱「事後才查到」仍被遮（整段緩衝、離開時依最終詞集輸出）④ 突變（關遮罩）→ 洩漏 ⑤ 兩支腳本的 `__main__` 確實走 `run_masked`。
"""
from __future__ import annotations

import ast
import importlib.util
import os
import pathlib
import signal
import subprocess
import sys

import pytest

from shared.private_log_mask import MASK, PrivateLogMask, run_masked

REPO = pathlib.Path(__file__).resolve().parents[1]
CODES = ("9987", "00987A", "8765")
NAMES = ("測試甲公司", "乙乙ETF")
LEAKS = (*CODES, *NAMES)


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── 純函式：遮罩規則 ────────────────────────────────────────────────────
def test_masks_codes_suffix_variants_and_names_but_keeps_everything_else():
    m = PrivateLogMask([*CODES, *NAMES])
    t = "[Proxy] chart/9987.TW 與 9987.TWO、9987；00987a=乙乙ETF；測試甲公司 ValueError: x 持股 3 檔"
    out = m.mask_text(t)
    assert not any(x.lower() in out.lower() for x in LEAKS), out
    assert "ValueError" in out and "持股 3 檔" in out and out.count(MASK) >= 6
    assert out.count("\n") == t.count("\n")


def test_boundaries_do_not_mask_longer_numbers_or_words():
    m = PrivateLogMask(["9987"])
    assert m.mask_text("99870 29987 abc9987x") == "99870 29987 abc9987x"
    assert m.mask_text("code=9987;") == f"code={MASK};"


def test_too_short_terms_and_bad_types_are_ignored_not_fatal():
    m = PrivateLogMask(["T", "GE", "乙", "", "  ", None, 5, 1.5])          # type: ignore[list-item]
    assert m.terms == frozenset()
    assert m.mask_text("T GE 乙 5") == "T GE 乙 5"
    m.register(None)                                                      # type: ignore[arg-type]
    assert m.mask_text(None) == "None"                                    # type: ignore[arg-type]


# ── run_masked：串流／例外／退出碼 ────────────────────────────────────────
def _scenario():
    """模擬共用 fetcher 的洩漏行；名稱在「印出之後」才登錄（resolve_holding_names 的實際順序）。"""
    print("[FinMind/zhname] OK 9987.TW = 測試甲公司")
    print("[Proxy] 已透過 Synology NAS 成功抓取: 00987A.TW", file=sys.stderr)
    return None


def _run(capsys, fn, mask):
    rc = run_masked(fn, mask)
    cap = capsys.readouterr()
    return rc, cap.out, cap.err


def test_late_registered_names_are_still_masked_and_exit_code_kept(capsys):
    m = PrivateLogMask(["9987", "00987A"])

    def fn():
        _scenario()
        m.register(NAMES)                    # 名稱事後才查回
        print("持股 2 檔、觀察 1 檔")
        return 7

    rc, out, err = _run(capsys, fn, m)
    assert rc == 7 and "持股 2 檔、觀察 1 檔" in out
    assert not any(x.lower() in (out + err).lower() for x in LEAKS), (out, err)
    assert "[FinMind/zhname] OK" in out and "已透過 Synology NAS 成功抓取" in err      # 行本身仍在（只遮成員）


def test_uncaught_exception_traceback_is_masked_but_error_stays_loud(capsys):
    m = PrivateLogMask(["9987"])

    def fn():
        print("start 9987")
        raise ValueError("讀取失敗 9987.TW")

    rc, out, err = _run(capsys, fn, m)
    assert rc == 1 and "Traceback" in err and "ValueError" in err and "讀取失敗" in err
    assert "9987" not in out + err


def test_systemexit_codes_and_keyboardinterrupt_are_preserved(capsys):
    m = PrivateLogMask(["9987"])
    assert run_masked(lambda: (_ for _ in ()).throw(SystemExit(3)), m) == 3
    assert run_masked(lambda: (_ for _ in ()).throw(SystemExit(None)), m) == 0
    assert run_masked(lambda: (_ for _ in ()).throw(SystemExit("bad 9987")), m) == 1
    assert "9987" not in capsys.readouterr().err
    assert run_masked(lambda: (_ for _ in ()).throw(KeyboardInterrupt()), m) == 130
    capsys.readouterr()


def test_sigterm_drains_masked_output_and_exits_143(capsys):
    m = PrivateLogMask(["9987"])

    def fn():
        print("working 9987")
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("SIGTERM 應已中斷")

    rc, out, err = _run(capsys, fn, m)
    assert rc == 143 and "working" in out and "9987" not in out + err


def test_streams_are_restored_after_the_context(capsys):
    before = (sys.stdout, sys.stderr)
    run_masked(lambda: None, PrivateLogMask())
    assert (sys.stdout, sys.stderr) == before


def test_negative_control_with_masking_disabled_the_leak_is_visible(capsys, monkeypatch):
    """突變：遮罩函式失效（恆等）→ 同一情境洩漏；證明上面的斷言有牙。"""
    monkeypatch.setattr(PrivateLogMask, "mask_text", lambda self, text: text if isinstance(text, str) else str(text))
    m = PrivateLogMask(["9987", "00987A"])
    m.register(NAMES)
    rc, out, err = _run(capsys, _scenario, m)
    assert "9987" in out and "測試甲公司" in out and "00987A" in err


# ── 腳本整合：push_holdings_daily 全程 ────────────────────────────────────
@pytest.fixture
def holdings_script(monkeypatch):
    mod = _load("scripts/push_holdings_daily.py", "_phd_under_test")
    mod._MASK = PrivateLogMask()
    sent: list[str] = []

    hold_raw = [{"ticker": "9987", "name": "", "lots": 1, "avg_price": 10.0},
                {"ticker": "00987A", "name": "乙乙ETF", "lots": 2, "avg_price": 20.0}]
    monkeypatch.setattr(mod, "_read_inputs", lambda creds: (hold_raw, ["8765"]))
    monkeypatch.setattr(mod, "_build_risk_alert", lambda: ("", False))
    import src.data.portfolio.gsheet_sa_reader as sa
    import src.data.notify.dispatch as dp
    import src.services.dividend_station_service as ds
    import src.compute.notify.holdings_digest_message as hm
    monkeypatch.setattr(sa, "load_sa_credentials", lambda: {})
    monkeypatch.setattr(dp, "send_notification", lambda msg, *a, **k: sent.append(msg) or 1)

    def _resolve(entries):
        for e in entries:
            if e["ticker"] == "9987":
                e["name"] = "測試甲公司"
        print("[FinMind/zhname] OK 9987.TW = 測試甲公司")        # 名稱剛查回的那一行
        return entries

    def _rows(entries):
        print("[Proxy] 已透過 Synology NAS 成功抓取: 00987A.TW")
        print("[fetch_etf_zh_name] 8765.TW → 乙乙ETF", file=sys.stderr)
        return [], None

    monkeypatch.setattr(ds, "resolve_holding_names", _resolve)
    monkeypatch.setattr(ds, "get_station_rows", _rows)
    monkeypatch.setattr(ds, "get_station_macro", lambda: {"regime": None})
    monkeypatch.setattr(ds, "get_switch_in_candidates", lambda **k: [])
    monkeypatch.setattr(ds, "build_switch_advice", lambda *a, **k: {})
    monkeypatch.setattr(ds, "build_station_digest", lambda *a, **k: {})
    monkeypatch.setattr(hm, "format_holdings_message", lambda *a, **k: "msg")
    return mod, sent


def test_push_holdings_daily_full_run_leaks_no_member_and_keeps_counts(holdings_script, capsys):
    mod, sent = holdings_script
    rc = run_masked(lambda: mod.main([]), mod._MASK)
    cap = capsys.readouterr()
    assert rc == 0 and sent == ["msg"]
    assert not any(x.lower() in (cap.out + cap.err).lower() for x in LEAKS), (cap.out, cap.err)
    assert "持股 2 檔、觀察 1 檔" in cap.out and "已送出 1 則訊息" in cap.out          # 計數／成功列保留


def test_push_holdings_daily_error_path_is_loud_and_masked(holdings_script, capsys, monkeypatch):
    mod, _ = holdings_script
    import src.services.dividend_station_service as ds
    monkeypatch.setattr(ds, "get_station_rows", lambda e: (_ for _ in ()).throw(RuntimeError("抓價失敗 9987.TW 測試甲公司")))
    rc = run_masked(lambda: mod.main([]), mod._MASK)
    cap = capsys.readouterr()
    assert rc == 1 and "RuntimeError" in cap.err and "抓價失敗" in cap.err and "Traceback" in cap.err
    assert not any(x.lower() in (cap.out + cap.err).lower() for x in LEAKS)


def test_push_holdings_daily_mutation_without_registration_leaks(holdings_script, capsys, monkeypatch):
    """突變：不登錄詞集（等同遮罩沒做）→ 洩漏；證明整合測試有牙。"""
    mod, _ = holdings_script
    monkeypatch.setattr(mod, "_register_private_terms", lambda *a, **k: None)
    monkeypatch.setattr(mod._MASK, "register", lambda *a, **k: None)
    run_masked(lambda: mod.main([]), mod._MASK)
    cap = capsys.readouterr()
    assert "9987" in cap.out + cap.err


def test_register_private_terms_tolerates_bad_rows():
    mod = _load("scripts/push_holdings_daily.py", "_phd_terms")
    mod._register_private_terms([{"ticker": "9987", "name": "測試甲公司"}, None, 5, {"ticker": None}], ["8765", None, 3])  # type: ignore[list-item]
    assert {"9987", "測試甲公司", "8765"} <= set(mod._MASK.terms)


# ── 腳本整合：push_weekly_report（同型外洩：印出整份追蹤代號）──────────────────
def test_push_weekly_report_tickers_line_is_masked(capsys, monkeypatch):
    mod = _load("scripts/push_weekly_report.py", "_pwr_under_test")
    mod._MASK = PrivateLogMask()
    monkeypatch.setattr(mod, "collect_tickers", lambda urls: ["9987", "8765"])
    import src.services.weekly_review_service as wr
    monkeypatch.setattr(wr, "build_weekly_review", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("週報失敗 9987")))
    rc = run_masked(lambda: mod.main(["--csv-url", "https://example.invalid/x.csv"]), mod._MASK)
    cap = capsys.readouterr()
    assert rc == 1 and "RuntimeError" in cap.err and "追蹤 2 檔" in cap.out
    assert "9987" not in cap.out + cap.err and "8765" not in cap.out + cap.err
    assert "追蹤 2 檔(來源 1 份)" in cap.out and "、" not in cap.out.split("追蹤 2 檔")[1].split("\n")[0]   # 只印檔數、不列代號（即使遮罩失效也不外洩）


# ── __main__ 入口確實走 run_masked（靜態＋真行程）───────────────────────────
@pytest.mark.parametrize("rel", ["scripts/push_holdings_daily.py", "scripts/push_weekly_report.py"])
def test_main_guard_runs_inside_run_masked(rel):
    tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
    guard = next(n for n in tree.body if isinstance(n, ast.If) and "__name__" in ast.dump(n.test))
    calls = [c for c in ast.walk(guard) if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "run_masked"]
    assert len(calls) == 1 and [getattr(a, "id", None) for a in calls[0].args] == ["main", "_MASK"]
    assert "sys.exit(run_masked(" in ast.unparse(guard)


def test_real_process_error_exit_code_and_loud_stderr(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GCP_", "GOOGLE_", "PORTFOLIO_", "STOCK_PORTFOLIO_"))}
    r = subprocess.run([sys.executable, "-I", str(REPO / "scripts/push_holdings_daily.py"), "--dry-run"],
                       cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode != 0 and "Traceback" in r.stderr, (r.returncode, r.stderr[-400:])

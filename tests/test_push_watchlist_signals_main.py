"""離線契約測試 — scripts/push_watchlist_signals.main() 的 §1 四態與送出契約（STK-TESTGAP-1206；
BACKLOG DEC178-QB2-DAILY-WATCHLIST-MAIN-UNTESTED）。

範圍（誠實界線）：**離線 orchestrator 契約測試**。全程 monkeypatch：不連網、不抓真 CSV、不抓真 K 線、
不碰 Secrets、不真的推播。K 線為**合成資料**（非真實行情）。它**不是** Production E2E，也**不證明**
推播送達、憑證有效、觸發規則的投資有效性 —— 皆 NOT VERIFIED。不改任何 production 程式與既有門檻。

釘住的契約（寫法沿用 `tests/test_push_weekly_report_main.py`；腳本檔頭自述的 §1 四態）：
  態1 CSV 連結未設定 / 取清單失敗 / --ma-windows 非法 → rc=1、不送。
  態2 讀到 0 檔 → 推「觀察池是空的」、rc=0（不是「沒訊號」）、不抓價。
  態3 **全部**抓不到 K 線 → 推「掃描失敗」且 rc=1；**絕不可**推「無觸發 / 運作正常」（把全失敗說成全安全）。
  態4 部分檔未評估 → 照常推播、訊息逐檔列出未評估原因；單檔抓價/取名失敗不中斷其餘。
  另：有觸發→推警報（深連結視 APP_BASE_URL）；無觸發預設不送；--health-check 無觸發才送狀態；
      --dry-run 不送；送出端 raise → rc=1（此腳本把推播失敗轉成紅燈，與 push_daily 的「往外拋」不同，如實釘住）；
      來源優先序 --csv-url > WATCHLIST_CSV_URL > WEEKLY_WATCH_CSV_URL。
突變反向驗證：用 tests/_fina_mutants.py::load_mutant 拔掉「全失敗保護」「全失敗 rc=1」「dry-run 保護」，
對應契約必須轉紅（原碼為綠的對照在同一測試內）。
golden 只釘 rc、送出次數與結構性子字串，不釘含日期的全文。
"""
from __future__ import annotations

import pandas as pd
import pytest

import src.config as CFG
import src.data.notify.dispatch as D
import src.data.stock.picker_fetcher as PF
from tests._fina_mutants import load_mutant, load_real

_REL = "scripts/push_watchlist_signals.py"
_URL = "https://example.invalid/synthetic.csv"
_APP = "https://app.example.invalid/"


def _df_fired():
    """合成：24 根 100 → 最後一根 90：收盤 < MA20 且前一日 ≥ 前一日 MA20 ⇒ 跌破 MA20。"""
    _c = [100.0] * 24 + [90.0]
    return pd.DataFrame({"close": _c}, index=pd.date_range("2026-01-01", periods=25))


def _df_quiet():
    """合成：25 根全 100 ⇒ 不跌破、無技術轉空。"""
    return pd.DataFrame({"close": [100.0] * 25}, index=pd.date_range("2026-01-01", periods=25))


def _df_short():
    """合成：僅 5 根 ⇒ 歷史不足（< 21 根）而不評估。"""
    return pd.DataFrame({"close": [100.0] * 5}, index=pd.date_range("2026-01-01", periods=5))


def _run(mod, argv=(), *, env=None, tickers=("2330",), dfs=None, collect_raises=None,
         fetch_raises=(), name_raises=False, send_raises=None, capsys=None):
    """在隔離 monkeypatch 下跑 `mod.main(argv)`，回 (rc, sent, calls, out, err)。

    dfs: {代號: DataFrame}；未列者視為抓不到（回 None）。
    """
    env = env or {}
    dfs = dfs or {}
    sent: list[str] = []
    calls = {"collect_url": [], "fetch": []}
    with pytest.MonkeyPatch.context() as mp:
        for k in ("WATCHLIST_CSV_URL", "WEEKLY_WATCH_CSV_URL", "APP_BASE_URL", "NOTIFY_CHANNEL"):
            mp.delenv(k, raising=False)
        for k, v in env.items():
            mp.setenv(k, v)

        def _collect(url):
            calls["collect_url"].append(url)
            if collect_raises is not None:
                raise collect_raises
            return list(tickers)
        mp.setattr(mod, "_collect_watchlist", _collect)

        def _hist(code):
            calls["fetch"].append(code)
            if code in fetch_raises:
                raise RuntimeError("合成：抓價失敗")
            return dfs.get(code), None
        mp.setattr(PF, "fetch_stock_history_1y", _hist)

        def _name(code):
            if name_raises:
                raise RuntimeError("合成：取名失敗")
            return f"合成名{code}"
        mp.setattr(CFG, "get_stock_name", _name)

        def _send(text, **k):
            if send_raises is not None:
                raise send_raises
            sent.append(text)
            return 1
        mp.setattr(D, "send_notification", _send)

        rc = mod.main(list(argv))
    cap = capsys.readouterr() if capsys is not None else None
    return rc, sent, calls, (cap.out if cap else ""), (cap.err if cap else "")


_ENV = {"WATCHLIST_CSV_URL": _URL}


# ───────────────────────── 契約斷言（真實模組與突變模組共用）─────────────────────────
def _check_all_skipped_is_failure_not_quiet(mod, capsys):
    """態3：全部抓不到 ⇒ 送『掃描失敗』且 rc=1；不得送『運作正常 / 無觸發』。"""
    rc, sent, calls, out, err = _run(mod, ["--health-check"], env=_ENV,
                                     tickers=("2330", "2317"), dfs={}, capsys=capsys)
    assert rc == 1, "全部抓不到 K 線必須 rc=1（cron 紅燈）"
    assert len(sent) == 1 and "觀察池掃描失敗" in sent[0]
    assert "運作正常" not in sent[0] and "目前無觸發" not in sent[0], \
        "全失敗不得被說成全安全（§1 最危險的假訊號）"


def _check_all_skipped_rc_is_1_even_in_dry_run(mod, capsys):
    rc, sent, calls, out, err = _run(mod, ["--dry-run"], env=_ENV, dfs={}, capsys=capsys)
    assert rc == 1 and sent == []
    assert "DRY RUN (failure)" in out


def _check_dry_run(mod, capsys):
    rc, sent, calls, out, err = _run(mod, ["--dry-run"], env=_ENV, dfs={"2330": _df_fired()},
                                     capsys=capsys)
    assert rc == 0
    assert sent == [], "--dry-run 不得送出"
    assert "DRY RUN (alert)" in out and "觀察池提醒" in out


# ───────────────────────── 態1：硬錯 ─────────────────────────
def test_no_csv_url_is_hard_error_and_does_not_send(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), capsys=capsys)
    assert rc == 1 and sent == []
    assert "未設定觀察池 CSV 連結" in err
    assert calls["collect_url"] == [] and calls["fetch"] == []


def test_blank_csv_url_is_hard_error(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), env={"WATCHLIST_CSV_URL": "   "}, capsys=capsys)
    assert rc == 1 and sent == [] and "未設定觀察池 CSV 連結" in err


@pytest.mark.parametrize("bad", ["abc", "20,x", ",", " , "])
def test_invalid_ma_windows_is_hard_error(bad, capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), ["--ma-windows", bad], env=_ENV, capsys=capsys)
    assert rc == 1 and sent == []
    assert "--ma-windows" in err
    assert calls["collect_url"] == [], "參數錯誤應在取清單前就擋下"


def test_collect_failure_returns_1_and_does_not_send(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), env=_ENV,
                                     collect_raises=RuntimeError("合成：CSV 抓取炸了"), capsys=capsys)
    assert rc == 1 and sent == []
    assert "觀察池 CSV 抓取失敗" in err and "合成：CSV 抓取炸了" in err
    assert calls["fetch"] == []


# ───────────────────────── 來源優先序 ─────────────────────────
def test_source_priority_cli_over_watchlist_over_weekly(capsys):
    mod = load_real(_REL)
    both = {"WATCHLIST_CSV_URL": "https://w.invalid/a", "WEEKLY_WATCH_CSV_URL": "https://k.invalid/b"}
    _, _, c1, out1, _ = _run(mod, ["--csv-url", "https://cli.invalid/c"], env=both, capsys=capsys)
    assert c1["collect_url"] == ["https://cli.invalid/c"] and "清單來源：--csv-url" in out1
    _, _, c2, out2, _ = _run(mod, env=both, capsys=capsys)
    assert c2["collect_url"] == ["https://w.invalid/a"] and "清單來源：WATCHLIST_CSV_URL" in out2
    _, _, c3, out3, _ = _run(mod, env={"WEEKLY_WATCH_CSV_URL": "https://k.invalid/b"}, capsys=capsys)
    assert c3["collect_url"] == ["https://k.invalid/b"] and "清單來源：WEEKLY_WATCH_CSV_URL" in out3


# ───────────────────────── 態2：空清單 ─────────────────────────
def test_empty_watchlist_sends_empty_notice_not_quiet(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), ["--health-check"], env=_ENV, tickers=(),
                                     capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert "觀察池是空的" in sent[0] and "沒有監控任何東西" in sent[0]
    assert "運作正常" not in sent[0]
    assert calls["fetch"] == [], "空清單不得抓價"


# ───────────────────────── 態3：全部抓不到 ─────────────────────────
def test_all_skipped_sends_failure_and_returns_1(capsys):
    _check_all_skipped_is_failure_not_quiet(load_real(_REL), capsys)


def test_all_skipped_returns_1_even_in_dry_run(capsys):
    _check_all_skipped_rc_is_1_even_in_dry_run(load_real(_REL), capsys)


def test_all_fetch_exceptions_also_count_as_all_skipped(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), env=_ENV, tickers=("2330", "2317"),
                                     fetch_raises=("2330", "2317"), capsys=capsys)
    assert rc == 1 and "觀察池掃描失敗" in sent[0]
    assert "2330 K 線抓取失敗" in err


def test_all_too_short_history_counts_as_all_skipped_with_reason(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), env=_ENV, dfs={"2330": _df_short()}, capsys=capsys)
    assert rc == 1 and "歷史不足（5 根 < 21 根）" in sent[0], "診斷應帶逐檔未評估原因"


# ───────────────────────── 有觸發 / 無觸發 / 健康碼 ─────────────────────────
def test_fired_sends_alert_with_reason_and_deep_link(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), env={**_ENV, "APP_BASE_URL": _APP},
                                     dfs={"2330": _df_fired()}, capsys=capsys)
    assert rc == 0 and len(sent) == 1
    _t = sent[0]
    assert _t.startswith("🔔 觀察池提醒") and "觸發 1 檔" in _t
    assert "2330" in _t and "合成名2330" in _t
    assert "跌破 MA20" in _t and "收 90.00" in _t
    assert f"{_APP}?sid=2330" in _t, "有 APP_BASE_URL 應附深連結"
    assert "非買賣建議" in _t


def test_fired_without_app_base_url_prints_no_link(capsys):
    rc, sent, *_ = _run(load_real(_REL), env=_ENV, dfs={"2330": _df_fired()}, capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert "?sid=" not in sent[0] and "🔗" not in sent[0], "未設 APP_BASE_URL 不得印壞連結"


def test_no_trigger_default_sends_nothing_and_returns_0(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), env=_ENV, dfs={"2330": _df_quiet()}, capsys=capsys)
    assert rc == 0 and sent == []
    assert "無觸發，依設定不推播" in out


def test_no_trigger_with_health_check_sends_status_with_period_label(capsys):
    rc, sent, *_ = _run(load_real(_REL), ["--health-check", "--period-label", "本日"], env=_ENV,
                        dfs={"2330": _df_quiet()}, capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert sent[0].startswith("✅ 觀察池運作正常")
    assert "本日監控 1 檔，目前無觸發" in sent[0]


def test_health_check_does_not_replace_alert_when_fired(capsys):
    rc, sent, *_ = _run(load_real(_REL), ["--health-check"], env=_ENV, dfs={"2330": _df_fired()},
                        capsys=capsys)
    assert rc == 0 and len(sent) == 1 and sent[0].startswith("🔔 觀察池提醒")


# ───────────────────────── 態4：部分未評估 ─────────────────────────
def test_partial_skip_still_sends_alert_and_lists_skipped_reasons(capsys):
    rc, sent, calls, out, err = _run(
        load_real(_REL), env=_ENV, tickers=("2330", "2317", "9999"),
        dfs={"2330": _df_fired(), "9999": _df_short()},   # 2317 抓不到(None)；9999 歷史不足
        capsys=capsys)
    assert rc == 0 and len(sent) == 1
    _t = sent[0]
    assert "⚪ 未評估 2 檔（**不代表沒事**）" in _t
    assert "2317" in _t and "抓不到 K 線" in _t
    assert "9999" in _t and "歷史不足（5 根 < 21 根）" in _t


def test_partial_skip_with_health_check_still_lists_skipped(capsys):
    rc, sent, *_ = _run(load_real(_REL), ["--health-check"], env=_ENV, tickers=("2330", "2317"),
                        dfs={"2330": _df_quiet()}, capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert "運作正常" in sent[0] and "未評估 1 檔" in sent[0] and "2317" in sent[0]


def test_single_fetch_exception_does_not_abort_others(capsys):
    rc, sent, calls, out, err = _run(
        load_real(_REL), env=_ENV, tickers=("2330", "2317"),
        dfs={"2317": _df_fired()}, fetch_raises=("2330",), capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert calls["fetch"] == ["2330", "2317"], "逐檔抓取，前一檔失敗不中斷"
    assert "2317" in sent[0] and "跌破 MA20" in sent[0]
    assert "2330" in sent[0] and "未評估 1 檔" in sent[0]


def test_name_lookup_failure_does_not_abort(capsys):
    rc, sent, *_ = _run(load_real(_REL), env=_ENV, dfs={"2330": _df_fired()}, name_raises=True,
                        capsys=capsys)
    assert rc == 0 and len(sent) == 1 and "2330" in sent[0]
    assert "合成名2330" not in sent[0]


# ───────────────────────── 參數 / 送出契約 ─────────────────────────
def test_ma_windows_flag_parsed_and_used(capsys):
    """--ma-windows '20,60'：監控列印含兩個期數；60 期因 25 根不足而略過、20 期仍判定。"""
    rc, sent, calls, out, err = _run(load_real(_REL), ["--ma-windows", "20, 60"], env=_ENV,
                                     dfs={"2330": _df_fired()}, capsys=capsys)
    assert rc == 0 and "MA(20, 60)" in out
    assert "跌破 MA20" in sent[0] and "跌破 MA60" not in sent[0]


def test_dry_run_returns_0_and_does_not_send(capsys):
    _check_dry_run(load_real(_REL), capsys)


def test_send_failure_returns_1_with_error_not_swallowed(capsys):
    """推播端 raise ⇒ rc=1（cron 紅燈）。注意：此腳本是『轉成 rc=1』，與 push_daily 的『往外拋』不同。"""
    rc, sent, calls, out, err = _run(load_real(_REL), env=_ENV, dfs={"2330": _df_fired()},
                                     send_raises=RuntimeError("合成：推播 secret 缺"), capsys=capsys)
    assert rc == 1 and sent == []
    assert "推播失敗（alert）" in err and "合成：推播 secret 缺" in err


def test_send_failure_on_failure_notice_still_returns_1(capsys):
    rc, sent, *_ = _run(load_real(_REL), env=_ENV, dfs={}, send_raises=RuntimeError("合成"), capsys=capsys)
    assert rc == 1, "掃描失敗 + 推播也失敗 ⇒ 仍是 rc=1，不得變成 0"


# ───────────────────────── 突變反向驗證（拔掉保護必須轉紅）─────────────────────────
MUTANTS = {
    "drop_all_skipped_guard": ("    if _scan.all_skipped:\n", "    if False:\n",
                               _check_all_skipped_is_failure_not_quiet),
    "all_skipped_rc_0": ("        return 1  # cron 紅燈：這是故障不是常態\n",
                         "        return 0  # cron 紅燈：這是故障不是常態\n",
                         _check_all_skipped_rc_is_1_even_in_dry_run),
    "drop_dry_run_guard": ("    if dry_run:\n        print(f\"\\n===== DRY RUN",
                           "    if False:\n        print(f\"\\n===== DRY RUN",
                           _check_dry_run),
}


def test_harness_loads_unmutated_source():
    assert callable(load_real(_REL).main)


@pytest.mark.parametrize("name", list(MUTANTS))
def test_mutant_is_killed(name, capsys):
    old, new, chk = MUTANTS[name]
    chk(load_real(_REL), capsys)                       # 原碼（同 harness）為綠
    mut = load_mutant(_REL, old, new, name=f"_watch_{name}")
    with pytest.raises(AssertionError):                # 拔掉保護 → 契約轉紅
        chk(mut, capsys)

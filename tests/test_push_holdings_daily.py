"""守衛 — 每日持股續抱/換股推播 cron（scripts/push_holdings_daily.py,#35）。

涵蓋:_build_entries 去重/分流/held 旗標、憑證/ sheet id fail-loud、空清單提醒、
populated 沿用引擎 orchestration（真 build_switch_advice/build_station_digest）、
AI 缺 key 略過、workflow 結構 + headless（無 top-level streamlit）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import scripts.push_holdings_daily as P
import src.data.notify.dispatch as D
import src.data.portfolio.gsheet_sa_reader as R
import src.services.dividend_station_service as DS

_REPO = Path(__file__).resolve().parents[1]
# 在任何 monkeypatch 之前抓住真實實作 —— `_wire_populated` 會把它換成短路版。
_REAL_BUILD_RISK_ALERT = P._build_risk_alert
from shared.global_lead_markets import LEAD_MARKETS as _LEAD_MARKETS  # noqa: E402
_VALID_SA = json.dumps({"client_email": "bot@proj.iam.gserviceaccount.com",
                        "private_key": "-----BEGIN PRIVATE KEY-----\nx\n-----END PRIVATE KEY-----"})


# ── _build_entries 純邏輯 ────────────────────────────────────────────────
def test_build_entries_watchlist_dedup_classify_held_keeps_duplicate_holdings():
    hold = [{"ticker": "0050", "lots": 2, "avg_price": 130},
            {"ticker": "2330", "lots": 1, "avg_price": 600},
            {"ticker": "0050", "lots": 9, "avg_price": 1}]      # 持股同檔 → Q11：保留（交 L3 標異常）
    wl = ["2317", "2330", "00878"]                              # 2330 已持有 → 不重列
    ent = P._build_entries(hold, wl)
    assert sorted(e["ticker"] for e in ent) == sorted(["0050", "0050", "2330", "2317", "00878"])
    _by = {e["ticker"]: e for e in ent if not (e["ticker"] == "0050" and e["lots"] == 9)}
    assert set(_by) == {"0050", "2330", "2317", "00878"}
    assert _by["0050"]["asset_kind"] == "etf" and _by["0050"]["held"] is True
    assert _by["2330"]["asset_kind"] == "stock" and _by["2330"]["held"] is True
    assert _by["2317"]["asset_kind"] == "stock" and _by["2317"]["held"] is False
    assert _by["00878"]["asset_kind"] == "etf" and _by["00878"]["held"] is False
    # 持股帶 lots/avg,觀察清單不帶（§1 無價格）
    assert _by["0050"]["lots"] == 2 and _by["2317"]["lots"] is None


def test_build_entries_empty():
    assert P._build_entries([], []) == []


def test_build_entries_suffix_aware_dedup():
    """稽核1a:持有 2330、觀察清單放 2330.TW → 不重列（不會反推換入已持有）。"""
    ent = P._build_entries([{"ticker": "2330", "lots": 1, "avg_price": 600}],
                           ["2330.TW", "2317"])
    _tk = [e["ticker"] for e in ent]
    assert "2330" in _tk and "2330.TW" not in _tk
    assert [e for e in ent if e["ticker"] == "2317"][0]["held"] is False


def test_read_inputs_merges_two_sheets(monkeypatch):
    """稽核6b:兩條 sheet 通道都設 → 持股/觀察清單跨表合併。"""
    monkeypatch.setenv("PORTFOLIO_SHEET_ID", "ETF_SHEET")
    monkeypatch.setenv("STOCK_PORTFOLIO_SHEET_ID", "STK_SHEET")

    def _rh(sid, creds):
        return {"ETF_SHEET": [{"ticker": "0050", "lots": 1, "avg_price": 130}],
                "STK_SHEET": [{"ticker": "2330", "lots": 1, "avg_price": 600}]}.get(sid, [])

    def _rw(sid, creds):
        return {"STK_SHEET": ["2317"]}.get(sid, [])
    monkeypatch.setattr(R, "read_holdings", _rh)
    monkeypatch.setattr(R, "read_watchlist", _rw)
    hold, wl = P._read_inputs({"x": 1})
    assert {h["ticker"] for h in hold} == {"0050", "2330"}
    assert wl == ["2317"]


# ── fail-loud（§1）──────────────────────────────────────────────────────
def test_main_missing_credentials_raises(monkeypatch):
    monkeypatch.delenv("GCP_SERVICE_ACCOUNT_JSON", raising=False)
    monkeypatch.setenv("STOCK_PORTFOLIO_SHEET_ID", "S1")
    with pytest.raises(ValueError, match="未設定"):
        P.main([])


def test_main_missing_all_sheet_ids_raises(monkeypatch):
    monkeypatch.setenv("GCP_SERVICE_ACCOUNT_JSON", _VALID_SA)
    monkeypatch.delenv("PORTFOLIO_SHEET_ID", raising=False)
    monkeypatch.delenv("STOCK_PORTFOLIO_SHEET_ID", raising=False)
    with pytest.raises(ValueError, match="皆未設定"):
        P.main([])


# ── 空清單 → 提醒（不偽造持股）─────────────────────────────────────────
def test_main_empty_lists_sends_notice(monkeypatch):
    monkeypatch.setenv("GCP_SERVICE_ACCOUNT_JSON", _VALID_SA)
    monkeypatch.setenv("STOCK_PORTFOLIO_SHEET_ID", "S1")
    monkeypatch.delenv("PORTFOLIO_SHEET_ID", raising=False)
    monkeypatch.setattr(R, "read_holdings", lambda sid, creds: [])
    monkeypatch.setattr(R, "read_watchlist", lambda sid, creds: [])
    _sent = {}
    monkeypatch.setattr(D, "send_notification", lambda text, **k: _sent.setdefault("t", text) and 1 or 1)
    rc = P.main([])
    assert rc == 0
    assert "讀不到任何持股" in _sent["t"] and "分享" in _sent["t"]


# ── populated → 沿用引擎 orchestration（真純函式）──────────────────────
def _red_held_row():
    return {"代號": "2412", "名稱": "中華電", "種類": "個股", "健檢": "🔴",
            "建議動作": "財報C 建議換出", "held": True, "加碼金": "", "235 燈號": "—",
            "市值": None, "損益%": None, "_detail": {}}


def _wire_populated(monkeypatch, *, with_ai_key=False):
    monkeypatch.setenv("GCP_SERVICE_ACCOUNT_JSON", _VALID_SA)
    monkeypatch.setenv("STOCK_PORTFOLIO_SHEET_ID", "S1")
    monkeypatch.delenv("PORTFOLIO_SHEET_ID", raising=False)
    if with_ai_key:
        monkeypatch.setenv("GEMINI_API_KEY", "k")
    else:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(R, "read_holdings", lambda sid, creds: [{"ticker": "2412", "lots": 5, "avg_price": 100}])
    monkeypatch.setattr(R, "read_watchlist", lambda sid, creds: [])
    monkeypatch.setattr(DS, "resolve_holding_names", lambda hs: hs)
    monkeypatch.setattr(DS, "get_station_rows", lambda hs: ([_red_held_row()], 21.5))
    monkeypatch.setattr(DS, "get_station_macro",
                        lambda: {"regime": "bull", "loaded": True, "defense": False,
                                 "posture_label": "🟢 積極", "posture_range": "70–90%"})
    monkeypatch.setattr(DS, "get_switch_in_candidates",
                        lambda **k: [{"代碼": "2330", "名稱": "台積電", "綜合分": 88}])
    _sent = {}
    monkeypatch.setattr(D, "send_notification",
                        lambda text, **k: (_sent.setdefault("t", text), 1)[1])
    # 風險警語預設短路 —— 它會打 6 次 Yahoo（國際盤提示層）。不擋的話每一條走 main()
    # 的測試都要等真實網路逾時:實測單條 0.69s → 75s。警語自身的行為由
    # tests/test_extreme_risk_banner.py 與下方 test_main_wires_risk_alert 覆蓋。
    monkeypatch.setattr(P, "_build_risk_alert", lambda: ("", False))
    return _sent


def test_main_populated_sends_switch_message(monkeypatch):
    _sent = _wire_populated(monkeypatch)
    rc = P.main([])
    assert rc == 0
    _t = _sent["t"]
    assert "建議換出" in _t and "2412" in _t          # 持有紅燈 → 換出
    assert "今日選股" in _t and "2330" in _t          # 選股清單(換股池)含候選(screener 換入已併入清單)
    assert "AI 總結" not in _t                        # 無 GEMINI_API_KEY → 無 AI 段
    assert "非投資建議" in _t


def test_main_requests_top10_picks_and_shows_list(monkeypatch):
    """§ user 2026-08-23 合併每日選股:換入候選以 top_n=10 抓,訊息併入「今日選股」清單。"""
    _sent = _wire_populated(monkeypatch)
    _seen = {}

    def _cands(**k):
        _seen["top_n"] = k.get("top_n")
        return [{"代碼": "2330", "名稱": "台積電", "綜合分": 92},
                {"代碼": "2454", "名稱": "聯發科", "綜合分": 88}]
    monkeypatch.setattr(DS, "get_switch_in_candidates", _cands)   # 覆蓋 _wire_populated 的預設
    rc = P.main([])
    assert rc == 0
    assert _seen["top_n"] == 10, "選股清單應抓前 10 名"
    assert "今日選股" in _sent["t"] and "2454" in _sent["t"]


def test_main_wires_risk_alert(monkeypatch):
    """警語真的有接進訊息 —— L1 取數 stub 掉,不碰網路。

    `_wire_populated` 預設把 `_build_risk_alert` 短路(避免每條測試等真實網路),
    所以**必須**有這一條把真的那支裝回來,否則「orchestrator 忘了呼叫警語」
    會完全沒有測試發現。
    """
    _sent = _wire_populated(monkeypatch)
    monkeypatch.setattr(P, "_build_risk_alert", _REAL_BUILD_RISK_ALERT)

    import src.data.macro.macro_cache_reader as MCR
    monkeypatch.setattr(MCR, "load_extreme_risk_legs",
                        lambda *a, **k: {"twii_20d_pct": -9.1, "foreign_5d_yi": -612.0,
                                         "twii_date": None, "foreign_date": None})
    monkeypatch.setattr(MCR, "fetch_lead_market_changes", lambda *a, **k: {"^SOX": -6.1})

    rc = P.main([])
    assert rc == 0
    _t = _sent["t"]
    assert _t.startswith("🚨 極端風險"), f"警語沒排在最前面：{_t[:40]!r}"
    assert "10%" in _t and "停止買賣" in _t
    assert "費城半導體" in _t                             # 提示層也接上了
    assert "今日無需動作：續抱、定期定額即可。" not in _t   # 矛盾抑制生效


def test_main_no_risk_alert_on_calm_day(monkeypatch):
    """反向守衛:兩腿都沒到 → 訊息裡不得出現任何警語,且原本的續抱那行要在。

    沒有這條,把警語寫成「無條件輸出」也能讓上面那條過。
    """
    _sent = _wire_populated(monkeypatch)
    monkeypatch.setattr(P, "_build_risk_alert", _REAL_BUILD_RISK_ALERT)
    import src.data.macro.macro_cache_reader as MCR
    monkeypatch.setattr(MCR, "load_extreme_risk_legs",
                        lambda *a, **k: {"twii_20d_pct": +3.6, "foreign_5d_yi": +239.0,
                                         "twii_date": None, "foreign_date": None})
    monkeypatch.setattr(MCR, "fetch_lead_market_changes",
                        lambda *a, **k: {m.symbol: -0.2 for m in _LEAD_MARKETS})
    assert P.main([]) == 0
    _t = _sent["t"]
    assert "🚨" not in _t and "⬜ 極端風險" not in _t
    assert _t.startswith("💼 持股戰情室")


def test_risk_alert_survives_fetch_failure(monkeypatch):
    """L1 取數整個炸掉 → `_build_risk_alert` 回 ("", False),不把持股推播一起拖垮。

    測的是**真的那支函式**的容錯,不是 monkeypatch 本身。
    """
    import src.data.macro.macro_cache_reader as MCR

    def _boom(*a, **k):
        raise RuntimeError("simulated upstream failure")
    monkeypatch.setattr(MCR, "load_extreme_risk_legs", _boom)
    monkeypatch.setattr(MCR, "fetch_lead_market_changes", _boom)
    assert _REAL_BUILD_RISK_ALERT() == ("", False)


def test_risk_alert_reports_unknown_when_legs_missing(monkeypatch):
    """取數回 None（parquet 缺 / 過舊）→ **不是**沉默,而是明講無法判斷。

    這條與上一條的差別是本功能的核心:
      「整支炸掉」→ 靜默(可接受,警語是附加)
      「取數回 None」→ 必須出聲(這是資料問題,使用者要知道)
    """
    import src.data.macro.macro_cache_reader as MCR
    monkeypatch.setattr(MCR, "load_extreme_risk_legs",
                        lambda *a, **k: {"twii_20d_pct": None, "foreign_5d_yi": None,
                                         "twii_date": None, "foreign_date": None})
    monkeypatch.setattr(MCR, "fetch_lead_market_changes", lambda *a, **k: {})
    _block, _extreme = _REAL_BUILD_RISK_ALERT()
    assert "無法判斷" in _block and "不代表安全" in _block
    assert _extreme is False


def test_redundant_push_workflows_schedule_disabled():
    """§ user 2026-08-23:選股/觀察池推播已停自動排程（併入持股推）,只保留手動觸發。"""
    for _f in ("push_daily_signals.yml", "push_watchlist_signals.yml"):
        y = (_REPO / ".github/workflows" / _f).read_text(encoding="utf-8")
        assert "cron:" not in y, f"{_f} 不應再有 cron 排程（已併入持股推）"
        assert "workflow_dispatch" in y, f"{_f} 應保留手動觸發"


def test_main_dry_run_does_not_send(monkeypatch, capsys):
    _sent = _wire_populated(monkeypatch)
    rc = P.main(["--dry-run"])
    assert rc == 0
    assert "t" not in _sent                            # dry-run 不送
    assert "DRY RUN" in capsys.readouterr().out


def test_main_never_sends_holdings_to_llm_even_with_key(monkeypatch):
    """GPT Q1（#1199 c7574516879；fail-closed）：有 GEMINI_API_KEY 也不外送持股衍生資料 → post_gemini 0 次、無 AI 段、規則式主體照送。"""
    _sent = _wire_populated(monkeypatch, with_ai_key=True)
    import src.services.ai_fetcher as AF
    _calls = {"n": 0}

    def _tripwire(*a, **k):
        _calls["n"] += 1
        raise AssertionError("持股推播不得呼叫 post_gemini")
    monkeypatch.setattr(AF, "post_gemini", _tripwire)
    rc = P.main([])
    assert rc == 0
    assert _calls["n"] == 0
    assert "AI 總結" not in _sent["t"] and "🤖" not in _sent["t"].split("\n\n")[-1]
    assert "建議換出" in _sent["t"]                    # 規則式主體仍在


def test_main_message_identical_with_and_without_key(monkeypatch):
    """修前『AI 缺席』路徑＝唯一路徑：有無金鑰送出的正文逐字相同（規則式正文不變）。"""
    _a = _wire_populated(monkeypatch, with_ai_key=True)
    assert P.main([]) == 0
    _b = _wire_populated(monkeypatch, with_ai_key=False)
    assert P.main([]) == 0
    assert _a["t"] == _b["t"]


def test_maybe_ai_summary_returns_empty_and_logs_no_private_values(monkeypatch, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", "k-should-not-be-used")
    digest = {"held_reds": [{"代號": "PRIV-TICKER-9", "建議動作": "PRIV-ACTION"}], "total": 3,
              "adds": [{"代號": "PRIV-TICKER-9", "235": "x", "加碼金": 987654}]}
    assert P._maybe_ai_summary(digest, None) == ""
    out = capsys.readouterr()
    for v in ("PRIV-TICKER-9", "PRIV-ACTION", "987654", "k-should-not-be-used"):
        assert v not in out.out and v not in out.err


# ── workflow 結構 + headless ─────────────────────────────────────────────
def test_workflow_file_structure():
    y = (_REPO / ".github/workflows/push_holdings_daily.yml").read_text(encoding="utf-8")
    # 2026-08-23 user 決定:從 TW 17:15(收盤後)搬到 TW 06:30(開盤前),讓結論在
    # 還能下單的時點送達,並與風險警語的時效對齊。
    assert 'cron: "30 22 * * 0-4"' in y
    assert 'cron: "15 9 * * 1-5"' not in y, "舊的收盤後排程沒清掉 → 一天會推兩則"
    assert "scripts/push_holdings_daily.py" in y
    for _sec in ("GCP_SERVICE_ACCOUNT_JSON", "PORTFOLIO_SHEET_ID",
                 "STOCK_PORTFOLIO_SHEET_ID", "LINE_CHANNEL_ACCESS_TOKEN",
                 "FINMIND_TOKEN", "GEMINI_API_KEY"):
        assert _sec in y, f"workflow 缺 secret env: {_sec}"


def test_cron_really_lands_on_tw_weekday_0630():
    """把 cron 實際換算成台灣時間 —— 釘住最容易寫錯的那一步。

    台灣是 UTC+8,TW 06:30 落在 UTC 前一日 22:30,所以**星期欄必須一起往前挪**
    (1-5 → 0-4)。只改時不改星期的話:週一那班變成台灣週二、週五那班整個消失,
    而且 workflow 照樣是合法 YAML、CI 全綠 —— 沒有這條測試不會有人發現。
    """
    import datetime as _dt
    import re

    y = (_REPO / ".github/workflows/push_holdings_daily.yml").read_text(encoding="utf-8")
    _m = re.search(r'cron:\s*"(\S+) (\S+) (\S+) (\S+) (\S+)"', y)
    assert _m, "找不到 cron"
    _min, _hour, _dom, _mon, _dow = _m.groups()
    assert _dom == "*" and _mon == "*"

    _lo, _hi = (int(x) for x in _dow.split("-"))
    _tw_days = set()
    for _d in range(_lo, _hi + 1):
        # 取一個該 UTC 星期幾的具體日期(2026-08-23 是週日 = cron 的 0),換算成台灣時間
        _base = _dt.datetime(2026, 8, 23, int(_hour), int(_min), tzinfo=_dt.timezone.utc)
        _utc = _base + _dt.timedelta(days=_d)
        _tw = _utc.astimezone(_dt.timezone(_dt.timedelta(hours=8)))
        assert (_tw.hour, _tw.minute) == (6, 30), f"台灣時間是 {_tw:%H:%M},不是 06:30"
        _tw_days.add(_tw.weekday())          # Monday=0
    assert _tw_days == {0, 1, 2, 3, 4}, f"台灣的星期落點是 {sorted(_tw_days)},應為週一~週五"


def test_script_no_toplevel_streamlit():
    """headless cron:腳本本體不得 top-level import streamlit（沿用 push_daily_signals 慣例）。"""
    src = (_REPO / "scripts/push_holdings_daily.py").read_text(encoding="utf-8")
    assert "import streamlit" not in src


def test_script_runtime_pulls_no_l5_ui():
    """稽核4a:headless cron 匯入鏈不得拉進 L5 UI（src.ui.tabs / src.ui.etf）——那會把整個
    streamlit 分頁 UI 拉進 cron。grep 只看本文抓不到 transitive 洩漏,故用 subprocess 實測
    sys.modules。(L4 render 因既有 V-CHECKLIST-1 被 src.services.__init__ 帶入屬另案,此處
    只釘「不得碰 L5 分頁」這條真正的 headless 界線。)"""
    import subprocess
    import sys
    _code = (
        "import scripts.push_holdings_daily\n"
        "import src.services.dividend_station_service\n"          # main() 會 import 的重鏈
        "import src.compute.notify.holdings_digest_message\n"
        "import src.data.portfolio.gsheet_sa_reader\n"
        "import src.data.notify.dispatch\n"
        "import sys\n"
        "bad=[m for m in sys.modules if m.startswith('src.ui.tabs') "
        "or m.startswith('src.ui.etf')]\n"
        "assert not bad, bad\n"
        "print('HEADLESS_OK')\n"
    )
    r = subprocess.run([sys.executable, "-c", _code], cwd=str(_REPO),
                       capture_output=True, text=True)
    assert r.returncode == 0, (
        f"headless 匯入鏈拉進 L5 UI 或失敗:\nSTDOUT:{r.stdout}\nSTDERR:{r.stderr[-1500:]}")
    assert "HEADLESS_OK" in r.stdout


# ── 極端風險兩腿的「今日」基準＝台北日（cron 於台北 06:30＝UTC 22:30，runner 日期少 1 天）────────────
def _write_leg_parquets(cache_dir, last_date: str) -> None:
    """測試夾具（非產品資料）：兩腿各 30 列、最新資料日＝last_date。"""
    import pandas as pd
    _d = pd.date_range(end=last_date, periods=30, freq="D")
    pd.DataFrame({"date": _d, "close": [18000.0 + i for i in range(30)]}).to_parquet(
        cache_dir / "twii_ohlcv.parquet")
    pd.DataFrame({"date": _d, "foreign_buy": [-1.0] * 30}).to_parquet(cache_dir / "finmind_inst.parquet")


def _freeze_clock(monkeypatch, tmp_path, *, utc_today: str, taipei_today_iso: str, last_date: str):
    """系統日期（`date.today()`）＝utc_today、台北今日＝taipei_today_iso；L1 讀 tmp 夾具（路徑以 wrapper 帶入，不動 L1 簽章）。"""
    import datetime as _dt
    import src.data.macro.macro_cache_reader as MCR

    _fixed = _dt.date.fromisoformat(utc_today)

    class _FakeDate(_dt.date):
        @classmethod
        def today(cls):
            return cls(_fixed.year, _fixed.month, _fixed.day)

    monkeypatch.setattr(_dt, "date", _FakeDate)
    _tp = _dt.date.fromisoformat(taipei_today_iso)
    monkeypatch.setattr(P, "_taipei_today", lambda: _tp)
    _write_leg_parquets(tmp_path, last_date)
    _real = MCR.load_extreme_risk_legs
    monkeypatch.setattr(MCR, "load_extreme_risk_legs", lambda *a, **k: _real(tmp_path, **k))
    monkeypatch.setattr(MCR, "fetch_lead_market_changes", lambda *a, **k: {m.symbol: -0.2 for m in _LEAD_MARKETS})


def test_risk_alert_uses_taipei_today_not_runner_date_stale_boundary(monkeypatch, tmp_path):
    """runner（UTC）12-09、台北 12-10；最新資料日 11-29 → 台北口徑落後 11 天 > 10 ⇒ 兩腿都「無法判斷」。
    負控：不注入台北日（用 runner 日期）時落後只算 10 天、仍被採用 ⇒ 本條轉紅。"""
    _freeze_clock(monkeypatch, tmp_path, utc_today="2026-12-09", taipei_today_iso="2026-12-10", last_date="2026-11-29")
    _block, _extreme = _REAL_BUILD_RISK_ALERT()
    assert "⬜ 極端風險：無法判斷" in _block and "不代表安全" in _block
    assert _extreme is False


def test_risk_alert_taipei_today_still_evaluates_at_threshold(monkeypatch, tmp_path):
    """正控：最新資料日 11-30 → 台北落後恰 10 天（未超過 10）⇒ 兩腿照常評估，不得變成「無法判斷」。"""
    _freeze_clock(monkeypatch, tmp_path, utc_today="2026-12-09", taipei_today_iso="2026-12-10", last_date="2026-11-30")
    _block, _extreme = _REAL_BUILD_RISK_ALERT()
    assert "極端風險：無法判斷" not in _block


def test_taipei_today_body_uses_taipei_calendar_day(monkeypatch):
    """`_taipei_today` 本體守衛：凍結時鐘＝UTC 2026-12-09T22:30（cron 實際觸發時刻）→ 台北日＝2026-12-10。
    突變（改用 UTC 日期／`date.today()` 的 UTC 日）會得到 2026-12-09 ⇒ 本條轉紅（已實測）。"""
    import datetime as _dt

    _real_dt = _dt.datetime
    _instant = _real_dt(2026, 12, 9, 22, 30, tzinfo=_dt.timezone.utc)

    class _FrozenDT(_real_dt):
        @classmethod
        def now(cls, tz=None):
            return _instant.astimezone(tz) if tz is not None else _instant.replace(tzinfo=None)

    monkeypatch.setattr(_dt, "datetime", _FrozenDT)
    assert P._taipei_today() == _dt.date(2026, 12, 10)

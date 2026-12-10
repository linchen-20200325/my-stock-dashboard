"""tests/test_weekly_review.py — 每週組合週報 L2 prompt + L3 service。

L2:prompt 硬約束 + 逐檔事實組字。L3:大盤定調 headless、AI 失敗仍送真實數據(§1)、
訊息格式。AI/取價/體檢皆 monkeypatch(不觸網)。
"""
from __future__ import annotations

import pandas as pd

import src.services.weekly_review_service as svc
from src.compute.notify.weekly_review_prompt import (
    build_holding_fact_lines,
    build_weekly_review_prompt,
)


# ── L2 prompt ───────────────────────────────────────────────────────────
def test_fact_lines_from_rows():
    rows = [{"代號": "00980A", "類型": "ETF", "燈號": "🚨 連續3季輸盤",
             "相對基準%": -12.3, "連敗季數": 3}]
    lines = build_holding_fact_lines(rows)
    assert "00980A ETF" in lines[0]
    assert "🚨 連續3季輸盤" in lines[0]
    assert "相對基準-12.3%" in lines[0]
    assert "連敗3季" in lines[0]


def test_prompt_has_guardrails_and_blocks():
    p = build_weekly_review_prompt(
        ["加權指數 收 20,000｜站上年線"],
        [{"代號": "A", "類型": "個股", "燈號": "🟢 體質正常"}],
        as_of="2026-08-11")
    assert "絕對禁止" in p and "非投資建議" in p          # §1 硬約束
    assert "站上年線" in p                                # 有餵大盤
    assert "A 個股" in p                                  # 有餵逐檔
    assert "2026-08-11" in p


def test_prompt_empty_holdings_graceful():
    p = build_weekly_review_prompt([], [], as_of="x")
    assert "清單無標的或皆無資料" in p


# ── L3 macro-lite ───────────────────────────────────────────────────────
def _twii_df(n=300):
    idx = pd.bdate_range(end="2026-08-07", periods=n)
    return pd.DataFrame({"Close": [10000 + i * 10 for i in range(n)]}, index=idx)


def test_macro_lite_above_year_line(monkeypatch):
    monkeypatch.setattr(svc, "fetch_etf_price", lambda *a, **k: _twii_df())
    lines = svc._macro_lite_lines()
    assert any("加權指數 收" in l for l in lines)
    assert any("站上年線" in l for l in lines)
    assert any("近20交易日" in l for l in lines)


def test_macro_lite_unavailable_honest(monkeypatch):
    monkeypatch.setattr(svc, "fetch_etf_price", lambda *a, **k: None)
    assert svc._macro_lite_lines() == ["加權指數：資料暫時無法取得"]


# ── L3 build_weekly_review ──────────────────────────────────────────────
def _patch_common(monkeypatch, rows):
    monkeypatch.setattr(svc, "fetch_etf_price", lambda *a, **k: _twii_df())
    monkeypatch.setattr(svc, "get_watchlist_health_rows", lambda t, **k: rows)


def test_build_review_never_calls_llm_even_with_api_key(monkeypatch):
    """GPT Q1（#1199 c7574516879；fail-closed）：週報不外送追蹤代號／燈號 → 有 api_key 也不呼叫任何 LLM，真實數據照回。"""
    _patch_common(monkeypatch, [{"代號": "00980A", "類型": "ETF",
                                 "燈號": "🚨 連續3季輸盤", "相對基準%": -12.0, "連敗季數": 3}])
    import src.services.ai_fetcher as AF

    def _tripwire(*a, **k):
        raise AssertionError("週報不得呼叫 post_gemini（私資料不外送）")
    monkeypatch.setattr(AF, "post_gemini", _tripwire)
    assert not hasattr(svc, "post_gemini")          # 模組內不再有外送點名稱
    rv = svc.build_weekly_review(["00980A"], api_key="k", as_of="2026-08-11")
    assert rv["ai_text"] is None and rv["ai_err"] is None
    assert rv["rows"] and rv["macro_lines"]
    assert "00980A" in rv["prompt"]                 # prompt 仍組出供檢視（⛔ 不送出）


def test_build_review_no_api_key_same_result_as_with_key(monkeypatch):
    """有無金鑰回傳完全相同（AI 缺席路徑唯一；規則式週報正文與修前『AI 缺席』逐字相同）。"""
    rows = [{"代號": "A", "類型": "個股", "燈號": "🟢 體質正常"}]
    _patch_common(monkeypatch, rows)
    a = svc.build_weekly_review(["A"], api_key=None, as_of="2026-08-11")
    b = svc.build_weekly_review(["A"], api_key="k", as_of="2026-08-11")
    assert a == b
    assert svc.format_weekly_message(a, as_of="2026-08-11") == svc.format_weekly_message(b, as_of="2026-08-11")
    assert "AI 建議" not in svc.format_weekly_message(a, as_of="2026-08-11")


# ── L3 format_weekly_message ────────────────────────────────────────────
def test_format_message_laggards_ai_and_disclaimer():
    review = {"macro_lines": ["加權指數 收 20,000", "站上年線"],
              "rows": [{"代號": "00980A", "燈號": "🚨 連續3季輸盤", "相對基準%": -12.0},
                       {"代號": "B", "燈號": "🟢 體質正常"}],
              "ai_text": "AI 建議段落"}
    msg = svc.format_weekly_message(review, as_of="2026-08-11")
    assert "本週組合週報（2026-08-11）" in msg
    assert "00980A" in msg and "🚨" in msg and "亮警示 1/2" in msg
    assert "AI 建議段落" in msg
    assert "非投資建議" in msg
    assert "非完整6因子總經" in msg          # §1 誠實:標明大盤定調為簡版


def test_format_message_ai_absent_still_sends_real_data():
    review = {"macro_lines": ["加權指數 收 20,000"],
              "rows": [{"代號": "00980A", "燈號": "🔴 雙向弱勢", "相對基準%": -5.0}],
              "ai_text": None}
    msg = svc.format_weekly_message(review)
    assert "00980A" in msg and "🔴" in msg              # 真實數據仍送
    assert "AI 研判本次未產生" in msg


def test_format_message_all_normal():
    review = {"macro_lines": ["加權指數 收 20,000"],
              "rows": [{"代號": "A", "燈號": "🟢 體質正常"}],
              "ai_text": None}
    msg = svc.format_weekly_message(review)
    assert "均無連續落後" in msg


# ── QA 回修 #3（XV-H1-EXT 同一原則：missing ≠ HOLD）──────────────────────
def test_format_message_all_failed_no_blanket_hold():
    review = {"macro_lines": ["加權指數 收 20,000"],
              "rows": [{"代號": "0056.TW", "燈號": "⚪ 抓取失敗：ConnectionError"},
                       {"代號": "VOO", "燈號": "⚪ 無法判定（非台股代號）"}],
              "ai_text": None}
    msg = svc.format_weekly_message(review)
    assert "均無連續落後" not in msg and "續抱觀察" not in msg
    assert "⬜ 資料不足／無法判定：0056.TW（抓取失敗：ConnectionError）、VOO（無法判定（非台股代號））" in msg


def test_format_message_partial_unjudged():
    review = {"macro_lines": [], "ai_text": None,
              "rows": [{"代號": "A", "燈號": "🟢 體質正常"},
                       {"代號": "B", "燈號": "⚪ 價格資料不足"}]}
    msg = svc.format_weekly_message(review)
    assert "續抱觀察" not in msg and "✅ 判得出的 1/2 檔無連續落後" in msg
    assert "⬜ 資料不足／無法判定：B（價格資料不足）" in msg


def test_format_message_lag_plus_unjudged_lists_both():
    review = {"macro_lines": [], "ai_text": None,
              "rows": [{"代號": "A", "燈號": "🔴 雙向弱勢"}, {"代號": "B", "燈號": "⚪ 樣本不足 (n=3)"}]}
    msg = svc.format_weekly_message(review)
    assert "亮警示 1/2" in msg and "⬜ 資料不足／無法判定：B（樣本不足 (n=3)）" in msg


# ── 複驗 C MAJOR-3：週報 AI prompt ─────────────────────────────────
def test_weekly_prompt_short_data_requires_insufficient_wording():
    from src.compute.notify.weekly_review_prompt import build_weekly_review_prompt as B
    p = B(["加權指數 收 20,000"], [{"代號": "A", "燈號": "🟢 體質正常"},
                                   {"代號": "B", "燈號": "⚪ 價格資料不足"}], as_of="t")
    assert "留意即可" not in p and "寫「資料不足／無法判定」" in p
    assert "4. <Holdings> 有標的資料不足或判不出:該標的請寫『資料不足／無法判定』" in p
    assert "不得自行補上缺少的資料" in p


def test_weekly_prompt_complete_data_unchanged():
    from src.compute.notify.weekly_review_prompt import build_weekly_review_prompt as B
    p = B(["加權指數 收 20,000"], [{"代號": "A", "燈號": "🟢 體質正常"}], as_of="t")
    assert "資料不足 → 留意即可）" in p and "4. <Holdings>" not in p

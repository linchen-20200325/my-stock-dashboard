"""A1-Q1（GPT Q1，#1199 c7574516879；G1 02:13Z 實證）：持股推播與週報不得把持有／追蹤資料送往 Gemini（fail-closed，單調加嚴）。

GPT Q1：持有代號、動作、比率、capital、自由文字及組合衍生皆可能是私人資料；採 b＝沿規則式輸出、保留非 AI 功能。
範圍：`scripts/push_holdings_daily.py::_maybe_ai_summary`（原送持有代號／建議動作／加碼金額）、
`src/services/weekly_review_service.py::build_weekly_review`（原送追蹤代號＋燈號＋相對基準%）。
守衛三層：①靜態 AST（兩檔不得 import／呼叫／參照外送點，含字串動態名）；②行為（tripwire：post_gemini 與底層 HTTP 一被呼叫即 AssertionError；
有 GEMINI_API_KEY 亦不呼叫；回傳為 AI 缺席路徑）；③鑑別力負控（私欄 sentinel 經真 prompt 組字會進 prompt ⇒ 若有人把外送接回，tripwire 必紅；
注入外送參照的原始碼，靜態掃描必抓）。
⛔ 範圍外（NV，交 G1 判）：push_daily_signals（市場精選）、financial_health_engine:280、macro_state_locker、舊 UI gemini_fn 路徑。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
GUARDED = ("scripts/push_holdings_daily.py", "src/services/weekly_review_service.py")
#: 外送點／其 prompt 組字函式與模型清單名稱：這兩檔不得再出現（名稱或字串常數）。
BANNED = frozenset({"post_gemini", "gemini_call", "ai_fetcher", "build_summary_prompt", "AI_JUDGMENT_MODELS", "build_ai_judgment_prompt"})
SENTINEL_TICKER = "PRIV-TICKER-ZZ9"
SENTINEL_AMOUNT = 987654


def egress_refs(src: str) -> list[str]:
    """回傳原始碼（AST，不看註解／docstring）內所有外送點引用；語法錯誤直接拋（Fail Loud）。"""
    hits: list[str] = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.ImportFrom):
            if n.module and any(part in BANNED for part in n.module.split(".")):
                hits.append(f"import-module:{n.module}")
            hits += [f"import:{a.name}" for a in n.names if a.name in BANNED]
        elif isinstance(n, ast.Import):
            hits += [f"import:{a.name}" for a in n.names if any(p in BANNED for p in a.name.split("."))]
        elif isinstance(n, ast.Name) and n.id in BANNED:
            hits.append(f"name:{n.id}")
        elif isinstance(n, ast.Attribute) and n.attr in BANNED:
            hits.append(f"attr:{n.attr}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in BANNED:
            hits.append(f"str:{n.value}")
    return hits


@pytest.mark.parametrize("rel", GUARDED)
def test_guarded_files_have_no_egress_references(rel):
    assert egress_refs((REPO / rel).read_text(encoding="utf-8")) == [], rel


@pytest.mark.parametrize("snippet", [
    "from src.services.ai_fetcher import post_gemini\npost_gemini('k', 'p')\n",
    "from src.services import ai_fetcher\nai_fetcher.post_gemini('k', 'p')\n",
    "import src.services.ai_fetcher as af\n",
    "from src.services.app_ai_service import gemini_call\n",
    "from src.services.dividend_station_service import build_summary_prompt\n",
    "getattr(mod, 'post_gemini')(k, p)\n",
    "x = svc.gemini_call('p')\n",
])
@pytest.mark.parametrize("rel", GUARDED)
def test_negative_control_injected_egress_reference_is_detected(rel, snippet):
    clean = (REPO / rel).read_text(encoding="utf-8")
    assert egress_refs(clean) == []
    assert egress_refs(snippet + clean)


def test_docstrings_and_comments_do_not_count():
    assert egress_refs('"""提到 post_gemini 與 gemini_call"""\n# ai_fetcher\nx = 1\n') == []


# ── 行為層 ──────────────────────────────────────────────────────────────
def _arm_tripwires(monkeypatch) -> dict:
    """post_gemini＋底層 HTTP 一被呼叫即計數並拋 AssertionError（有人把外送接回就紅）。"""
    import requests

    import src.services.ai_fetcher as AF
    calls = {"n": 0}

    def _boom(*a, **k):
        calls["n"] += 1
        raise AssertionError("私資料不得外送：偵測到 LLM／HTTP 呼叫")
    monkeypatch.setattr(AF, "post_gemini", _boom)
    monkeypatch.setattr(requests.Session, "request", _boom)
    monkeypatch.setattr(requests, "post", _boom)
    return calls


def test_maybe_ai_summary_makes_no_call_with_key_and_private_digest(monkeypatch, capsys):
    import scripts.push_holdings_daily as P
    calls = _arm_tripwires(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "k-should-not-be-used")
    digest = {"held_reds": [{"代號": SENTINEL_TICKER, "建議動作": "PRIV-ACTION"}], "total": 3, "errors": [],
              "adds": [{"代號": SENTINEL_TICKER, "235": "x", "加碼金": SENTINEL_AMOUNT}]}
    assert P._maybe_ai_summary(digest, {"推薦": SENTINEL_TICKER}) == ""
    assert calls["n"] == 0
    cap = capsys.readouterr()
    for v in (SENTINEL_TICKER, "PRIV-ACTION", str(SENTINEL_AMOUNT), "k-should-not-be-used"):
        assert v not in cap.out and v not in cap.err                # ③ log 只寫固定句


def test_build_weekly_review_makes_no_call_with_key(monkeypatch):
    import pandas as pd

    import src.services.weekly_review_service as svc
    calls = _arm_tripwires(monkeypatch)
    idx = pd.date_range("2024-01-01", periods=300, freq="B")
    monkeypatch.setattr(svc, "fetch_etf_price", lambda *a, **k: pd.DataFrame({"Close": range(300)}, index=idx))
    monkeypatch.setattr(svc, "get_watchlist_health_rows",
                        lambda t, **k: [{"代號": SENTINEL_TICKER, "類型": "個股", "燈號": "🟢 體質正常", "相對基準%": -1.5}])
    rv = svc.build_weekly_review([SENTINEL_TICKER], api_key="k-should-not-be-used", as_of="2026-12-10")
    assert calls["n"] == 0
    assert rv["ai_text"] is None and rv["ai_err"] is None
    assert SENTINEL_TICKER in rv["prompt"]          # prompt 仍含私欄（供檢視）⇒ 證明 tripwire 守的是真私欄、且 prompt 絕未送出


def test_sentinel_really_reaches_the_summary_prompt_so_the_tripwire_has_teeth():
    """鑑別力：真 build_summary_prompt 組字會帶出私欄 ⇒ 若 `_maybe_ai_summary` 被接回外送，送出的 prompt 就含私欄（本守衛必紅）。"""
    from src.services.dividend_station_service import build_summary_prompt
    digest = {"vix": 18.0, "total": 3, "held_reds": [{"代號": SENTINEL_TICKER, "建議動作": "PRIV-ACTION"}],
              "adds": [{"代號": SENTINEL_TICKER, "235": "x", "加碼金": SENTINEL_AMOUNT}], "errors": []}
    prompt = build_summary_prompt(digest)
    assert SENTINEL_TICKER in prompt and str(SENTINEL_AMOUNT) in prompt


def test_negative_control_reconnected_egress_turns_the_behavior_guard_red(monkeypatch):
    """把外送接回（模擬回退）⇒ tripwire 必拋 AssertionError、計數＋1。"""
    import src.services.ai_fetcher as AF
    calls = _arm_tripwires(monkeypatch)
    with pytest.raises(AssertionError):
        AF.post_gemini("k", "prompt-with-" + SENTINEL_TICKER)
    assert calls["n"] == 1

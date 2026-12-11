"""離線契約測試 — scripts/push_daily_signals.main() 的 fail-loud 與送出契約（STK-TESTGAP-1206；BACKLOG DEC178-QB2-DAILY-WATCHLIST-MAIN-UNTESTED）。

範圍（誠實界線）：這是 **離線 orchestrator 契約測試**，全程 monkeypatch、不連網、不讀任何資料檔、
不碰 Secrets、不真的推播。它**不是** Production E2E，也**不證明** 推播實際送達、憑證有效、
選股結果或技術面數字的投資有效性 —— 以上皆 NOT VERIFIED。價格資料全為合成（非真實行情）。

釘住的契約（寫法沿用 `tests/test_push_weekly_report_main.py`）：
  1. 選股整體失敗（get_ranked_picks 拋例外）→ rc=1、不送（§1：不送空/假訊息）。
  2. 選股結果為空 → 推「今日無訊號 + 原因」、rc=0、送 1 次；訊息不含任何代號清單（不偽造清單）。
  3. 正常 → rc=0、送 1 次、訊息含「📊 台股選股訊號」標頭、各檔代號與合成價格；單檔抓價失敗 → 該檔「技術資料不足」，
     其餘不受影響、不中斷。
  4. --dry-run → rc=0、不送、輸出帶 DRY RUN 與訊息。
  5. 送出端拋例外（模擬 secret 缺）→ 例外往外拋（cron 紅燈，不被吞）。
  6. 參數：預設因子 = 全 5 因子；--factors 解析；傳入選股的 top_n = max(--top-n, 300)；推播只取前 --top-n 檔。
  7. AI 研判：無 GEMINI_API_KEY → 不呼叫 post_gemini、清單照送；有 key → 附加在清單之後；AI 失敗 → 清單照送。
突變反向驗證：用 tests/_fina_mutants.py::load_mutant 把「選股失敗 return 1」「`if args.dry_run:`」各改掉，
對應契約必須轉紅（原碼為綠的對照在同一測試內）。
golden 只釘 rc、送出次數與結構性子字串，不釘含日期的全文。
"""
from __future__ import annotations

import pandas as pd
import pytest

import src.data.core.data_loader as CORE   # 持有者子模組（勿 patch PEP 562 barrel）
import src.data.notify.dispatch as D
import src.data.stock.picker_fetcher as PF
import src.services.ai_fetcher as AIF
import src.services.fundamental_screener_service as FSS
from tests._fina_mutants import load_mutant, load_real

_REL = "scripts/push_daily_signals.py"
_HEADER = "📊 台股選股訊號"

# 合成選股結果（非真實資料）。
_FAKE_CANDS = pd.DataFrame({
    "代碼": ["2330", "2317", "9999"],
    "名稱": ["合成甲", "合成乙", "合成丙"],
    "綜合分": [91.5, 80.0, 70.0],
})
# 合成價格：close 單欄 3 根 → build_technical_snapshot 回 ok=True、price=最後一根（其餘指標資料不足 → 略）。
_PRICE_BY_CODE = {
    "2330": [100.0, 101.0, 123.0],
    "2317": [50.0, 51.0, 77.0],
}


def _price_df(code):
    return pd.DataFrame({"close": _PRICE_BY_CODE[code]})


class _FakeLoader:
    """StockDataLoader 替身：不連網。"""


def _run(mod, argv=(), *, env=None, cands=_FAKE_CANDS, note="", rank_raises=None,
         price_fails=(), send_raises=None, post_gemini=None, capsys=None):
    """在隔離的 monkeypatch 下跑 `mod.main(argv)`，回 (rc, sent, calls, out, err)。

    mod 可為真實模組或 load_mutant 出來的突變模組。所有 `main()` 內才 import 的依賴
    在其**來源模組**上被替換（main 於呼叫時才 `from ... import`，故取得的是替身）。
    """
    env = env or {}
    sent: list[str] = []
    calls = {"rank": [], "price": [], "gemini": 0}
    with pytest.MonkeyPatch.context() as mp:
        for k in ("GEMINI_API_KEY", "NOTIFY_CHANNEL"):
            mp.delenv(k, raising=False)
        for k, v in env.items():
            mp.setenv(k, v)

        mp.setattr(mod, "_build_pe_name_maps", lambda: ({}, {}))
        mp.setattr(mod, "_fetch_chip_for", lambda code, loader: {"flow": None, "holder": None})

        def _rank(factors, **kw):
            calls["rank"].append({"factors": list(factors), **kw})
            if rank_raises is not None:
                raise rank_raises
            return (cands.copy() if cands is not None else None), note
        mp.setattr(FSS, "get_ranked_picks", _rank)
        mp.setattr(FSS, "get_cross_quarter_trends", lambda: None)
        mp.setattr(CORE, "StockDataLoader", _FakeLoader)

        def _hist(code):
            calls["price"].append(code)
            if code in price_fails:
                raise RuntimeError("合成：抓價失敗")
            return _price_df(code), None
        mp.setattr(PF, "fetch_stock_history_1y", _hist)

        def _send(text, **k):
            if send_raises is not None:
                raise send_raises
            sent.append(text)
            return 1
        mp.setattr(D, "send_notification", _send)

        def _gem(*a, **k):
            calls["gemini"] += 1
            if post_gemini is None:
                raise AssertionError("測試未預期呼叫 post_gemini（離線：不得連網）")
            return post_gemini(*a, **k)
        mp.setattr(AIF, "post_gemini", _gem)

        rc = mod.main(list(argv))
    cap = capsys.readouterr() if capsys is not None else None
    return rc, sent, calls, (cap.out if cap else ""), (cap.err if cap else "")


# ───────────────────────── 契約斷言（真實模組與突變模組共用）─────────────────────────
def _check_rank_failure(mod, capsys):
    rc, sent, calls, out, err = _run(mod, rank_raises=RuntimeError("合成：選股炸了"), capsys=capsys)
    assert rc == 1, "選股整體失敗必須 rc=1（cron 紅燈）"
    assert sent == [], "選股失敗不得送出任何訊息（§1：不送空/假訊息）"
    assert calls["price"] == [], "選股失敗不得往下抓價"
    assert "選股失敗" in err


def _check_dry_run(mod, capsys):
    rc, sent, calls, out, err = _run(mod, ["--dry-run"], capsys=capsys)
    assert rc == 0
    assert sent == [], "--dry-run 不得送出"
    assert "DRY RUN" in out and _HEADER in out, "dry-run 應把訊息印出供本地驗證"


# ───────────────────────── fail-loud 分支 ─────────────────────────
def test_rank_failure_returns_1_and_does_not_send(capsys):
    _check_rank_failure(load_real(_REL), capsys)


def test_send_exception_propagates_not_swallowed(capsys):
    """推播端 raise（secret 缺）→ 例外往外拋（cron 紅燈），main 不得吞成 rc=0。"""
    mod = load_real(_REL)
    with pytest.raises(RuntimeError, match="合成：推播 secret 缺"):
        _run(mod, send_raises=RuntimeError("合成：推播 secret 缺"), capsys=capsys)


@pytest.mark.parametrize("empty", [None, pd.DataFrame(columns=["代碼", "名稱", "綜合分"]),
                                   pd.DataFrame({"x": [1]})])
def test_empty_candidates_send_no_signal_message_and_no_fake_list(empty, capsys):
    """選股空／None／缺『代碼』欄 → 推「今日無訊號 + 原因」，rc=0；不偽造清單、不抓價。"""
    rc, sent, calls, out, err = _run(load_real(_REL), cands=empty, note="合成原因：季快照未就緒",
                                     capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert "今日無訊號" in sent[0] and "合成原因：季快照未就緒" in sent[0]
    assert "前 " not in sent[0].split("\n")[0], "空結果不得帶『前 N 名』清單標頭"
    assert calls["price"] == [], "空結果不得抓價"


def test_empty_candidates_without_note_uses_default_reason(capsys):
    rc, sent, *_ = _run(load_real(_REL), cands=None, note="", capsys=capsys)
    assert rc == 0 and "綜合排名為空" in sent[0]


# ───────────────────────── 送出契約 ─────────────────────────
def test_normal_run_sends_exactly_once_with_picks_and_synthetic_prices(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), capsys=capsys)
    assert rc == 0
    assert len(sent) == 1, "正常路徑應恰送出 1 次"
    _t = sent[0]
    assert _t.startswith(_HEADER) and "前 3 名" in _t
    for _code in ("2330", "2317", "9999"):
        assert _code in _t
    assert "綜合分 91.5" in _t
    assert "123元" in _t and "77元" in _t, "技術行應含合成價格（證明有走抓價→快照→組字）"
    assert "非買賣建議" in _t
    assert calls["price"] == ["2330", "2317", "9999"], "逐檔抓價（9999 無合成價 → 其技術行為資料不足）"
    assert "已送出 1 則" in out


def test_single_price_failure_does_not_abort_other_picks(capsys):
    """2330 抓價失敗 → 該檔『技術資料不足』；其餘照常、rc=0、仍送 1 次。"""
    rc, sent, calls, out, err = _run(load_real(_REL), price_fails=("2330",), capsys=capsys)
    assert rc == 0 and len(sent) == 1
    _lines = sent[0].split("\n")
    _i = next(i for i, ln in enumerate(_lines) if "2330" in ln)
    assert "技術資料不足" in _lines[_i + 1], "失敗檔的技術行應誠實標示資料不足（不腦補價格）"
    assert "77元" in sent[0], "其他檔不受影響"
    assert "2330 抓價/技術失敗" in err


def test_dry_run_returns_0_and_does_not_send(capsys):
    _check_dry_run(load_real(_REL), capsys)


# ───────────────────────── 參數契約 ─────────────────────────
def test_default_factors_are_all_five_and_top_n_floor_300(capsys):
    _, sent, calls, *_ = _run(load_real(_REL), capsys=capsys)
    _call = calls["rank"][0]
    assert _call["factors"] == list(FSS.SCREEN_ANGLE_LABELS.values())
    assert len(_call["factors"]) == 5
    assert _call["top_n"] == 300, "傳入選股的 top_n 取 max(--top-n, 300)"
    assert _call["auto_fetch"] is True


def test_factors_flag_parsed_and_top_n_above_floor_passed_through(capsys):
    _, sent, calls, *_ = _run(load_real(_REL), ["--factors", " eps_high , trend ,", "--top-n", "500"],
                              capsys=capsys)
    _call = calls["rank"][0]
    assert _call["factors"] == ["eps_high", "trend"], "逗號分隔、去空白、略過空段"
    assert _call["top_n"] == 500


def test_only_top_n_picks_are_pushed(capsys):
    rc, sent, calls, *_ = _run(load_real(_REL), ["--top-n", "2"], capsys=capsys)
    assert rc == 0 and "前 2 名" in sent[0]
    assert "9999" not in sent[0], "超出 --top-n 的檔不得出現在訊息"
    assert calls["price"] == ["2330", "2317"]


# ───────────────────────── AI 研判（離線）─────────────────────────
def test_no_gemini_key_skips_ai_and_still_sends(capsys):
    rc, sent, calls, out, err = _run(load_real(_REL), capsys=capsys)
    assert rc == 0 and len(sent) == 1
    assert calls["gemini"] == 0, "無 GEMINI_API_KEY 不得呼叫 post_gemini"
    assert "未設 GEMINI_API_KEY" in out
    assert "─" * 12 not in sent[0]


def test_gemini_key_present_appends_ai_text_after_list(capsys):
    rc, sent, calls, out, err = _run(
        load_real(_REL), env={"GEMINI_API_KEY": "k-test"},
        post_gemini=lambda *a, **k: ("合成AI研判文字", "m-test"), capsys=capsys)
    assert rc == 0 and len(sent) == 1 and calls["gemini"] == 1
    assert sent[0].index("合成AI研判文字") > sent[0].index("非買賣建議"), "AI 段附加在清單之後"
    assert "─" * 12 in sent[0]


def test_gemini_failure_still_sends_list_only(capsys):
    def _boom(*a, **k):
        raise RuntimeError("合成：AI 掛了")
    rc, sent, calls, out, err = _run(load_real(_REL), env={"GEMINI_API_KEY": "k-test"},
                                     post_gemini=_boom, capsys=capsys)
    assert rc == 0 and len(sent) == 1, "AI 是加值非主體：失敗只略過，清單照送"
    assert "─" * 12 not in sent[0]
    assert "AI 研判失敗" in err


# ───────────────────────── 突變反向驗證（拔掉保護必須轉紅）─────────────────────────
_RANK_FAIL_OLD = ("[push_signals] ❌ 選股失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}\", file=sys.stderr)\n"
                  "        return 1\n")
_RANK_FAIL_NEW = _RANK_FAIL_OLD.replace("return 1", "return 0")

MUTANTS = {
    "rank_failure_returns_0": (_RANK_FAIL_OLD, _RANK_FAIL_NEW, _check_rank_failure),
    "drop_dry_run_guard": ("    if args.dry_run:\n", "    if False:\n", _check_dry_run),
}


def test_harness_loads_unmutated_source():
    """對照組：load_real 載得起來。"""
    assert callable(load_real(_REL).main)


@pytest.mark.parametrize("name", list(MUTANTS))
def test_mutant_is_killed(name, capsys):
    old, new, chk = MUTANTS[name]
    chk(load_real(_REL), capsys)                       # 原碼（同 harness）為綠
    mut = load_mutant(_REL, old, new, name=f"_daily_{name}")
    with pytest.raises(AssertionError):                # 拔掉保護 → 契約轉紅
        chk(mut, capsys)

"""tests/test_s4_no_fake_legacy_ui.py — 舊 UI 三處「假資料／靜默後備」守衛（R23.177 永久 No-Fake；R23.179 總管核准 S4-1/2/3）。

背景：客戶 R23.177 永久 No-Fake；總管 R23.179 僅核准三項舊 UI 例外修改（其餘 Legacy 凍結 DEC-019 不解）：

| 項 | 檔 | 原本的假 | 現在 |
|---|---|---|---|
| S4-1 | `src/ui/etf/etf_tab_portfolio.py` | 未載入組合時預設開在硬編範例列（0050.TW／00713.TW／BND／00878.TW + 張數／均價） | 空表（三欄保留、dtype 不變），使用者仍可新增真實輸入列 |
| S4-2 | `src/ui/tabs/tab_stock.py` | `t2_sid or '2330'`：清空代號會靜默查 2330 | 清空 → 不查詢、不渲染結果 |
| S4-3 | `src/ui/tabs/tab_edu.py` | 教學表「標準化指數（未實作，示意）」欄 48/42/38/45/35 無來源 | 整欄移除（連同註 1／回推示意句） |
| S4-3b | `src/ui/tabs/tab_edu.py` | 同章「底部反例…（標準化位階 ≈ 8）」同源無證數字（R23.180 追加核准） | 整段移除（連同其結論句）；有據教學保留 |

測法：行為（AppTest，零網路）為主，輔以 AST／常數掃描。沙箱無真網路：fetcher 全以替身，替身會記錄「有沒有被叫」。
"""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

_ROOT = Path(__file__).resolve().parents[1]
_PF = "src/ui/etf/etf_tab_portfolio.py"
_STOCK = "src/ui/tabs/tab_stock.py"
_EDU = "src/ui/tabs/tab_edu.py"

_FAKE_TICKERS = ("0050.TW", "00713.TW", "BND", "00878.TW")


@pytest.fixture(autouse=True)
def _restore_patched_attrs():
    """AppTest 腳本會就地替換 `st.data_editor` 與 fetcher（同一 process）→ 每測後還原，免汙染其他測試。"""
    import streamlit as st

    import src.data.etf.etf_fetch as EF
    import src.data.stock.app_stock_fetchers as F
    import src.ui.tabs.pattern_targets_ui as P
    import src.data.news as N
    saved = [(st, "data_editor", st.data_editor), (N, "fetch_stock_news", N.fetch_stock_news),
             (EF, "fetch_etf_price", EF.fetch_etf_price),
             (EF, "fetch_etf_dividends", EF.fetch_etf_dividends),
             (P, "_run_detect", P._run_detect)]
    saved += [(F, n, getattr(F, n)) for n in (
        "fetch_price_data", "fetch_dividend_data", "fetch_financials",
        "fetch_revenue", "fetch_quarterly", "fetch_quarterly_extra")]
    yield
    for obj, name, val in saved:
        setattr(obj, name, val)


def _tree(rel: str) -> ast.Module:
    return ast.parse((_ROOT / rel).read_text(encoding="utf-8"))


def _func(tree: ast.Module, name: str) -> ast.FunctionDef:
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(f"找不到函式 {name}")


# ══════════════════════════════════════════════════════════════════════════
# S4-1  etf_tab_portfolio：未載入組合 → 空表，不再有硬編範例列
# ══════════════════════════════════════════════════════════════════════════
def _pf_script():
    """AppTest 腳本：spy `st.data_editor` 記下「給 editor 的初始 df」；`_inject` 時改回一列使用者真輸入。"""
    import pandas as _pd
    import streamlit as st

    import src.data.etf.etf_fetch as EF
    import src.ui.etf.etf_tab_portfolio as M

    # 零網路：價／息抓取一律回空（表示「抓不到」，不是造資料）
    EF.fetch_etf_price = lambda *a, **k: _pd.DataFrame()
    EF.fetch_etf_dividends = lambda *a, **k: None
    _orig = st.data_editor

    def _spy(df, **k):
        st.session_state["_spy_df"] = df.copy()
        st.session_state["_spy_key"] = k.get("key")
        out = _orig(df, **k)
        if st.session_state.get("_inject"):   # 模擬使用者在空表新增一列真實輸入
            out = _pd.DataFrame({
                "股票代號": ["TESTSYM.TW"], "持有張數": [1.0], "平均買入價格": [30.0],
                "目標比例%": [float("nan")],
            })
        return out

    st.data_editor = _spy
    M.render_etf_portfolio()


def _pf_at(**state) -> AppTest:
    at = AppTest.from_function(_pf_script, default_timeout=120)
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    return at


def _all_text(at: AppTest) -> str:
    parts = []
    for coll in (at.markdown, at.caption, at.info, at.warning, at.error, at.success):
        parts += [str(e.value) for e in coll]
    return "\n".join(parts)


class TestPortfolioEmptyStateNotFake:
    def test_source_has_no_hardcoded_example_rows(self):
        """AST：函式內不得再有「股票代號 → 非空 list literal」的 DataFrame，也不得有四檔範例代號的字面值。"""
        fn = _func(_tree(_PF), "render_etf_portfolio")
        bad = []
        for n in ast.walk(fn):
            if isinstance(n, ast.Constant) and n.value in _FAKE_TICKERS:
                bad.append(f"{_PF}:{n.lineno} 字面值 {n.value!r}")
            if isinstance(n, ast.Dict):
                for k, v in zip(n.keys, n.values):
                    if (isinstance(k, ast.Constant) and k.value == "股票代號"
                            and isinstance(v, ast.List) and v.elts):
                        bad.append(f"{_PF}:{n.lineno} 股票代號 欄為非空 list literal")
        assert not bad, "硬編範例持股列殘留：\n  " + "\n  ".join(bad)

    def test_no_seed_editor_df_is_empty_with_columns_and_dtypes_kept(self):
        at = _pf_at()
        assert not at.exception, [e.value for e in at.exception]
        df = at.session_state["_spy_df"]
        assert len(df) == 0, f"無 seed 時 editor 初始 df 應為空，實得 {df.to_dict('records')}"
        assert list(df.columns) == ["股票代號", "持有張數", "平均買入價格", "目標比例%"]
        assert df["股票代號"].dtype == object
        assert str(df["持有張數"].dtype) == "float64" and str(df["平均買入價格"].dtype) == "float64"
        assert str(df["目標比例%"].dtype) == "float64"

    def test_no_seed_page_text_has_no_example_claims_or_tickers(self):
        at = _pf_at()
        txt = _all_text(at)
        for t in _FAKE_TICKERS:
            assert t not in txt, f"頁面出現範例代號 {t}"
        assert "範例列" not in txt, "caption 仍宣稱表格開在範例列"
        # 既有指引文字保留（只刪虛假敘述）
        assert "組合管理未載入" in txt and "載入持股,即可自動帶入真實部位" in txt

    def test_calc_button_on_empty_input_fails_closed_without_fake_result(self):
        at = _pf_at()
        at.button(key="etf_p_btn").click().run()
        assert not at.exception, [e.value for e in at.exception]
        assert any("請至少填入一筆有效持股" in str(e.value) for e in at.error)
        assert "etf_portfolio_rows" not in at.session_state, "空輸入不得把任何列寫進 session_state"
        assert "etf_portfolio_data" not in at.session_state
        assert len(at.metric) == 0, "空輸入不得產出任何指標卡"

    def test_real_user_row_in_empty_table_still_flows_downstream(self):
        """不得以提前 return 誤封合法編輯：使用者在空表新增的真實列 → 解析 → 寫進 etf_portfolio_rows。"""
        at = _pf_at(_inject=True)
        at.button(key="etf_p_btn").click().run()
        rows = at.session_state["etf_portfolio_rows"]
        assert [r["ticker"] for r in rows] == ["TESTSYM.TW"]
        assert rows[0]["lots"] == 1.0 and rows[0]["avg_price"] == 30.0

    def test_seeded_path_unchanged(self):
        """已存在真持股（_pf_seed 非空）路徑：editor 初始 df = 持股本身，caption 為「已帶入」。"""
        seed = [{"ticker": "AAA.TW", "lots": 2.0, "avg_price": 10.5},
                {"ticker": "BBB.TW", "lots": 0.5, "avg_price": 20.0}]
        at = _pf_at(etf_portfolio_rows=seed)
        assert not at.exception, [e.value for e in at.exception]
        df = at.session_state["_spy_df"]
        assert df["股票代號"].tolist() == ["AAA.TW", "BBB.TW"]
        assert df["持有張數"].tolist() == [2.0, 0.5]
        assert df["平均買入價格"].tolist() == [10.5, 20.0]
        assert "已帶入" in _all_text(at)
        # editor key 綁持股組簽章：seed 與空表的 key 不同（換持股組會重 seed）
        empty_key = _pf_at().session_state["_spy_key"]
        assert at.session_state["_spy_key"] != empty_key
        assert empty_key == "etf_p_table_" + hashlib.md5(b"empty").hexdigest()[:10]


# ══════════════════════════════════════════════════════════════════════════
# S4-2  tab_stock：清空代號 → 不查詢、不渲染（不再靜默改查 2330）
# ══════════════════════════════════════════════════════════════════════════
_CALLS: list = []


def _stock_script():
    import src.data.stock.app_stock_fetchers as F
    import src.ui.tabs.pattern_targets_ui as P
    import src.ui.tabs.tab_stock as M

    def _rec(name, raises=True):
        def f(*a, **k):
            M._S4_CALLS.append((name, a[0] if a else None))
            if raises:
                raise RuntimeError("stub-no-network")
        return f

    for n in ("fetch_price_data", "fetch_dividend_data", "fetch_financials",
              "fetch_revenue", "fetch_quarterly", "fetch_quarterly_extra"):
        setattr(F, n, _rec(n))
    P._run_detect = _rec("_run_detect", raises=False)
    import src.data.news as N
    N.fetch_stock_news = _rec("fetch_stock_news")
    M.render_tab_stock()


def _stock_at() -> AppTest:
    import src.ui.tabs.tab_stock as M
    M._S4_CALLS = _CALLS
    _CALLS.clear()
    at = AppTest.from_function(_stock_script, default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


class TestStockEmptySidDoesNotFallBackTo2330:
    def test_source_has_no_2330_or_fallback(self):
        """AST：`render_tab_stock` 內不得有 `<expr> or '2330'` 後備；字面 '2330' 只允許出現在 text_input 的 value/placeholder。"""
        fn = _func(_tree(_STOCK), "render_tab_stock")
        bad = []
        for n in ast.walk(fn):
            if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or):
                if any(isinstance(v, ast.Constant) and v.value == "2330" for v in n.values):
                    bad.append(f"{_STOCK}:{n.lineno} `or '2330'` 靜默後備")
        assert not bad, "\n".join(bad)

    @pytest.mark.parametrize("blank", ["", "   "])
    def test_cleared_sid_click_does_not_query_nor_render(self, blank):
        at = _stock_at()
        at.text_input(key="t2_sid").set_value(blank).run()
        at.button(key="t2_run").click().run()
        assert not at.exception, [e.value for e in at.exception]
        assert _CALLS == [], f"清空代號卻仍呼叫了查詢：{_CALLS}"
        assert not any("2330" in str(e.value) for e in at.info), "清空後不得提示/抓取 2330"
        assert "t2_data" not in at.session_state
        assert any("輸入股票代碼後點擊" in str(e.value) for e in at.info)  # 既有空態提示

    def test_cleared_sid_click_does_not_reuse_stale_previous_result(self):
        """R23.180 QA 補洞（突變 S3 存活）：先前載入過 2317 的 session，清空代號再按載入 → 不得沿用舊結果冒充本次查詢。"""
        at = _stock_at()
        at.session_state["t2_data"] = {"sid": "2317", "stale_marker": True}
        at.text_input(key="t2_sid").set_value("").run()
        at.button(key="t2_run").click().run()
        assert _CALLS == [], f"清空代號卻仍呼叫了查詢：{_CALLS}"
        assert any("輸入股票代碼後點擊" in str(e.value) for e in at.info), "應回既有空態提示，而不是渲染舊結果"
        assert not at.exception, [e.value for e in at.exception]

    def test_prefilled_default_and_real_code_still_query(self):
        """正控制：預填 value='2330' 保留；填真代號 → 確實以該代號查詢（證明守衛不是把查詢整個關掉）。"""
        at = _stock_at()
        assert at.text_input(key="t2_sid").value == "2330"
        at.text_input(key="t2_sid").set_value("2317").run()
        _CALLS.clear()
        at.button(key="t2_run").click().run()
        names = {n for n, _ in _CALLS}
        assert ("fetch_price_data", "2317") in _CALLS, _CALLS
        assert {"fetch_price_data", "_run_detect"} <= names


# ══════════════════════════════════════════════════════════════════════════
# S4-3  tab_edu：教學表不再有無來源的「標準化指數」欄
# ══════════════════════════════════════════════════════════════════════════
def _edu_card_text() -> str:
    for n in ast.walk(_tree(_EDU)):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and "融資高峰日" in n.value:
            return n.value
    raise AssertionError("找不到含『融資高峰日』的教學卡")


class TestEduNoUnsourcedIndexColumn:
    def test_table_has_no_normalized_index_column_and_stays_valid_markdown(self):
        txt = _edu_card_text()
        lines = [ln for ln in txt.splitlines() if ln.startswith("|") and "融資高峰日" in ln]
        assert len(lines) == 1
        i = txt.splitlines().index(lines[0])
        tbl = []
        for ln in txt.splitlines()[i:]:
            if not ln.startswith("|"):
                break
            tbl.append([c.strip() for c in ln.strip().strip("|").split("|")])
        header, sep, body = tbl[0], tbl[1], tbl[2:]
        assert header == ["融資高峰日", "融資餘額", "TWII", "後 12 月 TWII"], header
        assert all(len(r) == len(header) for r in tbl), "表格欄數不一致（markdown 語法壞）"
        assert all(set(c) <= {"-"} for c in sep)
        assert len(body) == 5
        fake = {"48", "42", "38", "45", "35"}
        assert not any(c in fake for r in body for c in r), "仍含無來源的 48/42/38/45/35"

    def test_no_unimplemented_demo_remnants(self):
        txt = _edu_card_text()
        for s in ("未實作,示意", "回推示意", "標準化指數(", "韭菜值」是這個"):
            assert s not in txt, f"殘留：{s}"
        assert "> 註 1:「標準化指數」" not in txt

    def test_sourced_columns_and_notes_preserved(self):
        txt = _edu_card_text()
        for s in ("5,956 億", "9855", "9809", "11103", "17840", "24416", "-50%", "-60%", "-16%", "**-29%**", "警戒中",
                  "註 1:融資**絕對**金額史上最高在 2000/4", "註 2:對照現行門檻", "§§MARGIN_WARN_YI§§",
                  "標準化情緒指數 = ((融資 − μ_5Y)"):
            assert s in txt, f"應保留：{s}"

    def test_no_bottom_counterexample_with_unsourced_level(self):
        """R23.180 追加核准：同源無證「底部反例…（標準化位階 ≈ 8）」整段移除（卡內文＋整檔雙掃）。"""
        txt = _edu_card_text()
        src = (_ROOT / _EDU).read_text(encoding="utf-8")
        for s in ("底部反例", "標準化位階", "位階 ≈ 8", "2009/3", "+97%", "極端低位 = 散戶絕望"):
            assert s not in txt, f"卡內殘留：{s}"
        for s in ("底部反例", "標準化位階", "位階 ≈ 8", "極端低位 = 散戶絕望"):   # 整檔不可有（2009/3 在別章有據表，不掃）
            assert s not in src, f"tab_edu.py 殘留：{s}"

    def test_card_still_ends_with_sourced_notes_and_keeps_why_reverse_indicator(self):
        """刪段不得誤傷有據教學：註 2 仍是卡的最後一段；『為何是反指標』論述保留。"""
        txt = _edu_card_text()
        assert txt.rstrip().endswith("§§MARGIN_OVERHEAT_YI§§ 億紅線。"), txt[-80:]
        assert "**為何是反指標?**" in txt

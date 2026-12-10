"""tests/test_oldui_egress_revert_chain.py — 舊 UI 兩個私人資料外送入口的最小隱私修補（客戶具名核准 #1199 c7574834793；DEC-019 具名例外）。

只動 `section_portfolio_summary.py`（「🤖 AI 掃利空」：原把組合內每檔名稱＋新聞標題送 Gemini）與 `section_ai_portfolio.py`
（「生成 AI 投資組合分析報告」：原把全組合代號／健康度／警示 prompt 送 Gemini）。兩鍵維持原標籤／key，改 disabled；任何路徑皆不呼叫 LLM。
本檔：①還原鏈新節（寫死兩檔基底 sha＋「新→舊」還原組，基底＝origin/main 40a39571；套用後逐位元組等於基底）；
②負控——兩檔還原回基底，靜態守衛必紅（證明抓得到）；③行為守衛：哨兵私值經真元件渲染＋模擬舊按鈕 key，零外送。
⛔ 不放寬 z60 全樹指紋（只更新指紋並列具名 📌）；其餘 89 檔 sha 逐檔不變由 z60 指紋涵蓋。
"""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OLDUI_EGRESS_BASE_SHA = {'src/ui/tabs/stock_grp_sections/section_portfolio_summary.py': 'caa89870561a733a6f56319abf1bfd84898c22437dc5b2cbc8712bec129f06ab', 'src/ui/tabs/stock_grp_sections/section_ai_portfolio.py': 'e7edd51d52faeb341bcc24f9f773e8fd45f3f166f41e40eee5265405d3d852d3'}
OLDUI_EGRESS_REVERT_PAIRS = {'src/ui/tabs/stock_grp_sections/section_ai_portfolio.py': [('    with _t3ai_c1:\n'
                                                             "        st.button('🤖 生成 AI 投資組合分析報告', key='t3_ai_gen', type='primary', "
                                                             'disabled=True)\n'
                                                             '    with _t3ai_c2:\n',
                                                             '    with _t3ai_c1:\n'
                                                             "        _t3ai_btn = st.button('🤖 生成 AI 投資組合分析報告', key='t3_ai_gen', "
                                                             "type='primary')\n"
                                                             '    with _t3ai_c2:\n'),
                                                            ('    with _t3ai_c2:\n'
                                                             "        if st.button('🔄 重新生成', key='t3_ai_regen', disabled=True):\n"
                                                             '            st.session_state.pop(_t3ai_key, None)\n',
                                                             '    with _t3ai_c2:\n'
                                                             "        if st.button('🔄 重新生成', key='t3_ai_regen'):\n"
                                                             '            st.session_state.pop(_t3ai_key, None)\n'),
                                                            ('            st.rerun()\n'
                                                             '    # 📌 2026-12-10 客戶具名核准最小隱私修補（#1199 c7574834793；DEC-019 具名例外，⛔ '
                                                             '不是漏改）：全組合代號／健康度／警示的 prompt\n'
                                                             '    #   屬私人資料，不得送往第三方 LLM → 兩個按鈕維持原標籤／key 但 disabled，**不存在**任何 gemini 呼叫路徑\n'
                                                             '    #   （`gemini_call_fn` 僅為相容呼叫端而保留、不使用；`_build_portfolio_prompt` '
                                                             '保留不動且不被呼叫送出）。\n'
                                                             '    #   被隱藏的原說明句（會誘導再次外送，不渲染）：「▲ 點擊上方按鈕,AI 將生成投資組合強弱排序矩陣與汰弱留強建議。」\n'
                                                             '    if _t3ai_cached:\n',
                                                             '            st.rerun()\n'
                                                             '    if _t3ai_btn:\n'
                                                             '        _t3ai_prompt = _build_portfolio_prompt(\n'
                                                             '            results_t3=results_t3,\n'
                                                             '            score_t3=score_t3,\n'
                                                             '            risk_alerts=risk_alerts,\n'
                                                             '            fund_map=fund_map,\n'
                                                             '            fh_cached=fh_cached,\n'
                                                             '            fetch_news_fn=fetch_news_fn,\n'
                                                             '            build_prompt_fn=build_prompt_fn,\n'
                                                             '        )\n'
                                                             "        with st.spinner('AI 基金經理人分析中(約 30 秒)...'):\n"
                                                             '            _t3ai_result = gemini_call_fn(_t3ai_prompt, max_tokens=2000)\n'
                                                             '        st.session_state[_t3ai_key] = _t3ai_result\n'
                                                             '        # E-1(稽核):生成後立刻回寫本地變數 → 本次 rerun 就顯示新報告,\n'
                                                             '        #   不再「慢一個 rerun」或在重新生成時秀上一份舊報告。\n'
                                                             '        _t3ai_cached = _t3ai_result\n'
                                                             '    if _t3ai_cached:\n'),
                                                            ('        st.markdown(_t3ai_cached)\n\n',
                                                             '        st.markdown(_t3ai_cached)\n'
                                                             '    elif not _t3ai_btn:\n'
                                                             "        st.caption('▲ 點擊上方按鈕,AI 將生成投資組合強弱排序矩陣與汰弱留強建議。')\n"
                                                             '\n')],
 'src/ui/tabs/stock_grp_sections/section_portfolio_summary.py': [('    evaluate_exit_signals,\n)\n',
                                                                  '    evaluate_exit_signals,\n    judge_news_sentiment_cached,\n)\n'),
                                                                 ('from src.config import WEIGHT_TABLES\n'
                                                                  'from src.data.stock.app_stock_fetchers import (\n',
                                                                  'from src.config import WEIGHT_TABLES\n'
                                                                  'from src.data.news import fetch_stock_news as _fetch_stock_news\n'
                                                                  'from src.data.stock.app_stock_fetchers import (\n'),
                                                                 ("    st.markdown(strategy_conclusion(STRATEGY_TECHNICAL, f'汰弱留強(共 "
                                                                  "{stats.n_total} 支)', _e4c, _e4a), unsafe_allow_html=True)\n"
                                                                  '    # ── 出場警示掃描鈕(利空新聞 LLM 第三維)──\n'
                                                                  '    # 📌 2026-12-10 客戶具名核准最小隱私修補（#1199 c7574834793；DEC-019 具名例外，⛔ '
                                                                  '不是漏改）：組合內每檔名稱＋新聞標題\n'
                                                                  '    #   屬組合成分（私人資料），不得送往第三方 LLM → 按鈕維持原標籤／key 但 disabled、點擊路徑**不存在**任何 '
                                                                  'LLM 呼叫\n'
                                                                  '    #   （本檔不再 import／呼叫 judge_news_sentiment*；`gemini_call_fn` '
                                                                  '參數僅為相容呼叫端而保留，不使用）。\n'
                                                                  '    #   被隱藏的原說明句（會誘導再次外送，不渲染）：「出場欄目前為「技術＋籌碼」兩維;按左鈕加入「利空新聞(LLM)」第三維」。\n'
                                                                  '    if not results_t3:\n',
                                                                  "    st.markdown(strategy_conclusion(STRATEGY_TECHNICAL, f'汰弱留強(共 "
                                                                  "{stats.n_total} 支)', _e4c, _e4a), unsafe_allow_html=True)\n"
                                                                  '    # ── 出場警示掃描鈕(利空新聞 LLM 第三維,按需觸發以省額度)──\n'
                                                                  '    if not results_t3:\n'),
                                                                 ('    with _scan_c1:\n'
                                                                  "        st.button('🤖 AI 掃利空', key='_grp_scan_news', disabled=True,\n"
                                                                  "                  help='對組合內每檔近期新聞做 Gemini 利空判讀(6h 快取)')\n"
                                                                  "    _grp_sent = st.session_state.get('_grp_news_sent', {})\n",
                                                                  '    with _scan_c1:\n'
                                                                  "        _scan_news = st.button('🤖 AI 掃利空', key='_grp_scan_news',\n"
                                                                  "                               help='對組合內每檔近期新聞做 Gemini 利空判讀(6h 快取)')\n"
                                                                  '    if _scan_news:\n'
                                                                  '        _sent_map = {}\n'
                                                                  "        _prog_n = st.progress(0.0, text='AI 掃描利空新聞中...')\n"
                                                                  '        for _ni, _r3n in enumerate(results_t3):\n'
                                                                  "            _sidn = _r3n.get('stock_id', _r3n.get('代碼', ''))\n"
                                                                  "            _nmn = _r3n.get('名稱', _sidn)\n"
                                                                  '            _prog_n.progress((_ni + 1) / len(results_t3),\n'
                                                                  "                             text=f'AI 判讀 {_sidn} 利空... "
                                                                  "({_ni+1}/{len(results_t3)})')\n"
                                                                  '            try:\n'
                                                                  '                _rawn = _fetch_stock_news(_sidn, _nmn, 8, '
                                                                  "recency='3m')\n"
                                                                  "                _titlesn = [n.get('title', '') for n in (_rawn or []) "
                                                                  "if n.get('title')]\n"
                                                                  '                _sent_map[_sidn] = '
                                                                  '(judge_news_sentiment_cached(gemini_call_fn, _sidn, _nmn, _titlesn)\n'
                                                                  '                                    if _titlesn else None)\n'
                                                                  '            except Exception:\n'
                                                                  '                _sent_map[_sidn] = None\n'
                                                                  '        _prog_n.empty()\n'
                                                                  "        st.session_state['_grp_news_sent'] = _sent_map\n"
                                                                  "    _grp_sent = st.session_state.get('_grp_news_sent', {})\n"),
                                                                 ("            st.caption(f'✅ 已掃描;偵測 {_nh} 檔利空。出場欄＝三維計分(🔴3／🟠2／🟡1／🟢0)')\n"
                                                                  '    _elim_rows = []\n',
                                                                  "            st.caption(f'✅ 已掃描;偵測 {_nh} 檔利空。出場欄＝三維計分(🔴3／🟠2／🟡1／🟢0)')\n"
                                                                  '        else:\n'
                                                                  "            st.caption('出場欄目前為「技術＋籌碼」兩維;按左鈕加入「利空新聞(LLM)」第三維')\n"
                                                                  '    _elim_rows = []\n')]}
SUMMARY = "src/ui/tabs/stock_grp_sections/section_portfolio_summary.py"
AIPORT = "src/ui/tabs/stock_grp_sections/section_ai_portfolio.py"


def oldui_egress_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = OLDUI_EGRESS_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} OLDUI-EGRESS 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_oldui_egress_revert_is_exact_base_source():
    for rel, sha in OLDUI_EGRESS_BASE_SHA.items():
        code = oldui_egress_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == sha, rel
        assert oldui_egress_revert_for(rel, code) == code


def test_oldui_egress_revert_ignores_other_files():
    assert oldui_egress_revert_for("src/ui/tabs/tab_stock.py", "x") == "x"


# ── 靜態：兩檔不得呼叫／import 外送點 ─────────────────────────────────────
_BANNED = {"judge_news_sentiment", "judge_news_sentiment_cached", "gemini_call", "post_gemini", "gemini_call_fn"}


def _egress_refs(src: str) -> list[str]:
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call):
            f = n.func
            nm = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if nm in _BANNED:
                out.append("call:" + nm)
        elif isinstance(n, ast.ImportFrom):
            out += ["import:" + a.name for a in n.names if a.name in _BANNED]
            if n.module and n.module.split(".")[-1] == "ai_fetcher":
                out.append("import:ai_fetcher")
    return out


def test_static_no_egress_in_the_two_entries():
    for rel in (SUMMARY, AIPORT):
        assert _egress_refs((REPO / rel).read_text(encoding="utf-8")) == [], rel


def test_static_negative_control_base_is_detected():
    for rel in (SUMMARY, AIPORT):
        base = oldui_egress_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert _egress_refs(base), rel


# ── 行為：哨兵私值＋模擬舊按鈕 key；注入的 LLM 替身一呼叫即記錄並 AssertionError ──
SENT_ID, SENT_NAME = "PRIV-TICKER-ZZ9", "PRIV-NAME-ZZ9"

_AI_APP = """
import sys
sys.path.insert(0, {repo!r})
import streamlit as st
from src.ui.tabs.stock_grp_sections import render_ai_portfolio_section
def tw(*a, **k):
    st.session_state['_egress_calls'] = st.session_state.get('_egress_calls', 0) + 1
    raise AssertionError('LLM egress attempted')
rows = [{{'stock_id': {sid!r}, '代碼': {sid!r}, '名稱': {nm!r}, '_health': 3}}]
render_ai_portfolio_section(results_t3=rows, score_t3=[], risk_alerts=[{sid!r}], fund_map={{}}, fh_cached={{}},
    gemini_call_fn=tw, fetch_news_fn=tw, build_prompt_fn=tw)
"""

_SUM_APP = """
import sys
sys.path.insert(0, {repo!r})
import streamlit as st
from src.compute.screener.scorability import summarize_candidates
from src.ui.tabs.stock_grp_sections import section_portfolio_summary as S
def tw(*a, **k):
    st.session_state['_egress_calls'] = st.session_state.get('_egress_calls', 0) + 1
    raise AssertionError('LLM egress attempted')
rows = [{{'stock_id': {sid!r}, '代碼': {sid!r}, '名稱': {nm!r}, '健康度': 80}}]
S._render_elimination_detail(rows, {{}}, summarize_candidates(rows, []), gemini_call_fn=tw)
"""


def _run(script):
    """真渲染（不點擊：disabled 按鈕 `click()` 在新版 streamlit 會拋 AppTestError）；LLM 替身一呼叫即計數＋AssertionError。"""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(script.format(repo=str(REPO), sid=SENT_ID, nm=SENT_NAME), default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def _no_click_path(rel: str) -> None:
    """「點擊也不外送」靜態證明：st.button 皆 disabled=True 且無 on_click／回呼；不存在外送／新聞抓取呼叫。"""
    tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
    buttons = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr == "button"]
    assert buttons, rel
    for call in buttons:
        kw = {k.arg: k.value for k in call.keywords}
        assert "on_click" not in kw, rel
        assert isinstance(kw.get("disabled"), ast.Constant) and kw["disabled"].value is True, rel
    assert _egress_refs((REPO / rel).read_text(encoding="utf-8")) == [], rel
    live = [f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name != "_build_portfolio_prompt"]  # 該 helper 保留但無 caller
    names = {n.func.id if isinstance(n.func, ast.Name) else n.func.attr
             for f in live for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))}
    assert not names & {"_fetch_stock_news", "fetch_stock_news", "_fetch_news_for", "fetch_news_fn", "build_prompt_fn"}, rel


def test_ai_portfolio_buttons_kept_disabled_and_zero_egress():
    at = _run(_AI_APP)
    keys = {b.key: b for b in at.button}
    assert set(keys) == {"t3_ai_gen", "t3_ai_regen"}
    assert all(b.disabled for b in keys.values())
    assert "_egress_calls" not in at.session_state
    assert "▲ 點擊上方按鈕" not in "".join(c.value for c in at.caption)  # 誘導句不渲染
    _no_click_path(AIPORT)


def test_summary_scan_button_kept_disabled_and_zero_egress():
    at = _run(_SUM_APP)
    keys = {b.key: b for b in at.button}
    assert set(keys) == {"_grp_scan_news"} and keys["_grp_scan_news"].disabled
    assert "_egress_calls" not in at.session_state
    assert "按左鈕加入" not in "".join(c.value for c in at.caption)
    assert "_grp_news_sent" not in at.session_state  # 無任何寫入者
    _no_click_path(SUMMARY)

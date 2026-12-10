"""tests/test_guard_exception_flow_scrub.py — A-6 續：例外文字「流出點」（raise／return／賦值／append／error=／detail=）守衛（單調加嚴）。

背景：#1661 的 test_guard_exception_log_scrub 只鎖 print／log／warn／write／exc_info 出口。
例外文字也會經 `raise HTTPException(detail=…)`（回傳給呼叫端）、`last_error=`（fetch_monitor 診斷頁）、
`StepResult.detail`／`on_job_done(detail)`（進度顯示）等流出；requests 例外常含完整 URL（?api_key=…／token=…）。

本檔：
1. 已修（單一寫入點洗 `scrub_secrets`）：nas_server 502 detail（H1）、fetch_monitor `_record` 的 last_error（H2）、
   macro_refresh_service `_step` 的 StepResult.detail／macro_fetch_orchestrator `_notify` 的 on_job_done 參數（M2）。
2. 守衛：SCOPE 內 `except … as e:` handler 中，流出點直接引用 `e`（未經 scrub_*、非 type(e)／安全屬性）者，
   以 (檔案::函式)→件數 的**既有基線**允許；新增或增加＝紅（只收緊，不放寬；修掉一處後可下調基線）。
   基線登記的是「現況殘餘」，不是核准；殘餘列為 NV，不在本 PR 改行為（訊息類別／例外型別／回傳語意不動）。
src/ui（舊 UI）、src/compute、src/ui2 不在範圍。
"""
from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

from tests.test_guard_exception_log_scrub import _SAFE_ATTRS, _SCRUBBERS, _scope_files

ROOT = Path(__file__).resolve().parents[1]
_ACC = {"append", "extend", "update", "setdefault", "add"}
_KW = {"error", "detail", "last_error", "message", "reason", "msg"}


def _flow_sites(source: str) -> list[int]:
    """handler 內 raise／return／賦值／容器寫入／error=／detail= 等流出點直接引用例外變數（未經 scrub_*）的行號。純函式。"""
    tree = ast.parse(source)
    parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    out: set[int] = set()
    for h in ast.walk(tree):
        if not isinstance(h, ast.ExceptHandler) or h.name is None:
            continue
        for st in ast.walk(h):
            vals: list[ast.AST] = []
            if isinstance(st, ast.Raise) and st.exc is not None and not (isinstance(st.exc, ast.Name) and st.exc.id == h.name):
                vals = [st.exc]
            elif isinstance(st, ast.Return) and st.value is not None:
                vals = [st.value]
            elif isinstance(st, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and st.value is not None:
                vals = [st.value]
            elif isinstance(st, ast.Call) and getattr(st.func, "id", None) not in _SCRUBBERS:
                if getattr(st.func, "attr", None) in _ACC:
                    vals += list(st.args)
                vals += [k.value for k in st.keywords if k.arg in _KW]
            for v in vals:
                for n in ast.walk(v):
                    if not (isinstance(n, ast.Name) and n.id == h.name and isinstance(n.ctx, ast.Load)):
                        continue
                    top = n
                    while isinstance(parents.get(top), (ast.Attribute, ast.Subscript)) and getattr(parents[top], "value", None) is top:
                        top = parents[top]
                    par = parents.get(top)
                    if isinstance(par, ast.Call) and getattr(par.func, "id", None) == "type":
                        continue
                    chain, t = [], top
                    while isinstance(t, ast.Attribute):
                        chain.append(t.attr)
                        t = t.value
                    if chain and chain[0] in _SAFE_ATTRS:
                        continue
                    q = par
                    if isinstance(q, ast.Call) and getattr(q.func, "id", None) in {"str", "repr"} and len(q.args) == 1:
                        q = parents.get(q)
                    if isinstance(q, ast.Call) and getattr(q.func, "id", None) in _SCRUBBERS:
                        continue
                    out.add(st.lineno)
    return sorted(out)


def _by_function(source: str) -> Counter:
    tree = ast.parse(source)
    spans = [(n.lineno, n.end_lineno, n.name) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    c: Counter = Counter()
    for ln in _flow_sites(source):
        cand = [s for s in spans if s[0] <= ln <= s[1]]
        c[min(cand, key=lambda s: s[1] - s[0])[2] if cand else "<module>"] += 1
    return c


#: 現況殘餘基線（檔案::函式 → 件數）。只可下調；新增鍵或調高＝紅。
BASELINE: dict[str, int] = {
    "mcp_server/server.py::_forward_test_reconcile_impl": 1,
    "mcp_server/server.py::_screen_stocks_impl": 1,
    "mcp_server/server.py::_stock_health_impl": 1,
    "scripts/analyze_ring1_gate.py::read_parquet_safe": 3,
    "scripts/calibrate_macro_traffic.py::emit_thresholds_json": 1,
    "scripts/calibrate_macro_traffic.py::fetch_twii_ohlcv": 1,
    "scripts/diagnose_etf_total_return_fix.py::_fetch_bundle": 1,
    "scripts/merge_official_twse_data_pr.py::dispatch_and_wait": 1,
    "scripts/merge_official_twse_data_pr.py::main": 2,
    "scripts/merge_official_twse_data_pr.py::run_flow": 2,
    "scripts/merge_official_twse_data_pr.py::update_branch": 1,
    "scripts/poc_mops_bulk.py::_post": 1,
    "scripts/probe_finmind_monthrev.py::fetch_rows": 1,
    "scripts/publish_data_pr.py::publish": 1,
    "scripts/risk_cap_permission_test.py::reverse_read": 1,
    "scripts/risk_cap_permission_test.py::run_p1": 3,
    "scripts/risk_cap_permission_test.py::run_reader": 3,
    "scripts/risk_cap_permission_test.py::run_writer": 1,
    "scripts/risk_cap_wif_auth_check.py::run_check": 4,
    "scripts/update_health_history.py::main": 1,
    "scripts/update_macro_history.py::fetch_finmind_m1m2": 1,
    "scripts/update_macro_history.py::update_one": 1,
    "shared/decision_digest.py::_safe": 1,
    "shared/decision_digest_rules.py::validate_action_order": 1,
    "shared/decision_digest_rules.py::validate_rule_ids": 1,
    "shared/fetch_monitor.py::wrapper": 1,
    "shared/macro_compute.py::analyze_20d_chips_from_df": 1,
    "shared/mk_test.py::mann_kendall": 1,
    "shared/schemas.py::try_validate": 1,
    "src/data/core/data_loader.py::<module>": 1,
    "src/data/core/data_loader.py::_fetch_finmind_inst_raw": 1,
    "src/data/core/data_loader.py::_get_combined_data_body": 2,
    "src/data/core/data_loader.py::_get_combined_data_cached": 1,
    "src/data/core/data_loader.py::_get_quarterly_data_body": 1,
    "src/data/core/data_loader.py::_wrapper": 1,
    "src/data/core/data_loader.py::get_combined_data": 1,
    "src/data/core/data_loader.py::get_monthly_revenue": 1,
    "src/data/core/data_loader.py::get_quarterly_bs_cf": 1,
    "src/data/core/data_loader.py::get_quarterly_data": 1,
    "src/data/core/data_loader_inst_fetchers.py::_fetch_tpex_inst_fallback": 1,
    "src/data/core/data_loader_inst_fetchers.py::_fetch_twse_inst_fallback": 1,
    "src/data/core/data_loader_inst_fetchers.py::_get_tpex_day": 2,
    "src/data/core/financial_statements_fetcher.py::_fetch_financial_statements_cached": 1,
    "src/data/core/financial_statements_fetcher.py::_fm": 1,
    "src/data/daily/daily_data_fetchers.py::_fetch_single_cached": 1,
    "src/data/daily/daily_data_fetchers.py::_one": 1,
    "src/data/daily/daily_data_fetchers.py::fetch_flow_snapshot": 1,
    "src/data/daily/daily_data_fetchers.py::fetch_single": 1,
    "src/data/etf/etf_fetch.py::_fetch_etf_nav_history_body": 1,
    "src/data/etf/etf_fetch.py::_fetch_etf_price_max": 1,
    "src/data/etf/etf_fetch.py::fetch_etf_dividends": 1,
    "src/data/etf/etf_fetch.py::fetch_etf_nav_history": 1,
    "src/data/etf/etf_fetch.py::fetch_etf_peer_history": 1,
    "src/data/macro/cbc_ef15m01.py::parse_cbc_ef15m01": 1,
    "src/data/macro/foreign_flow_fetcher.py::_fetch_foreign_flow_series_body": 1,
    "src/data/macro/foreign_flow_fetcher.py::fetch_foreign_flow_series": 1,
    "src/data/macro/leading_indicators.py::wrapper": 1,
    "src/data/macro/macro_alert.py::fetch_macro_snapshot": 1,
    "src/data/macro/macro_cache_reader.py::_read_parquet_with_status": 1,
    "src/data/macro/macro_cache_reader.py::load_twii_close": 1,
    "src/data/macro/macro_fwd_test_store.py::_atomic_write_parquet": 3,
    "src/data/macro/macro_fwd_test_store.py::load_signals": 3,
    "src/data/macro/macro_snapshot.py::_outer": 1,
    "src/data/macro/macro_snapshot.py::fetch_us10y_block": 1,
    "src/data/macro/macro_snapshot.py::fetch_vix_block": 1,
    "src/data/macro/tw_macro.py::fetch_finmind_foreign_investor": 1,
    "src/data/macro/tw_macro.py::fetch_foreign_consecutive_days": 1,
    "src/data/macro/tw_macro.py::fetch_twse_breadth": 1,
    "src/data/news/news_fetcher.py::fetch_stock_news": 1,
    "src/data/portfolio/gsheet_portfolio.py::_get_or_create_app_folder": 1,
    "src/data/portfolio/gsheet_portfolio.py::_oauth_import_error": 1,
    "src/data/portfolio/gsheet_portfolio.py::_read_sheet_title_raw": 1,
    "src/data/portfolio/gsheet_portfolio.py::_secrets_read_error": 1,
    "src/data/portfolio/gsheet_portfolio.py::create_new_sheet": 1,
    "src/data/portfolio/gsheet_portfolio.py::list_user_folders": 1,
    "src/data/portfolio/gsheet_portfolio.py::list_user_sheets": 1,
    "src/data/portfolio/gsheet_portfolio.py::rename_sheet": 1,
    "src/data/portfolio/gsheet_sa_reader.py::load_sa_credentials": 1,
    "src/data/proxy/yf_proxy.py::cached_dividends": 1,
    "src/data/sector_flow/reader.py::read_sector_daily_net_latest": 2,
    "src/data/stock/app_stock_fetchers.py::_fetch_dividend_data_body": 5,
    "src/data/stock/app_stock_fetchers.py::_fetch_dividend_data_cached": 1,
    "src/data/stock/app_stock_fetchers.py::_fetch_quarterly_body": 1,
    "src/data/stock/app_stock_fetchers.py::_fetch_quarterly_extra_body": 1,
    "src/data/stock/app_stock_fetchers.py::_fetch_revenue_body": 1,
    "src/data/stock/app_stock_fetchers.py::fetch_financials": 2,
    "src/data/stock/app_stock_fetchers.py::fetch_price_data": 1,
    "src/data/stock/app_stock_fetchers.py::fetch_quarterly": 1,
    "src/data/stock/app_stock_fetchers.py::fetch_quarterly_extra": 1,
    "src/data/stock/app_stock_fetchers.py::fetch_revenue": 1,
    "src/data/stock/chip_concentration_fetcher.py::_fetch_chip_concentration_body": 2,
    "src/data/stock/chip_concentration_fetcher.py::fetch_chip_concentration": 1,
    "src/data/stock/dividend_fetcher.py::fetch_annual_dividends": 1,
    "src/data/stock/market_close_fetcher.py::_official_industry_codes": 1,
    "src/data/stock/market_close_fetcher.py::fetch_tpex_close_day": 2,
    "src/data/stock/monthly_revenue_fetcher.py::_fetch_batch_monthly_revenue_with_status": 1,
    "src/data/stock/monthly_revenue_fetcher.py::_fetch_monthly_revenue_with_status": 1,
    "src/data/stock/monthly_revenue_fetcher.py::_openapi_market_rows": 1,
    "src/data/stock/quarterly_financials_fetcher.py::_fetch_quarterly_shortage_frame_with_status": 1,
    "src/data/stock/share_capital_fetcher.py::fetch_share_capital": 1,
    "src/data/stock/tw_stock_data_fetcher.py::_fetch_5_years_cash_flow_body": 1,
    "src/data/stock/tw_stock_data_fetcher.py::fetch_5_years_cash_flow": 1,
    "src/data/stock/tw_stock_data_fetcher.py::fetch_goodinfo_metrics": 1,
    "src/data/stock/twse_holiday_fetcher.py::_fetch_calendar_cached": 1,
    "src/data/stock/twse_holiday_fetcher.py::_fetch_json": 1,
    "src/data/stock/twse_holiday_fetcher.py::fetch_twse_holiday_calendar": 1,
    "src/data/stock/yield_pe_fetcher.py::_fetch_tpex_yield_pe_cached": 1,
    "src/data/stock/yield_pe_fetcher.py::_fetch_twse_yield_pe_cached": 1,
    "src/services/ai_fetcher.py::post_gemini": 1,
    "src/services/ai_qa_service.py::_run_tool": 1,
    "src/services/ai_qa_service.py::_tool_get_etf_quality": 1,
    "src/services/ai_qa_service.py::_tool_get_financial_health": 1,
    "src/services/ai_qa_service.py::_tool_get_market_leading": 1,
    "src/services/ai_qa_service.py::_tool_get_risk_plan": 1,
    "src/services/ai_qa_service.py::_tool_get_stock_score": 1,
    "src/services/ai_qa_service.py::discuss": 2,
    "src/services/ai_qa_service.py::run_agent": 1,
    "src/services/bounded_fetch.py::bounded_call": 1,
    "src/services/connection_diag_service.py::_http_probe": 1,
    "src/services/connection_diag_service.py::_probe_nas_relay": 3,
    "src/services/decision_digest_assembly.py::_consistency_problems": 1,
    "src/services/dividend_station_service.py::_fetch_peer_ranks": 1,
    "src/services/dividend_station_service.py::_fetch_stock_metrics": 2,
    "src/services/dividend_station_service.py::build_station_rows": 1,
    "src/services/dividend_station_service.py::fetch_metrics": 3,
    "src/services/fundamental_screener_service.py::gate_pool_by_fundamentals": 1,
    "src/services/holdings_service.py::get_holdings": 2,
    "src/services/macro_engine_inputs.py::_load_calendar": 1,
    "src/services/macro_refresh_service.py::_session_fingerprint": 1,
    "src/services/macro_state_locker.py::_load_macro_state_checked": 1,
    "src/services/macro_state_locker.py::_read_risk_cap_snapshot": 1,
    "src/services/margin_fact_service.py::get_margin_fact": 1,
    "src/services/market_twii_view_service.py::_get_twii_trend_view_with_ohlc": 1,
    "src/services/market_twii_view_service.py::get_twii_trend_view": 1,
    "src/services/me_account_service.py::_read_names": 2,
    "src/services/me_account_service.py::get_account": 2,
    "src/services/me_account_service.py::get_sheet_view": 2,
    "src/services/onebrain_shadow.py::run_shadow": 1,
    "src/services/portfolio_binding_service.py::_read_login_and_sheet": 2,
    "src/services/portfolio_binding_service.py::get_active_sheet": 2,
    "src/services/portfolio_binding_service.py::get_binding_state": 1,
    "src/services/portfolio_deep_service.py::_daily_returns": 1,
    "src/services/portfolio_deep_service.py::_resolve_yf_ticker": 1,
    "src/services/risk_cap_apply.py::_input_provenance_shadow": 1,
    "src/services/risk_cap_apply.py::_log_shadow_failure": 1,
    "src/services/risk_cap_apply.py::compute_and_lock_risk_cap": 1,
    "src/services/risk_cap_history_reader_service.py::_load_target": 1,
    "src/services/risk_cap_history_reader_service.py::read_history": 1,
    "src/services/risk_cap_history_reader_service.py::smoke_check": 2,
    "src/services/rs_leader_service.py::_scan_cached": 1,
    "src/services/rs_leader_service.py::run_rs_leader_scan": 1,
    "src/services/sector_flow_fact_service.py::_compute": 4,
    "src/services/sector_flow_fact_service.py::get_sector_flow_fact": 1,
    "src/services/sector_flow_service.py::_active_selection_tickers": 2,
    "src/services/shortage_screener_service.py::run_shortage_scan": 1,
    "src/services/trading_calendar_service.py::get_today_trading_status": 1,
    "src/services/ui2_holdings_readonly_service.py::guarded": 1,
}


def test_flow_sites_do_not_exceed_baseline():
    over = {}
    for rel in _scope_files():
        for fn, n in _by_function((ROOT / rel).read_text(encoding="utf-8")).items():
            if n > BASELINE.get(f"{rel}::{fn}", 0):
                over[f"{rel}::{fn}"] = (n, BASELINE.get(f"{rel}::{fn}", 0))
    assert not over, f"新增未經 scrub_* 的例外流出點（現況, 基線）：{over}"


def test_baseline_keys_point_to_existing_files():
    files = set(_scope_files())
    assert {k.split("::")[0] for k in BASELINE} <= files


def test_scanner_flags_and_clears_expected_shapes():
    bad = [
        "def f():\n    try:\n        pass\n    except Exception as e:\n        raise HTTPException(status_code=502, detail=f'x {e}')\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        return {'error': str(e)}\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        msg = f'x {e}'\n",
        "def f(l):\n    try:\n        pass\n    except Exception as e:\n        l.append(repr(e))\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        g(error=f'{type(e).__name__}: {e}')\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        raise RuntimeError(f'x {e}') from e\n",
    ]
    ok = [
        "def f():\n    try:\n        pass\n    except Exception as e:\n        raise HTTPException(status_code=502, detail=f'x {scrub_secrets(str(e))}')\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        return {'error': scrub_secrets(str(e))}\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        return type(e).__name__\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        raise\n",
        "def f():\n    try:\n        pass\n    except Exception as e:\n        raise e\n",
    ]
    for s in bad:
        assert _flow_sites(s), s
    for s in ok:
        assert _flow_sites(s) == [], s


def test_h1_nas_server_502_detail_is_scrubbed_and_negative_control_turns_red():
    src = (ROOT / "src/data/proxy/nas_server.py").read_text(encoding="utf-8")
    assert "detail=f'中繼失敗: {scrub_secrets(str(_e_px))}'" in src
    assert _flow_sites(src) == []                       # 現況：nas_server 無未洗流出點
    mutated = src.replace("detail=f'中繼失敗: {scrub_secrets(str(_e_px))}'", "detail=f'中繼失敗: {_e_px}'", 1)
    assert mutated != src and _flow_sites(mutated), "H1 未洗＝守衛必須紅"


def test_h2_fetch_monitor_last_error_is_scrubbed_at_single_write_point():
    from shared import fetch_monitor as fm
    key = "abcdef0123456789abcdef0123456789"
    fm._record("a6_probe", "failed", error=f"HTTPError: https://api.stlouisfed.org/x?api_key={key}&file_type=json")
    got = fm._MONITOR_REGISTRY["a6_probe"]["last_error"]
    fm._MONITOR_REGISTRY.pop("a6_probe", None)
    assert key not in got and got.startswith("HTTPError")
    fm._record("a6_probe2", "ok", error=None)          # None 維持 None（不改語意）
    assert fm._MONITOR_REGISTRY.pop("a6_probe2")["last_error"] is None


def test_m2_step_and_notify_write_points_scrub():
    ref = (ROOT / "src/services/macro_refresh_service.py").read_text(encoding="utf-8")
    orc = (ROOT / "src/services/macro_fetch_orchestrator.py").read_text(encoding="utf-8")
    assert "detail=scrub_secrets(detail) if isinstance(detail, str) else detail" in ref
    assert "on_job_done(_name, bool(_ok), scrub_secrets(str(_detail)))" in orc

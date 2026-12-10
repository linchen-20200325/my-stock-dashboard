"""test_rf_not_live_revert_chain.py — Q25／Q27（夏普 rf 非即時／未證適用→健檢 B 暫不評等）的還原鏈新頭節。

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 在各鏈頭**往前再接一節**：`asof_only_revert`、`station_vix_revert_for` 開頭先呼叫本節 `rf_not_live_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RF_NOT_LIVE_BASE_SHA = {'shared/station_specs.py': 'f337eaec8bd2952ff3d570ca2be406da7e31c4215215cb4ca702eaedec9fe185',
 'src/compute/etf/dividend_station.py': 'aca3a9c6b11ca18ad1c7cc1c35050e6713edbd8968f01799732c312c6ed84a36',
 'src/compute/notify/holdings_digest_message.py': '5321308c5ddc5ac61d04dc0aeedb9ff1a634bf861b39a298801f8332b5ee6f1a',
 'src/services/dividend_station_service.py': '081861999f1f9c0b3127c34145c3200f42437ec2dc16785004409e7fc4b6bf9c'}
RF_NOT_LIVE_REVERT_PAIRS = {'shared/station_specs.py': (('MISS_NO_VARIATION = "no_variation"\n'
                              '#: 夏普的**無風險利率不是即時值**（FRED/FEDFUNDS 注入失敗 → etf_calc 維持政策常數 fallback，\n'
                              '#: 或取利率例外退 rf=0）→ 健檢 B 的 Sharpe < 0 門檻是拿「非當期觀測」的 rf 算的，不得冒充即時判定。\n'
                              '#: 2026-12-10 新增（客戶 Gate：GPT #1199 c7582809812 Q25；AI2 核可 A–F）。為什麼既有原因都不能用：\n'
                              '#:   - `MISS_NOT_ENOUGH`「等時間累積」—— 週數是夠的、Sharpe 算得出來，等再久也不會因此好；\n'
                              '#:   - `MISS_NO_INPUT`「可以重跑一次」—— 它指「該燈的輸入沒抓到」，這裡 Sharpe 的輸入（週K）齊全，\n'
                              '#:     缺的是**外部參數的即時性**；\n'
                              '#:   - 其餘（抓取失敗／契約漂移／零波動／不適用）語意皆不符。\n'
                              '#: 判定來源是 `fetch_metrics` 的**來源旗標**（注入成功與否），⛔ 不得以「rf 值 == 5.33」推斷。\n'
                              'MISS_RF_NOT_LIVE = "rf_not_live"\n'
                              '#: Q27（客戶 Gate：GPT #1199 c7585434902 (ii)）：rf **未證適用**於該標的夏普 —— 即使 rf 是即時值，\n'
                              '#: 缺「同幣別／期間／年化口徑」證據（例：USD FEDFUNDS 評 TWD ETF）→ 健檢 B 未評，⛔ 不當 0／安全／中性。\n'
                              '#: 判定在 L0 `shared/rf_provenance.rf_unproven_reason`（fail-closed）。與 '
                              '`MISS_NOT_APPLICABLE`\n'
                              '#: （「這類持股不適用這盞燈」）不同：那是標的類型不適用；這裡是**外部參數**缺適用證據。\n'
                              'MISS_RF_NOT_APPLICABLE = "rf_not_applicable"\n'
                              '#: 「健檢 B 因無風險利率（非即時／未證適用）而未評」的缺值原因集合（行動閘、換入閘、揭露共用，單一來源）。\n'
                              'RF_UNRATED_MISS: frozenset[str] = frozenset({MISS_RF_NOT_LIVE, '
                              'MISS_RF_NOT_APPLICABLE})\n'
                              '\n',
                              'MISS_NO_VARIATION = "no_variation"\n\n'),
                             ('                       "等它開始有價格變動才算得出來。",\n'
                              '    MISS_RF_NOT_LIVE: "夏普用的無風險利率是預設值、不是即時資料 —— 這項健檢暫不評等，"\n'
                              '                      "不會據此判紅燈汰弱；即時利率取得後才會恢復評等。",\n'
                              '    MISS_RF_NOT_APPLICABLE: "夏普用的無風險利率未證明適用於這檔（幣別／期間／年化口徑缺證）—— "\n'
                              '                            "這項健檢暫不評等，不會據此判汰弱或加碼；有合格的同幣別利率才會恢復評等。",\n'
                              '}\n'
                              '\n'
                              '#: 健檢 B 在 `MISS_RF_NOT_LIVE` 時的燈內說明（⚪）。**待本人 Copy Gate**（暫用 GPT 候選字樣）。\n'
                              'RF_NOT_LIVE_B_TEXT = "B 無風險利率非即時，這項健檢暫不評等"\n'
                              '#: LINE／摘要的揭露行（有持有列 B 因此不評等時才出現）。**待本人 Copy Gate**。\n'
                              'RF_NOT_LIVE_NOTE_TEXT = '
                              '"夏普健檢（B）暫不評等：無風險利率非即時或未證適用（幣別／期間／年化口徑缺證），未據此判汰弱、加碼或換入"\n'
                              '#: 健檢 B 在 `MISS_RF_NOT_APPLICABLE` 時的燈內說明（⚪）。**待本人 Copy Gate**。\n'
                              'RF_NOT_APPLICABLE_B_TEXT = "B 無風險利率未證適用（幣別／期間／年化口徑缺證），這項健檢暫不評等"\n'
                              '#: 235 加碼被「B 未評」擋下時的揭露行。**待本人 Copy Gate**。\n'
                              'RF_ADD_WITHHELD_TEXT = "加碼訊號暫緩：夏普健檢（B）因無風險利率未證適用而未評，不據此加碼"\n'
                              '\n',
                              '                       "等它開始有價格變動才算得出來。",\n}\n\n'),
                             ('    MISS_NO_VARIATION,\n'
                              '    MISS_RF_NOT_LIVE,\n'
                              '    MISS_RF_NOT_APPLICABLE,\n'
                              '    MISS_NO_INPUT,\n',
                              '    MISS_NO_VARIATION,\n    MISS_NO_INPUT,\n')),
 'src/compute/etf/dividend_station.py': (('def health_b(sharpe: float | None, *, rf_is_default: bool = '
                                          'False,\n'
                                          '             rf_unproven: str | None = None) -> Flag:\n',
                                          'def health_b(sharpe: float | None) -> Flag:\n'),
                                         ('\n'
                                          '    Q25（客戶 Gate：GPT #1199 c7582809812；AI2 '
                                          '核可）：`rf_is_default=True`（夏普用的無風險利率\n'
                                          '    **不是即時值**：FEDFUNDS 注入失敗維持政策常數 fallback，或取利率例外退 rf=0）→ Sharpe '
                                          '有值也\n'
                                          '    ⚪ 暫不評等（⛔ 不判 🔴 汰弱、⛔ 不判 '
                                          '🟢），`miss_reason=SS.MISS_RF_NOT_LIVE`，`invalid=False`\n'
                                          '    （⚠️ 刻意不設 invalid：不是資料壞掉，且 invalid 會經 `invalid_keys` 排除整列，吞掉 '
                                          'A／C／D 的真紅燈）。\n'
                                          '    先判「資料異常」與「算不出夏普」（那兩條病因更具體、與 rf 無關）；其後才看 rf 即時性。\n'
                                          '    `rf_is_default` 由呼叫端依**來源旗標**傳入，⛔ 不得以「rf 值 == 5.33」推斷。預設 '
                                          'False＝舊行為逐字不變。\n'
                                          '\n'
                                          '    Q27（GPT c7585434902 '
                                          '(ii)）：`rf_unproven`＝`shared.rf_provenance.rf_unproven_reason` '
                                          '的理由碼（非 None＝\n'
                                          '    rf 未證適用於該標的：幣別不符／缺期間／缺年化口徑／過期…）→ 同樣 ⚪ '
                                          '暫不評等，`miss_reason=SS.MISS_RF_NOT_APPLICABLE`\n'
                                          '    （⛔ 不判 🔴／🟢、`invalid=False`；理由同上）。`rf_is_default`（非即時）優先於 '
                                          '`rf_unproven`。\n'
                                          '    """\n'
                                          '    if SS.is_invalid_number(sharpe):\n'
                                          '        return Flag("⚪", SS.invalid_data_text("夏普"), '
                                          'invalid=True)\n'
                                          '    if sharpe is None:\n'
                                          '        return Flag("⚪", "B 無夏普（週數不足或波動為零,算不出來）",\n'
                                          '                    miss_reason=SS.MISS_NOT_ENOUGH)\n'
                                          '    if rf_is_default:\n'
                                          '        return Flag("⚪", SS.RF_NOT_LIVE_B_TEXT, '
                                          'miss_reason=SS.MISS_RF_NOT_LIVE)\n'
                                          '    if rf_unproven:\n'
                                          '        return Flag("⚪", SS.RF_NOT_APPLICABLE_B_TEXT, '
                                          'miss_reason=SS.MISS_RF_NOT_APPLICABLE)\n',
                                          '    """\n'
                                          '    if SS.is_invalid_number(sharpe):\n'
                                          '        return Flag("⚪", SS.invalid_data_text("夏普"), '
                                          'invalid=True)\n'
                                          '    if sharpe is None:\n'
                                          '        return Flag("⚪", "B 無夏普（週數不足或波動為零,算不出來）",\n'
                                          '                    miss_reason=SS.MISS_NOT_ENOUGH)\n'),
                                         ('                   asset_kind: str = T.KIND_ETF,\n'
                                          '                   rf_is_default: bool = False,\n'
                                          '                   rf_unproven: str | None = None) -> '
                                          'HoldingAssessment:\n'
                                          '    """把單一標的的預算指標 → 健檢 + 235燈 + 3-3-3 一列。純函式。\n'
                                          '\n'
                                          '    `rf_is_default`（Q25）：夏普的無風險利率非即時值 → 健檢 B ⚪ 暫不評等（見 '
                                          '`health_b`）。預設 False。\n',
                                          '                   asset_kind: str = T.KIND_ETF) -> '
                                          'HoldingAssessment:\n'
                                          '    """把單一標的的預算指標 → 健檢 + 235燈 + 3-3-3 一列。純函式。\n'),
                                         ('    fb = health_b(sharpe, rf_is_default=rf_is_default, '
                                          'rf_unproven=rf_unproven)\n',
                                          '    fb = health_b(sharpe)\n'),
                                         ('\n'
                                          'def b_unrated_by_rf(a: HoldingAssessment) -> bool:\n'
                                          '    """健檢 B 因無風險利率（非即時／未證適用）而未評（Q27；單一判定，行動閘／換入閘／揭露共用）。"""\n'
                                          '    _b = a.health_b\n'
                                          '    return _b.level == "⚪" and _b.miss_reason in '
                                          'SS.RF_UNRATED_MISS\n'
                                          '\n'
                                          '\n'
                                          'def add_withheld_by_rf(a: HoldingAssessment) -> bool:\n'
                                          '    """235 亮加碼燈、但因 B 未評（rf '
                                          '缺證）而被擋下加碼／暫停加碼（Q27；供揭露；CUT／停利優先序不變）。"""\n'
                                          '    return (a.light.light in (T.LIGHT_1, T.LIGHT_2, T.LIGHT_3) '
                                          'and b_unrated_by_rf(a)\n'
                                          '            and a.health_a.level != "🔴" and a.light.take_profit '
                                          'not in ("force", "partial"))\n'
                                          '\n'
                                          '\n'
                                          'def action_branch(a: HoldingAssessment) -> str:\n',
                                          '\ndef action_branch(a: HoldingAssessment) -> str:\n'),
                                         ('    #    Q27：健檢 B 因 rf 非即時／未證適用而未評 → 加碼／暫停加碼都不成立（⛔ '
                                          '不據未評維度給正向「加碼」，\n'
                                          '    #    也不假裝有「暫停」結論），往下走 4)／5)；揭露見 `add_withheld_by_rf`。\n'
                                          '    if a.light.light in (T.LIGHT_1, T.LIGHT_2, T.LIGHT_3) and not '
                                          'b_unrated_by_rf(a):\n',
                                          '    if a.light.light in (T.LIGHT_1, T.LIGHT_2, T.LIGHT_3):\n')),
 'src/compute/notify/holdings_digest_message.py': (('    # Q25：持有列健檢 B 因 rf 非即時暫不評等（`rf_not_live`）→ '
                                                    '該維度未評，同樣不印「無紅燈,續抱」。\n'
                                                    '    return (HDS.digest_data_short(digest) or '
                                                    'bool(digest.get("invalid"))\n'
                                                    '            or bool(digest.get("rf_not_live")))\n',
                                                    '    return HDS.digest_data_short(digest) or '
                                                    'bool(digest.get("invalid"))\n'),
                                                   ('\n'
                                                    'def _rf_not_live_line(digest: dict) -> list[str]:\n'
                                                    '    """Q25：持有列的健檢 B（夏普）因無風險利率非即時而暫不評等 → 點名＋白話原因。空 → '
                                                    '略過（逐字不變）。"""\n'
                                                    '    _codes = digest.get("rf_not_live") or []\n'
                                                    '    if not _codes:\n'
                                                    '        return []\n'
                                                    '    return [f"ℹ️ {SS.RF_NOT_LIVE_NOTE_TEXT}：" + '
                                                    '"、".join(str(_c) for _c in _codes)]\n'
                                                    '\n'
                                                    '\n'
                                                    'def _add_withheld_line(digest: dict) -> list[str]:\n'
                                                    '    """Q27：235 加碼燈亮、但因健檢 B 未評（rf 缺證）而擋下加碼 → 點名＋白話原因（空 → '
                                                    '略過，逐字不變）。"""\n'
                                                    '    _codes = digest.get("add_withheld_rf") or []\n'
                                                    '    if not _codes:\n'
                                                    '        return []\n'
                                                    '    return [f"ℹ️ {SS.RF_ADD_WITHHELD_TEXT}：" + '
                                                    '"、".join(str(_c) for _c in _codes)]\n'
                                                    '\n'
                                                    '\n'
                                                    'def _switch_in_rf_line(switch: "dict | None") -> '
                                                    'list[str]:\n'
                                                    '    """Q25（O1 M1）：觀察清單標的因健檢 B 暫不評等而未列入「建議換入」→ 揭露（空 → '
                                                    '略過，逐字不變）。"""\n'
                                                    '    _codes = (switch or '
                                                    '{}).get("switch_in_rf_not_live") or []\n'
                                                    '    if not _codes:\n'
                                                    '        return []\n'
                                                    '    return ["ℹ️ 觀察清單 " + "、".join(str(_c) for _c in '
                                                    '_codes)\n'
                                                    '            + "：夏普健檢（B）暫不評等（無風險利率非即時或未證適用），未列入建議換入"]\n'
                                                    '\n'
                                                    '\n'
                                                    'def _errors_line(digest: dict) -> list[str]:\n',
                                                    '\ndef _errors_line(digest: dict) -> list[str]:\n'),
                                                   ('                 _insufficient_line(digest), '
                                                    '_rf_not_live_line(digest), _add_withheld_line(digest),\n'
                                                    '                 _switch_in_rf_line(switch)):\n',
                                                    '                 _insufficient_line(digest)):\n'),
                                                   ('                  or digest.get("contract_drift") or '
                                                    'not HDS.total_judged(digest.get("total")))),\n'
                                                    '            ("部分持股的夏普健檢（B）因無風險利率非即時或未證適用暫不評等", '
                                                    'bool(digest.get("rf_not_live"))),\n'
                                                    '            ("部分持股缺現價", '
                                                    'bool(digest.get("price_missing_kept"))),\n',
                                                    '                  or digest.get("contract_drift") or '
                                                    'not HDS.total_judged(digest.get("total")))),\n'
                                                    '            ("部分持股缺現價", '
                                                    'bool(digest.get("price_missing_kept"))),\n')),
 'src/services/dividend_station_service.py': (('from shared import price_asof_label as PAL\n'
                                               'from shared import rf_provenance as RFP\n'
                                               'from shared.dated_value import coerce_plain_date as '
                                               '_coerce_plain_date\n',
                                               'from shared import price_asof_label as PAL\n'
                                               'from shared.dated_value import coerce_plain_date as '
                                               '_coerce_plain_date\n'),
                                              ('        "_action": ds.action_branch(a),\n'
                                               '        # Q27（非顯示欄）：235 加碼燈亮、但因健檢 B 因 rf '
                                               '缺證未評而**擋下加碼**（揭露用；CUT／停利不受影響）。\n'
                                               '        "_add_withheld_rf": ds.add_withheld_by_rf(a),\n'
                                               '        # 展開明細（UI 下鑽用；不進主表）\n',
                                               '        "_action": ds.action_branch(a),\n'
                                               '        # 展開明細（UI 下鑽用；不進主表）\n'),
                                              ('                    peer_ranks=m.get("peer_ranks"),\n'
                                               '                    '
                                               'rf_is_default=bool(m.get("sharpe_rf_is_default", False)),\n'
                                               '                    '
                                               'rf_unproven=m.get("sharpe_rf_unproven"))\n',
                                               '                    peer_ranks=m.get("peer_ranks"))\n'),
                                              ('\n'
                                               'def _rf_unproven_reason(ticker: str, rf_live: float | None, '
                                               'as_of) -> str | None:\n'
                                               '    """Q27：夏普 rf 對這檔是否「已證適用」→ '
                                               'None＝適用；否則理由碼（`shared.rf_provenance`，fail-closed）。\n'
                                               '\n'
                                               '    FEDFUNDS provenance：幣別 USD、月頻、名目年化 %（`sharpe_weekly` 以 '
                                               'rf/100/52 使用）；觀測日取\n'
                                               '    `fetch_fed_funds_block` 的 `date`（取不到 → '
                                               '`as_of_missing`）。rf 非即時（`rf_live is None`）→ '
                                               '`no_provenance`。\n'
                                               '    標的幣別以 `asset_currency_gate.is_confirmed_twd_ticker` 判（確認 '
                                               'TWD → "TWD"，否則 None＝未確認）。\n'
                                               '    """\n'
                                               '    if rf_live is None:\n'
                                               '        return RFP.R_NO_PROVENANCE\n'
                                               '    import pandas as pd\n'
                                               '    _obs = None\n'
                                               '    try:\n'
                                               '        import os\n'
                                               '        from src.data.macro.macro_snapshot import '
                                               'fetch_fed_funds_block\n'
                                               '        _d = '
                                               '((fetch_fed_funds_block(fred_api_key=os.environ.get("FRED_API_KEY", '
                                               '"")) or {})\n'
                                               '              .get("fed_funds") or {}).get("date")\n'
                                               '        _obs = pd.Timestamp(_d).date() if _d else None\n'
                                               '    except Exception:  # noqa: BLE001 — 取不到觀測日 → '
                                               'as_of_missing（fail-closed），不炸\n'
                                               '        _obs = None\n'
                                               '    _prov = RFP.RfProvenance(source="FRED/FEDFUNDS", '
                                               'currency="USD", as_of=_obs, frequency="monthly",\n'
                                               '                             '
                                               'annualization=RFP.SHARPE_WEEKLY_RF_ANNUALIZATION)\n'
                                               '    _ref = pd.Timestamp(as_of).date() if as_of is not None '
                                               'else None\n'
                                               '    return RFP.rf_unproven_reason(_prov, '
                                               'asset_currency="TWD" if FXG.is_confirmed_twd_ticker(ticker) '
                                               'else None,\n'
                                               '                                  ref_date=_ref)\n'
                                               '\n'
                                               '\n'
                                               'def fetch_metrics(ticker: str, asset_kind: str = T.KIND_ETF, '
                                               '*,\n',
                                               '\n'
                                               'def fetch_metrics(ticker: str, asset_kind: str = T.KIND_ETF, '
                                               '*,\n'),
                                              ('        _rf_live = ensure_etf_rf_injected()    # '
                                               'cached(FEDFUNDS @st.cache_data 1h);失敗回 None\n'
                                               '        _rf_ds = get_risk_free_rate_pct()\n'
                                               '        # Q25：rf 是否「非即時」以**來源旗標**判（注入成功與否），⛔ 不以值==5.33 推斷。\n'
                                               '        m["sharpe_rf_is_default"] = _rf_live is None\n'
                                               '        # Q27：rf 是否「已證適用於這檔」（幣別／期間／年化口徑；L0 '
                                               '`rf_provenance`，fail-closed）。\n'
                                               '        #   現況 FEDFUNDS＝USD、月頻、名目年化 %；TWD 標的 → '
                                               'currency_mismatch（B 未評，預期結果）。\n'
                                               '        m["sharpe_rf_unproven"] = '
                                               '_rf_unproven_reason(ticker, _rf_live, _as_of)\n'
                                               '    except Exception as _e_rf:  # noqa: BLE001 — 取 rf 失敗 → 退 '
                                               'rf=0(等同修前行為),不炸\n'
                                               '        print(f"[dividend_station] {ticker} rf 取得失敗,退 rf=0: '
                                               '{type(_e_rf).__name__}")\n'
                                               '        _rf_ds = 0.0\n'
                                               '        m["sharpe_rf_is_default"] = True       # rf=0 '
                                               '同樣非即時觀測\n'
                                               '        m["sharpe_rf_unproven"] = RFP.R_NO_PROVENANCE\n',
                                               '        ensure_etf_rf_injected()               # '
                                               'cached(FEDFUNDS @st.cache_data 1h)\n'
                                               '        _rf_ds = get_risk_free_rate_pct()\n'
                                               '    except Exception as _e_rf:  # noqa: BLE001 — 取 rf 失敗 → 退 '
                                               'rf=0(等同修前行為),不炸\n'
                                               '        print(f"[dividend_station] {ticker} rf 取得失敗,退 rf=0: '
                                               '{type(_e_rf).__name__}")\n'
                                               '        _rf_ds = 0.0\n'),
                                              ('                     and r.get("健檢") == "🟢"]\n'
                                               '    # Q25（O1 M1）：健檢 B 因「無風險利率非即時」暫不評等的列 ⛔ '
                                               '不得當綠燈推薦換入（不據未評維度產生換股行動）；\n'
                                               '    #   被排除者另列 `switch_in_rf_not_live` 揭露（只有非空才有這一鍵）。⚠️ 不可設 '
                                               'invalid／不動 Digest enum。\n'
                                               '    #   ⚠️ 上面的篩選式（Z51 還原鏈錨點）一字未動，Q25 條件以後置過濾加上。\n'
                                               '    _b_unrated_codes = {str(r.get("代號", "")) for r in (rows '
                                               'or [])\n'
                                               '                        if (r.get("_health_miss") or '
                                               '{}).get(SS.KEY_HEALTH_B) in SS.RF_UNRATED_MISS}\n'
                                               '    _rf_excluded = [d["代號"] for d in _watch_greens if '
                                               'd["代號"] in _b_unrated_codes]\n'
                                               '    _watch_greens = [d for d in _watch_greens if d["代號"] not '
                                               'in _b_unrated_codes]\n'
                                               '    if _watch_greens:\n',
                                               '                     and r.get("健檢") == "🟢"]\n'
                                               '    if _watch_greens:\n'),
                                              ('    }\n'
                                               '    if _rf_excluded:\n'
                                               '        _out["switch_in_rf_not_live"] = _rf_excluded\n'
                                               '    # 批 Z53：持有列健檢 A（唯一會亮 🔴 且有資料異常路徑的燈；批 Z58 起含 '
                                               'B）資料異常、判不出要不要換出\n',
                                               '    }\n'
                                               '    # 批 Z53：持有列健檢 A（唯一會亮 🔴 且有資料異常路徑的燈；批 Z58 起含 '
                                               'B）資料異常、判不出要不要換出\n'),
                                              ('            _out["price_missing_kept_satellite"] = '
                                               '_kept_sat\n'
                                               '    # Q25：持有列的健檢 B 因「無風險利率非即時」暫不評等 → '
                                               '代號清單（只有非空才有這一鍵，資料完整時逐鍵不變）。\n'
                                               '    #   只看持有列（續抱結論針對持股）；來源是 L3 '
                                               '`_health_miss[健檢B]==MISS_RF_NOT_LIVE`（不重判）。\n'
                                               '    _rf_nl = [str(r.get("代號", "")) for r in (rows or [])\n'
                                               '              if not r.get("_detail", {}).get("error") and '
                                               'r.get("held")\n'
                                               '              and (r.get("_health_miss") or '
                                               '{}).get(SS.KEY_HEALTH_B) in SS.RF_UNRATED_MISS]\n'
                                               '    if _rf_nl:\n'
                                               '        _out["rf_not_live"] = _rf_nl     # 鍵名沿用（Q25）；Q27 '
                                               '起涵蓋「非即時」與「未證適用」兩種 B 未評原因\n'
                                               '    # Q27：被 B 未評擋下加碼的持有列（只有非空才有這一鍵）。\n'
                                               '    _add_wh = [str(r.get("代號", "")) for r in (rows or [])\n'
                                               '               if not r.get("_detail", {}).get("error") and '
                                               'r.get("held") and r.get("_add_withheld_rf")]\n'
                                               '    if _add_wh:\n'
                                               '        _out["add_withheld_rf"] = _add_wh\n'
                                               '    # XV-H3：幣別未確認、未納入總額／比例的持有列（只有非空才有這一鍵；`allocation` 此時為 '
                                               'None）。\n',
                                               '            _out["price_missing_kept_satellite"] = '
                                               '_kept_sat\n'
                                               '    # XV-H3：幣別未確認、未納入總額／比例的持有列（只有非空才有這一鍵；`allocation` 此時為 '
                                               'None）。\n'),
                                              ('    #   Q25：另加「持有列健檢 B 因 rf 非即時暫不評等」（`rf_not_live`）—— '
                                               '該維度未評，⛔ 不給「全部續抱」。\n'
                                               '    _short = HDS.digest_data_short(digest) or '
                                               'bool(digest.get("rf_not_live"))\n',
                                               '    _short = HDS.digest_data_short(digest)\n'),
                                              ('                             + "）" for d in _inv) + "\\n")\n'
                                               '    if digest.get("rf_not_live"):\n'
                                               '        _base += (f"- {SS.RF_NOT_LIVE_NOTE_TEXT}："\n'
                                               '                  + "、".join(str(_c) for _c in '
                                               'digest["rf_not_live"]) + "\\n")\n'
                                               '    if digest.get("contract_drift"):\n',
                                               '                             + "）" for d in _inv) + "\\n")\n'
                                               '    if digest.get("contract_drift"):\n'))}


def rf_not_live_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = RF_NOT_LIVE_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} RF_NOT_LIVE 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_rf_not_live_revert_is_exact_base_source():
    assert set(RF_NOT_LIVE_REVERT_PAIRS) == set(RF_NOT_LIVE_BASE_SHA)
    for rel in sorted(RF_NOT_LIVE_REVERT_PAIRS):
        code = rf_not_live_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == RF_NOT_LIVE_BASE_SHA[rel], rel
        assert rf_not_live_revert_for(rel, code) == code, rel


def test_rf_not_live_anchors_present_once_and_never_in_base():
    for rel, pairs in RF_NOT_LIVE_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = rf_not_live_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_rf_not_live_revert_ignores_other_files():
    assert rf_not_live_revert_for("src/services/other.py", "x") == "x"


def test_chain_heads_call_rf_not_live_first():
    """鏈頭必須先呼叫本節，再處理自己的表。"""
    import inspect

    from tests.test_asof_revert_chain import asof_only_revert
    from tests.test_station_vix_revert_chain import station_vix_revert_for
    a = inspect.getsource(asof_only_revert)
    assert a.index("rf_not_live_revert_for") < a.index("station_vix_revert_for")
    assert "rf_not_live_revert_for" in inspect.getsource(station_vix_revert_for)

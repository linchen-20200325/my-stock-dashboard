"""L2 Compute — 每日「持股續抱 / 換股」推播訊息格式化（純函式）。

`build_station_digest`（規則式事實）+ `build_switch_advice`（換出/換入/攻守）→ 一則
LINE 可讀文字。這是每日推播的**可靠主體**（不需 AI 也成立;AI 潤稿由腳本另外附加）。

§8.2 L2:純字串,無 I/O、無 streamlit。
§1 Fail-Loud / 反捏造:所有代號 / 數字**只**來自 digest / switch,不重抓、不推估。
  缺資料的區段誠實標「無」或整段略過,不硬湊;抓取失敗的檔明列為「未納入」而非當作無事。
"""
from __future__ import annotations

import math
import numbers

from shared import asset_currency_gate as FXG
from shared import holdings_data_short as HDS
from shared import dividend_station_thresholds as T
from shared import station_specs as SS

_DISCLAIMER = "　研究參考,非投資建議。"


def _num(x) -> "float | None":
    # numbers.Real 涵蓋 np.int64 / np.float64（pandas 衍生值）;排除 bool（True/False 不是數字）。
    return x if isinstance(x, numbers.Real) and not isinstance(x, bool) else None


def _code(d: dict, key: str = "代號") -> str:
    """安全取代號/字串欄:`.get(k,'')` 只在 key 缺席時給預設,present-but-None 仍會印字面
    "None" → 一律 `str(... or '')`（§1/§3.3 不印 None、不捏造）。"""
    return str(d.get(key) or "")


def _vix_line(vix: "float | None", total: int, *, data_short: bool = False) -> list[str]:
    """VIX 一行 + **一句白話該怎麼辦**（user 2026-08-24:「我也不知道該怎麼半」）。

    原本只印一個裸數字「😱 VIX：15.9」—— 對不看盤的人那等於沒有資訊,
    他無從判斷 15.9 是好是壞、更不知道要做什麼。故補上分級與對應動作。

    ═══ 門檻一律走 SSOT,不在這裡編數字 ═══════════════════════════════
    分級用 `shared/macro_buckets.SPECS_BY_KEY["vix"]` + `classify_danger()`,
    即全站統一的 **黃 22 / 紅 30**(對齊 `macro_core.MACRO_THRESHOLDS['VIX']`,
    由 `test_macro_buckets.py::test_mirror_matches_macro_core` 擋漂移)。
    §3.3:**禁止**在本檔寫 22 / 30 這種 inline magic number —— 那會讓推播與看板
    在同一個 VIX 值上講不一樣的話。

    ═══ §1:抓不到就不給建議 ═══════════════════════════════════════════
    VIX 缺值 → classify 回 'gray' → 只誠實說抓取失敗,**不給任何動作建議**。
    沒有數字卻給「照原計畫」等於憑空捏造一個「市場平靜」的結論。

    ═══ DEC-102(1)（客戶 2026-10-28，XV-LINE-VIX-LINE＝同意）：持股資料不足就不給行動句 ═══
    `data_short`（呼叫端以本檔 `_data_short(digest)` 判定，其謂詞是
    `digest_data_short(...) or digest.get("invalid")` —— 與本檔續抱抑制同一謂詞，⛔ 不另造判定）為真時，只陳述 VIX 分級事實那一行，**不附**「→ 該怎麼做」那一行
    （missing ≠ HOLD；VIX 不得代替持股完整性判斷）。預設 False ＝ 修前輸出逐字不變。
    """
    from shared.macro_buckets import LEVEL_EMOJI, SPECS_BY_KEY, classify_danger

    _spec = SPECS_BY_KEY["vix"]
    _level = classify_danger(vix, _spec)

    if _level == "gray":
        return [f"😱 VIX：無資料　有效判斷 {total} 檔",  # 批 D4 NF-f4：涵蓋 None／不可解析／非有限值
                "　→ 本項無資料，不做波動度判讀（不是「市場平靜」）。"]

    _label, _advice = {
        "green": ("市場平靜",
                  "照原計畫走，定期定額正常扣款即可。"),
        "yellow": ("波動升高",
                   "新單放慢、分批進場，不追高；手上部位先不動。"),
        "red": ("市場恐慌",
                "別急著接刀，也別恐慌殺出；等波動收斂再分批，不要一次全下。"),
    }[_level]
    _fact = f"😱 VIX：{vix:.1f}　{LEVEL_EMOJI[_level]} {_label}　有效判斷 {total} 檔"
    if data_short:
        return [_fact]      # DEC-102(1)：持股資料不足 → 只陳述分級事實，不附行動建議
    return [_fact, f"　→ {_advice}"]


def _data_short(digest: dict) -> bool:
    """XV-H1-EXT（客戶 2026-10-28 裁示 A）：有抓取失敗或資料不足（燈全判不出／缺現價）的標的？

    成立時正文**不印「續抱」**當缺資料的替代結論（missing ≠ HOLD；unavailable ≠ safe）。
    """
    # QA 回修 #2：持有列輸入／燈資料異常同樣是「判不出來」，不是「沒事」。
    # 複驗 C MAJOR-1/2：改用 L0 單一判定（與 ① gate、⑦ prompt 同一份）；`invalid` 仍額外看
    # （觀察清單列的燈異常也不該被講成「無紅燈」）。
    # Q25：持有列健檢 B 因 rf 非即時暫不評等（`rf_not_live`）→ 該維度未評，同樣不印「無紅燈,續抱」。
    return (HDS.digest_data_short(digest) or bool(digest.get("invalid"))
            or bool(digest.get("rf_not_live")))


def _switch_out_lines(digest: dict, switch: "dict | None") -> list[str]:
    """建議換出（持有紅燈汰弱）。優先用 switch.switch_out（held-only,語意正確:只換你持有的）;
    switch 缺（極少數 build 失敗）才退 digest.reds,並誠實標「含觀察清單」以免暗示賣掉未持有標的。"""
    if switch is not None:
        _outs = switch.get("switch_out") or []
        _caveat = ""
    else:
        _outs = digest.get("reds") or []
        _caveat = "（含觀察清單紅燈）"
    if not _outs:
        if _data_short(digest):
            # XV-H1-EXT：資料不足時「無紅燈」只是「判得出的沒有紅燈」，⛔ 不接「續抱」。
            return ["🔴 建議換出（持有紅燈汰弱）", "　✅ 判得出的標的無紅燈（資料不足者未下結論）"]
        return ["🔴 建議換出（持有紅燈汰弱）", "　✅ 無紅燈,續抱"]
    _lines = [f"🔴 建議換出（持有紅燈汰弱）{_caveat}"]
    for d in _outs:
        _act = str(d.get("建議動作", "") or "").strip()
        _lines.append(f"　・{_code(d)}" + (f"（{_act}）" if _act else ""))
    return _lines


def _switch_in_lines(switch: "dict | None") -> list[str]:
    """建議換入候選（來源:你的觀察清單綠燈 優先,否則選股池排名）。空 → 整段略過。"""
    if not switch:
        return []
    _ins = switch.get("switch_in") or []
    if not _ins:
        return []
    _src = "你的觀察清單" if switch.get("switch_in_src") == "watchlist" else "選股池排名"
    _lines = [f"🟢 建議換入（來源：{_src}）"]
    for c in _ins:
        _nm = str(c.get("名稱", "") or "").strip()
        _score = _num(c.get("綜合分"))
        _tail = f"（綜合分 {_score:.0f}）" if _score is not None else ""
        _lines.append(f"　・{_code(c)} {_nm}".rstrip() + _tail)
    return _lines


def _picks_lines(picks) -> list[str]:
    """今日選股 Top N（換股池,已排除持股 → 全是「可換入」標的）。空/None → 略過。

    picks 來源 = get_switch_in_candidates（同一次 get_ranked_picks,不重抓),鍵為 代碼/名稱/綜合分。
    這段把「每日選股清單」併進持股推:換出的持股從這個池 + 觀察清單🟢 挑換入(§ user 2026-08-23)。
    ⚠️ 「已排除持股」由 caller 保證（picks 傳自 get_switch_in_candidates(exclude=held)）,
    本純函式不自行過濾;若他處重用本函式且未先排除持股,header 措辭需相應調整。
    """
    if not picks:
        return []
    _lines = [f"📈 今日選股 Top{len(picks)}（換股池·已排除持股）"]
    for _i, c in enumerate(picks, 1):
        _nm = str(c.get("名稱", "") or "").strip()
        _score = _num(c.get("綜合分"))
        _tail = f"（綜合分 {_score:.0f}）" if _score is not None else ""
        _lines.append(f"　{_i}. {_code(c, '代碼')} {_nm}".rstrip() + _tail)
    return _lines


def _adds_lines(digest: dict) -> list[str]:
    """235 逢低加碼觸發（**只含持有列**、且建議動作就是「加碼」那條分支，見 L3
    `build_station_digest`；AUD-C3）。空 → 略過。"""
    _adds = digest.get("adds") or []
    if not _adds:
        return []
    _lines = ["➕ 235 逢低加碼觸發"]
    for d in _adds:
        _lines.append(f"　・{_code(d)} {_code(d, '235')}"
                      f" 加碼{_code(d, '加碼金')}".rstrip())
    return _lines


def _watch_adds_lines(digest: dict) -> list[str]:
    """觀察清單（未持有）的 235 燈號（AUD-C3）。空 → 略過。

    與持股加碼段**分開**：你沒持有這些標的,故**只列代號**,
    **不寫「加碼 N%」**（那是對持股的操作指令）、不帶燈號名稱（名稱含「加碼」字樣,
    如「急跌加碼」）、也不帶燈號 emoji（燈三是 🔴,易被讀成汰弱紅燈）,也不計入「今日要動作」。
    同樣受 `suggest_action` 優先序約束（汰弱 / 停利 / 暫停加碼者不會出現在這裡,由 L3 篩）。
    """
    _w = digest.get("watch_adds") or []
    if not _w:
        return []
    _lines = ["🚦 觀察清單（未持有）235 燈號"]
    for d in _w:
        _lines.append(f"　・{_code(d)}")
    return _lines


def _take_profit_lines(digest: dict) -> list[str]:
    """衛星達停利門檻（§3.3 門檻走 SSOT,不硬寫 15）。空 → 略過。"""
    _tp = digest.get("take_profit") or []
    if not _tp:
        return []
    _lines = [f"💰 衛星達停利門檻（≥{T.SATELLITE_TAKE_PROFIT_PCT:.0f}%,建議滾回核心）"]
    for d in _tp:
        _pnl = _num(d.get("損益%"))
        _lines.append(f"　・{_code(d)}"
                      + (f"（+{_pnl:.0f}%）" if _pnl is not None else ""))
    return _lines


def _allocation_line(digest: dict) -> list[str]:
    """80/20 實際配置偏離。缺（無張數/均價 → allocation=None,或上游契約漂移缺鍵）→ 略過
    （§1 不捏造;不因單一區段缺鍵而 KeyError 炸掉整則推播,與其他區段一致走 .get + _num）。"""
    _a = digest.get("allocation")
    if not _a:
        _fx = digest.get("fx_excluded") or []
        if _fx:
            # XV-H3（客戶 2026-10-28 裁示 A）：外幣／幣別未確認資產未納入 → 不印比例數字。
            return [f"⚖️ 配置：{FXG.FX_PARTIAL_TEXT}（{FXG.fx_excluded_text(_fx)}）"]
        return []
    _core, _sat = _num(_a.get("core_pct")), _num(_a.get("sat_pct"))
    _ct, _st, _dev = _num(_a.get("core_target")), _num(_a.get("sat_target")), _num(_a.get("core_dev"))
    if None in (_core, _sat, _ct, _st, _dev):
        return []
    _partial = "（部分持股缺金額,僅供參考）" if _a.get("partial") else ""
    return [f"⚖️ 配置：核心 {_core:.0f}% / 衛星 {_sat:.0f}%"
            f"（目標 {_ct:.0f}/{_st:.0f},核心偏離 {_dev:+.0f}%）{_partial}"]


def _insufficient_line(digest: dict) -> list[str]:
    """XV-H1-EXT：資料不足／無法判定的標的（燈全判不出、缺現價）。空 → 略過。"""
    _ins = digest.get("insufficient") or []
    _out: list[str] = []
    # QA 回修 #11：持有／觀察清單分開標明。#7：只列建議動作真的被換成 ⬜ 的標的。
    for _lbl, _grp in (("持有", [d for d in _ins if d.get("held", True)]),
                       ("觀察清單", [d for d in _ins if not d.get("held", True)])):
        if _grp:
            _out.append(f"{SS.INSUFFICIENT_ACTION_TEXT}（{_lbl}）：" + "、".join(
                f"{_code(d)}（" + "、".join(SS.INSUFF_REASON_TEXT.get(_r, str(_r))
                                        for _r in (d.get("原因") or ())) + "）" for d in _grp))
    _kept = digest.get("price_missing_kept") or []
    _kept_sat = set(digest.get("price_missing_kept_satellite") or ())
    # 複驗 C MINOR-2：衛星（個股）缺現價 → 停利判不了，⛔ 不說「結論不受影響」。
    for _txt, _grp in ((SS.PRICE_MISSING_KEPT_TEXT, [c for c in _kept if c not in _kept_sat]),
                       (SS.PRICE_MISSING_KEPT_SAT_TEXT, [c for c in _kept if c in _kept_sat])):
        if _grp:
            _out.append(f"ℹ️ {_txt}：" + "、".join(str(_c) for _c in _grp))
    return _out


def _invalid_line(digest: dict) -> list[str]:
    """QA 回修 #2：資料異常未判的標的（與 ⑦ prompt「- 資料異常未判：」同一份 digest、同一種格式）。空 → 略過。"""
    _inv = digest.get("invalid") or []
    _out = (["⚠️ 資料異常未判：" + "、".join(
        f"{_code(d)}（" + "　".join(f"{_l}：{_t}" for _l, _t in (d.get("項目") or ())) + "）"
        for d in _inv)] if _inv else [])
    # 複驗 C 第二輪 MINOR-A：契約漂移列（財報評等不在已知分級）同樣點名，讓收尾的「見上方清單」確有清單。
    if digest.get("contract_drift"):
        _out.append("⚠️ 資料異常未判（契約漂移）：" + "、".join(str(_c) for _c in digest["contract_drift"]))
    return _out


def _rf_not_live_line(digest: dict) -> list[str]:
    """Q25：持有列的健檢 B（夏普）因無風險利率非即時而暫不評等 → 點名＋白話原因。空 → 略過（逐字不變）。"""
    _codes = digest.get("rf_not_live") or []
    if not _codes:
        return []
    return [f"ℹ️ {SS.RF_NOT_LIVE_NOTE_TEXT}：" + "、".join(str(_c) for _c in _codes)]


def _add_withheld_line(digest: dict) -> list[str]:
    """Q27：235 加碼燈亮、但因健檢 B 未評（rf 缺證）而擋下加碼 → 點名＋白話原因（空 → 略過，逐字不變）。"""
    _codes = digest.get("add_withheld_rf") or []
    if not _codes:
        return []
    return [f"ℹ️ {SS.RF_ADD_WITHHELD_TEXT}：" + "、".join(str(_c) for _c in _codes)]


def _switch_in_rf_line(switch: "dict | None") -> list[str]:
    """Q25（O1 M1）：觀察清單標的因健檢 B 暫不評等而未列入「建議換入」→ 揭露（空 → 略過，逐字不變）。"""
    _codes = (switch or {}).get("switch_in_rf_not_live") or []
    if not _codes:
        return []
    return ["ℹ️ 觀察清單 " + "、".join(str(_c) for _c in _codes)
            + "：夏普健檢（B）暫不評等（無風險利率非即時或未證適用），未列入建議換入"]


def _errors_line(digest: dict) -> list[str]:
    """抓取失敗未納入判斷的檔（§1 誠實排除,不當作無事）。空 → 略過。"""
    _errs = digest.get("errors") or []
    if not _errs:
        return []
    return [f"⚠️ {len(_errs)} 檔抓取失敗未納入：" + "、".join(str(e) for e in _errs)]


def format_holdings_message(digest: dict, switch: "dict | None" = None, *,
                            as_of: str, picks: "list | None" = None,
                            alert_block: str = "", alert_has_action: bool = False) -> str:
    """digest(+switch+picks) → 每日持股續抱/換股 LINE 訊息（純函式,§1 數字全來自上游）。

    區段:標題 → VIX → 換出 → 換入 → 今日選股 Top N（換股池）→ 235 加碼 →
    觀察清單（未持有）235 燈號 →
    衛星停利 → 配置 → 抓取失敗 → 免責。

    ⚠️ 2026-08-24 起**不再有「總經位階」那一行**(user 指定移除)。原本它在標題與 VIX
    之間印「🧭 總經位階：…｜建議持股 …」。移除理由:那一行給的是**常態的**建議持股
    區間,而 `alert_block` 給的是**極端狀況的**持股上限 —— 兩個數字語意不同卻長得像,
    同時出現在一則訊息裡只會讓人分不清該聽哪個。AI 摘要端的對應段落亦一併移除
    (`services/dividend_station_service.build_summary_prompt`),否則刪了這行、
    AI 總結還在講總經位階,等於沒刪。

    `alert_has_action`:上方警語是否含**動作指令**(任一動作層成立)。用來抑制
    「今日無需動作:續抱」——同一則訊息不可同時出現「盡量脫手」與「續抱」。
    由 `market_alert_banner.has_action_directive()` 算出。
    picks（get_switch_in_candidates 的清單,已排除持股）併入「每日選股」→ 一則涵蓋
    持股續抱/換股 + 選股清單（§ user 2026-08-23 合併需求）;None → 不顯示該段（向後相容）。
    「今日無需動作」判定:無換出、無加碼、無停利 → 明講續抱（對齊 build_summary_prompt 語氣）。
    XV-H1-EXT（客戶 2026-10-28 裁示 A）：但有抓取失敗或資料不足（`digest.insufficient`）時
    ⛔ 不印「續抱」，改講「判得出的標的無訊號、資料不足者未下結論」。
    「加碼」只看 digest.adds（持有列；AUD-C3）—— 觀察清單（未持有）的 235 燈號
    (`watch_adds`)不是持股動作,不阻擋這句。
    """
    digest = digest or {}
    _vix = _num(digest.get("vix"))
    # ~~`_total = int(_num(digest.get("total")) or 0)`~~（XV-H1-EXT 順手修，⛔ 不是漏刪）：NaN／±inf
    # 是 truthy，`int(nan)` 拋 ValueError、`int(inf)` 拋 OverflowError → 整則推播炸掉。
    # 現：非有限值與非數一律當 0（＝不可判斷），走下方「未能判斷」路徑。
    _t_raw = _num(digest.get("total"))
    _total = int(_t_raw) if _t_raw is not None and math.isfinite(_t_raw) else 0

    # 風險警語置頂:LINE 手機通知的預覽只顯示開頭數十字,要行動的訊息若排在
    # 標題與位階之後,推播列上根本看不到。由 orchestrator 傳入(見
    # src/compute/notify/market_alert_banner.build_alert_block);空字串 → 不佔行。
    lines: list[str] = ([alert_block, ""] if alert_block else []) + [
        "💼 持股戰情室｜每日續抱 / 換股",
        f"🕐 {as_of}（開盤前檢視,價格以最近交易日收盤為準）",
        *_vix_line(_vix, _total, data_short=_data_short(digest)),   # DEC-102(1)
        "",
    ]
    lines += _switch_out_lines(digest, switch)
    _in = _switch_in_lines(switch)
    _src = (switch or {}).get("switch_in_src")
    # 換入段顯示條件:來自你的觀察清單🟢 → 顯示(與全市場排名不同來源,各有價值);
    #   來自 screener 排名 + 已附「今日選股(換股池)」→ 同一批,只留清單(去重)。
    _show_in = bool(_in) and not (picks and _src == "screener")
    # cross-section 去重:換入段有顯示時,選股清單別重列同一檔(觀察清單🟢 也可能同時排進 screener)。
    _picks_show = picks
    if _show_in and picks:
        _in_codes = {T.normalize_ticker(d.get("代號"))
                     for d in (switch or {}).get("switch_in", [])}
        _picks_show = [c for c in picks
                       if T.normalize_ticker(c.get("代碼")) not in _in_codes]
    _pk = _picks_lines(_picks_show)
    if _show_in:
        lines += [""] + _in
    if _pk:
        lines += [""] + _pk
        # 風控(稽核🟡):總經轉守時 build_switch_advice 本把換入 cap 到 3 檔,但 screener 去重把
        # 換入段抹平 → 防禦盤易讀成「買這 10 檔」。補「換股從嚴」提醒,不需 AI 也看得到防禦訊號。
        if (switch or {}).get("stance") == "defensive":
            lines += ["　⚠️ 總經轉守：換股從嚴、優先汰弱、勿追高（此為換股池,非全數買進建議）"]
    for _seg in (_adds_lines(digest), _watch_adds_lines(digest), _take_profit_lines(digest),
                 _allocation_line(digest), _errors_line(digest), _invalid_line(digest),
                 _insufficient_line(digest), _rf_not_live_line(digest), _add_withheld_line(digest),
                 _switch_in_rf_line(switch)):
        if _seg:
            lines += [""] + _seg

    # 收尾判定（§1 不含糊、不從零資料給安心結論）:
    #   total==0（代號讀到了但每檔抓取全失敗,例如 FinMind quota/斷網）→ 誠實「未能判斷」,
    #     **絕不**印「續抱、無需動作」的假 all-clear（稽核 🔴 A）;
    #   total>0 且無換出/加碼/停利 → 明講續抱。
    _switch_out = (switch or {}).get("switch_out") if switch is not None else digest.get("reds")
    _no_action = (not (_switch_out or [])
                  and not (digest.get("adds") or [])
                  and not (digest.get("take_profit") or []))
    if _total <= 0 and not digest.get("errors") and digest.get("contract_drift"):
        # 複驗 C 第二輪 MINOR-A：0 檔有效判斷、但原因不是抓取失敗（例：全是契約漂移）→ ⛔ 不寫「資料抓取全失敗」。
        lines += ["", "⚠️ 今日無任何持股完成評估（資料異常，見上方清單），未能判斷。"]
    elif _total <= 0:
        lines += ["", "⚠️ 今日無任何持股完成評估（資料抓取全失敗），未能判斷 —— 請稍後檢視或查 log。"]
    elif _no_action and _data_short(digest):
        # XV-H1-EXT（客戶 2026-10-28 裁示 A）：部分抓取失敗／燈全判不出／缺現價 → ⛔ 不印「續抱」
        # 當缺資料的替代結論；只講判得出的範圍，並把資料不足的標的指回上方清單。
        # 複驗 C MINOR-2：只講實際存在的那幾種（只有缺現價保留結論／外幣時，⛔ 不寫「資料不足…未下結論」）。
        _why = [_t for _t, _on in (
            ("資料不足或抓取失敗的標的未下結論",
             bool(digest.get("errors") or digest.get("insufficient") or digest.get("invalid")
                  or digest.get("contract_drift") or not HDS.total_judged(digest.get("total")))),
            ("部分持股的夏普健檢（B）因無風險利率非即時或未證適用暫不評等", bool(digest.get("rf_not_live"))),
            ("部分持股缺現價", bool(digest.get("price_missing_kept"))),
            ("部分持股為外幣／幣別未確認", bool(digest.get("fx_excluded")))) if _on]
        lines += ["", "📭 判得出的標的今日無換出／加碼／停利訊號；"
                      + "、".join(_why or ["部分持股資料不足"]) + "（見上方清單），不給組合層總結。"]
    elif _no_action and alert_has_action:
        # 個股健檢與大盤/國際盤風險是**兩個不同的判斷範圍**,結論可以相反:
        # 手上每一檔的體質都還行(無換出/加碼/停利)、但大盤與資金面同時崩,
        # 或國際盤全面 risk-off。
        # 若照常印「今日無需動作:續抱」,使用者會在同一則訊息裡讀到
        # 「清倉」與「續抱」兩個相反指令,而多數人會採信讓自己舒服的那個。
        # 故任一動作層成立時明確限縮這句話的範圍,並把裁決權指回上方警語。
        lines += ["", "📭 個股層面無須換出 —— 但這只看單一持股體質，"
                      "不覆蓋上方的大盤／國際盤風險，請以警語為準。"]
    elif _no_action:
        lines += ["", "📭 今日無需動作：續抱、定期定額即可。"]

    lines += ["", _DISCLAIMER]
    return "\n".join(lines)

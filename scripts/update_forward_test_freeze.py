"""scripts/update_forward_test_freeze.py — 前進式驗證「每月自動凍結」cron CLI(v19.147)。

解 forward-test 卡在 0 樣本的根因:原本凍結只能手動按 + 只存私人 Google Sheet(headless
cron 無 OAuth 用不了)。本腳本每月自動跑「完整選股網」→ 取綜合評分前 N 名 → 抓當下進場價
→ 存本地 git 追蹤 parquet(data_cache/forward_test/picks.parquet),workflow 再 commit 進 repo。
這樣數據會自己累積、可稽核,日後對帳看「這套選股實際贏不贏 0050」(零 lookahead/存活者偏誤)。

同源保證(§8 SSOT):選股走 L3 `get_ranked_picks` —— 與 app.py 選股網畫面**同一支函式**,
所以「自動凍結的清單 = 使用者畫面按『開始選股』會看到的清單」。

用法(GitHub Actions / 本地):
  python scripts/update_forward_test_freeze.py                 # 用全 5 因子、今天(TW)當 cohort、前 20 名
  python scripts/update_forward_test_freeze.py --cohort 2026-07-01 --top-n 20   # 指定批次日/檔數
  python scripts/update_forward_test_freeze.py --factors pe_low,eps_high        # 只用部分因子

§1 fail-loud:存活池空 / 綜合排名空(季快照未就緒)→ log + exit 0(該月不凍結,非錯誤,
不讓 workflow 紅燈);真實例外 → exit 1。§5 冪等:同 (cohort, stock_id) 重跑不重複新增。
§8.2:本檔為 orchestrator(同 app.py / update_fundamentals_snapshot),可**往下**跨層 import
(L2/L3;已登記 C3-a)。⚠️ 但 orchestrator 身分**不涵蓋**去 L5 UI 層取數 —— 那是方向錯,
不是例外(E2 2026-08 已修:PE / 名稱改吃 L1 `src.data.stock.yield_pe_fetcher`)。
"""
from __future__ import annotations

import argparse
import re
import datetime as _dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

# TW 時區(UTC+8):cohort 標籤用 TW 日,對齊 app.py 手動凍結(_tw_now)。
_TW_TZ = _dt.timezone(_dt.timedelta(hours=8))


def _tw_today() -> str:
    return _dt.datetime.now(_TW_TZ).strftime("%Y-%m-%d")


def _build_pe_name_maps() -> tuple[dict, dict]:
    """全市場(上市 TWSE + 上櫃 TPEX)本益比 / 名稱 → (pe_map, name_map)。抓不到 → 兩個空 dict。

    走 SSOT `fetch_pe_name_maps`(**L1** `src/data/stock/yield_pe_fetcher.py`)——
    畫面 / 推播 / 凍結 / MCP 四 orchestrator 同源。抓不到時 pe_low 因子自然缺料
    (composite 不計入、不記 0),不炸(§1)。上櫃股同樣有估值 + 名稱。

    E2(2026-08)修:原本 import 的是 `src.ui.tabs.yield_screener`(**L5 UI Tab**,該檔
    module-level 無條件 `import streamlit`),原註解寫「本腳本為 orchestrator 可直呼」
    —— 那不是豁免理由,是把已知錯誤敘述成設計(§8.2.A.0 規則 5)。真實風險:本腳本是
    headless cron,走那條 import 等於把整條 streamlit UI 依賴鏈拉進 cron,鏈一斷
    前進式驗證紀錄就**靜默停止更新**(§1),而那是本專案唯一零 lookahead / 零存活者
    偏誤的績效量測。fetcher 已下沉 L1,cron(L1)取 L1 是同層,不再違憲。
    """
    try:
        from src.data.stock.yield_pe_fetcher import fetch_pe_name_maps
        return fetch_pe_name_maps()
    except Exception as _e:  # noqa: BLE001 — PE 抓不到 → pe_low 缺料,不炸整體
        print(f"[ft_freeze] 本益比抓取失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}")
        return {}, {}


C17_PUBLIC_REASON_CODE = "C17_UNVERIFIED_SNAPSHOT"   # 公開 log 用通用原因碼（不含內部函式名／PR 編號／取數版本）


def _c17_candidates(codes: list[str], meta: dict, loaded_seasons: "tuple[str, ...] | None" = None) -> list[dict]:
    """AUD-C17 C3 接入：把凍結候選碼配上「本腳本能證明的排序所依賴季別」＝本期＋去年同季（自快照 meta；#1644 契約）。

    季別格式 "{民國年}Q{季}"（與 data_cache/fundamentals 檔名同格式）。⚠ 範圍限制（誠實揭露）：排序另會讀其他季別
    （跨季趨勢／單季化需前一季），**本函式不推測、不擴取**；manifest 若含此集合以外的季別，由 `_apply_c17_quarantine`
    fail-closed（不凍結），而不是默默放行。meta 缺 roc_year／season／prev_roc_year、型別不合、季別超範圍，或
    `prev_roc_year != roc_year-1`（去年同季必須恰為上一民國年）→ ValueError（fail-closed：不推測、不補年份）。**不遞補、不改排序**。
    """
    try:
        roc, season, prev_roc = meta["roc_year"], meta["season"], meta["prev_roc_year"]
    except (KeyError, TypeError) as _e:
        raise ValueError(f"快照 meta 缺必要欄位，無法判定排序所依賴季別：{type(_e).__name__}") from _e
    # 嚴格型別（O1 NIT）：只接受真正的 int（排除 bool／float／str／None；不以 int() 強轉，'114'、114.0 一律拒）
    if any(type(v) is not int for v in (roc, season, prev_roc)):
        raise ValueError("快照 meta 的 roc_year／season／prev_roc_year 必須為 int（不強轉）")
    if not 1 <= season <= 4 or roc < 1 or prev_roc < 1:
        raise ValueError("快照 meta 季別超出範圍")
    if prev_roc != roc - 1:
        raise ValueError("快照 meta 的 prev_roc_year 不等於 roc_year-1，無法確認去年同季")
    _seasons = [f"{roc}Q{season}", f"{prev_roc}Q{season}"]
    if loaded_seasons is not None:
        # Q34（P1 c7617783502）：R3 跨季趨勢讀快照目錄內**全部**已載入季別；依賴集合＝{當期, 去年同季} ∪ 已載入季別（當期在前，順序穩定）
        if (isinstance(loaded_seasons, (str, bytes)) or not all(isinstance(x, str) and re.fullmatch(r"[0-9]{3}Q[1-4]", x) for x in loaded_seasons)):
            raise ValueError("loaded_seasons 必須是 'NNNQn' 字串序列")
        _seasons += sorted(set(loaded_seasons) - set(_seasons))
    return [{"stock_id": str(c), "seasons": list(_seasons)} for c in codes]


_REQUIRED_MARKETS = ("sii", "otc")   # 與 fundamentals_snapshot_loader._MARKETS 同值（載入器私有常數；由測試釘住相等）


def _loaded_snapshot_seasons() -> tuple[str, ...]:
    """快照目錄內實際已載入的全部季別（R3 跨季趨勢的實際讀入範圍；本機唯讀、無網路）。讀不到／空／缺欄 → ValueError（fail-closed，不猜）。"""
    from src.data.stock.fundamentals_snapshot_loader import load_all_fundamentals_quarters
    _df = load_all_fundamentals_quarters()
    if _df is None or getattr(_df, "empty", True) or not {"roc_year", "season", "market"} <= set(_df.columns):
        raise ValueError("無法判定快照已載入季別（空或缺 roc_year／season／market 欄），不凍結")
    _pairs = _df[["roc_year", "season", "market"]].drop_duplicates()
    _markets: dict = {}
    for _r, _s, _m in zip(_pairs["roc_year"].tolist(), _pairs["season"].tolist(), _pairs["market"].tolist()):
        if not (float(_r).is_integer() and float(_s).is_integer() and 1 <= int(_s) <= 4 and int(_r) >= 1):
            raise ValueError("快照季別欄位值不合法，不凍結")
        _markets.setdefault(f"{int(_r):03d}Q{int(_s)}", set()).add(str(_m))
    _incomplete = sorted(q for q, ms in _markets.items() if not set(_REQUIRED_MARKETS) <= ms)
    if _incomplete:
        # 市場別（上市／上櫃）缺任一＝該季依賴不完整 → fail-closed（不以單一市場宣稱該季已涵蓋）
        raise ValueError(f"快照季別市場別不齊備 {_incomplete}，不凍結")
    return tuple(sorted(_markets))


def _apply_c17_quarantine(codes: list[str], meta: dict, *, requested_n: int, manifest=None,
                          loaded_seasons: "tuple[str, ...] | None" = None, covered_quarters: "tuple[str, ...] | None" = None):
    """AUD-C17 C3：對「已截成前 N 名」的候選套用離線隔離名單 → (保留碼清單, note, ok)。

    只擋 (股號, 季別) 命中者；**不遞補**（實際樣本可少於 requested_n）；ok=False＝無樣本（不得造成功）。
    manifest 缺欄／格式錯或候選形狀不合 → 例外（ManifestError／ValueError）上拋，呼叫端 fail-closed。
    """
    from shared.c17_quarantine import POPULATION_CAVEAT, apply_quarantine, load_manifest_v2
    _eff = None
    if manifest is None:
        _m, _mmeta = load_manifest_v2()                   # Q34：schema_version=2 嚴格驗證（v1／未知版本／回退／畸形→例外→呼叫端 fail-closed）
        _eff = _mmeta.effective_quarters
        covered_quarters = _mmeta.covered_quarters
    else:
        _m = manifest                                     # 注入路徑（單測）：沿用既有 entries 契約；覆蓋檢查見 effective_quarters 參數
    if loaded_seasons is None and manifest is None:
        # production 路徑（manifest=None）必須帶實際已載入季別；注入 manifest 的單測路徑才可省略（沿用僅當期＋去年同季，非 production）
        raise ValueError("缺少快照已載入季別（loaded_seasons），無法證明依賴季別全覆蓋，不凍結")
    _cands = _c17_candidates(codes, meta, loaded_seasons)
    _covered = {x for c in _cands for x in c["seasons"]}
    _outside = sorted({str(e["season"]) for e in _m} - _covered)
    if _outside:
        # manifest 含候選所帶季別以外的季別 → 該列在本次凍結不會被比對（會默默放行）→ fail-closed，須先更新 manifest／契約
        raise ValueError(f"manifest 含候選季別集合以外的季別 {_outside}（候選 seasons={sorted(_covered)}），不凍結")
    if _eff is not None and _cands and _cands[0]["seasons"][0] not in _eff:
        # Q34：反向覆蓋——當期未被人工宣告的 effective_quarters 涵蓋 → fail-closed（不得以空名單／殘留舊列靜默放行）
        raise ValueError("manifest 未涵蓋當期季別（需人工更新 manifest 後才可凍結）")
    if covered_quarters is not None and _cands:
        _uncovered = sorted(set(_cands[0]["seasons"]) - set(covered_quarters))
        if _uncovered:
            # Q34：manifest 列／候選（依賴）季別集合／快照已載入季別三者須同步；任一季未被 manifest 宣告涵蓋 → fail-closed
            raise ValueError(f"manifest 未涵蓋依賴季別 {_uncovered}（需人工更新 manifest 後才可凍結）")
    _res = apply_quarantine(_cands, _m, requested_n=requested_n)
    # 公開 Actions log：只印通用原因碼（細節留 manifest；G1 SHOULD-1：不外露內部函式名／PR 編號／取數版本）
    _note = (f"requested_n={_res.requested_n} actual_n={_res.actual_n} excluded={len(_res.excluded)}"
             + "".join(f"；{x.stock_id}@{x.season}：{C17_PUBLIC_REASON_CODE}" for x in _res.excluded)
             + f"｜{POPULATION_CAVEAT}" + ("｜無樣本（不構成成功）" if _res.actual_n == 0 else ""))
    return [c["stock_id"] for c in _res.kept], _note, _res.ok


def main(argv=None) -> int:
    # 退出碼語意（C17 旗標開啟時）：1＝無法證明隔離已正確套用（fail-closed，不凍結）；0＋`::warning::`＝隔離後無樣本、刻意不凍結（非成功）。
    from shared.forward_test_thresholds import FORWARD_TEST_FREEZE_TOP_N
    from src.services.forward_test_service import freeze_current_picks_local
    from src.services.fundamental_screener_service import (
        SCREEN_ANGLE_LABELS,
        get_ranked_picks,
    )

    _all_factors = list(SCREEN_ANGLE_LABELS.values())   # ['pe_low','eps_high','shortage','rs_leader','trend']

    ap = argparse.ArgumentParser(description="前進式驗證每月自動凍結(完整選股網 → 前 N 名)")
    ap.add_argument("--cohort", default="", help="批次標籤(YYYY-MM-DD);留空=今天(TW)")
    ap.add_argument("--top-n", type=int, default=FORWARD_TEST_FREEZE_TOP_N,
                    help=f"凍結綜合評分前 N 名(預設 {FORWARD_TEST_FREEZE_TOP_N})")
    ap.add_argument("--factors", default="",
                    help="逗號分隔因子 key(留空=全 5 因子;如 pe_low,eps_high)")
    ap.add_argument("--c17-quarantine", action="store_true", default=False,
                    help="AUD-C17 C3：凍結前套用離線隔離名單（shared/c17_quarantine_manifest.json）。"
                         "預設關＝正式產出不變；啟用須具名 Gate（會改公開不可逆凍結結果），只自下一合格 cohort 生效")
    args = ap.parse_args(argv)

    _cohort = args.cohort.strip() or _tw_today()
    _factors = ([f.strip() for f in args.factors.split(",") if f.strip()]
                if args.factors.strip() else _all_factors)
    print(f"[ft_freeze] cohort={_cohort} top_n={args.top_n} factors={_factors}")

    # 完整選股網(同 app.py 畫面同源):auto_fetch=True → 缺貨/RS/跨季自動掃;PE 由本層注入。
    _pe_map, _name_map = _build_pe_name_maps()
    try:
        _cands, _note = get_ranked_picks(
            _factors, top_n=max(args.top_n, 300),
            pe_map=_pe_map, name_map=_name_map, auto_fetch=True,
        )
    except Exception as _e:  # noqa: BLE001 — 選股整體失敗才走這;視為硬錯
        print(f"[ft_freeze] ❌ 選股失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}")
        return 1
    if _note:
        print(f"[ft_freeze] note: {_note}")

    if _cands is None or _cands.empty or "代碼" not in _cands.columns:
        print("[ft_freeze] ⚠️ 綜合排名為空(季快照未就緒 / 存活池空)→ 本月不凍結,exit 0。")
        return 0

    _top = _cands.head(int(args.top_n))
    _codes = [str(c) for c in _top["代碼"].tolist()]
    _names = (dict(zip(_codes, _top["名稱"].astype(str)))
              if "名稱" in _top.columns else {})

    if args.c17_quarantine:
        # 旗標預設關（正式產出不變）。啟用＝fail-closed：任何無法證明隔離已正確套用之情形 → 不凍結（exit 1，log 原因）。
        try:
            from src.data.stock.fundamentals_snapshot_loader import load_fundamentals_snapshot
            _meta = load_fundamentals_snapshot()[2]   # st.cache_data（TTL 1 日）：與 get_ranked_picks 內部同一份快取，第二次為 cache hit、無額外 IO
            _codes, _qnote, _qok = _apply_c17_quarantine(_codes, _meta, requested_n=len(_codes), loaded_seasons=_loaded_snapshot_seasons())   # 截取後、隔離前的候選數（≠ --top-n；池短於 top_n 時不失真）
        except Exception as _e:  # noqa: BLE001 — manifest／meta／候選形狀任一失敗：寧可不凍結，不得放行未隔離候選
            print(f"[ft_freeze] ❌ C17 隔離無法套用，本次不凍結：{type(_e).__name__}: {scrub_secrets(str(_e))}")
            return 1
        print(f"[ft_freeze] C17 quarantine: {_qnote}")
        if not _qok:
            print("::warning::[ft_freeze] C17 隔離後無樣本 → 本月刻意不凍結（exit 0＝刻意不凍結，非成功；不遞補）")
            print("[ft_freeze] ⚠️ C17 隔離後無樣本 → 本月不凍結（不遞補、不造成功），exit 0。")
            return 0

    _n, _miss = freeze_current_picks_local(
        _codes, factors=_factors, cohort=_cohort, names=_names)
    print(f"[ft_freeze] ✅ 凍結 {_n} 檔(cohort {_cohort});"
          f"{_miss} 檔抓不到進場價已略過;候選 {len(_codes)} 檔。")
    if _n == 0 and _codes:
        # 有候選卻 0 檔存入:通常是這批已凍結過(冪等)或全抓不到價。log 但不算失敗。
        print("[ft_freeze] (0 檔新增:該 cohort 可能已凍結過,或全數抓不到進場價)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

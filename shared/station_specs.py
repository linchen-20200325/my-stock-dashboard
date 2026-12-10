"""shared/station_specs.py — L0 戰情室燈號規格表（2026-08-25）。

## 為什麼需要這個檔

戰情室**有**結構化的燈（每檔 ETF 8 盞、每檔個股 4 盞，L2 已用 frozen dataclass
表達），**但沒有「一筆一盞燈」的規格清單**。燈的規格（單位 / 方向 / 門檻 / 來源）
只以**中文字串**存在 `Flag.msg` 裡 —— 畫面端無法列舉、無法反查、無法回答
「這盞燈可不可信」。

這正是總經 v2 做得到四態揭露、戰情室做不到的唯一結構落差：
總經有 `shared/macro_buckets.BUCKET_DANGER_SPECS`（16 筆 `DangerSpec`），
戰情室什麼都沒有。本檔補上對應物。

## 這個檔**不做**什麼（很重要）

- **不重抄任何門檻數字**。所有門檻一律 `import` 自
  `shared/dividend_station_thresholds.py`（既有 L0 SSOT），本檔只是把
  「哪盞燈用哪個門檻、單位是什麼、方向是高好還是低好」記錄下來。
  §3.3：本檔零 inline magic number。
- **不判燈**。判燈邏輯留在 L2 `src/compute/etf/dividend_station.py`，
  本檔只描述規格。改判燈規則不該動這裡，改揭露方式才動這裡。

## 四態的語意（與總經 v2 對齊）

| 狀態 | 意思 | 燈會亮嗎 | 該怎麼辦 |
|---|---|---|---|
| `live` | 正常運作 | ✅ | 照讀 |
| `degraded` | 有值、燈會亮，但**門檻本身已失去判別力** | ✅ | 別照門檻讀，看相對變化 |
| `missing` | 這輪沒取到值 | ❌ | 看 reason 決定怎麼補 |
| `unwired` | 決策端**刻意沒接** | ❌ 永遠不亮 | 別等它亮 |

⚠️ **`unwired` 與 `missing` 的差別是本檔存在的主要理由。** 戰情室現在把
「刻意沒接」「這輪沒抓到」「該項缺輸入」「一切正常」**全部畫成 ⚪**
（是的，包含「一切正常」—— 見 `dividend_station.py` 的 `suggest_action`
「⚪ 巡航：維持定期定額」）。使用者無從分辨。
"""
from __future__ import annotations

from dataclasses import dataclass

from shared import dividend_station_thresholds as T
from shared import unified_verdict_thresholds as UV
from shared.signal_thresholds import ETF_SHARPE_RF_FALLBACK_PCT

# ══════════════════════════════════════════════════════════════════
# 燈的 canonical key —— 一個字串只准定義一次
# ══════════════════════════════════════════════════════════════════
#
# 為什麼要把 key 抽成常數:這些字串**同時**是規格表的主鍵、與 L2 回報缺值原因時
# 的字典鍵（`Screen333.miss_reasons` / 組表的 `_health_miss`）。兩邊各自寫字面值 =
# 改一個字就靜默斷開對照，而且斷開時**不會有任何錯誤** —— 只是明細面板從此查不到
# 那盞燈的 label / why / source（§3.3 SSOT）。
KEY_HEALTH_A = "health_a"
KEY_HEALTH_B = "health_b"
KEY_HEALTH_C = "health_c"
KEY_HEALTH_D = "health_d"
KEY_LIGHT235 = "light235"
KEY_SCREEN_INCEPTION = "screen_inception"
KEY_SCREEN_RETURN = "screen_return"
KEY_SCREEN_PEER = "screen_peer"
KEY_STOCK_HEALTH = "stock_health"
KEY_STOCK_TREND = "stock_trend"
KEY_STOCK_KD = "stock_kd"
KEY_STOCK_SWAP = "stock_swap"

# ══════════════════════════════════════════════════════════════════
# 分組（`StationSpec.group`）的畫面名稱 —— SSOT（2026-09-09）
# ══════════════════════════════════════════════════════════════════
#
# 為什麼要有這張表：`group` 欄存的是**程式用的英文代碼**（health / timing /
# screen / stock）。畫面端若各自翻一次，就會出現「同一組在這一頁叫『四燈體檢』、
# 在那一頁叫『健檢』」的漂移；而不翻、直接把代碼原樣印出去
# （📖 憑什麼 那一頁的「分組」欄 2026-09-09 前的實況）等於把**內部代碼當成
# 使用者文案** —— 使用者看到 `screen` 不會知道那是 3-3-3 篩選。
# 兩種錯法都由這張表消除：**一組一個名字，只准定義在這裡。**
#
# 名稱由 user 2026-09-09 拍板（四個字串逐字照收，不得「順手優化」）。
# ⚠️ 刻意**不配 emoji**：總經那五桶的 emoji 是 `macro_buckets.BUCKET_META`
#    早就有的既有資產（讀它 = 讀 SSOT）；這四組**沒有**任何既有 emoji 可讀，
#    在這裡現編一個等於在 SSOT 裡放一個沒有出處的東西（§3.3）。
GROUP_HEALTH = "health"
GROUP_TIMING = "timing"
GROUP_SCREEN = "screen"
GROUP_STOCK = "stock"

#: 分組代碼 → 畫面中文名。
#: ⚠️ 消費端查不到 key 時**原樣顯示代碼**，不要編一個看起來合理的名字 ——
#:    查不到代表註冊表多了一組而這張表沒跟上，那是要修的 bug，不是要美化的畫面。
#:    守衛：`tests/test_station_specs.py::TestGroupTitles`（新增一組忘了命名 → CI 紅燈）。
STATION_GROUP_TITLES: dict[str, str] = {
    GROUP_HEALTH: "四燈體檢",
    GROUP_SCREEN: "3-3-3 篩選",
    GROUP_STOCK: "個股體質",
    GROUP_TIMING: "進場時機",
}

# ══════════════════════════════════════════════════════════════════
# 235 加碼燈的三個判斷軸
# ══════════════════════════════════════════════════════════════════
#
# 為什麼三個軸要具名:235 是「三取一取最嚴重」，任一軸沒資料**燈照樣會亮**
# （剩下的軸還在判）。所以「這盞燈用了幾個依據」是燈本身以外的獨立資訊 ——
# 只用 1 個依據亮出來的巡航燈，跟三個依據都同意的巡航燈，可信度差很多。
# 消費端要能講出「少了哪一個」而不只是「少了幾個」，故用具名軸而非計數。
AXIS_VIX = "vix"
AXIS_WEEKLY = "weekly"
AXIS_BOLL = "boll"

#: 固定順序 —— 畫面文字一律照這個序組出，不隨傳入順序漂移。
LIGHT235_AXES: tuple[str, ...] = (AXIS_VIX, AXIS_WEEKLY, AXIS_BOLL)

#: 軸 → 畫面用短名（表格塞得下）。
AXIS_LABELS: dict[str, str] = {
    AXIS_VIX: "VIX",
    AXIS_WEEKLY: "週線",
    AXIS_BOLL: "布林",
}


def axes_text(axes) -> str:
    """把軸代號串成畫面文字（如 `"VIX/週線"`）。順序固定為 `LIGHT235_AXES`。

    傳入順序**刻意忽略** —— 同一組軸不該因為呼叫端迴圈順序不同就印出兩種字串
    （那會讓「文案有沒有變」變成不可判定的事）。
    """
    _s = set(axes or ())
    return "/".join(AXIS_LABELS[a] for a in LIGHT235_AXES if a in _s)


# ══════════════════════════════════════════════════════════════════
# 規格
# ══════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class StationSpec:
    """一盞燈的規格。欄位語意刻意對齊 `shared.macro_buckets.DangerSpec`，
    讓兩邊的畫面可以共用同一套四態渲染邏輯。"""

    key: str                      #: 程式用識別字（跨層傳遞的 canonical key）
    label: str                    #: 畫面用中文名
    kind: str                     #: T.KIND_ETF / T.KIND_STOCK / "both"
    group: str                    #: 分組（health / timing / screen / stock）
    unit: str                     #: "%" / "" / "σ" …（§4.1:單位一律寫明）
    direction: str                #: high_bad / low_bad / band / categorical
    threshold_text: str           #: 門檻的人話描述（由下方常數組出，不寫死數字）
    source: str                   #: 這盞燈的值從哪來（給明細面板顯示）
    why: str                      #: 這盞燈在防什麼（一句話，寫給使用者看）

    #: 決策端刻意沒接 → 永遠不會亮。`False` 時 `unwired_reason` **必填**。
    wired: bool = True
    unwired_reason: str = ""

    #: 有值、燈會亮，但門檻已失去判別力。`False` 時 `degraded_reason` **必填**。
    discriminative: bool = True
    degraded_reason: str = ""

    #: 這盞燈**依規格就不產出等級** —— 不是「這輪算不出來」，是「還沒有判燈規則」。
    #: `False` 時 `no_level_reason` **必填**。
    #:
    #: 為什麼不改用 `MISS_NOT_APPLICABLE` 把它移出分母（2026-08-26 user 裁示時一併定案）：
    #: 那個原因的畫面文案是「這類持股不適用這盞燈（不是壞掉）」—— 對 KD 是**假話**。
    #: KD 對個股完全適用、K/D 也照抓照印，缺的是「幾點算 🟢、幾點算 🔴」這條規則本身。
    #: 為了讓分母好看而在畫面上寫一句假的，正是 §1 要擋的東西。故另立一個
    #: **結構性宣告**：這盞燈依規格就不出等級 → 不進「給得出判定」的分母；
    #: 但它照樣在看、照樣畫在燈格牆上、照樣有值可讀。
    #:
    #: 與另外兩個旗標的分工（三者互相獨立，不可互相替代）：
    #:   · `wired=False`          → 決策端刻意沒接，**燈根本不會亮**
    #:   · `discriminative=False` → 燈會亮、也有等級，只是門檻已失去判別力
    #:   · `emits_level=False`    → 燈亮著、資料也通，但**從來不出等級**
    #:
    #: 哪天真的替它接上判燈邏輯 → 把旗標翻回 `True`，分母自動長回來；
    #: 而「宣告會出等級卻始終不出等級」會被測試當場抓到（那才是 bug）。
    emits_level: bool = True
    no_level_reason: str = ""


# ══════════════════════════════════════════════════════════════════
# 註冊表 —— ETF 8 盞 + 個股 4 盞
# ══════════════════════════════════════════════════════════════════
#
# ⚠️ 門檻文字一律用 f-string 從 T.* 組出，**不得**寫死數字（§3.3）。
#    上游改門檻，這裡自動跟著改；不存在「規格表寫 1.5% 但實作用 2%」的漂移。
#
# ⚠️ **`source` 欄同一條規矩**（2026-08-26 補）。原本只有 `threshold_text` 被守，
#    理由是「門檻才是判燈用的」—— 但 `source` 裡的數字一樣會被使用者拿來對帳，
#    而且已經出過兩次事:`health_b` 寫「無風險利率視為 0」（實際 5.33%）、
#    `health_d` 寫「近 35 交易日」（實際 `days=10`,且回溯天數根本不進判燈）。
#    用「哪一種比較嚴重」排優先序、卻用「欄位名」劃守衛範圍，是兩把不一致的尺。
#    現行:`source` 的每個數字要嘛組自 SSOT 常數，要嘛在測試端登錄為
#    「記法」或「上游沒有 SSOT 的既知欠債」（見 `tests/test_station_specs.py`）。
#    **不要為了讓測試變綠而新造一個常數** —— 那是把 §3.3 的違憲藏起來。

STATION_SPECS: list[StationSpec] = [
    # ── ETF 健檢 A/B/C/D ──────────────────────────────────────────
    StationSpec(
        key=KEY_HEALTH_A, label="A 不吃本金", kind=T.KIND_ETF, group="health",
        unit="%", direction="low_bad",
        threshold_text="🔴 近一年總報酬 < 年化配息率（吃到本金）",
        source="ETF 5 年日線回推 365 天總報酬 vs TTM 配息 / 現價",
        why="配息看起來很香，但如果總報酬追不上配息率，領到的是自己的本金。",
    ),
    StationSpec(
        key=KEY_HEALTH_B, label="B 夏普", kind=T.KIND_ETF, group="health",
        unit="", direction="low_bad",
        threshold_text=f"🔴 Sharpe < {T.SHARPE_NEG_THRESHOLD:g}",
        # 2026-08-26:原文寫「5 年日報酬年化（無風險利率視為 0）」—— 兩件事都錯,
        # 而且是**會改變燈色**的錯（本盞門檻為 Sharpe < 0,rf 直接平移分子）:
        #   · 週期:實作走 `sharpe_weekly(weekly, ...)`,用**週**報酬 ×√52 年化,不是日報酬。
        #   · rf:實作注入即時 FEDFUNDS;注入失敗維持 SSOT fallback
        #     `ETF_SHARPE_RF_FALLBACK_PCT`,只有連取值本身都拋例外才退 0。
        #     也就是 production 的常態是 rf≈5% 而非 0 —— 畫面卻告訴使用者 rf=0,
        #     使用者會把一檔「rf=5.33% 下為負」的 ETF 讀成「連 0 都跑不贏」。
        # ⚠️ 只改敘述:`sharpe_weekly` 與 rf 注入鏈一字未動（文件修正,非行為變更）。
        source=(f"5 年日線轉週線，週報酬 ×√52 年化；無風險利率取即時 FEDFUNDS"
                f"（未注入時退 {ETF_SHARPE_RF_FALLBACK_PCT:g}%，連利率都取不到才退 0）"),
        why="承擔了波動卻沒換到超額報酬 —— 那不如放定存。",
    ),
    StationSpec(
        key=KEY_HEALTH_C, label="C 趨勢防守", kind=T.KIND_ETF, group="health",
        unit="", direction="categorical",
        threshold_text=f"🟡 週收 < {T.MA_QUARTER_WEEKS} 週季線**且**季線下彎",
        source="週 K（由日線衍生）",
        why="兩個條件同時成立才算轉弱 —— 只是跌破季線不夠，季線本身要開始往下。",
    ),
    StationSpec(
        key=KEY_HEALTH_D, label="D 折溢價", kind=T.KIND_ETF, group="health",
        unit="%", direction="high_bad",
        threshold_text=f"🟡 溢價 > {T.PREMIUM_ALERT_PCT:g}%",
        # 2026-08-26:原文寫「近 35 交易日 NAV 對照市價」—— 那個 35 是
        # `fetch_etf_nav_history` 的**預設值**,而本盞燈的呼叫端明確傳 `days=10`;
        # 更根本的是「回溯幾天」根本不進判燈 —— `calc_premium_discount` 只取
        # **最新一日**的淨值,與**同一日**的市價對照（跨日配對會產生假溢價,
        # 那正是 3 個守門員在擋的東西）。寫一個既不是實際值、又不影響判燈的數字,
        # 只會讓查門檻的人以為這盞燈在看一個月的區間。改成講它實際對照什麼。
        # ⚠️ 只改敘述:`calc_premium_discount` 與 `days=10` 一字未動。
        source="ETF 淨值取最新一日，與同一日市價對照（TWSE 官方折溢價 → 淨值歷史同日配對 → yfinance 依序備援）",
        why="溢價買進等於先付一筆看不見的手續費。個股沒有這個概念，故不適用。",
    ),
    # ── ETF 235 加碼引擎（三取一取最嚴重）──────────────────────────
    StationSpec(
        key=KEY_LIGHT235, label="235 加碼燈", kind=T.KIND_ETF, group="timing",
        unit="σ", direction="low_bad",
        # 2026-08-26:三段加碼的 −1σ / −2σ / −3σ 原為**寫死字面值**,違反本檔開頭
        # 自訂的「門檻文字一律用 f-string 從 T.* 組出」—— 上游改 Z_LIGHT* 這裡不會跟著動。
        # 改走 SSOT 後畫面字串**逐字不變**（Z_LIGHT1/2/3 現值 = -1/-2/-3）,純去漂移風險。
        # 負號寫死為「−」而數值取 abs():這三個常數依定義恆為負（下檔 σ 帶）,
        # 直接 :g 會輸出 ASCII "-1" 而非現行排版用的 U+2212「−1」。
        # 2026-08-26:加碼帶的符號由 `≤` 改為 `<` —— 實作是 `z < T.Z_LIGHT*`（嚴格小於）,
        # 邊界上那一點原本是假敘述。**改文字不改程式**,證據是程式沒錯:
        #   · `dividend_station_thresholds` 三個常數自己的註解就寫 `# z < -1σ → 燈一`;
        #   · 判燈當下印給使用者的理由字串是 `布林<-1σ`,同樣嚴格小於;
        #   · 同一段程式用 `z >= Z_LIGHT2` 當「布林未達 -2σ」的補集 —— 補集是 `>=`,
        #     反證主集是 `<`（同一刀切下去,兩邊不會都含邊界）;
        #   · 這句話的停利那半段本來就寫 `>` 且與程式一致 —— 前後兩半用兩套符號,
        #     比較像排版手滑,不像有意宣告「加碼帶含邊界」。
        # 反向（把程式改成 `<=`）會改變燈號行為:z 剛好等於 −1σ 時燈從不亮變成亮,
        # 屬行為變更,需 user 核准,不在「只改敘述」的範圍內。
        threshold_text=(
            f"{T.BOLL_PERIOD_WEEKS} 週布林 z < −{abs(T.Z_LIGHT1):g}σ / "
            f"−{abs(T.Z_LIGHT2):g}σ / −{abs(T.Z_LIGHT3):g}σ "
            f"三段加碼；z > +{T.Z_TAKE_PROFIT_PARTIAL:g}σ 分批停利、"
            f"> +{T.Z_TAKE_PROFIT_FORCE:g}σ 強制停利"
        ),
        # 2026-08-26:兩處修正。
        #   · `20` 原為寫死字面值,而它就是隔壁 threshold_text 已在用的
        #     `BOLL_PERIOD_WEEKS` —— 上游改週期,門檻欄會跟著動、來源欄不會,
        #     同一張卡會自己打自己。改走同一個 SSOT。
        #   · 「年線位置」把週線軸講窄了:週線軸實際比的是月線（燈一）/ 季線（燈二）/
        #     年線（燈三共伴條件）三條,只寫年線會讓使用者查不到「為什麼跌破月線就亮燈一」。
        source=(f"週 K {T.BOLL_PERIOD_WEEKS} 週布林 + VIX + 週收相對月線 / 季線 / 年線，"
                "三條件取最嚴重"),
        why="跌得越深、加碼越多。三個條件只要有一個觸發就算，取最嚴重那個。",
    ),
    # ── ETF 3-3-3 篩選（三個子項）─────────────────────────────────
    StationSpec(
        key=KEY_SCREEN_INCEPTION, label="3-3-3 ① 成立年數", kind=T.KIND_ETF,
        group="screen", unit="年", direction="low_bad",
        threshold_text=f"需 ≥ {T.MIN_INCEPTION_YEARS:g} 年",
        source="ETF 基本資料成立日",
        why="太年輕的 ETF 沒經歷過完整多空，過去表現參考價值有限。",
    ),
    StationSpec(
        key=KEY_SCREEN_RETURN, label="3-3-3 ② 三年報酬", kind=T.KIND_ETF,
        group="screen", unit="%", direction="low_bad",
        # 2026-08-26:原文門檻寫「需為正報酬」、why 寫「三年還是負的」—— 兩句都把門檻
        # **講寬了**。實作是 `ann_return_3y_pct >= MIN_ANN_RETURN_3Y_PCT` 或
        # `cum_return_3y_pct >= MIN_CUM_RETURN_3Y_PCT`（達一即可）,不是「> 0」。
        # 一檔三年年化 +5% 是正報酬、照舊文案該過,實際判 ❌ —— 使用者查門檻欄
        # 會以為程式算錯（§1:錯的門檻比沒有門檻更危險）。
        # ⚠️ 只改敘述:`screen_333` 一字未動（文件修正,非行為變更）。
        threshold_text=(f"需三年年化 ≥ {T.MIN_ANN_RETURN_3Y_PCT:g}%，"
                        f"或三年累積 ≥ {T.MIN_CUM_RETURN_3Y_PCT:g}%（兩者達一即可）"),
        source="ETF 5 年日線回推 3 年",
        why=("光是沒虧不算過關 —— 三年年化跑不到這個水準，"
             "代表它長期就是跟不上，不是短期回檔的問題。"),
    ),
    StationSpec(
        key=KEY_SCREEN_PEER, label="3-3-3 ③ 同儕排名", kind=T.KIND_ETF,
        group="screen", unit="", direction="low_bad",
        threshold_text=(
            f"需 {'/'.join(f'{m}M' for m in T.PEER_WINDOWS_MONTHS)} "
            f"三個時間框**皆**落在同類前 1/{round(1 / T.PEER_TOP_FRACTION)}"
        ),
        source=f"同類 ETF 排名（同類少於 {T.PEER_MIN_GROUP_SIZE} 檔時不計算）",
        why="三個時間框都要贏，避免只是剛好某一段跑得好。",
        # ⚠️ 這不是「未接線」——2026-08-25 查證確認實作已接
        # `compute_etf_peer_ranking`（service 層），只是 L3 的 docstring 還停在
        # 「Phase 2 未接」的舊文案、與實作漂移了。真正的問題是：同類不足
        # `PEER_MIN_GROUP_SIZE` 檔時回 None，而畫面上那個「❔ 待資料」跟
        # 「整檔抓取失敗」長得一模一樣 —— 那是揭露問題，由本檔的四態解決。
    ),
    # ── 個股 4 盞 ─────────────────────────────────────────────────
    StationSpec(
        key=KEY_STOCK_HEALTH, label="財報體檢", kind=T.KIND_STOCK, group="stock",
        unit="", direction="categorical",
        # 2026-08-25(B3):這盞燈開始出自己的等級後，門檻文字必須講得出
        # 「🟢/🟡/🔴 各是哪些評等」——原文只講得出「哪些列入汰換候選」，
        # 使用者看到 🟡 會查不到它代表什麼。三段全部組自既有 SSOT（§3.3 零寫死）：
        # KEEP/WATCH 走 `unified_verdict_thresholds`（`fundamental_grade_to_state`
        # 用的就是這兩個），CUT 走 `STOCK_SWAP_GRADES`（同一份汰換候選名單）。
        threshold_text=(
            f"🟢 {'/'.join(UV.FUNDAMENTAL_KEEP_GRADES)}"
            f"　🟡 {'/'.join(UV.FUNDAMENTAL_WATCH_GRADES)}"
            f"　🔴 {'/'.join(T.STOCK_SWAP_GRADES)}（列入汰換候選）"
        ),
        source="財報體檢引擎（季報）",
        why="個股不像 ETF 有一籃子分散，體質壞掉就是壞掉。",
    ),
    StationSpec(
        key=KEY_STOCK_TREND, label="財報趨勢", kind=T.KIND_STOCK, group="stock",
        unit="", direction="categorical",
        # 2026-08-25(B3):改寫成「這盞燈的等級怎麼來的」。原文列的
        # 「盈轉虧 / 轉機」是 `diff_fin_health` 的**另外兩個旗標**，它們餵的是
        # 「汰換建議」那盞燈，不是本盞的等級 —— 門檻欄寫別盞燈的門檻 = 假敘述(§1)。
        threshold_text=(
            "兩季逐項比評等：🟢 變好多於變差　🟡 有好有壞　🔴 變差多於變好"
            "　⚪ 每一項都沒變"
            "（另有「本業盈轉虧 / 虧轉盈」旗標，那兩個餵的是「汰換建議」那盞燈）"
        ),
        source="本季 vs 上一季財報",
        why="體檢分數是靜態的，趨勢告訴你它正在變好還是變壞。",
        discriminative=False,
        degraded_reason=(
            "這格只比較**最近兩季**，看不出趨勢。同一份季度快照其實有 6 季"
            "（114Q1 起）可以算斜率，但戰情室目前沒接上去 —— 所以「逐季惡化」"
            "這個說法在這裡其實只有一季的根據。該怎麼看：把它當「上季到這季有沒有"
            "轉折」，真要看趨勢請到 🏆 個股組合的「📊 財報趨勢×轉機」區塊。"
        ),
    ),
    StationSpec(
        key=KEY_STOCK_KD, label="KD 指標", kind=T.KIND_STOCK, group="stock",
        unit="", direction="categorical",
        # 2026-08-26:原文寫「高檔鈍化 / 黃金交叉 / 死亡交叉」—— 把**兩組不同的值**
        # 混成一列,而且兩組都沒列全:
        #   · 鈍化 / 背離（`analyze_kd_state` 的 `label`）實際有四種,可並列,
        #     原文只列了「高檔鈍化」,漏掉低檔鈍化 / 頂背離 / 底背離 ——
        #     使用者在畫面上看到「頂背離」,回頭查門檻欄卻查無此項。
        #   · 黃金 / 死亡交叉（`kd_cross_state` 的 `cross`）根本**不在這一欄的值裡**:
        #     這盞燈的「值」印的是 `KD明細`（K/D 數字 + label）,交叉印在下方
        #     「其他明細」的「KD交叉」。把它列在這裡等於指著一個不在這裡的東西。
        # ⚠️ 只改敘述:`analyze_kd_state` / `kd_cross_state` 一字未動。
        # ⚠️ 刻意不寫數字門檻（K 連 N 日 ≥/≤ 某值、背離回看 N 日）:那幾個常數住在
        #    `shared/signal_thresholds.py`,本檔目前只 import `T` / `UV`,為了幾個
        #    數字新增 import 已超出「只改敘述字串」的範圍 —— 要加另案。
        threshold_text=(
            "鈍化 / 背離（可同時成立，畫面以「／」並列）："
            "高檔鈍化 · 低檔鈍化 · 頂背離 · 底背離；皆不成立 → 「無」。"
            "這盞燈只描述狀態，不判 🟢🟡🔴。"
            "（黃金交叉 / 死亡交叉是**另一組**值 —— K、D 相鄰兩日的交叉，"
            "不在這一欄，印在下方「其他明細」的「KD交叉」）"
        ),
        source="個股 360 日 OHLC",
        why="短線進出場的參考，不決定要不要續抱。",
        # 2026-08-26 user 裁示：把「結構上永遠不出等級」視同不適用、移出
        # 「給得出判定」的分母（個股分母 4 → 3）。
        # 為什麼非移不可：只要組合裡有任何一檔個股，這盞燈就讓那一列永遠不可能
        # 「每一盞都給得出判定」—— 巡航那句話因此**永遠印不出來**，變成死碼。
        # 一個永遠不會成立的 gate，跟沒有 gate 一樣沒有防護力，卻讓人以為有。
        # ⚠️ 移出的是**分母**，不是畫面：這盞燈照樣畫在燈格牆上、照樣可以點開看
        # K/D 值與鈍化／背離。它「在看」，只是不「給判定」。
        emits_level=False,
        # ⚠️ 這段話由明細面板**只看旗標、不看四態**印出來（面板端有對應註解）——
        # 也就是說它會在 live / degraded / missing / unwired **四種狀態下都出現**。
        # 故全段**不得**有任何「現在如何」的事實斷言（例如「K、D 值都抓得到」
        # 「把 K、D 數字當短線參考」）：那種句子只有在有值時才成立，缺資料那列
        # （`assess_stock(kd=None)` → 四態 missing 且沒有缺值原因可印，畫面上
        # 唯一的解釋就是這一段）與整檔抓取失敗那列（每盞燈都 missing）讀到的
        # 就是一句假話 —— 正是 §1 要擋的東西。
        # 現行寫法一律用**條件句／反事實句**（「就算…也…」）描述**結構事實**，
        # 因此四種狀態下都為真；「這輪到底有沒有抓到」交給它上面那行「狀態」
        # 與下面的缺值原因講，本段不重複、也不否認。
        no_level_reason=(
            "這盞燈**還沒有判定規則** —— 就算 K、D 都抓得到、鈍化／背離也照印，"
            "還是從來沒有人定義過「幾點算 🟢、幾點算 🔴」，所以它不會出等級。"
            "這**不是**「這類持股不適用」（KD 對個股完全適用），缺的是規則本身。"
            "這也與「這輪有沒有抓到」是**兩件不同的事**（那件事看上面那行「狀態」）："
            "抓到了照樣沒有等級，重跑一百次也一樣不會有等級。"
            "該怎麼看：有 K、D 數字時把它當短線參考自己判讀，不要等它變色；"
            "要不要續抱看上面的財報體檢與汰換建議。"
            "另外，因為它結構上不出等級，「幾盞給得出判定」那個分母不把它算進去 ——"
            "算進去會讓每一檔個股都永遠差一盞，那個數字就再也不會滿。"
        ),
    ),
    StationSpec(
        key=KEY_STOCK_SWAP, label="汰換建議", kind=T.KIND_STOCK, group="stock",
        unit="", direction="categorical",
        threshold_text="🔴 換出 / 🟡 留意 / 🟢 續抱",
        # 2026-08-26:原文寫「財報體檢 + 趨勢 + KD 匯總」—— 與同一張卡下方的 `why`
        # （「它自己是一條獨立的判定，不是把上面三盞燈取最嚴重的那一盞」）**正面矛盾**。
        # 明細面板依序印「值 / 門檻 / 來源 / … / why」,兩句相隔兩個元素,使用者一眼
        # 就看得到同一張卡自己打自己。上一輪改了 `why` 卻沒改 `source`,謊只搬了家。
        # 新文字照 `assess_stock` 的階梯如實寫「吃什麼、各自扮什麼角色」,
        # 並避開「匯總 / 取最嚴重」這種會讓人以為它是彙總燈的字眼。
        source="財報體檢評等（主判）· 本業盈轉虧旗標（提前預警）· KD 短線狀態（調整急迫度）",
        # 2026-08-26:原文寫「上面三盞燈的結論。這是彙總，不是第四個獨立判斷」——
        # 與實作不符。`assess_stock` 裡的 `swap_level` 是一條**獨立的 if/elif 階梯**
        # （財報 grade 為主 · `is_breakdown` 提前預警 · KD 修飾急迫度），
        # 從來不是「把三盞燈取最嚴重的那一盞」。
        # B3 讓財報體檢 / 財報趨勢各自出等級之後，同一列就看得到「體檢 🔴 + 汰換 🟡」
        # （財報 C + KD 轉強）——照舊文案讀就是矛盾，使用者會當成 bug 回報，
        # 所以改成講它**實際的**判法，並明講它本來就可能與成分燈不同色。
        # ⚠️ 只改敘述:`swap_level` 一字未動（本次為文件修正，非行為變更）。
        why=("它自己是一條獨立的判定，不是把上面三盞燈取最嚴重的那一盞。"
             "以財報體檢的評等為主，本業由盈轉虧當提前預警，KD 只調整急迫度、"
             "不會把「換出」講成「續抱」。所以同一列出現「體檢 🔴、汰換 🟡」"
             "（體質不合格，但短線 KD 剛轉強 → 先分批換、還不急著全出），"
             "或「體檢 🟢、汰換 🟡」（財報好，但本業盈轉虧、或 KD 短線轉弱），都是正常的 —— "
             "兩盞燈各講各的，不是哪裡算錯了。"),
    ),
]

#: `key` → spec 快查表。
SPECS_BY_KEY: dict[str, StationSpec] = {s.key: s for s in STATION_SPECS}


def specs_for(kind: str) -> list[StationSpec]:
    """取某一類持股適用的燈。`kind` ∈ {T.KIND_ETF, T.KIND_STOCK}。

    `kind="both"` 的 spec 兩邊都回。ETF 8 盞、個股 4 盞（實測釘在測試裡）。
    """
    return [s for s in STATION_SPECS if s.kind in (kind, "both")]


# ══════════════════════════════════════════════════════════════════
# 四態
# ══════════════════════════════════════════════════════════════════

STATE_LIVE = "live"
STATE_DEGRADED = "degraded"
STATE_MISSING = "missing"
STATE_UNWIRED = "unwired"

#: 缺值原因。與 `shared/macro_buckets.py` 的 `MISSING_*` 同精神：
#: 處置方式不同的缺值必須分開，混在一起等於要使用者自己猜。
MISS_NO_INPUT = "no_input"          #: 該項的輸入沒抓到（如缺配息率）
MISS_FETCH_FAILED = "fetch_failed"  #: 整檔抓取失敗
MISS_NOT_ENOUGH = "not_enough"      #: 有資料但不足以計算（如週數 < 20）
#: 這盞燈對這一類持股**結構上不適用**（不是壞掉、也不是這輪沒抓到）。
#: 掛上它的地方（2026-08-26 起兩處，原文寫「唯一」已不成立，故據實補列）：
#:   1. `dividend_station.assess_holding` 的 `_is_etf=False` 分支（折溢價 + 3-3-3
#:      三項共 4 盞）—— 但那條分支 production 走不到（個股走 `assess_stock`）。
#:   2. `dividend_station_service` 的**個股列 / 個股抓取失敗列**的週線走勢圖原料
#:      （`_weekly_series` 鍵）—— 個股列從頭到尾沒有週K 序列，那張圖結構上不存在。
#:      這一處**是 production 會走到的**。
#: ⚠️ 2026-08-26 更正:原文的舉例是「如個股沒有折溢價」—— 那個例子**描述不到任何
#: 實際會發生的情形**,個股走的是 `assess_stock`,不經過 `assess_holding`。
#: 沿用該例的畫面文案已在同批拿掉（`render.station_cards` 兩處 docstring 記著
#: 分析過程）。這裡保留常數語意與那條分支的指路,但不再拿一個走不到的情形當定義。
MISS_NOT_APPLICABLE = "n/a"
#: 上游**給了值，但值不在約定的形態裡**（如財報評等回了不在分級表內的字串）。
#: 2026-08-25 新增。為什麼上面四個都不能用：前四個講的都是「沒有值」，
#: 處置是等、是重跑、是不用管；這一個是**有值但值不對** —— 那是上下游契約破了，
#: 重跑一百次也一樣，要改的是程式。把它併進 `MISS_NO_INPUT` 會讓一個
#: **程式 bug 訊號**被畫成「來源這輪失敗，可以重跑一次」而永遠沒人去修。
MISS_CONTRACT_DRIFT = "contract_drift"
#: 輸入齊、值也合法，但**這段期間完全沒有變異**（std≈0）→ 需要「離散程度」的
#: 統計量（布林位階 z 的分母）在數學上沒有定義。
#: 2026-08-27 新增。為什麼上面五個都不能用（逐一比對過，不是嫌它們不夠精準）：
#:   - `MISS_NO_INPUT` 說「可以重跑一次」—— **重跑一百次 std 還是 0**，是**錯的指引**；
#:     而且輸入其實抓到了（週K 一筆不缺），連前提都不成立。
#:   - `MISS_NOT_ENOUGH` 說「筆數不夠，等時間累積」—— 筆數是**夠的**（≥ 布林視窗）。
#:     等的是「它開始動」，不是「它變長」，兩者該做的事不同：一檔上市十年、
#:     這段期間平盤的 ETF，再等一年長度也不會是問題；而它可能永遠不會動（已停牌）。
#:   - `MISS_FETCH_FAILED` 會叫人去看該列的錯誤訊息 —— 沒有錯誤，其他燈都正常亮。
#:   - `MISS_NOT_APPLICABLE` 說「這類持股結構上不適用」—— ETF 結構上完全適用布林，
#:     只是**這一段期間**算不出來，下一段有波動就會恢復。
#:   - `MISS_CONTRACT_DRIFT` 會叫人去改程式 —— 值完全合法，程式沒 bug。
#: 掛載點（2026-08-27 起 **一處**）：`dividend_station_service._weekly_series_payload`
#: 的 `_line_miss` —— 週數夠、整條 z 卻無有限值，且週收本身零波動。
#: ⚠️ `dividend_station.light_235` 的「三軸全不可用 → `MISS_NO_INPUT`」**刻意沒改**：
#: 三軸同時掛掉時多半真的是 VIX + 週線都沒抓到，那裡的 `MISS_NO_INPUT` 是對的;
#: 要逐軸給原因得先讓 `Light235.miss_reason` 從單一字串變成 `dict[軸, 原因]`。
MISS_NO_VARIATION = "no_variation"
#: 夏普的**無風險利率不是即時值**（FRED/FEDFUNDS 注入失敗 → etf_calc 維持政策常數 fallback，
#: 或取利率例外退 rf=0）→ 健檢 B 的 Sharpe < 0 門檻是拿「非當期觀測」的 rf 算的，不得冒充即時判定。
#: 2026-12-10 新增（客戶 Gate：GPT #1199 c7582809812 Q25；AI2 核可 A–F）。為什麼既有原因都不能用：
#:   - `MISS_NOT_ENOUGH`「等時間累積」—— 週數是夠的、Sharpe 算得出來，等再久也不會因此好；
#:   - `MISS_NO_INPUT`「可以重跑一次」—— 它指「該燈的輸入沒抓到」，這裡 Sharpe 的輸入（週K）齊全，
#:     缺的是**外部參數的即時性**；
#:   - 其餘（抓取失敗／契約漂移／零波動／不適用）語意皆不符。
#: 判定來源是 `fetch_metrics` 的**來源旗標**（注入成功與否），⛔ 不得以「rf 值 == 5.33」推斷。
MISS_RF_NOT_LIVE = "rf_not_live"
#: Q27（客戶 Gate：GPT #1199 c7585434902 (ii)）：rf **未證適用**於該標的夏普 —— 即使 rf 是即時值，
#: 缺「同幣別／期間／年化口徑」證據（例：USD FEDFUNDS 評 TWD ETF）→ 健檢 B 未評，⛔ 不當 0／安全／中性。
#: 判定在 L0 `shared/rf_provenance.rf_unproven_reason`（fail-closed）。與 `MISS_NOT_APPLICABLE`
#: （「這類持股不適用這盞燈」）不同：那是標的類型不適用；這裡是**外部參數**缺適用證據。
MISS_RF_NOT_APPLICABLE = "rf_not_applicable"
#: 「健檢 B 因無風險利率（非即時／未證適用）而未評」的缺值原因集合（行動閘、換入閘、揭露共用，單一來源）。
RF_UNRATED_MISS: frozenset[str] = frozenset({MISS_RF_NOT_LIVE, MISS_RF_NOT_APPLICABLE})

#: 缺值原因 → 給使用者的「該怎麼辦」。畫面直接印這句。
MISS_TEXT: dict[str, str] = {
    MISS_NO_INPUT: "這盞燈需要的數字沒抓到 —— 通常是上游來源這輪失敗，可以重跑一次。",
    MISS_FETCH_FAILED: "這一檔整批抓取失敗 —— 看該列的錯誤訊息，多半是代號或來源問題。",
    MISS_NOT_ENOUGH: "資料筆數不夠算 —— 新上市或剛納入的標的會這樣，等時間累積。",
    MISS_NOT_APPLICABLE: "這類持股不適用這盞燈（不是壞掉）。",
    MISS_CONTRACT_DRIFT: "上游給的值不在約定的形態裡（不是沒資料，是資料長得不對）"
                         "—— 重跑不會好，這是程式要修的訊號，請回報。",
    MISS_NO_VARIATION: "這段期間價格完全沒有波動（標準差為 0）—— 這盞燈量的是"
                       "「離開平均多遠」，分母是 0 就沒有答案。"
                       "不是抓取失敗，重跑不會改變；多半是停牌或極低流動性，"
                       "等它開始有價格變動才算得出來。",
    MISS_RF_NOT_LIVE: "夏普用的無風險利率是預設值、不是即時資料 —— 這項健檢暫不評等，"
                      "不會據此判紅燈汰弱；即時利率取得後才會恢復評等。",
    MISS_RF_NOT_APPLICABLE: "夏普用的無風險利率未證明適用於這檔（幣別／期間／年化口徑缺證）—— "
                            "這項健檢暫不評等，不會據此判汰弱或加碼；有合格的同幣別利率才會恢復評等。",
}

#: 健檢 B 在 `MISS_RF_NOT_LIVE` 時的燈內說明（⚪）。**待本人 Copy Gate**（暫用 GPT 候選字樣）。
RF_NOT_LIVE_B_TEXT = "B 無風險利率非即時，這項健檢暫不評等"
#: LINE／摘要的揭露行（有持有列 B 因此不評等時才出現）。**待本人 Copy Gate**。
RF_NOT_LIVE_NOTE_TEXT = "夏普健檢（B）暫不評等：無風險利率非即時或未證適用（幣別／期間／年化口徑缺證），未據此判汰弱、加碼或換入"
#: 健檢 B 在 `MISS_RF_NOT_APPLICABLE` 時的燈內說明（⚪）。**待本人 Copy Gate**。
RF_NOT_APPLICABLE_B_TEXT = "B 無風險利率未證適用（幣別／期間／年化口徑缺證），這項健檢暫不評等"
#: 235 加碼被「B 未評」擋下時的揭露行。**待本人 Copy Gate**。
RF_ADD_WITHHELD_TEXT = "加碼訊號暫緩：夏普健檢（B）因無風險利率未證適用而未評，不據此加碼"

#: 「誰比較根本」的排序：**同一盞燈同時有多個缺值原因時，取排在前面的那個**。
#:
#: 為什麼需要這個而不是各處自己挑一個：把「哪個原因該勝出」寫死在各個判燈函式裡，
#: 等於同一個問題有 N 份答案，而且彼此不知道對方存在（健檢 A 兩因、組表四盞燈彙總、
#: 3-3-3 三子項 —— 現況就是三個地方各挑各的）。排序理由是**解釋力涵蓋範圍**：
#:   1. 整檔抓取失敗 → 其他項不可能算得出來，它解釋了全部
#:   2. 契約漂移     → 有值但值不對，是程式 bug，優先於任何「等一等就好」
#:   3. 資料不足     → 結構性、等時間累積會好
#:   4. 整段零波動   → 資料齊、但這一段的統計量沒有定義（2026-08-27 插入）
#:   5. 該項沒抓到   → 單項的、重跑可能就好
#:   6. 不適用       → 根本不是問題，只有在**全部**都不適用時才該勝出
#:
#: 第 4 位為什麼在「資料不足」之後、「沒抓到」之前（沿用本表自己的「解釋力涵蓋
#: 範圍」標準）：歷史長度不足時**整條線都不存在**（涵蓋面大，該讓它贏）；
#: 而「整段沒動」解釋的是**單一統計量算不出來**，比「整檔某一項沒抓到」具體。
#: ⚠️ 這個順序**只影響「同一盞燈同時有多個原因時印哪一句」，不影響判燈**。
MISS_PRIORITY: tuple[str, ...] = (
    MISS_FETCH_FAILED,
    MISS_CONTRACT_DRIFT,
    MISS_NOT_ENOUGH,
    MISS_NO_VARIATION,
    MISS_RF_NOT_LIVE,
    MISS_RF_NOT_APPLICABLE,
    MISS_NO_INPUT,
    MISS_NOT_APPLICABLE,
)


def most_fundamental_miss(reasons) -> str:
    """多個缺值原因 → 取最根本的那個（依 `MISS_PRIORITY`）。全空 → 回 `""`。

    §1：這裡**不發明**新原因、也不合併成「多項缺失」這種等於沒講的字眼；
    只從實際發生過的原因裡挑一個最能解釋現況的，其餘由呼叫端保留明細。
    未登錄的原因字串一律排在最後（不認得的東西不該贏過認得的）。
    """
    _seen = [r for r in (reasons or ()) if r]
    if not _seen:
        return ""
    return min(_seen, key=lambda r: (MISS_PRIORITY.index(r)
                                     if r in MISS_PRIORITY else len(MISS_PRIORITY)))


def classify_state(spec: StationSpec, *, has_value: bool,
                   reason: str | None = None) -> str:
    """決定一盞燈的四態。**不判燈**，只判「這盞燈可不可信」。

    順序有意義（下列即**程式碼的實際順序**；程式碼是 SSOT，文件對齊程式碼）：
      1. `wired=False`          → 永遠 unwired（就算硬塞值進來也一樣）
      2. 沒值                    → missing
      3. `discriminative=False` → degraded（**有值、燈照亮**，只是別照門檻讀）
      4. 其餘                    → live

    為什麼 missing 必須排在 degraded 前面（**勿再對調**）
    ────────────────────────────────────────────────
    degraded 的語意是「**有值**，但門檻失準，別照門檻讀」—— 它本身就預設
    「有東西可讀」。當一個值都沒有時，「門檻準不準」是個沒有意義的問題：
    先判 degraded 會讓畫面對著空資料說「門檻已失準」，使用者讀成「有值，
    只是別太當真」，而事實是**根本沒有值**。「沒值」比「門檻失準」更根本，
    故先判（§1：錯的敘述比沒有敘述更危險）。

    ⚠️ 2026-08-25 更正本 docstring：原文把第 2、3 步寫反（列成
       discriminative → missing），而開頭又寫著「順序有意義」——
       **把順序寫反的文件比沒有文件更糟**。現行行為已有測試釘住
       （`tests/test_station_specs.py` 的 `classify_state` 四態 +
       `tests/test_station_light_cells.py::test_no_value_beats_not_discriminative`
       —— 後者釘的正是 `stock_trend` 沒趨勢資料時是 missing 而非 degraded）。
       這次改的是**文件**，程式碼一行未動；若日後真要換順序，
       先改測試並在 PR 說明為什麼，不要「順手把 docstring 改回去」。
    """
    if not spec.wired:
        return STATE_UNWIRED
    if not has_value:
        return STATE_MISSING
    if not spec.discriminative:
        return STATE_DEGRADED
    return STATE_LIVE


#: 四態的畫面表示。**刻意不用 ⚪** —— 戰情室現行把
#: 「一切正常（⚪ 巡航）」「該項缺資料」「整檔抓取失敗」三種意思
#: 全部畫成 ⚪，使用者無從分辨。這裡給四態各自獨立的符號，
#: 並把 ⚪ 留給「巡航＝正常」那個既有語意（user 2026-08-25 拍板拆開）。
STATE_META: dict[str, tuple[str, str]] = {
    STATE_LIVE: ("運作中", "🟢"),
    STATE_DEGRADED: ("門檻已失準", "🟠"),
    STATE_MISSING: ("無資料", "▨"),
    STATE_UNWIRED: ("未接線", "⛔"),
}


# ══════════════════════════════════════════════════════════════════
# 批 Z49：數值資料異常（NaN／±inf／無法轉成數字）
# ══════════════════════════════════════════════════════════════════
#: 客戶 2026-10-13 裁示 B（逐字，⛔ 一字不改、⛔ 不另寫其他說明）：數值資料異常時
#: 該卡停止計算、不下結論，說明一律用這一句；`{item}` 填最直接的資料名稱。
#: ⚠️ 與 `MISS_*` **不是同一件事**：`MISS_*` 講「沒有值」（缺、不足、不適用），本句講
#:    「**有值、但值不是有效數字**」。故不登記成 `MISS_*`（`MISS_TEXT` 是逐原因一句、
#:    不帶項目名，且排序表 `MISS_PRIORITY` 的「解釋力涵蓋範圍」準則套不上「值壞了」）。
INVALID_DATA_TEXT: str = "{item}資料異常，無法計算，不下結論。"

#: 持股列三個輸入的項目名（＝ `INVALID_DATA_TEXT` 的 `{item}`，也是 L3 標記的值）。
ITEM_LOTS: str = "張數"
ITEM_AVG_PRICE: str = "均價"
ITEM_PRICE: str = "現價"

#: L3 `dividend_station_service.build_station_rows` 在**持股列**上標「哪幾個輸入是異常值」
#: 的非顯示欄（底線開頭，同 `_detail` / `_lights` 慣例，不進表格）。值 ＝ 上面三個項目名
#: 的 tuple（固定依 張數 → 均價 → 現價 排序）。⚠️ **只有異常時才有這一鍵** —— 正常列
#: 與修前逐鍵相同（下游 `dict` 比對、鍵清單守衛都不受影響）。
KEY_INVALID_INPUTS: str = "_invalid_inputs"

#: 批 Z50：L3 `dividend_station_service.row_from_assessment` 在 **ETF 列**上標「哪幾盞燈因
#: 資料異常而不判定」的非顯示欄（值 ＝ L2 `HoldingAssessment.invalid_keys`，規格表 key 的 tuple）。
#: ⚠️ **只有異常時才有這一鍵**（正常列與修前逐鍵相同）。下游要下**正面結論**（例：換入建議）
#: 前必須排除帶這一鍵的列 —— 整列 `健檢` 把 ⚪ 排最低，一盞異常加三盞 🟢 仍顯示 🟢。
KEY_INVALID_LIGHTS: str = "_invalid_lights"

#: 批 Z51：與 `KEY_INVALID_LIGHTS` 同時出現（**只有異常時才有**）的非顯示欄 ——
#: `((項目, 客戶句), …)`，項目沿用戰情表既有名稱（「健檢A」～「健檢D」「3-3-3」「235」），
#: 客戶句即 L2 該盞燈不判定時的說明（`INVALID_DATA_TEXT` 組成）。供 ⑦ AI 輸入列出
#: 「資料異常未判」的事實（L3 `build_station_digest` → `build_summary_prompt`），⛔ 不解析 `_detail`。
KEY_INVALID_TEXTS: str = "_invalid_texts"


def invalid_data_text(item: str) -> str:
    """`INVALID_DATA_TEXT` 填入項目名。"""
    return INVALID_DATA_TEXT.format(item=item)


def is_invalid_number(value) -> bool:
    """這個值是不是「**有給、但不是有效數字**」（批 Z49）。

    - `None`／空字串（含只有空白）→ `False`：那是**缺值**，由各呼叫端既有的缺值規則處理。
    - 轉不成 `float`（如 `"abc"`、`object()`）→ `True`。
    - NaN／+inf／-inf → `True`。
    - 其餘（有限數，含 0 與負數）→ `False`：0／負數照各呼叫端既有規則處理，本函式不管。
    """
    import math     # 區域 import：不在檔頭加行，免得他處引用的 `station_specs.py:<行號>` 漂移

    if value is None or (isinstance(value, str) and not value.strip()):
        return False
    try:
        _f = float(value)
    except (TypeError, ValueError, OverflowError):
        return True
    return not math.isfinite(_f)


# ══════════════════════════════════════════════════════════════════════
# XV-H1-EXT（客戶 2026-10-28 裁示 A）：missing ≠ HOLD；unavailable ≠ safe
# ══════════════════════════════════════════════════════════════════════
#: 缺資料標的的建議動作句。取代「⚪ 巡航：維持定期定額」「🟢 續抱：…」這類**持有結論**
#: —— 資料不足時不得以「續抱」當缺資料的替代結論。有充分資料的列一字不動。
INSUFFICIENT_ACTION_TEXT: str = "⬜ 資料不足／無法判定"

#: L3 `build_station_rows` 在列上標「這列為什麼資料不足」的非顯示欄（同 `_detail` 慣例）。
#: 值 ＝ 下列原因常數的 tuple。⚠️ **只有資料不足時才有這一鍵** —— 資料完整的列逐鍵不變。
KEY_INSUFFICIENT: str = "_insufficient"
#: 該列**每一盞燈都判不出**（ETF：健檢四燈皆 ⚪ 且 235 落在巡航；個股：汰換燈 ⚪）。
INSUFF_ALL_UNJUDGED: str = "all_lights_unjudged"
#: 持有列缺現價（含現價資料異常被排除）。
INSUFF_NO_PRICE: str = "no_price"
#: QA 回修 #7：持有列缺現價、但**結論可證明**（🔴 汰弱／加碼／停利／🟡 留意，建議動作未被換成 ⬜）
#: 的非顯示欄。⚠️ 這種列**不進** `KEY_INSUFFICIENT`（不得被列成「無法判定」），只另列事實句
#: 「缺現價（結論不受影響）」。只有成立時才有這一鍵。
KEY_PRICE_MISSING_KEPT: str = "_price_missing_kept"
#: 上一鍵的事實句（⑦ prompt／LINE 共用）。
PRICE_MISSING_KEPT_TEXT: str = "缺現價（結論不受影響）"
#: 複驗 C MINOR-2：衛星（個股）缺現價時停利（損益%）判不了 ⇒「結論不受影響」不成立，改用這一句。
PRICE_MISSING_KEPT_SAT_TEXT: str = "缺現價（停利無法判定，其餘結論不受影響）"
#: 原因 → 給 ⑦ AI prompt／LINE 的事實短句（只講事實，不給結論）。
INSUFF_REASON_TEXT: dict = {
    INSUFF_ALL_UNJUDGED: "燈號全部判不出",
    INSUFF_NO_PRICE: "缺現價",
}

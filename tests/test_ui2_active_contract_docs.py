"""New UI2 Active Presentation Contract — docs-consistency 守衛（DEC-128，客戶 2026-11-03 (13)）。

為什麼有這個檔
    客戶 (13) 第 10 點：「只允許一套 Active SSOT … 不得要求新 session 自己猜『哪一段比較新』」。
    這個檔把「單一現行有效讀法」機械化——
      (i)   Active Contract 單一入口文件存在，頂端宣告「現行唯一有效、衝突時以本文件與 DEC-128 為準」；
      (ii)  DEC-128 存在、客戶原文 15 點完整在 fence 內、取代範圍 S21～S35 與 PROVISIONAL 標示在；
      (iii) 被取代的主要文件含 `SUPERSEDED / HISTORICAL — NOT ACTIVE` 橫幅並指向 DEC-128 與 Active Contract；
      (iv)  append-only：舊 DEC／舊條文的關鍵原句仍在（沒有人偷改歷史），且 10 個被部分取代的 DEC 條頭都有 📌；
      (v)   仍斷言舊 presentation 的測試登記在 `PENDING_UI_CORRECTION_TESTS`（後續 UI correction 批的待改清單；
            這些測試**照常執行、不得 xfail／skip**）。

⛔ 本檔不碰任何 `src/`、不改任何既有測試的斷言；純讀 docs。
⛔ 本檔不是「UI 已改好」的證明——現行 Preview 仍有舊 L2／L3（implementation deviation，BACKLOG NUI2-TESTS-PENDING-UI-CORRECTION）。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ACTIVE_REL = "docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md"
ACTIVE_NAME = "NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md"
BANNER = "SUPERSEDED / HISTORICAL — NOT ACTIVE"


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


#: DEC-173 Q1（2026-11-12）：`docs/HANDOFF.md` 歷史段逐字搬入此分冊；Safe Handoff 錨點段在分冊內。
HANDOFF_HISTORY_REL = "docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md"


#: STK-MEM-DEDUP（2026-12-06）：`docs/PROJECT_STATE.md` 指定歷史段逐字搬入此分冊（取代制；主檔留索引）。
STATE_HISTORY_REL = "docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md"


def _state_chain() -> str:
    """PROJECT_STATE 串接鏈＝歷史分冊（較早）＋主檔（現行）；§63／§64 錨點段已搬入分冊（逐字）。"""
    return _read(STATE_HISTORY_REL) + _read("docs/PROJECT_STATE.md")


def _handoff_chain() -> str:
    """HANDOFF 交接鏈＝歷史分冊（較早）＋主檔（現行，含檔尾最新接手段），依時序串接。

    DEC-173 Q1 前讀的是主檔單檔；搬移後錨點在分冊，故改讀串接鏈——「錨點段起至鏈尾」的斷言語意由
    「主檔最末」變為「歷史鏈中、且其後內容（含主檔現行段）」。
    """
    return _read(HANDOFF_HISTORY_REL) + _read("docs/HANDOFF.md")


_HANDOFF_ANCHOR_PREFIX = "Safe Handoff（"


def _block_of(chain: str, key: str) -> str:
    """依錨點鍵取該 Safe Handoff 段：鍵最末一次出現處起，至下一個 `Safe Handoff（` 錨點或鏈尾。

    W-GUARD-SSOT-9C A9：原斷言取「錨點至鏈尾」（含其後各段，位置耦合）；改為只看該錨點自己的段落，語意更嚴；
    錨點不存在時 `rindex` 直接 ValueError（不放寬）。
    """
    i = chain.rindex(key)
    j = chain.find(_HANDOFF_ANCHOR_PREFIX, i + len(key))
    return chain[i:] if j == -1 else chain[i:j]


def _handoff_block(key: str) -> str:
    return _block_of(_handoff_chain(), key)


def test_handoff_block_helper_negative_controls():
    """負控：helper 必須能區分「內容在本段」與「內容只在別段」，且缺錨點會報錯。"""
    chain = "Safe Handoff（A）甲乙 Safe Handoff（B）丙丁"
    assert "甲" in _block_of(chain, "Safe Handoff（A）") and "丙" not in _block_of(chain, "Safe Handoff（A）")
    assert "丙" in _block_of(chain, "Safe Handoff（B）") and "甲" not in _block_of(chain, "Safe Handoff（B）")
    with pytest.raises(ValueError):
        _block_of(chain, "Safe Handoff（C）")


def _dec128() -> str:
    t = _read("docs/DECISIONS.md")
    i = t.index("### DEC-128｜")
    return t[i:]


def _dec128_fence() -> str:
    d = _dec128()
    a = d.index("```\n") + 4
    b = d.index("\n```", a)
    return d[a:b]


# ---------------------------------------------------------------- (i) Active Contract
def test_active_contract_exists_and_declares_single_source_of_truth():
    t = _read(ACTIVE_REL)
    # R18 B 類：原 `t[:2500]` 位置窗口改為全文斷言（內容不變式不降）
    assert "現行唯一有效" in t
    assert "DEC-128" in t
    assert "以本文件與" in t and "為準" in t
    assert "不得依舊 Wireframes" in t     # 禁止依舊 L2／L3 expander 施工
    # 內容骨架：五頁優先順序、Chart SPEC、資料健康度三層、禁曝險、Preview 去向、OneBrain、projection、跨文件對照
    for must in ("## §2 五頁與每頁優先順序", "## §4 Chart-first", "## §5 🗂 資料與設定 → 資料健康度",
                 "## §6 Preview 控制", "## §7 `🤖 OneBrain Outlook`", "## §8 Projection",
                 "## §10 仍有效的跨文件對照", "Level 1", "Level 2", "Level 3", "raw exception", "traceback",
                 "SPEC｜日頻｜TWSE｜資料日 11/03｜缺值不補"):
        assert must in t, must
    for status in ("KEEP", "SUPERSEDE", "REMOVE", "MIGRATE"):
        assert status in t, status
    # 撰寫組暫定必須被標出（不得偽裝成客戶裁示）
    assert "撰寫組暫定" in t and "未經客戶覆核" in t


def test_active_contract_does_not_supersede_the_kept_layout_rules():
    """DEC-127 的 CTA 順序／W-4 與資料語意三軸、Single Action Authority 必須明列為仍有效。"""
    t = _read(ACTIVE_REL)
    d = _dec128()
    for must in ("DEC-127", "W-4"):
        assert must in t and must in d
    for must in ("DEC-124", "Single Action Authority", "Presentation Slice ≠ Decision Context"):
        assert must in d, must


# ---------------------------------------------------------------- (ii) DEC-128
_CUSTOMER_HEADINGS = (
    "1. 最新最高 Presentation 原則", "2. 四頁正式 Human UI", "3. 一般四頁不得再顯示完整 L2 / L3 資料",
    "4. Chart-first + Chart SPEC", "5. 👤 我的 → 資料健康度", "6. 資料健康度分層",
    "7. UI ViewModel 與 OneBrain Context 必須分離", "8. OneBrain 不是 UI Summary Bot",
    "9. Active Rule Cleanup — 本次新增強制要求", "10. 只允許一套 Active SSOT",
    "11. DECISIONS 歷史不得破壞", "12. Tests / Guards 也要清理", "13. 本批最多三項",
    "14. Model Gate", "15. Durable Persistence Gate",
)


def test_dec128_exists_with_verbatim_customer_text_in_order():
    d = _dec128()
    assert d.startswith("### DEC-128｜")
    fence = _dec128_fence()
    pos = -1
    for h in _CUSTOMER_HEADINGS:           # 15 點標題都在 fence 內，且依序
        i = fence.find(h, pos + 1)
        assert i > pos, h
        pos = i
    for must in ("Presentation Compression ≠ Information Loss",
                 "UI 沒顯示的資料，不代表 OneBrain 不得讀。OneBrain 能讀的資料，也不代表 UI 必須全部呈現。",
                 "✅ 正常、◷ 可能過期、◇ 資料未備、⛔ 來源不可用、⬜ 尚未接線",
                 "不得一般曝光：API key、secret、env var 名、raw exception、traceback、module path、credential detail、internal stack",
                 "SPEC｜日頻｜TWSE｜資料日 11/03｜缺值不補",
                 "SUPERSEDED / HISTORICAL — NOT ACTIVE",
                 "不得要求新 session 自己猜「哪一段比較新」。",
                 "KEEP：仍與最新裁示一致。", "REMOVE FROM ACTIVE CONTRACT", "MIGRATE：內容仍需要"):
        assert must in fence, must


def test_dec128_lists_supersede_scope_unsuperseded_and_marks_provisional():
    d = _dec128()
    for i in range(21, 36):
        assert f"**S{i}**" in d, i
    assert "不被取代" in d
    for must in ("DEC-124", "DEC-127", "Single Action Authority", "Presentation Slice ≠ Decision Context",
                 "PROVISIONAL", "(a)", "(b)", "(c)", "Decision Re-open Proposal"):
        assert must in d, must
    # PROVISIONAL 區必須明講「不是客戶裁示」
    assert "不是客戶裁示" in d
    # 不新增第 6 個資料語意態
    assert "不新增第 6 個資料語意態" in d


def test_supersede_map_and_project_rules_section_30_are_wired():
    sm = _read("docs/vnext/FINAL_UI_SUPERSEDE_MAP_2026-11-02.md")
    for i in range(21, 36):
        assert f"| **S{i}** |" in sm, i
    pr = _read("PROJECT_RULES.md")
    assert "## 第 30 節｜Presentation Compression ≠ Information Loss" in pr
    sec = pr[pr.index("## 第 30 節｜"):]
    for n in range(1, 10):
        assert f"\n{n}. **" in sec, n
    sec30 = pr[pr.index("## 第 30 節｜"):pr.index("## 第 31 節｜")]
    assert ACTIVE_NAME in sec30
    # DEC-130 後 (a)(b)(c) 已升正式 Active：第 30 節現行本文以 DEC-130 為據，不得再出現 PROVISIONAL（含劃線；防復活）
    assert "DEC-130" in sec30
    assert "PROVISIONAL" not in sec30
    # §24.2 舊判準的守衛（GPT c7553553115：不再「要求舊句必須存在」）見下方 `_legacy_sentence_violations`／
    # `test_legacy_sentence_is_boundary_marked_if_present_and_never_revived`。


# ---------------------------------------------------------------- 舊句（§24.2「第一屏三層答不出＝FAIL」）的 Legacy 邊界
LEGACY_CORE = "第一屏三層答不出＝FAIL"
LEGACY_FULL = LEGACY_CORE + "（客戶原文）"
#: 歷史原件（逐字紀錄，不得刪）：①UI_VISUAL_FIDELITY_GATE 決策來源列＝客戶 2026-10-29 原裁示的出處；
#: ②DECISIONS DEC-128 S21 取代範圍列＝被取代條文的原位置；③#1199 留言封存＝舊句全文（含「（客戶原文）」）。
LEGACY_GATE_REL = "docs/governance/UI_VISUAL_FIDELITY_GATE.md"
LEGACY_ARCHIVE_REL = "docs/archive/historical/ISSUE_1199_COMMENTS_ARCHIVE_2026-12-09.jsonl"


def _legacy_sentence_violations(pr: str) -> list:
    """PROJECT_RULES 內的舊句規則：**可有可無**（不再要求存在）；若出現，每一處都必須是 Legacy 標註形式、且不得劃線復活。"""
    bad = []
    if f"~~{LEGACY_CORE}" in pr or f"~~{LEGACY_FULL}~~" in pr:
        bad.append("struck-through-revival")
    for m in re.finditer(re.escape(LEGACY_CORE), pr):
        near = pr[m.start():m.start() + 400]
        for need in ("DEC-128", "不是現行規則", "Legacy", ACTIVE_NAME):
            if need not in near:
                bad.append(f"unmarked-legacy:{need}@{m.start()}")
    return bad


def _legacy_origin_missing(gate: str, dec: str, archive: str) -> list:
    """歷史原件完整性：客戶原文逐字仍在歷史原件（以檔內字串核）。"""
    miss = []
    if not (LEGACY_CORE in gate and "客戶 2026-10-29" in gate and "DEC-109" in gate):
        miss.append("gate-decision-source-line")
    if not (f"`PROJECT_RULES.md` §24.2「{LEGACY_CORE}」" in dec and "DEC-109 四" in dec):
        miss.append("decisions-S21-row")
    if LEGACY_FULL not in archive:
        miss.append("archive-legacy-full-sentence")
    return miss


def test_active_rule_exists_and_dec128_is_the_current_reading():
    assert (ROOT / ACTIVE_REL).is_file()
    assert "現行唯一有效" in _read(ACTIVE_REL)[:6000]
    assert "### DEC-128｜" in _read("docs/DECISIONS.md")


def test_legacy_sentence_is_boundary_marked_if_present_and_never_revived():
    pr = _read("PROJECT_RULES.md")
    assert _legacy_sentence_violations(pr) == [], _legacy_sentence_violations(pr)
    assert f"~~{LEGACY_FULL}~~" not in pr


def test_legacy_sentence_guard_has_teeth_and_does_not_require_presence():
    pr = _read("PROJECT_RULES.md")
    # 舊句被整句拿掉：守衛不得因此紅（不再要求存在）
    assert _legacy_sentence_violations(pr.replace(LEGACY_FULL, "").replace(LEGACY_CORE, "")) == []
    if LEGACY_CORE in pr:
        i = pr.index(LEGACY_CORE)
        # 負控①：移除 Legacy 標註（400 字窗內的任一關鍵詞）→ 紅
        for need in ("DEC-128", "不是現行規則", "Legacy", ACTIVE_NAME):
            window = pr[i:i + 400]
            assert need in window
            mutated = pr[:i] + window.replace(need, "XX") + pr[i + 400:]
            assert any(v.startswith("unmarked-legacy") for v in _legacy_sentence_violations(mutated)), need
    # 負控②：未標註復活（在檔尾追加一句裸的舊句）→ 紅
    assert any(v.startswith("unmarked-legacy") for v in _legacy_sentence_violations(pr + f"\n- {LEGACY_FULL}\n"))
    # 負控③：劃線復活 → 紅
    assert "struck-through-revival" in _legacy_sentence_violations(pr + f"\n~~{LEGACY_FULL}~~\n")


def test_legacy_customer_original_still_preserved_in_historical_originals():
    gate, dec, arc = _read(LEGACY_GATE_REL), _read("docs/DECISIONS.md"), _read(LEGACY_ARCHIVE_REL)
    assert _legacy_origin_missing(gate, dec, arc) == []
    # 負控：歷史原件被刪／被改 → 紅（逐一）
    assert _legacy_origin_missing(gate.replace(LEGACY_CORE, ""), dec, arc) == ["gate-decision-source-line"]
    assert _legacy_origin_missing(gate, dec.replace("DEC-109 四", "DEC-109"), arc) == ["decisions-S21-row"]
    assert _legacy_origin_missing(gate, dec, arc.replace(LEGACY_FULL, "")) == ["archive-legacy-full-sentence"]


# ---------------------------------------------------------------- (iii) 橫幅
BANNERED = (
    "docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md",
    "docs/vnext/PRESENTATION_CONTRACT_vNext_2026-10-29.md",
    "docs/vnext/FINAL_UI_CAPABILITY_MAP_2026-11-02.md",
    "docs/vnext/NEWUI2_REAL_FEED_MAPPING_2026-11-03.md",
    "docs/vnext/ME_PAGE_DRAFT_2026-10-25.md",
)


@pytest.mark.parametrize("rel", BANNERED)
def test_superseded_documents_carry_banner_pointing_to_dec128_and_active_contract(rel):
    t = _read(rel)
    head = t[:6000]
    assert BANNER in head, rel
    line = next(ln for ln in head.split("\n") if BANNER in ln)       # 橫幅是單一行：同一行內必須指向 DEC-128 與 Active Contract
    assert "DEC-128" in line and ACTIVE_NAME in line, rel
    assert "仍有效" in line or "整份為 HISTORICAL" in line, rel         # 部分取代必須講清楚「其餘仍有效」（或整份歷史）


TOP_FIVE_DOC = "docs/vnext/NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md"
# 非放行語句（逐字；原 R6 守衛承接）：刪任一句必紅
TOP_FIVE_NO_RELEASE_PHRASES = (
    "**不是**施工授權",
    "**不是**任何 Gate 的通過",
    "不授權正式 OAuth／Sheet、資料來源、公式、Risk Cap、System Action 或 OneBrain runtime",
    "不得宣稱完成真機／無障礙全面驗收",
    "未實測則標 NOT VERIFIED",
)


def _top_five_missing_no_release(t: str) -> list:
    return [ph for ph in TOP_FIVE_NO_RELEASE_PHRASES if ph not in t]


def _top_five_violations(t: str) -> list:
    bad = []
    if "R6 目標差額註記" in t or "~~" in t or BANNER in t:
        bad.append("superseded-layer")
    if "第一批只做獨立 Preview View" in t:
        bad.append("stale-first-batch-limit")
    if "Dark-only、Mobile-first，" in t or "桌機不留左 rail" in t:
        bad.append("old-layout-as-current")
    for must in ("NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "不做臨時過渡導航", "p2_nav_margin_160", "≥160px",
                 "NOT VERIFIED", "只在使用者主動點擊", "Streamlit rerun 不得自動對外探測", "fail-closed",
                 "GitHub code/CI PASS ≠ Cloud runtime NAS/APIs PASS", "DEC-177", "A 首屏＋B 展開明細", "⛔ 新增 `fetched_at`／`published_at` 欄位", "`SHOWN_FOLDS`", "## 7. 2026-11-16 裁示", "### 7.2", "### 7.3", "DEC-177 與 R7 衝突時以 R7 為準（依 R7 §2＋AC §5）"):
        if must not in t:
            bad.append("missing:" + must)
    if "AC §13" in t:
        bad.append("dangling-ac13")
    rank = next((ln for ln in t.split("\n") if ln.startswith("- **位階**")), "")
    if not rank or rank.find("NEWUI2_CURRENT_TARGET_R7") > rank.find("DEC-177"):
        bad.append("rank-r7-below-dec177")
    return bad


def test_top_five_gate_is_current_and_keeps_safety_obligations():
    t = _read(TOP_FIVE_DOC)
    assert _top_five_violations(t) == []
    assert _top_five_missing_no_release(t) == []
    for ph in TOP_FIVE_NO_RELEASE_PHRASES:
        assert _top_five_missing_no_release(t.replace(ph, "")) == [ph], ph
    assert "superseded-layer" in _top_five_violations(t + "\n~~舊~~")
    assert "old-layout-as-current" in _top_five_violations(t + "\n桌機不留左 rail")
    assert any(v.startswith("missing:") for v in _top_five_violations(t.replace("≥160px", "")))
    assert any(v.startswith("missing:") for v in _top_five_violations(t.replace("DEC-177", "")))
    assert "stale-first-batch-limit" in _top_five_violations(t + "\n第一批只做獨立 Preview View、正確導航")
    assert any(v.startswith("missing:") for v in _top_five_violations(t.replace("只在使用者主動點擊", "")))
    assert "rank-r7-below-dec177" in _top_five_violations(t.replace("- **位階**：", "- **位階**：DEC-177 ", 1))
    assert any(v.startswith("missing:") for v in _top_five_violations(t.replace("依 R7 §2＋AC §5", "")))
    assert "dangling-ac13" in _top_five_violations(t + "\n（依 AC §13.1 第 6 列）")


# R18：MIGRATION_CUTOVER 已全文取代為現行契約（無「部分取代」橫幅）；改守其核心義務（原橫幅守衛不得單純刪除而不補）
MIGRATION_DOC = "docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md"
# 原 R6 守衛釘住的「不放行任何 Gate」義務，由現行文件第 8 行三句承接（逐字）
MIGRATION_NO_GATE_PHRASES = ("**不是**任何 Gate 的通過", "現有 Preview 不等於 C1～C7 通過", "所有待驗證與資料／授權 Gate 仍 HOLD")


def _migration_missing_no_gate(t: str) -> list:
    return [ph for ph in MIGRATION_NO_GATE_PHRASES if ph not in t]


def test_migration_cutover_contract_is_current_and_keeps_core_obligations():
    t = _read(MIGRATION_DOC)
    for must in (
        "客戶 Q4（DEC-123）裁示", "現有 New UI 與 Old UI 在 Cutover 後先保留 rollback path", "不得先刪程式",
        "正式切換後，再另進 Removal Gate", "C1", "C7", "NUI2-CUTOVER", "NUI2-AGGREGATOR-IMPL",
        "Cutover ≠ Removal", "NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "NUI2-PREVIEW-CONTROL-AXES",
        "NUI2-CAPABILITY-MARKER-CUTOVER-ZERO", "不是 C5 通過", "⛔ 第二套 pipeline",
        "cutover 批須補「production VM 0 capability marker」runtime 測試", "「真資料已接上」", "僅接 2 個事實",
        *MIGRATION_NO_GATE_PHRASES,
    ):
        assert must in t, must
    # 負控：刪掉任一「不放行 Gate」句，同一檢查必轉紅
    assert _migration_missing_no_gate(t) == []
    for ph in MIGRATION_NO_GATE_PHRASES:
        assert _migration_missing_no_gate(t.replace(ph, "")) == [ph], ph
    # 現行文件不得再帶「部分取代」橫幅、刪除線或舊四頁驗收對象
    assert BANNER not in t and "~~" not in t and "四頁逐頁驗收" not in t


WF_DOC = "docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md"


ME_WF_PHRASES = (
    "### §5.4 候選池＋綜合決策（文字線框第一批｜§5.4＝部分核准〔客戶 2026-12-08，#1199 c7516073050，DEC-240〕，不授權 UI 施工）",
    "不授權寫任何 UI 程式", "客戶只核准版位與下列原則，不是施工授權",
    "公開合法研究候選池不要求登入", "OneBrain 維持頁底全寬單一槽", "保留未核（不因簽核放行）", "資格判準（公開研究母集、DEC-215 可評分全集、DEC-218 持有全集、私人清單不得直接等同）", "新文案一律「待 Copy Gate」", "認證流程不在此畫",
    "確證完整母集為 0 筆時才可呈現真 0（僅原契約允許）", "未取得／未定母集／未評估＝`⬜` 不補 0", "公開合法研究母集", "本人私人觀察清單／組合", "需登入只標在私人清單", "跨頁完整合格證據與前瞻／反證", "正式規則為唯一 Action 權威", "本批只核候選池與綜合決策兩區，不稱整頁完成", "`⬜ 無法判定`", "`⬜ 尚未登入`", "`⬜ 尚未提供`（空槽）",
    "本批不畫", "預設收合（DEC-130 (b)）",
    "**§5.4（候選池＋綜合決策）＝部分核准（客戶 2026-12-08，#1199 c7516073050，DEC-240），不授權實作；核准範圍僅限 §5.4 所列版位與七項原則，不在上述 Q3 核准範圍內。**",
    "⛔ 補成 HOLD／續抱／未觸發", "⛔ 以 AI 文字取代規則結果", "〔未核〕，不擅填", "〔部分核准，DEC-240；不授權施工〕",
)


def _wf_violations(t: str) -> list:
    bad = []
    if "R6 錨點註記" in t or "~~" in t or BANNER in t or "歷史線框，非施工腳本" in t:
        bad.append("superseded-layer")
    if "▸ 為什麼（L2）" in t or "▸ 指標明細（16 項）（L3）" in t or "▸ L2" in t or "▸ L3" in t or "（L3）" in t:
        bad.append("l2-l3-layer")
    if "手機底部固定列 4 格" in t or "New UI2 四頁 Textual Wireframe" in t:
        bad.append("four-page-bottom-nav-as-current")
    for pat in ("（2 欄堆疊）", "（2×3）", "（3×2 小格）", "│ 基本面 ✅… │ 估值 …", "Notifications ⬜", "Display preference ⬜", "💼 持股", "OneBrain Outlook ⬜ 尚未提供 │", "OneBrain 持股摘要"):
        if pat in t.split("## §9 ")[0]:
            bad.append("r7-conflict:" + pat)
    for pat in ("（💼 持股桌機）", "OneBrain 槽＋Primary", "＋OneBrain 槽＋"):
        if pat in t:
            bad.append("r7-conflict-any:" + pat)
    for stale in ("未簽核草稿", "待客戶簽核，未核准", "客戶簽核前不得寫任何 UI 程式", "§5.4（候選池＋綜合決策）＝未簽核"):
        if stale in t:
            bad.append("stale-unsigned-reading:" + stale)
    if "「四頁 wireframe 核准」" not in t.split("## §9 ")[1]:
        bad.append("q3-quote-not-verbatim")
    if "DEC-129：Product／Logo → Login／Auth Status" not in t:
        bad.append("missing-dec129-nav")
    if "| 🗂 資料與設定 | 首屏摘要" not in t:
        bad.append("missing-data-settings-state-row")
    for must in ("NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "## §1 第一屏四問對照表", "## §6 各頁狀態矩陣", "## §9 客戶裁示 Q3",
                 "### §5.3 🗂 資料與設定（線框待補）", "W-4", "W-5", "W-9", "W-10", "W-11", "可判定覆蓋度", "建議持股區間不得被誤寫成已啟用的 Portfolio Risk Cap",
                 "⛔ 自行選一邊", "禁止先做 desktop 再縮手機", "DEC-127", "P1R-P6-WF-TWO-SCALES", "missing ≠ 0") + ME_WF_PHRASES:
        if must not in t:
            bad.append("missing:" + must)
    return bad


def test_wireframes_is_current_five_page_and_keeps_approved_layout_points():
    t = _read(WF_DOC)
    assert _wf_violations(t) == []
    assert "superseded-layer" in _wf_violations(t + "\n~~舊~~")
    assert "l2-l3-layer" in _wf_violations(t + "\n│ ▸ 為什麼（L2）")
    assert "stale-unsigned-reading:未簽核草稿" in _wf_violations(t + "\n§5.4＝未簽核草稿")
    assert "stale-unsigned-reading:待客戶簽核，未核准" in _wf_violations(t + "\n〔待客戶簽核，未核准〕")
    assert "stale-unsigned-reading:客戶簽核前不得寫任何 UI 程式" in _wf_violations(t + "\n客戶簽核前不得寫任何 UI 程式")
    assert "four-page-bottom-nav-as-current" in _wf_violations(t + "\n手機底部固定列 4 格")
    assert any(v.startswith("missing:") for v in _wf_violations(t.replace("可判定覆蓋度", "")))
    for ph in ME_WF_PHRASES:
        assert _wf_violations(t.replace(ph, "")) == ["missing:" + ph], ph
    assert any(v.startswith("missing:") for v in _wf_violations(t.replace("⛔ 自行選一邊", "")))
    assert "r7-conflict:（2 欄堆疊）" in _wf_violations(t.replace("## §9 ", "核心指標卡（2 欄堆疊）\n## §9 ", 1))
    assert "r7-conflict:Notifications ⬜" in _wf_violations(t.replace("## §9 ", "Notifications ⬜ 尚未提供\n## §9 ", 1))
    assert "r7-conflict:💼 持股" in _wf_violations(t.replace("## §9 ", "💼 持股\n## §9 ", 1))
    assert "r7-conflict-any:（💼 持股桌機）" in _wf_violations(t + "\n**W-11（💼 持股桌機）**")
    assert "r7-conflict-any:＋OneBrain 槽＋" in _wf_violations(t + "\n今日需處理一行＋OneBrain 槽＋Primary")
    assert "q3-quote-not-verbatim" in _wf_violations(t.replace("「四頁 wireframe 核准」", "「wireframe 核准」"))
    assert "missing-dec129-nav" in _wf_violations(t.replace("DEC-129：Product", "Product"))
    assert "missing-data-settings-state-row" in _wf_violations(t.replace("| 🗂 資料與設定 | 首屏摘要", "| x | 首屏摘要"))


UI_EXEC_DOC = "docs/vnext/NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md"


def _ui_exec_violations(t: str) -> list:
    bad = []
    if "R6 錨點註記" in t or "~~" in t or BANNER in t or "HISTORICAL／REFERENCE" in t:
        bad.append("superseded-layer")
    if "新 UI2 四頁 UI 施工說明" in t or "不新增第五導航頁" in t or "REMOVE**；統一「👤 我的 → 資料健康度」" in t:
        bad.append("four-page-as-current")
    for must in ("NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "## 0. 不可退化的六項設計原則", "Presentation Compression ≠ Information Loss",
                 "Chart-first 但不是 Chart Wall", "## 5.", "## 6. OneBrain", "## 7. 過時規則清理清單", "## 8. 施工／驗收",
                 "FORBID**；auth 只能正式 contract", "Data State 僅 OK／Missing／Stale／Unavailable／Not Evaluated",
                 "不得出現兩種登入真相", "DEC-132", "禁止將本文視為 client approval for pending layout",
                 "本文件中沒有任何「請恢復 L2／L3」的施工步驟", "## 5. 👤 我的／🗂 資料與設定", "待 BACKLOG M5／FUI-FOUR-STATE-MAP 處理，本檔不定"):
        if must not in t:
            bad.append("missing:" + must)
    if "⚙ 資料與設定" in t:
        bad.append("settings-icon-drift")
    return bad


def test_ui_execution_spec_is_current_five_page_and_keeps_obligations():
    t = _read(UI_EXEC_DOC)
    assert _ui_exec_violations(t) == []
    assert "superseded-layer" in _ui_exec_violations(t + "\n~~舊~~")
    assert "four-page-as-current" in _ui_exec_violations(t + "\n不新增第五導航頁")
    assert any(v.startswith("missing:") for v in _ui_exec_violations(t.replace("不得出現兩種登入真相", "")))
    assert any(v.startswith("missing:") for v in _ui_exec_violations(t.replace("Chart-first 但不是 Chart Wall", "")))
    assert "settings-icon-drift" in _ui_exec_violations(t + "\n⚙ 資料與設定")
    assert any(v.startswith("missing:") for v in _ui_exec_violations(t.replace("FUI-FOUR-STATE-MAP", "")))


AUDIT_DOC = "docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md"


def _audit_violations(t: str) -> list:
    """現行驗收清單的不變量；回傳違規名稱（供負向對照以注入驗證守衛會轉紅）。"""
    bad = []
    if re.search(r"\[[xX]\]", t):
        bad.append("self-checked")
    if BANNER in t or "~~" in t or "R6 錨點註記" in t or "📌" in t:
        bad.append("superseded-layer")
    disclaimer = "「四頁」「手機底部四格」是舊口徑，不是現行驗收對象"
    if disclaimer not in t or "四頁正式 Human UI" in t or "手機底部四格" in t.replace(disclaimer, ""):
        bad.append("four-page-current")
    for must in ("NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "六問", "G5′", "NUI2-CAPABILITY-MARKER-CUTOVER-ZERO",
                 "不得勾選為 C5 通過", "ui2_dev` 只控制開發面是否顯示，不得當登入證據", "Digest evidence coverage 缺口維持 open",
                 "無平均總分", "`⬜ 尚未提供` 只表示功能尚未實作", "GRADUATED_TEETH", "無人名字樣", "## §22 UI2 測試與呈現不變量", "`ENGINEERING_VOCAB`", "FAKE 示意結論", "## §13 永久收尾 Gate", "## §1 每批 PR 驗收六問",
                 "⛔ 風險項／「無風險」「安全」字樣", "NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW",
                 "「沒有寫進 GitHub的項目，不視為可靠專案狀態。」"):
        if must not in t:
            bad.append("missing:" + must)
    if "⛔「尚未登入」誤歸為錯誤" in t:
        bad.append("signedout-new-inference")
    return bad


def test_audit_checklist_is_current_not_self_checked_and_keeps_obligations():
    t = _read(AUDIT_DOC)
    assert _audit_violations(t) == []
    # 負向對照（同強度）：注入任一違規，守衛必轉紅
    assert "self-checked" in _audit_violations(t + "\n- [x] 注入")
    assert "superseded-layer" in _audit_violations(t + "\n~~舊~~")
    assert "superseded-layer" in _audit_violations(t + "\n" + BANNER)
    assert any(v.startswith("missing:") for v in _audit_violations(t.replace("無平均總分", "")))
    assert any(v.startswith("missing:") for v in _audit_violations(t.replace("不得勾選為 C5 通過", "")))
    assert any(v.startswith("missing:") for v in _audit_violations(t.replace("GRADUATED_TEETH", "")))
    assert any(v.startswith("missing:") for v in _audit_violations(t.replace("無人名字樣", "")))
    assert any(v.startswith("missing:") for v in _audit_violations(t.replace("⛔ 風險項／「無風險」「安全」字樣", "")))
    assert any(v.startswith("missing:") for v in _audit_violations(t.replace("GitHub的項目", "GitHub 的項目")))
    assert "signedout-new-inference" in _audit_violations(t + "\n⛔「尚未登入」誤歸為錯誤")


LEGACY_ERA = (
    "docs/vnext/PHASE3_SHARED_COMPONENTS_WIREFRAME_2026-10-30.md",
    "docs/vnext/PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30.md",
    "docs/vnext/PHASE5_TARGET_PAGE_WIREFRAME_2026-10-31.md",
    "docs/vnext/PRESENTATION_MIGRATION_PLAN_2026-10-29.md",
    "docs/vnext/NEWUI_D25_A_FOUR_PAGE_SPEC_2026-10-27.md",
    "docs/vnext/NEWUI_D25_UIT_WIREFRAME_2026-10-29.md",
)


@pytest.mark.parametrize("rel", LEGACY_ERA)
def test_legacy_era_documents_say_they_are_not_active_for_new_ui2(rel):
    head = _read(rel)[:4000]
    line = next(ln for ln in head.split("\n") if BANNER in ln)
    assert "DEC-128" in line and ACTIVE_NAME in line and "Legacy" in line, rel


def test_section_level_banners_exist_in_wireframes_and_freeze():
    fz = _read("docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md")
    assert fz.count(BANNER) >= 8       # 頂端＋§2.0～§2.4＋§10＋§12.2＋§16.1～§16.5


def test_non_superseded_notes_do_not_claim_supersede():
    """Reuse Matrix／Digest Contract／OneBrain Architecture 只加補註，不得被標成 NOT ACTIVE。"""
    for rel in ("docs/vnext/NEWUI2_REUSE_MATRIX_2026-11-02.md",
                "docs/vnext/DECISION_DIGEST_CONTRACT_vNext_2026-10-29.md",
                "docs/vnext/ONEBRAIN_ARCHITECTURE_2026-10-31.md"):
        head = _read(rel)[:3000]
        assert "DEC-128" in head, rel
        assert BANNER not in head, rel


# ---------------------------------------------------------------- (iv) append-only
_OLD_ORIGINAL_SENTENCES = (
    # DEC-091 §一 Level 3（被部分取代；原文必須仍在）
    "- Level 3：「查看依據」展開後才看：原始數字、計算邏輯、資料來源、freshness、missing reason、門檻、工程診斷。不得預設展開 Level 3。",
    # DEC-105 第 4 點
    "3. **指標危險度卡＝A**：降階到「指標明細（16 項）」展開區最上方。",
    # DEC-122 客戶 §9／§22／§25（fence 內）
    "L3：raw table、full macro detail、engineering diagnostics",
    "詳細：fundamental、risk、chip、evidence、rule IDs 放 L2。",
    "新增正式入口：Decision Digest、Rule Registry、Data Freshness、System Information",
    # DEC-081 第 7 點
    "**📊 大盤**：更新／重新整理、資料中心入口、展開理由、問 AI／查看依據；⛔ 不得塞 Sheet CRUD。",
    # 不被取代的：DEC-124／DEC-127
    "正式資料語意只有 OK／Missing／Stale／Unavailable／Not Evaluated 五個",
    "目前 CTA 放在第一屏四問最後屬 implementation deviation，不是規格衝突。",
)


@pytest.mark.parametrize("sentence", _OLD_ORIGINAL_SENTENCES)
def test_old_decisions_original_text_still_present(sentence):
    assert sentence in _read("docs/DECISIONS.md"), sentence


def test_ten_partially_superseded_decisions_have_pointer_line_right_after_heading():
    t = _read("docs/DECISIONS.md")
    for dec in ("072", "076", "081", "091", "105", "109", "111", "112", "117", "122"):
        m = re.search(rf"^###? DEC-{dec}｜.*$", t, re.M)
        assert m, dec
        near = t[m.end():m.end() + 1500]
        assert "SUPERSEDED IN PART BY DEC-128" in near, dec
        assert "原文一字未改" in near, dec


def test_project_rules_old_text_not_deleted():
    pr = _read("PROJECT_RULES.md")
    assert "明顯偏離＝Visual Fidelity FAIL" in pr
    # P0-R2-T：§19.2 舊六頁責任清單已移出現行正文（R7 §2 為現行目標）；原六行逐字保全於 archive 區塊，
    # 強度等同「舊文不得遺失」＋防復活「舊責任方向不得以現行正文形式重新出現」。
    import hashlib
    import re
    old_bullets = (
        "- 📊 大盤：市場狀態、大盤、台股趨勢、國際趨勢與必要風險脈絡。",
        "- 🎯 標的：尋找、篩選、探索值得進一步研究的標的。",
        "- ⚡ 行動：把既有資料與規則轉成「目前需要注意／處理什麼」。",
        "- 🛡️ 持股：持股、組合、觀察清單、風險與持續追蹤。",
        "- 👤 我的：登入、Sheet 綁定、個人設定、目前使用中的組合／觀察清單。",
        "- 🩺 資料中心：資料來源、資料健康、freshness、缺值與可用性。",
    )
    arc = _read("docs/archive/historical/HANDOFF_HOT1_2026-12-06.md")
    m = re.search(
        r"<!-- ARCHIVE_VERBATIM:BEGIN [^\n]*id=w10-rules-l19-2 [^\n]*sha256=([0-9a-f]{64}) -->\n(.*?)<!-- ARCHIVE_VERBATIM:END id=w10-rules-l19-2 -->",
        arc,
        re.S,
    )
    assert m, "archive 區塊 w10-rules-l19-2 遺失"
    assert hashlib.sha256(m.group(2).encode("utf-8")).hexdigest() == m.group(1)  # (a) sha256 相符
    for b in old_bullets:  # (a) 原六行逐字存在於 archive
        assert b in m.group(2), b
    sec192 = pr[pr.index("### 19.2 "):pr.index("### 19.3 ")]
    assert "docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md" in sec192  # (b) 精確指向 R7 §2
    # (b2) R18：現行本文不得再帶 archive 指標／sha256 附屬層（歷史只在 archive 與 Git；archive 本體完整性由 test_archive_verbatim_integrity 守）
    assert "w10-rules-l19-2" not in sec192 and m.group(1) not in sec192 and "sha256" not in sec192
    assert not re.search(r"\b[0-9a-f]{64}\b", sec192), "§19.2 不得帶任何 64-hex 裸 hash"
    for b in old_bullets:  # (c) 防復活：舊責任方向不得以現行正文形式重新出現
        assert b not in pr, b


# ---------------------------------------------------------------- (v) 待更新測試登記
# DEC-129：真正「強制舊 presentation」的斷言（pointer 指向 L2、Preview 控制 expander 標題、①～④ 題號可見、
# 緊接 L1 必為卡片）**已在本批移除／改寫**（見 docs/BACKLOG.md NUI2-TESTS-PENDING-UI-CORRECTION「已改／移除的舊測試」）。
# 下列是**仍存活、但綁定目前 UI 位置／操作方式**的測試或 helper（資料／語意斷言仍有效；UI 批移動內容或控制時須同步改）：
#   位階說明目前在 📊 VM 的 `why` section（location-bound）、以及經 Preview 控制 selectbox 切場景／帳戶的 AppTest。
#   * 待 UI 批更新；更新後須同步移除登記（本檔的存在斷言會在改名／刪除時提醒）。
#   * ⛔ 不得用 xfail／skip 隱藏（下方有 AST 守衛）；⛔ 不得為了讓它們通過而保留錯誤 UI。
#   * 真正的資料／語意安全守衛（DEC-124 三軸、G2／G2F／G4／G9、白名單 teeth、no-write proof）**不在此列、不得降低**。
PENDING_UI_CORRECTION_TESTS: tuple[tuple[str, str], ...] = (
    # location-bound：位階完整說明目前在 📊 VM `why` section（P3／P6 把落點改資料健康度時同步）
    ("tests/test_ui2_real_feed.py", "_why_regime"),
    ("tests/test_ui2_real_feed.py", "test_regime_unloaded_is_not_evaluated_with_the_l0_explanation"),
    ("tests/test_ui2_real_feed.py", "check_cross_page_regime"),
    # 📌 P3（2026-11-03）複查：以上三項是 VM 層（`why` section 位置）測試；P3 只改渲染、VM 位置不變 → 仍成立，維持登記至 P6 搬位階說明。
    # ✅ P1（2026-11-03）已處理並自本登記移除：T10 `measure_viewport._select_box`、T13 依賴 Preview 控制 selectbox 的 6 個 AppTest
    # （test_full_rendered_page_has_no_global_update_time／_market_dom_order／_at_target／test_cta_order_in_real_page_default_lane／
    # test_me_page_switches_account_in_the_real_app／test_every_page_switches_and_renders_in_every_scenario）——
    # 已改以 `?ui2_dev=1`（AppTest `at.query_params["ui2_dev"]="1"`）開啟開發面驅動，斷言語意不變。
)


def _function_nodes(rel: str) -> dict[str, ast.AST]:
    tree = ast.parse(_read(rel))
    return {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


@pytest.mark.parametrize("rel,name", PENDING_UI_CORRECTION_TESTS)
def test_pending_ui_correction_registry_entries_exist_and_are_not_hidden(rel, name):
    fns = _function_nodes(rel)
    assert name in fns, (
        f"{rel}::{name} 不存在——若已隨 UI correction 批更新／改名，請同步移除 PENDING_UI_CORRECTION_TESTS 登記"
        f"與 docs/BACKLOG.md NUI2-TESTS-PENDING-UI-CORRECTION")
    # ⛔ 不得用 xfail／skip 隱藏
    for dec in fns[name].decorator_list:
        src = ast.unparse(dec)
        assert "xfail" not in src and "skip" not in src, f"{rel}::{name} 被 {src} 隱藏"


def test_pending_registry_matches_backlog_test_change_list():
    row = _open_row("NUI2-TESTS-PENDING-UI-CORRECTION")
    assert _status(row) == "OPEN" and "PENDING_UI_CORRECTION_TESTS" in row
    for rel, name in PENDING_UI_CORRECTION_TESTS:
        assert name in row, (rel, name)      # 逐名比對


def test_no_pending_test_is_hidden_by_module_level_skip_or_xfail():
    for rel in sorted({r for r, _ in PENDING_UI_CORRECTION_TESTS if r.endswith(".py") and "/test_" in r}):
        t = _read(rel)
        assert "pytestmark = pytest.mark.skip" not in t and "pytestmark = pytest.mark.xfail" not in t, rel


def test_legacy_tests_are_not_in_the_pending_registry():
    """Legacy New UI／Old UI 測試鎖 Legacy 行為（凍結不刪，DEC-019／020）——不是 New UI2 active contract 的待改清單。"""
    for rel, _ in PENDING_UI_CORRECTION_TESTS:
        base = Path(rel).name
        assert base.startswith("test_ui2_") or base == "measure_viewport.py", rel


# ---------------------------------------------------------------- (vi) 防復活 teeth 檔（DEC-129）
TEETH_REL = "tests/test_ui2_contract_teeth_pending.py"


#: 已隨 UI correction 批修好、**移除 xfail** 的 teeth（永久守衛；值＝畢業批）。新畢業者在此登記，docs 測試會要求它們不得再掛 xfail。
GRADUATED_TEETH: dict[str, str] = {
    "test_T_new_2_human_text_has_no_engineering_tokens": "P1",
    "test_T_new_5_preview_controls_are_dev_surface_only": "P1",
    "test_T_new_9_ui2_dev_shows_preview_controls_and_never_changes_account_area": "P1",
    "test_T_new_1_human_pages_have_no_full_evidence_expander": "P3",
    "test_T_new_6_main_chart_has_short_spec_line": "P2",      # DEC-133：台股 Primary 空槽＋SPEC 行落地後畢業
    # 取代舊 T_new_1b（規格錯誤，DEC-131／客戶 (17) A2）：驗收對象＝渲染層無 evidence expander ＋ VM 仍完整保留
    "test_T_new_1b_vm_keeps_evidence_while_human_ui_hides_it": "P3",
}


def test_graduated_teeth_exist_and_are_plain_tests():
    fns = _function_nodes(TEETH_REL)
    for name in GRADUATED_TEETH:
        assert name in fns, name
        assert not any("xfail" in ast.unparse(d) or "skip" in ast.unparse(d) for d in fns[name].decorator_list), name


def test_pending_teeth_are_strict_xfail_with_dec128_reason_and_never_hide_safety_tests():
    """逐一驗證每個 xfail：必須是 strict=True 且 reason 含 DEC-128（AST，不是 substring 計數）；
    xfail 只准出現在這個 teeth 檔——其餘 tests/ 不得新增指向 DEC-128 的 xfail（防止拿它隱藏現有守衛）。"""
    src = _read(TEETH_REL)
    tree = ast.parse(src)
    # (a) `_xfail(p)` 工廠本身：pytest.mark.xfail(strict=True, reason=<含 DEC-128 的字串>)
    fac = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_xfail")
    calls = [c for c in ast.walk(fac) if isinstance(c, ast.Call) and ast.unparse(c.func) == "pytest.mark.xfail"]
    assert len(calls) == 1
    kw = {k.arg: k.value for k in calls[0].keywords}
    assert isinstance(kw.get("strict"), ast.Constant) and kw["strict"].value is True
    assert "DEC-128" in ast.unparse(kw["reason"]) and "待 UI correction 批" in ast.unparse(kw["reason"])
    # DEC-130：`_xfail130` 工廠同樣 strict=True，reason 同時含 DEC-128 與 DEC-130
    fac130 = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_xfail130")
    calls130 = [c for c in ast.walk(fac130) if isinstance(c, ast.Call) and ast.unparse(c.func) == "pytest.mark.xfail"]
    assert len(calls130) == 1
    kw130 = {k.arg: k.value for k in calls130[0].keywords}
    assert isinstance(kw130.get("strict"), ast.Constant) and kw130["strict"].value is True
    assert "DEC-130" in ast.unparse(kw130["reason"]) and "待 UI correction 批" in ast.unparse(kw130["reason"])
    # (b) 每個 test_T_new_* 都用 `_xfail("P#")`（或直接 pytest.mark.xfail 且同樣 strict+DEC-128）
    n = 0
    for fn in [x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef) and x.name.startswith("test_T_new_")]:
        if fn.name in GRADUATED_TEETH:       # P1 修好後移除 xfail 的永久守衛：必須真的沒有 xfail／skip（不得又被偷偷掛回去）
            assert not any("xfail" in ast.unparse(d) or "skip" in ast.unparse(d) for d in fn.decorator_list), fn.name
            continue
        ok = False
        for d in fn.decorator_list:
            if isinstance(d, ast.Call) and ast.unparse(d.func) in ("_xfail", "_xfail130"):
                assert re.fullmatch(r"P\d", ast.literal_eval(d.args[0])), fn.name
                ok = True
            elif isinstance(d, ast.Call) and ast.unparse(d.func) == "pytest.mark.xfail":
                k = {x.arg: x.value for x in d.keywords}
                assert isinstance(k.get("strict"), ast.Constant) and k["strict"].value is True, fn.name
                assert "DEC-128" in ast.unparse(k["reason"]), fn.name
                ok = True
        assert ok, f"{fn.name} 沒有 strict xfail"
        n += 1
    assert n == 3      # P2 後仍待後續批的 teeth：3（P6）、7（P7）、8（P6）；2／5／9（P1）、1／1b（P3）、6（P2）已畢業（GRADUATED_TEETH）
    # (c) 此檔內除 test_T_new_* 外，不得有任何 xfail／skip（現綠 teeth 不得被偷偷隱藏）
    for fn in [x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef) and not x.name.startswith("test_T_new_")]:
        for d in fn.decorator_list:
            assert "xfail" not in ast.unparse(d) and "skip" not in ast.unparse(d), fn.name
    for f in sorted((ROOT / "tests").glob("test_*.py")):
        if f.name in (Path(TEETH_REL).name, "test_ui2_active_contract_docs.py"):
            continue
        assert "待 UI correction 批" not in f.read_text(encoding="utf-8"), f.name


def test_old_presentation_enforcing_assertions_are_gone():
    """被移除的舊斷言不得復活（DEC-129 §四）。"""
    rf = _read("tests/test_ui2_real_feed.py")
    assert 'ctrl == ["Preview 控制（資料來源）"]' not in rf
    assert "assert RC.REGIME_SEE_WHY in m_.detail" not in rf
    b2 = _read("tests/test_ui2_batch2.py")
    assert 'h.index("① 現在狀態")' not in b2
    b3 = _read("tests/test_ui2_batch3.py")
    assert 'first_after[0] == "ui2-grid"' not in b3
    # 真正的資料／語意安全守衛仍在（未被順手拿掉）
    assert "def check_cross_page_regime" in rf and "test_cross_page_checker_has_teeth" in rf


# ---------------------------------------------------------------- (vii) DEC-129（客戶 (14)）
def _dec129() -> str:
    d = _read("docs/DECISIONS.md")
    return d[d.index("### DEC-129｜"):]


def test_dec129_has_verbatim_customer_text_and_account_area_rules():
    d = _dec129()
    a = d.index("```\n") + 4
    fence = d[a:d.index("\n```", a)]
    for must in ("Desktop 左側加入登入與狀態", "未登入：\n- \"登入\"\n- \"⬜ 尚未登入\"", "不得從 URL/query parameter 猜登入狀態",
                 "手機仍固定四格導航", "10. Desktop 左側有 Login + Auth Status", "11. Mobile 仍只有四格導航",
                 "強制移除不再適用的 Active Rules", "加 teeth test 防止舊行為復活"):
        assert must in fence, must
    for must in ("ui2_account", "不是 auth contract", "NUI2-AUTH-CONTRACT-GATE", "Opus 5.5＋High", "優先於 (13)", "S36", "S37"):
        assert must in d, must


def test_active_contract_lists_the_eleven_points_and_account_area_and_no_old_must_display_wording():
    t = _read(ACTIVE_REL)
    # R18 B 類：位置窗口與過期文字依賴改為全文＋R7 §2 等價不變式（G1 K1）
    assert "Active interpretation（11 點" in t
    assert "桌機固定左導覽" in t and "手機為上方五格導航" in t
    assert "手機仍只有四格導航" not in t                 # 防復活：過期現行主張不得回到本契約
    assert re.search(r"^###? §2\.5 .*Account Area", t, re.M)
    assert "不是 auth contract" in t and "從 URL／query parameter 猜登入狀態" in t and "不算獨立頁面" in t and "不開第六項" in t
    r7 = _read("docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md")
    for must in ("桌機左導覽", "手機上方五格", "不把私人資料/帳號/交易放網址", "真 OAuth"):
        assert must in r7, must
    # grep 證明：Active Contract 內不得有「L2／L3 必須顯示於四主頁」類有效措辭
    for bad in ("必須顯示於四", "L2／L3 必須顯示", "expander 必須存在", "OneBrain 只能讀 UI slice 的讀法是"):
        assert bad not in t, bad
    sm = _read("docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md")
    i = sm.index("### §0.4 導覽")
    assert BANNER not in sm[i:i + 1500] and "compact Account Area" in sm[i:i + 1500] and "由 URL／query 猜" in sm[i:i + 1500]
    pr = _read("PROJECT_RULES.md")
    assert "桌機 Account Area 與導覽" in pr and "舊 presentation 假設退出 Active" in pr


# ---------------------------------------------------------------- (viii) 客戶原文 fence 整段 sha256 釘住
# 值＝客戶 (13)／(14) 原文（總管轉交之全文，scratchpad customer_directive）的 sha256；fence 內任何一字被改都會紅。
_FENCE_SHA256 = {
    "### DEC-128｜": "ed26051734a3dc1df2aee6321ac218cda0b2439872006bf2f94090eff6272a87",
    "### DEC-129｜": "210c1c2d55e2f37f7a5e0fcb809f3c43539609b72ede829bcc195ea707fdcf79",
    "### DEC-130｜": "dc28ea44aab00f12d3a0eb4977c517550385a60616ae8dd5c7a51b9e7398899c",   # 客戶 (15) 覆核 PROVISIONAL (a)(b)(c)
    "### DEC-131｜": "4f7f8ee15add8b9dc54c57ddae11fba6320dbed1c917a27c1e8e5abddc692de9",   # 客戶 (17) 選 A 開始 P3（A2）
    "### DEC-132｜": "088c01425621fa7d46163813e304a23be872cb630aa863dfc6f89e3b4208c086",   # 客戶 (18) 覆核 #1009 兩灰區＋P2 文字線框先行
    "### DEC-133｜": "57e4269edbfd33b251a5a92673c539c045658c3b718adb6b99b1c0607779bbda",   # 客戶 (19) P2 線框有條件通過、開始 P2 施工
}


@pytest.mark.parametrize("head", list(_FENCE_SHA256))
def test_customer_fences_are_pinned_by_sha256(head):
    import hashlib
    d = _read("docs/DECISIONS.md")
    b = d[d.index(head):]
    a = b.index("```\n") + 4
    fence = b[a:b.index("\n```", a)]
    assert hashlib.sha256(fence.encode("utf-8")).hexdigest() == _FENCE_SHA256[head]


# ---------------------------------------------------------------- (ix) 章節橫幅逐節配對
_L23_LINE = re.compile(r"▸ *(為什麼|指標明細|原始資料表|完整分析|完整 6 欄表|L2|L3)|（L[23]）|↓ *L2|L2／L3 摺疊|▸ L[23]")


def _unbannered_sections(rel: str, text: str | None = None) -> list[str]:
    """每個『在 code fence 內含 ▸ L2／L3 行』的章節：從該章節標題到該行之間必須出現橫幅。回傳違規 `行號:標題`。"""
    lines = (text if text is not None else _read(rel)).split("\n")
    bad, head_idx, in_fence, fence_start = [], None, False, None
    for i, ln in enumerate(lines):
        if ln.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^#{2,3} ", ln):
            head_idx = i
            continue
        if in_fence and _L23_LINE.search(ln) and ("▸" in ln or "↓" in ln):
            seg = lines[head_idx:i] if head_idx is not None else lines[:i]
            if not any(BANNER in x for x in seg):
                bad.append(f"{i + 1}:{lines[head_idx] if head_idx is not None else '(top)'}")
    return sorted(set(bad))


@pytest.mark.parametrize("rel", ("docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md",))
def test_every_section_with_l2_l3_expander_lines_is_bannered_before_the_block(rel):
    assert _unbannered_sections(rel) == [], rel


def test_section_banner_pairing_has_teeth():
    """mutation：把 Wireframes §3.2 的章節橫幅拿掉 → 逐節配對必紅；且確實偵測得到有 ▸ L2／L3 行的章節。"""
    rel = "docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md"
    real = _read(rel)
    j = real.index(BANNER, real.index("### §16.2 "))
    mutated = real[:j] + "XX" + real[j + len(BANNER):]
    assert any("§16.2" in x for x in _unbannered_sections(rel, mutated))
    assert _unbannered_sections(rel, real) == []


LEGACY_ERA_2 = (
    "docs/vnext/INTERACTION_COVERAGE_MATRIX_2026-10-25.md",
    "docs/vnext/NEWUI_STAGE_B_DRAFT_2026-10-26.md",
    "docs/vnext/MARKET_PAGE_DECISION_GATE_2026-10-24.md",
    "docs/vnext/NEWUI_D25_B_COVERAGE_2026-10-27.md",
    "docs/vnext/VNEXT_PRODUCT_BLUEPRINT.md",
)


@pytest.mark.parametrize("rel", LEGACY_ERA_2)
def test_second_batch_of_legacy_era_documents_are_bannered(rel):
    head = _read(rel)[:4000]
    line = next(ln for ln in head.split("\n") if BANNER in ln)
    assert "DEC-128" in line and ACTIVE_NAME in line and "Legacy" in line, rel


@pytest.mark.parametrize("rel,needle", (
    ("docs/vnext/PRESENTATION_CONTRACT_vNext_2026-10-29.md", "DEC-128 S26/S40"),
    ("docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md", "DEC-128 S43"),
))
def test_audit_p2_sections_are_bannered(rel, needle):
    assert needle in _read(rel), (rel, needle)


# ---------------------------------------------------------------- (x) DEC-130（客戶 (15)：PROVISIONAL (a)(b)(c) 升 Active）
def _dec130() -> str:
    d = _read("docs/DECISIONS.md")
    return d[d.index("### DEC-130｜"):]


def _dec130_fence() -> str:
    d = _dec130()
    a = d.index("```\n") + 4
    return d[a:d.index("\n```", a)]


_BACKLOG_INDEX_HEAD = "## 已完成事項驗收索引"


def _backlog_parts() -> tuple[str, str]:
    """BACKLOG（客戶 R18：只留未結條目＋驗收索引）→ (未結區, 驗收索引區)。"""
    b = _read("docs/BACKLOG.md")
    i = b.index(_BACKLOG_INDEX_HEAD)
    return b[:i], b[i:]


def _open_row(item_id: str) -> str:
    op, _ = _backlog_parts()
    rows = [ln for ln in op.splitlines() if ln.startswith(f"| **{item_id}** |")]
    assert len(rows) == 1, (item_id, len(rows))
    return rows[0]


def _status(row: str) -> str:
    return [c.strip() for c in row.strip().strip("|").split("|")][1]


def _index_row(item_id: str) -> str:
    _, idx = _backlog_parts()
    rows = [ln for ln in idx.splitlines() if ln.startswith(f"| {item_id} |")]
    assert len(rows) == 1, (item_id, len(rows))      # 重複列＝互相矛盾的風險，一律不允許
    return rows[0]


def _strip_struck(text: str) -> str:
    """刪除線 `~~…~~` 內是「保留的舊字」，不算現行用法。"""
    return re.sub(r"~~.*?~~", "", text, flags=re.S)


_PROV_ABC = re.compile(r"PROVISIONAL[^\n]{0,6}\([abc]\)")


def test_dec130_fence_has_customer_text_and_effect_is_recorded():
    f = _dec130_fence()
    for must in ("(a) 有條件同意，需修正語意邊界", "Data State 仍只有五態", "不得新增第六態",
                 "⬜ 尚未接線不是 Data State。", "Capability / Implementation Availability",
                 "不得映射成 Not Evaluated、Missing、Unavailable 或任何第六態",
                 "必須拆成不同欄位／不同軸，不得混成單一 status", "\"Not Evaluated\" 仍保留原有正式語意",
                 "(b) 同意", "預設收合，不得搶主 UI", "不得讓這些功能把 🎯 主頁重新做成資料牆",
                 "(c) 同意", "\"?ui2_dev=1\"", "不放 sidebar", "不增加正式導航",
                 "不得將 \"ui2_dev\" query parameter 與正式 auth state 混用", "不能被當成登入證據",
                 "請從 PROVISIONAL 升為正式 Active interpretation", "NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT"):
        assert must in f, must
    d = _dec130()
    for must in ("升為正式 Active", "有條件同意", "兩軸", "⬜ 尚未接線", "Capability／Implementation Availability",
                 "ui2_dev", "不能被當成登入證據", "NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT",
                 "0 行 `src/`"):
        assert must in d, must


def test_dec128_provisional_block_is_marked_promoted_and_original_text_kept():
    d = _dec128()
    i = d.index("#### 四、⚠️ PROVISIONAL 判讀")
    near = d[i:i + 900]
    assert "已由 DEC-130 升為正式 Active" in near and "(a) 為「有條件同意」" in near
    # 原文一字未改
    assert "**(a) 資料健康度 Level 1 符號 ✅ ◷ ◇ ⛔ ⬜ 是「僅用於 👤 我的·資料健康度面」的別名**" in d
    assert "不得被引用為「客戶已核准」" in d and "不是客戶裁示" in d


def test_active_contract_no_longer_uses_provisional_abc_as_current_status():
    t = _read(ACTIVE_REL)
    live = _strip_struck(t)
    assert _PROV_ABC.findall(live) == [], _PROV_ABC.findall(live)
    assert "DEC-130 (a)(b)(c) 已是正式 Active" in t
    # 殘留的「撰寫組暫定」必須誠實標明、不得被寫成客戶已核准
    assert "撰寫組暫定" in t and "未經客戶覆核" in t


@pytest.mark.parametrize("rel", (
    "docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md", "docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md",
    "docs/vnext/NEWUI2_ARCHITECTURE_GATE_2026-11-02.md", "docs/vnext/FINAL_UI_SUPERSEDE_MAP_2026-11-02.md"))
def test_other_vnext_docs_do_not_keep_abc_as_provisional(rel):
    assert _PROV_ABC.findall(_strip_struck(_read(rel))) == [], rel


def test_project_rules_section_30_and_backlog_batch_table_treat_abc_as_active():
    pr = _read("PROJECT_RULES.md")
    sec = pr[pr.index("## 第 30 節｜"):]
    assert _PROV_ABC.findall(_strip_struck(sec)) == []
    for must in ("DEC-130", "`⬜ 尚未接線` 不是 Data State", "同一列同時需要兩者時**必須拆成不同欄位**",
                 "不能被當成登入證據", "預設收合、不搶主 UI"):
        assert must in sec, must
    op, idx = _backlog_parts()
    assert _PROV_ABC.findall(op + idx) == [], _PROV_ABC.findall(op + idx)
    gaps = _open_row("NUI2-DATA-HEALTH-FIELD-GAPS")
    assert "狀態(Data State)" in gaps and "接線(Capability)" in gaps
    assert "兩軸欄位分離" in gaps and "DEC-130" in gaps
    for item in ("NUI2-DATA-HEALTH-SYMBOLS-CONFIRM", "NUI2-AUDIT-SURFACE-CONFIRM"):
        assert f"**{item}**" not in op, item                  # 不得回到未結區
        assert "DEC-130" in _index_row(item), item
    assert "兩軸分離" in _index_row("NUI2-DATA-HEALTH-SYMBOLS-CONFIRM")


def test_independent_audit_item_is_kept_and_not_claimed_done():
    row = _open_row("NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT")
    assert _status(row) == "OPEN" and "closed" not in row.lower()
    _, idx = _backlog_parts()
    assert "NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT" not in idx      # 驗收索引不得把它列為已完成


_MAPPING_ROWS = (
    ("`✅ 正常`", "OK"), ("`◷ 可能過期`", "Stale"), ("`◇ 資料未備`", "Missing"), ("`⛔ 來源不可用`", "Unavailable"),
)


def _health_section(text: str) -> str:
    i = text.index("## §5 🗂 資料與設定 → 資料健康度")
    return text[i:text.index("## §6 Preview 控制")]


def test_active_contract_data_health_is_two_axis_separated():
    s = _health_section(_read(ACTIVE_REL))
    assert "### §5.1 Level 1 兩軸分離" in s
    # 四對映：符號 → Data State 軸 → 既有五態成員
    for sym, state in _MAPPING_ROWS:
        row = next((ln for ln in s.split("\n") if ln.startswith(f"| {sym} | Data State |")), None)
        assert row is not None and f"**{state}**" in row, (sym, state)
    # ⬜ 尚未接線 屬 Capability 軸、不對映任何 Data State
    cap = next(ln for ln in s.split("\n") if ln.startswith("| `⬜ 尚未接線` |"))
    assert "Capability／Implementation Availability" in cap and "不是 Data State" in cap and "無對映" in cap
    for st in ("**OK**", "**Stale**", "**Missing**", "**Unavailable**", "**Not Evaluated**"):
        assert st not in cap, st
    # 條文：不新增第六態、Not Evaluated 保留原義且不併入 ⬜、同列拆欄
    for must in ("**只有五態**：OK／Missing／Stale／Unavailable／Not Evaluated", "**不得新增第六態**",
                 "`Not Evaluated` **保留原有正式語意**", "**`⬜ 尚未接線` 不是 Data State**",
                 "⛔ 映射成 Not Evaluated、Missing、Unavailable 或任何第六態",
                 "Level 1 符號集**不含 Not Evaluated 的專用符號**", "Not Evaluated 另以**既有字樣**", "不併入 `⬜`（尚未接線）",
                 "必須拆成不同欄位", "`狀態(Data State)` 欄與 `接線(Capability)` 欄", "⛔ 單一 status 欄混用",
                 "只准出現在 `接線(Capability)` 欄"):
        assert must in s, must
    # Level 1 表格列本身也是兩欄（不是單一 status）
    l1 = next(ln for ln in s.split("\n") if ln.startswith("| **Level 1 使用者可讀摘要**"))
    assert "`狀態(Data State)`" in l1 and "`接線(Capability)`" in l1


def test_active_contract_health_example_rows_never_put_wiring_in_data_state_column():
    s = _health_section(_read(ACTIVE_REL))
    i = s.index("| 項目 | 狀態(Data State) | 接線(Capability) |")
    rows = [ln for ln in s[i:].split("\n")[2:] if ln.startswith("|")]
    assert rows
    for ln in rows:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        assert "尚未接線" not in cells[1], ln            # Data State 欄
        assert cells[1] in ("✅ 正常", "◷ 可能過期", "◇ 資料未備", "⛔ 來源不可用", "（不適用）"), ln


def test_active_contract_dev_surface_clauses_and_ui2_dev_is_not_login_evidence():
    s = _read(ACTIVE_REL)
    i = s.index("## §6 Preview 控制")
    sec = s[i:s.index("## §7 ")]
    for must in ("`?ui2_dev=1`", "developer-only surface", "不放 sidebar", "不增加正式導航", "production presentation 不依賴它",
                 "不曝光 secret／credential／raw developer diagnostics",
                 "`ui2_dev` query parameter 只能控制 developer preview surface", "不得與正式 auth state 混用",
                 "不能被當成登入證據"):
        assert must in sec, must
    # (b)：稽核面預設收合、🎯 不做成資料牆
    assert "預設收合、不搶主 UI" in s
    for must in ("選股條件只顯示精簡、人類可讀版本", "完整 rule detail／engineering detail 不上主頁",
                 "全部候選／CSV 為次層操作", "不得讓這些功能把 🎯 主頁做成資料牆"):
        assert must in s, must


# ---------------------------------------------------------------- (xi) DEC-131（客戶 (17)：P3／A2／T_new_1b 規格錯誤）
def _dec131() -> str:
    d = _read("docs/DECISIONS.md")
    return d[d.index("### DEC-131｜"):]


def test_dec131_records_a2_t_new_1b_error_and_transition_limit():
    d = _dec131()
    f = d[d.index("```\n") + 4:d.index("\n```", d.index("```\n") + 4)]
    for must in ("採用方案 A2", "完整 VM / Evidence 保留，只禁止 Human UI 渲染 L2/L3 evidence expander",
                 "修正測試不代表放寬驗收", "OneBrain 未來仍可從正式 headless Digest 取得完整 evidence"):
        assert must in f, must
    for must in ("T_new_1b 規格錯誤", "錯誤依據", "修正依據", "影響", "test_T_new_1b_vm_keeps_evidence_while_human_ui_hides_it",
                 "SHOWN_FOLDS", "過渡期使用者看不到完整說明", "REGIME_SEE_WHY", "P6 資料健康度承接",
                 "NUI2-P3-FRESH-SYSINFO-HIDDEN"):
        assert must in d, must


def test_p3_closure_is_recorded_in_backlog_and_active_contract():
    op, _ = _backlog_parts()
    assert "NUI2-PLAN1007-P3-T1B-TENSION" not in op
    row = _index_row("NUI2-PLAN1007-P3-T1B-TENSION")
    assert "closed（DEC-131）" in row and "test_ui2_p3_evidence_preservation" in row
    c = _read(ACTIVE_REL)
    assert "T_new_1b 驗收對象" in c and "過渡期限制（P3）" in c


# ---------------------------------------------------------------- (xii) P3 evidence baseline 檔 sha256 釘住（防無聲洗白）
#: `tests/fixtures/ui2_p3_evidence_baseline.json` 的 sha256。⚠ 重新產生 baseline 的流程（有意識的 evidence 變更才可做）：
#: ① `python -m tests.test_ui2_p3_evidence_preservation --regen` ② `sha256sum tests/fixtures/ui2_p3_evidence_baseline.json`
#: ③ 把新值填到下面 ④ PR 描述與 BACKLOG 說明為何 evidence 變了（不得是縮小）。
#: DEC-208（2026-11-20，G-2 有條件核准）重生：僅 `fake/p4_{market,hold,target}/cold/None` 的 cards／first_screen／context_rows 文字欄位變動
#: （「按 🚀 更新後載入（FAKE 示意）」→「FAKE 示意：尚未載入」；📊／💼 cold 下一步 override 刪除 → 既有 capability 欄）。舊值 fedfa62d…cb2a6。
#: DEC-209（W3-P1，2026-11-20，客戶同意）重生：僅 `real/p4_data/*` 九個 Real 狀態**新增**區塊 `data_freshness_items`（evidence 只增不減；
#: 其餘 78 個 key 逐欄不變）。舊值 ba1abae6…419ba。
#: DEC-211（C-OB-UI-FAKE-A1，2026-11-20，客戶設計確認＋總管裁示）重生：僅 `fake/p4_me/*`（6 場景×3 帳戶＝18 key）的 `sections.digest`
#: 由單一 `⬜ 尚未提供` 空槽欄位改為 8 欄固定靜態節錄（示意聲明＋節錄聲明＋6 句 ⬜ 缺值句）；其餘 69 個 key（含全部 Real）與 p4_me 其餘區塊逐值不變。舊值 e39cd203…e7a5。
#: DEC-214（B-UI2-STALE-COPY-1，2026-11-20，總管方案 B 授權）重生：僅 `real/p4_market/stale` **1 個 key**、2 行：台股卡的「有 detail」旗標 true→false、
#: detail 雜湊→null（L1 `stale_reason` 不再原樣當畫面 detail；chip「⚠ 過期 N 天」、資料日、來源逐值不變）。其餘 86 個 key 逐欄不變。舊值 235770bb…c7df0。
#: DEC-220（B-UI2-REAL-HOLDINGS-EXPECTATION-COPY-1，2026-11-21，#1199 comment 7056444741）重生：僅 `real/p4_target/*` **9 個 key** 的「是否需要行動」detail 雜湊
#: （「動作權威＝💼 持股」→「目前也無法查詢是否持有；持股頁與 OneBrain 的 Real 功能尚未開放」）；每 key 僅 1 行，其餘 78 個 key（含全部 FAKE）逐欄不變。舊值 d49a298f…1fd31。
_P3_BASELINE_SHA256 = "c5a0a1cb58135dae38429a59984d354fa56dea84110e0a30b9e25965a0dd03b8"


def test_p3_evidence_baseline_file_is_pinned_by_sha256():
    import hashlib
    got = hashlib.sha256((ROOT / "tests" / "fixtures" / "ui2_p3_evidence_baseline.json").read_bytes()).hexdigest()
    assert got == _P3_BASELINE_SHA256, (
        "evidence baseline 被改動。若是有意識的 evidence 變更：照本檔註解的四步驟重新產生並更新釘值；"
        "若不是，請還原——不得為了讓 evidence-preservation 測試通過而改 baseline。")


# ---------------------------------------------------------------- (xiii) DEC-132（客戶 (18)：兩灰區裁定＋Digest 缺口維持＋P2 文字線框先行）
P2_WIREFRAME_REL = "docs/vnext/NEWUI2_P2_TEXT_WIREFRAME_2026-11-04.md"


def _dec132() -> str:
    d = _read("docs/DECISIONS.md")
    return d[d.index("### DEC-132｜"):]


def test_dec132_fence_has_customer_text_and_records_both_rulings():
    d = _dec132()
    a = d.index("```\n") + 4
    f = d[a:d.index("\n```", a)]
    for must in ("維持不在四頁一般 Human UI 顯示", "未來由 P6「資料健康度」承接", "不得刪 VM、資料來源、provenance 或其他 Evidence",
                 "暫不恢復舊 L3 expander", "保留為後續使用者分析能力的設計候選", "不自行開工或新增公式",
                 "VM 保存不等於 Digest 已有", "未證實之前不得宣稱 OneBrain 可讀完整資料",
                 "本輪只授權提出線框與驗證資料欄位，不授權直接實作新版面", "TWII 最新收盤值不等於歷史圖表資料"):
        assert must in f, must
    # 落盤段（fence 之外）：兩項裁定、Digest 缺口維持、P2 不授權實作、文件措辭規則
    rest = d[d.index("\n```", a) + 4:]
    for must in ("裁定 1", "裁定 2", "仍 Pending／設計候選", "不是核准功能", "NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY",
                 "維持 open", "P2 線框待客戶驗收", "不授權任何實作", "NEWUI2_P2_TEXT_WIREFRAME_2026-11-04.md"):
        assert must in rest or must in d, must


def test_fresh_sysinfo_is_recorded_as_customer_ruling_not_overridable_reading():
    row = _index_row("NUI2-P3-FRESH-SYSINFO-HIDDEN")
    assert "DEC-132" in row and "客戶裁示" in row and "維持不在一般 Human UI" in row and "不得刪 VM" in row
    assert "實作組讀法" not in row and "可由總管／客戶推翻" not in row
    full = _open_row("NUI2-P3-FULL-TABLE-HIDDEN")
    assert "DEC-132" in full and "設計候選" in full and "不是核准功能" in full
    c = _read(ACTIVE_REL)
    assert "DEC-132" in c and "設計候選" in c and "不是核准功能" in c
    assert "🎯 跨季趨勢／完整分析" in c and "仍 Pending／設計候選" in c
    # 舊 DEC 原文不改（DEC-131 §三 第 3 點仍在）
    assert "是**總管可推翻的讀法**" in _read("docs/DECISIONS.md")


def _p2wf_violations(w: str) -> list:
    """P2 文字線框（現行義務版）的不變量；回傳違規名稱（供注入式負控驗證）。"""
    bad = []
    head = w[:1500]
    if "P2 已施工" not in head or "DEC-133" not in head or "不授權任何實作" not in head:
        bad.append("status-not-current")
    if "~~" in w or "📌" in w or "待客戶驗收" in w or "有意識的狀態更新" in w:
        bad.append("superseded-layer")
    if "OneBrain Outlook 位置" in w and "DEC-157" not in w:
        bad.append("onebrain-order-stale")
    for stale in ("手機四格", "手機底部四格", "## A. 現況首屏", "## G. 待客戶確認項", "▸ L2", "（L3）"):
        if stale in w:
            bad.append("stale:" + stale)
    if "，每日更新）」" in w and "已拿掉" not in w:
        bad.append("stale-source-text")
    if "來源字串「每日更新」" in w.replace("DEC-191 已刻意拿掉來源字串的「每日更新」", ""):
        bad.append("stale-frequency-evidence")
    if re.search(r"[A-Za-z_/]+\.py:\d+", w):
        bad.append("line-number-pointer")
    if "`OneBrain Outlook`（§7）→ Primary" in w or "「🤖 OneBrain Outlook ⬜ 尚未提供 …」→「Primary" in w:
        bad.append("old-onebrain-order-row")
    for must in ("DEC-191", "本欄不引", "NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "DEC-157", "以 Wireframes §2.1", "DEC-122 Q3=A", "DEC-127",
                 "TWII 最新收盤值≠歷史圖表資料", "不繪製假走勢線", "TWII_SOURCE_TEXT", "get_twii_trend_view(n)",
                 "⛔ 手寫「日頻」", "DEC-133 G-1＝A", "DEC-133 G-2＝B", "G-3＝A", "≥160px", "T_new_6", "`GRADUATED_TEETH`",
                 "⛔ 改寫成 TWSE", "⛔ 補今天", "freshness", "不增不減", "## 2. P2 現行呈現義務", "## 3. 驗收準則與施工邊界",
                 "## 4. 資料位置對照", "## 5. 限制與未驗"):
        if must not in w:
            bad.append("missing:" + must)
    return bad


def test_p2_text_wireframe_is_current_obligation_doc_not_pending_acceptance():
    w = _read(P2_WIREFRAME_REL)
    assert _p2wf_violations(w) == []
    # 注入式負控（同強度）：任一違規注入後守衛必轉紅
    assert "superseded-layer" in _p2wf_violations(w + "\n~~舊~~")
    assert "superseded-layer" in _p2wf_violations(w + "\n待客戶驗收")
    assert "status-not-current" in _p2wf_violations(w.replace("P2 已施工", "P2 待施工"))
    assert "stale:## G. 待客戶確認項" in _p2wf_violations(w + "\n## G. 待客戶確認項")
    assert "stale-source-text" in _p2wf_violations(w.replace("來源 Yahoo）」", "來源 Yahoo，每日更新）」").replace("已拿掉", "已刪"))
    assert "line-number-pointer" in _p2wf_violations(w + "\nreal_feed.py:30")
    assert "stale-frequency-evidence" in _p2wf_violations(w + "\n來源字串「每日更新」")
    assert "old-onebrain-order-row" in _p2wf_violations(w + "\n「🤖 OneBrain Outlook ⬜ 尚未提供 …」→「Primary")
    assert "stale:手機底部四格" in _p2wf_violations(w + "\n手機底部四格")
    for must in ("⛔ 手寫「日頻」", "⛔ 改寫成 TWSE", "不繪製假走勢線", "G-3＝A", "DEC-157", "TWII_SOURCE_TEXT"):
        assert any(v.startswith("missing:") for v in _p2wf_violations(w.replace(must, ""))), must


def test_dec132_is_wired_into_backlog_state_handoff_and_checklist():
    assert "DEC-132" in _index_row("NUI2-P3-FRESH-SYSINFO-HIDDEN")
    assert "## 63. DEC-132" in _state_chain()
    tail = _handoff_block("Safe Handoff（2026-11-04 DEC-132")   # 9C A9：ID 鍵取段
    assert "客戶驗收 P2 文字線框" in tail and "驗收通過前不得實作" in tail and "設計候選" in tail
    assert "## §20 DEC-128／DEC-130／DEC-132" in _read(AUDIT_DOC)
    op, _ = _backlog_parts()
    assert "NUI2-ACTIVE-CONTRACT-VS-WIREFRAME-RISK-ORDER" not in op
    r = _index_row("NUI2-ACTIVE-CONTRACT-VS-WIREFRAME-RISK-ORDER")
    assert "已判定" in r and "DEC-133" in r
    # Digest 缺口維持未結（不得被本批結案）
    dg = _open_row("NUI2-EVIDENCE-COVERAGE-PREFLIGHT")
    assert _status(dg) == "OPEN" and "未驗" in dg and "DEC-132" in dg
    assert "AST 靜態" in dg and "動態 import" in dg and "不得宣稱 OneBrain 可讀完整資料" in dg


def test_no_document_claims_onebrain_can_read_complete_data():
    """DEC-132 §三 文件措辭規則：不得宣稱 OneBrain 可讀完整資料／evidence 已在 Digest（反向守衛，僅掃本批新增文件）。"""
    for rel in (P2_WIREFRAME_REL,):
        w = _read(rel)
        for bad in ("OneBrain 可讀完整資料已", "evidence 已在 Digest", "Digest 已涵蓋"):
            assert bad not in w, (rel, bad)


def test_audit_checklist_section_24_is_not_self_checked_and_wireframe_discloses_g3():
    c = _read(AUDIT_DOC)
    sec = c[c.index("## §20 DEC-128／DEC-130／DEC-132"):]
    assert "[ ]" in sec and not re.search(r"\[[xX]\]", sec), "§20 不得自勾"
    w = _read(P2_WIREFRAME_REL)
    assert "G-3＝A" in w and "≥160px" in w and "不增不減" in w
    # G-2＝B：頻率欄省略，不得手寫「日頻」（DEC-133 客戶裁示）
    assert "DEC-133 G-2＝B" in w and "⛔ 手寫「日頻」" in w


# ---------------------------------------------------------------- (xiv) DEC-133（客戶 (19)：P2 線框有條件通過、P2 施工、最新收盤參考誠實性）
def _dec133() -> str:
    d = _read("docs/DECISIONS.md")
    return d[d.index("### DEC-133｜"):]


def test_dec133_fence_has_customer_text_and_records_rulings():
    d = _dec133()
    a = d.index("```\n") + 4
    f = d[a:d.index("\n```", a)]
    for must in ("G-1＝A：空槽依內容高度，不預留 220px 灰框", "G-2＝B：SPEC 省略頻率，僅使用已存在且可驗證的來源／資料日／缺值政策",
                 "不自行寫「日頻」", "G-3＝A：接受手機指標卡移至第一屏下方",
                 "今日主要風險 → OneBrain Outlook → 台股 Primary 空槽 → 核心指標卡",
                 "必須明確標示為「最新收盤參考」", "不得讓使用者誤以為主圖已有正式歷史序列",
                 "不接歷史資料、不畫假走勢、不新增 MA、不修改 canonical 或 VM schema",
                 "導覽餘裕維持既有 ≥160px 的驗收門檻；未達就停止，不擅自更改設計",
                 "T_new_6 真正修好後轉綠，移除對應 xfail"):
        assert must in f, must
    rest = d[d.index("\n```", a) + 4:]
    for must in ("G-1＝A", "G-2＝B", "G-3＝A", "最小文字勘誤", "最新收盤參考", "Real Feed／OneBrain／Digest 授權", "歷史序列接線授權"):
        assert must in rest, must


def test_dec133_is_wired_into_backlog_state_handoff_checklist_and_contract():
    assert "DEC-133" in _index_row("UI correction P2")
    r = _index_row("NUI2-ACTIVE-CONTRACT-VS-WIREFRAME-RISK-ORDER")
    assert "DEC-133" in r and "客戶已確認" in r
    assert "## 64. New UI2 UI Correction P2" in _state_chain()
    h = _handoff_chain()
    tail = _handoff_block("Safe Handoff（2026-11-04 DEC-133")   # 9C A9：ID 鍵取段
    assert "待客戶從 P6" in tail and "P7" in tail and "客戶未選定不動工" in tail and "設計候選" in tail
    assert h.rindex("Safe Handoff（2026-11-04 DEC-133") > h.rindex("Safe Handoff（2026-11-04 DEC-132")   # 最末（DEC-173 Q1 後＝串接鏈中的時序先後）
    c = _read(AUDIT_DOC)
    assert "[ ]" in c and not re.search(r"\[[xX]\]", c), "清單全檔不得自勾"
    assert "SPEC｜最新收盤參考｜<來源>｜資料日 <as_of>｜缺值不補" in c and "不寫「日頻」" in c
    ac = _read(ACTIVE_REL)
    assert "DEC-133" in ac and "客戶確認" in ac and "**手機**：市場目前狀態（五態；⛔ 偏多／中性／偏空）→ Risk Cap" in ac
    w = _read(P2_WIREFRAME_REL)
    assert "P2 已施工" in w[:600] and "DEC-133" in w[:600] and "~~" not in w          # 現行義務版：無刪除線／待驗收狀態
    # 舊 DEC 原文不改：DEC-132 fence 的 sha256 仍釘（見 _FENCE_SHA256）；此處只確認 DEC-132 區段仍在
    assert "### DEC-132｜" in _read("docs/DECISIONS.md")


def test_p2_text_is_honest_about_latest_close_reference():
    """DEC-133 §三：本批新增文件不得宣稱主圖已有歷史資料／OneBrain 可讀完整資料（反向守衛）。"""
    op, idx = _backlog_parts()
    p2 = _index_row("UI correction P2")
    for sec in (_dec133(), p2, op + idx):
        for bad in ("主圖已有歷史資料已", "OneBrain 可讀完整資料已", "evidence 已在 Digest", "Digest 已涵蓋"):
            assert bad not in sec, bad
    for sec in (_dec133(), p2):
        assert "最新收盤參考" in sec


def test_strict_xfail_count_is_three_after_p2():
    src = _read(TEETH_REL)
    assert src.count("@_xfail(") + src.count("@_xfail130(") == 3        # T_new_3／7／8



ARCH_DOC = "docs/vnext/NEWUI2_ARCHITECTURE_GATE_2026-11-02.md"


def _arch_violations(t: str) -> list:
    bad = []
    if "R6 錨點註記" in t or "~~" in t or BANNER in t or "SUPERSEDED / HISTORICAL" in t or "📌" in t:
        bad.append("superseded-layer")
    if "### §1.4 四頁 IA" in t or "## §3 四頁 textual wireframe" in t or "只維持 **1. 📊 市場　2. 🎯 標的　3. 💼 持股　4. 👤 我的**" in t:
        bad.append("four-page-as-current")
    if "PENDING G1" in t or "PENDING G2" in t or "待客戶核准" in t:
        bad.append("pending-gate-as-current")
    for stale in ("（）", "舊稱「」", "（尚不存在；", "0 production caller", "Aggregator 仍未實作", "System Action State` 層**不存在**",
                  "每頁底部固定 OneBrain", "檔頭標題仍為「四頁」歷史線框", "尚無線框（待補）"):
        if stale in t:
            bad.append("stale-or-empty:" + stale)
    for must in ("`src/ui2/**`（shell／components／views）", "DEC-222", "⛔ cutover 前改 `app.py` 預設入口", "舊稱「系統動作彙整層」停用",
                 "`PAGE_LABELS` 為準", "全寬單一 OneBrain 分析槽", "「資料與設定」頁不呼叫投資 AI", "「資料與設定」整頁線框未核准"):
        if must not in t:
            bad.append("missing:" + must)
    for must in ("NEWUI2_CURRENT_TARGET_R7_2026-12-07.md", "### §1.4 五頁 IA（現行，R7）", "資料與設定", "## §4 View Model boundary",
                 "### §4.6 System Action Aggregator 正式契約", "## §11 Decision Gates（已裁示）", "Q1=A", "Q2=A", "Q4=A",
                 "Human UI ViewModel ≠ Decision Digest", "?ui2_dev=1", "Cutover ≠ Removal", "undeterminable"):
        if must not in t:
            bad.append("missing:" + must)
    return bad


def test_architecture_gate_is_current_five_page_and_keeps_approved_boundaries():
    t = _read(ARCH_DOC)
    assert _arch_violations(t) == []
    assert "superseded-layer" in _arch_violations(t + "\n~~舊~~")
    assert "superseded-layer" in _arch_violations(t + "\n📌 舊註")
    assert "four-page-as-current" in _arch_violations(t + "\n### §1.4 四頁 IA")
    assert "pending-gate-as-current" in _arch_violations(t + "\n待客戶核准")
    assert any(v.startswith("missing:") for v in _arch_violations(t.replace("Cutover ≠ Removal", "")))
    assert any(v.startswith("missing:") for v in _arch_violations(t.replace("Q2=A", "")))
    assert "stale-or-empty:（）" in _arch_violations(t + "\nSystem Action Aggregator（）")
    assert "stale-or-empty:舊稱「」" in _arch_violations(t + "\n舊稱「」停用")
    assert "stale-or-empty:（尚不存在；" in _arch_violations(t + "\n（尚不存在；§6 提案")
    assert "stale-or-empty:0 production caller" in _arch_violations(t + "\n0 production caller")
    assert any(v.startswith("missing:") for v in _arch_violations(t.replace("⛔ cutover 前改 `app.py` 預設入口", "")))
    assert "stale-or-empty:每頁底部固定 OneBrain" in _arch_violations(t + "\n每頁底部固定 OneBrain 欄位")
    assert "stale-or-empty:檔頭標題仍為「四頁」歷史線框" in _arch_violations(t + "\n檔頭標題仍為「四頁」歷史線框")
    assert any(v.startswith("missing:") for v in _arch_violations(t.replace("「資料與設定」頁不呼叫投資 AI", "")))


def _ac_pc_row(t: str) -> str:
    return next((ln for ln in t.split("\n") if ln.startswith("| `PRESENTATION_CONTRACT_vNext` |")), "")


def _ac_topn_row_violations(row: str) -> list:
    """AC §10 表 PRESENTATION_CONTRACT_vNext 列須保留契約 §10 Top-N（DEC-128／SUPERSEDE_MAP S2 皆未取代）。"""
    bad = []
    if "§9、§10 Top-N、§11 R10" not in row:
        bad.append("missing-topn-keep")
    if "各頁實際 N 以 WIREFRAMES／DEC-121 為準" not in row:
        bad.append("missing-topn-note")
    if "DEFAULT_TOP_N" in row or "Top 5～10" in row:
        bad.append("rule-body-copied")
    return bad


def test_active_contract_cross_doc_row_keeps_presentation_contract_top_n():
    row = _ac_pc_row(_read("docs/vnext/" + ACTIVE_NAME))
    assert row and _ac_topn_row_violations(row) == []
    assert "missing-topn-keep" in _ac_topn_row_violations(row.replace("§10 Top-N、", ""))
    assert "missing-topn-note" in _ac_topn_row_violations(row.replace("各頁實際 N 以 WIREFRAMES／DEC-121 為準", ""))
    assert "rule-body-copied" in _ac_topn_row_violations(row + "Top 5～10")

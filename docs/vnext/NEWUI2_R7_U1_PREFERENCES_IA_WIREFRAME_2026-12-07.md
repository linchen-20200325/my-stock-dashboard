# R7-U1-IA-WIREFRAME｜通知／外觀偏好落點（👤 我的 → 🗂 資料與設定）IA 線框稿｜2026-12-07

> 派工 `R7-U1-IA-WIREFRAME`（AI2 → P1；依據 R7 §2：「資料與設定」含通知／外觀偏好、「我的」含帳號與本人風險期限偏好；O-GAP-AUDIT-b PASS c7482032352）。初稿基準 main `add02313`；**R7-U1-b 修訂（2026-12-07）**依 GPT c7482285495 與 AI2 對 D-U1-1～4 的裁定改寫 §3／§5／§6，並新增 §9（D-U1-4 研究）。修訂時 main＝`ed8ed105`，本修訂只動本檔（docs），`src/`、`tests/`、受保護 baseline 零變更。
> **本檔只是 UI 草稿先行（第 38 節）的文字線框：`src/`、`tests/` 零變更；不是實作、不是 Copy Gate 核准、不是 O1 PASS。** 不改 `PAGE_LABELS`、不動 OneBrain 位置、不碰 #1422 主題記憶／#1426 返回篩選、不碰桌機 grid。FACT＝讀 main（檔:行）；INFERENCE／RECOMMENDATION 另標。

## 1. 現況（FACT）
| # | 位置 | 內容 | 出處 |
|---|---|---|---|
| C1 | 👤 我的 `settings` 區塊（L1；標題「一般設定」） | 3 欄皆 `⬜`＋原因「此項目尚未開放」：`Strategy`、`Notifications`、`Display preference` | `src/services/ui2/real_canonical.py` L749–753；原因字串 L610 `_R_NOT_IN_BATCH` |
| C2 | 👤 我的 view 渲染順序 | 標題→首屏→（持股控制）→卡片→其餘區塊（含 `settings`）→頁底 OneBrain | `src/ui2/views/me.py` L18–24 |
| C3 | 外觀的**實際可用控制** | ①「暗色」`st.toggle`（key `ui2_dark`）在頂端狀態列；②「收合導覽」`st.toggle`（key `ui2_nav_collapsed`）在導覽工具區；皆為 session 內純 UI 偏好 | `src/ui2/shell/app.py` L34–35、L117–123 |
| C4 | 🗂 資料與設定 現行順序 | 標題→首屏（資料健康度⬜／下一步／CTA disabled）→🔌 連線診斷→卡片→區塊：`data_overview`（資料來源與連線，3 欄⬜）、`data_freshness_items`（各項明細，L2 已白名單預設收合） | `src/ui2/views/data.py` L105–110；`src/services/ui2/data_page.py` L19–22、L159–166 |
| C5 | 🗂 沒有任何偏好區塊；無投資 AI（`onebrain` 區塊不存在） | — | `data_page.py`（無 `settings`／`onebrain` key） |
| C6 | 與本搬移相關的既有守衛／測試 | `tests/test_ui2_digest_excerpt_parity.py` L235 斷言 👤 區塊 id 序＝`["settings","digest","registry","fresh","sysinfo","onebrain"]`（S3-b 為「尾端新增」先例）；`tests/fixtures/ui2_p3_evidence_baseline.json`（sha256 釘住，含各情境 👤「一般設定」）＋`tests/test_ui2_p3_evidence_preservation.py` | 見檔 |

## 2. R7 目標位置（R7 §2 原文）
- 🗂 資料與設定：「唯一全站四軸、完整明細、取數及分析紀錄、**通知／外觀偏好**、進階診斷」。
- 👤 我的：「候選池、觀察、綜合決策、提醒、帳號及**本人風險期限偏好**」。
- 「明亮預設、暗色與刷新偏好分列」（主題記憶另案 #1422，本稿不碰）。

## 3. 移動對照表（舊→新；一一對應；**不刪任何能力**）
| # | 舊位置（我的 `settings`） | 新位置 | 能力處置 | 備註 |
|---|---|---|---|---|
| 1 | `Notifications`（⬜，C1） | 🗂 偏好區塊內的「通知」列 | 原樣搬移（仍 ⬜＋既有原因；**不新增通知功能**，R7 §8 站內提醒本身未實作） | 站內提醒的「有效／歷史提醒」屬 👤，不在此表 |
| 2 | `Display preference`（⬜，C1） | 🗂 偏好區塊內的「外觀」列（候選名 N1「外觀偏好」） | 搬移（占位態不變）；**既有真控制（C3 暗色／收合導覽）不搬、不複製**，維持原位 | D-U1-2＝方向 B：該列帶一句**說明**指向既有控制（候選 N2），**不**新增第二顆同 key 的暗色 toggle、**不**做假控制。理由：①不刪能力、②S1 CSS／證據依賴狀態列位置、③避免與 #1422 的 `theme` 鏡像交疊（INFERENCE） |
| 3 | `Strategy`（⬜，C1） | **留在 👤 我的**（D-U1-1 已裁） | 原樣保留，**不改名**、不宣稱與 R7「本人風險期限偏好」同義（N3） | 「Strategy」與「風險期限偏好」是否同一概念＝未核對，本稿不自擬對應 |
| 4 | 區塊標題「一般設定」 | 🗂 新偏好區塊沿用同標題「一般設定」；👤 保留 `Strategy` 的區塊亦沿用 | 標題重用既有字串（D-U1-3 已裁；N4 不改名） | 兩頁各一個同名區塊，頁名已區分 |

> **語意風險 R-1（INFERENCE，需 Copy Gate 先判）**：原 `Display preference` 欄是 `⬜ 尚未提供`（此項目尚未開放）。但外觀其實**已有真控制**（暗色、收合導覽）。若搬到 🗂 後該列仍顯示 `⬜ 此項目尚未開放`，同時又附一句「暗色可在頁面上方切換…」，同一列會同時說「未開放」與「可用」。建議該列的**狀態**不是「已提供」也不是 ⬜ 的錯誤暗示，而是「說明列」（以 N2 為主文、不套 ⬜ 狀態）。如何呈現（沿用 ⬜＋說明，或改為說明列）＝Copy／UI Gate，不由本稿決定。

## 4. 資料與設定 新順序（手機單欄；桌機只沿 DOM 順序，**不動 grid**）
`標題 → 首屏（資料健康度／下一步／CTA）→ 🔌 連線診斷 → 資料來源與連線 → 一般設定（通知、外觀）→ 各項明細（預設收合）`
| 視窗 | 首屏順序與要求 |
|---|---|
| **390px** | 頂端狀態列（含暗色 toggle）→ 五格導覽 → 標題 → 首屏摘要 → 連線診斷 → 資料來源與連線 → 一般設定 → 各項明細（收合）。單欄、無橫捲 |
| **320px** | 同 390；列內文字自然折行（既有 `overflow-wrap`）、無橫捲；偏好區塊兩列（通知／外觀）各自一行 `label＋⬜ 此項目尚未開放` |
| 設計理由（INFERENCE） | 偏好屬低頻設定：置於診斷與來源之後、明細之前；不擠首屏摘要（R7「首屏摘要固定」）；四軸（未接入，另案）日後預期放在連線診斷之前或之後，**本稿不預占位** |

## 5. 字串清單（沿用＝附出處；新字串＝產品草稿候選，非客戶核准）
**沿用（既有字串，附出處）**
| 字串 | 出處 |
|---|---|
| 「一般設定」（區塊標題） | `real_canonical.py` L750 |
| `Notifications`／`Display preference`／`Strategy`（欄名，現為英文） | `real_canonical.py` L751–753 |
| 「此項目尚未開放」（原因） | `real_canonical.py` L610 |
| `⬜ 尚未提供`（占位狀態字） | `shared/ui2_contract/text.py`（`TEXT_NOT_PROVIDED`） |
| 頁名「🗂 資料與設定」「👤 我的」 | `shared/ui2_contract/pages.py` |

**需要新字串（產品草稿候選；非客戶核准文案；仍須過 Copy／UI Gate）**
| # | 位置 | 候選（草稿） | 說明 |
|---|---|---|---|
| N1 | 🗂「一般設定」兩列的中文欄名 | 「通知偏好」「外觀偏好」 | 現為英文 `Notifications`／`Display preference`；是否中文化＝文案決定 |
| N2 | 「外觀偏好」列的說明（D-U1-2 方向 B） | 「暗色可在頁面上方切換，導覽收合可在導覽區調整。」 | 指向既有控制（C3）；**不是控制本身**；依 R-1 另判呈現方式 |
| N3 | 👤 我的 `Strategy` 欄名 | **不改**；不強制改名、不宣稱同義於「風險期限偏好」 | D-U1-1：Strategy 留 👤 |
| N4 | 兩頁同名「一般設定」 | **不改名** | D-U1-3：同名 |

## 6. 決定（AI2 依 GPT c7482285495 裁定；原待裁表於下方「歷史」保留）
| 決定 | 裁定 | 在本稿的落點 |
|---|---|---|
| D-U1-1 `Strategy` 去向 | 留在 👤 我的 | §3 第 3 列 |
| D-U1-2 外觀實際控制 | 方向 B：🗂 偏好區塊加外觀偏好說明，指向既有控制（狀態列暗色 toggle＋導覽收合 toggle）；不做第二顆同 key toggle、不做假控制 | §3 第 2 列、§5 N2、R-1 |
| D-U1-3 兩頁同名區塊 | 同名「一般設定」 | §3 第 4 列、§5 N4 |
| D-U1-4 搬移的保護契約處理 | 先研究「Human-UI-only 搬移、VM／evidence 不變、無重複顯示」可行性；不可行才做逐欄逐情境等價證明並由 O／D／G 獨立驗，再送客戶裁示保護契約；不改守衛、不接受單純 regen 或永久寬泛豁免 | §9 |

**歷史（初稿待裁表；已被上表取代）**：D-U1-1 推薦 A（留 👤）→ 已採；D-U1-2 初稿推薦 A（不指向），AI2 改裁方向 B；D-U1-3 推薦 A → 已採。

## 7. 實作階段注意（非本稿決定；INFERENCE／風險）
1. 搬移會改 👤 VM 區塊（移除 `settings` 的兩欄）與 🗂 VM（新增區塊）：須同步改 `test_ui2_digest_excerpt_parity.py` L235 與受保護 P3 baseline／preservation 測試；**baseline 受 sha256 保護**，更新程序與是否屬「舊→新必須全保留」＝需 O1＋D1 先判（先例 S3-b 只有「尾端新增」，本案是「移動」，**不假設可比照**）。
2. 動 `src/ui2/**` 與否：本搬移主要在 `src/services/ui2/*`（canonical）；若同時改 views，DEC-137 證據與 optin 第 5 份須同 commit 重生，兩 Streamlit 版（1.56.0／1.59.2）皆驗。
3. 320／390 兩視窗須在實作時量測（`measure_viewport.py` 現僅 390／1440／1280——L-320 量測切片若先行可共用）。
4. 不新增儲存／JS／cookie／依賴；不寫 URL。

## 8. 驗收清單（供 O1）
- [ ] §1 每個 FACT 的檔:行可複驗；C6 的測試名／行號屬實。
- [ ] §3 每個舊欄位都有新位置，無能力被刪（含 C3 真控制維持原位）。
- [ ] §5 沿用字串皆有出處；新字串僅「標出」，未自擬。
- [ ] 未改 PAGE_LABELS／OneBrain 位置／#1422／#1426／桌機 grid。

## 9. D-U1-4 研究：「Human-UI-only 搬移（VM／evidence 不變、無重複顯示）」是否可行（R7-U1-b）
> 方法：在**拋棄式** worktree（`origin/claude/stk-r7-u1-ia-wireframe-1796645000` 7aaae798 上）做兩個 PoC，各跑 `-m "not ui2_browser" tests/test_ui2_*.py tests/test_c3_layering_guard.py`（Streamlit 1.59.2）；**PoC 不 commit、不進任何 PR**，已 `git checkout src` 還原。FACT＝實測；INFERENCE／RECOMMENDATION 另標。

**共同做法**：👤 VM 的 `settings`（`Strategy`／`Notifications`／`Display preference`）**一字不動**；在 Human UI 渲染層（`views/_page.render_sections` 新增 field 層級隱藏，以 `(section_id, label)` 為鍵；`views/me.py` 傳入 `Notifications`／`Display preference`）不畫那兩欄。既有先例＝`render_sections(skip=…)`「只影響在哪畫、不影響 VM」（`_page.py`）與 L2／L3「VM 完整保留、Human UI 不渲染」（P3 設計）。

| PoC | 🗂 側怎麼拿到那兩列 | 實測（FACT） | 判讀 |
|---|---|---|---|
| A：🗂 VM 新增 L1 區塊 `settings`（兩欄，`data_page.py`） | 走 PageVM（符合「view 只渲染 PageVM」） | **43 failed／6323**。其中 5 為預期的 DEC-137 新鮮度（重量測即解）；**其餘 38 項落在 4 個檔案的 🗂 專屬或「與 base 逐位元相同」守衛**（各檔精確項數未逐檔記錄，不在此宣稱）：`test_ui2_data_freshness_items_w3p1`（🗂 區塊結構「恰一個 L2、固定序」等）、`test_ui2_digest_excerpt_parity`（committed fingerprint 比對）、`test_ui2_market_wired_status::test_n9_…_bit_identical_to_base`（他頁／🗂 與 base 逐位元相同；參數化最多）、`test_ui2_twii_kbar::test_default_path_is_byte_identical_to_the_pre_change_baseline`。**受保護 P3 baseline（`ui2_p3_evidence_baseline.json`）與 `test_ui2_digest_excerpt_parity.py` L235 區塊序斷言皆維持綠** | 👤 側「VM／baseline 不變」成立；但🗂 VM 新增區塊＝**資料頁 VM 變更**，會觸發上述守衛，**不是「無 VM 變更」** |
| B：不改任何 VM，在 `views/data.py` 內直接畫兩列（字串與 `FieldVM` 寫在 view） | 繞過 VM | 結果含我 PoC 的 `_md` 區域變數錯誤造成的大量連帶紅（**不採計**）；**與設計本質相關、可採計的 2 項**：`test_ui2_guards`「`src/ui2/views/data.py` capability marker NOT_PROVIDED 不在 Preview 允許清單」、`test_ui2_a11y_three::test_d2_every_section_title_site_is_level2_heading`（標題站點 9≠8） | 違反「view 只渲染 PageVM」與 view 層不得自帶 capability／標題字串的守衛；**不可行** |

**結論（INFERENCE，依上列實測）**
1. 嚴格版「VM 與 evidence **完全不變**、只改 Human UI」：**不可行**——🗂 要顯示就必須有資料來源：走 VM（PoC A）會改 🗂 VM 並觸發 🗂 專屬／bit-identical 守衛；不走 VM（PoC B）違反 view 層守衛。
2. 「**👤 VM／受保護 P3 baseline 不變**＋ 🗂 VM 純新增區塊」**技術可行**，且 P3 baseline 與 L235 維持綠；但需要**同批**更新 4 組 🗂 守衛的 base／fingerprint，這些守衛各自釘著「他頁與 base 逐位元相同」「🗂 區塊結構固定」——**這就是「保護契約」要客戶裁示的範圍**，不是單純 regen。
3. 另有**重複來源風險**（INFERENCE）：同樣兩個欄位同時存在於 👤 VM（不畫）與 🗂 VM（畫），文案若分別維護會漂移；需一條同源守衛（兩處 label／狀態／原因必須相等、且 `hide_fields` 的 label 必須存在於 👤 VM，否則改名時會靜默變成「兩頁都顯示」）。

**D-U1-4 下一步（依 AI2 裁定順序）**：因嚴格版不可行，下列為「逐欄逐情境等價證明」的**準備清單**（本稿只列計畫，未執行；不放寬任何守衛、不 regen baseline）：
| 證明項 | 範圍 | 負向對照（必須紅） |
|---|---|---|
| E1 👤 VM 等價 | P3 baseline 全部 `p4_me` 鍵（FAKE 六場景×三帳戶＋Real 九態）：`Strategy`／`Notifications`／`Display preference` 每欄 label／state／value／status／detail／來源／資料日雜湊與 baseline 相同 | 刪欄、改 state、改 detail、偷換 value 各自使 baseline 紅（既有行為，逐項實證） |
| E2 🗂 新欄位同源 | 🗂 兩欄（label／capability／原因）逐欄等於 👤 對應欄，涵蓋 Real 全部態與 FAKE 全部場景 | 任一欄缺、label 漂移、狀態被改為「已提供」、原因字串改動 → 紅 |
| E3 Human UI 單一顯示 | 每場景 DOM：`Notifications`／`Display preference` 只出現在 🗂、不在 👤；`Strategy` 仍在 👤 | 隱藏鍵拼錯、誤隱藏 `Strategy`、兩頁同時出現 → 各自紅 |
| E4 他頁不變 | 📊／🎯／💼 與 base 逐位元相同；🗂 除新增區塊外逐位元相同 | 意外動到他頁欄位 → n9 紅（既有） |
| E5 獨立驗證 | O／D／G 非作者各自重跑 E1–E4 與負向對照 | — |
完成 E5 後才進入「客戶裁示保護契約」（Decision Gate：改 🗂 守衛的 base 與 fingerprint 範圍）；**在此之前不改任何守衛、不 regen、不接受永久寬泛豁免**。

### Decision Gate 預告（尚未送客戶；待 E5）
| 方案 | 優點 | 缺點／風險 |
|---|---|---|
| X 依本節「👤 VM 不變＋🗂 VM 純新增＋同批更新 4 組 🗂 守衛」 | 👤 evidence 完整保留；搬移後單一顯示；最小範圍 | 需客戶核准改 🗂 守衛的 base；同源守衛要新增 |
| Y 暫不搬、只在 🗂 加純說明列（N2 指向既有控制），`Notifications`／`Display preference` 維持在 👤 | 不動 👤；風險最小 | 與 R7「通知／外觀偏好在資料與設定」尚未對齊（部分達成） |
| Z 永久寬泛豁免守衛 | 實作快 | **不接受**（AI2 已排除） |
**AI 總管推薦：Y 先行（可立刻做、風險最小）→ X 待 E1–E5 證明後再送客戶**。理由：Y 不觸及受保護契約，且仍能先解決「使用者找不到外觀入口」；X 的守衛範圍須客戶裁示。

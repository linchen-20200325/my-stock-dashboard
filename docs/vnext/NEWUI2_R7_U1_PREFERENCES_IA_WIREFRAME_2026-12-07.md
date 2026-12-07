# R7-U1-IA-WIREFRAME｜通知／外觀偏好落點（👤 我的 → 🗂 資料與設定）IA 線框稿｜2026-12-07

> 派工 `R7-U1-IA-WIREFRAME`（AI2 → P1；依據 R7 §2：「資料與設定」含通知／外觀偏好、「我的」含帳號與本人風險期限偏好；O-GAP-AUDIT-b PASS c7482032352）。基準 main `add02313`。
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
| 2 | `Display preference`（⬜，C1） | 🗂 偏好區塊內的「外觀」列 | 原樣搬移（占位）；**既有真控制（C3 暗色／收合導覽）不搬**，維持原位 | 理由：①不刪能力、②S1 CSS／證據依賴狀態列位置、③避免與 #1422 的 `theme` 鏡像交疊（INFERENCE）。「外觀」列是否另放說明連到實際控制＝待裁（D-U1-2） |
| 3 | `Strategy`（⬜，C1） | **留在 👤 我的**（對應 R7「本人風險期限偏好」） | 原樣保留 | 「Strategy」與「風險期限偏好」是否同一概念＝**待裁（D-U1-1）**；本稿不自擬對應 |
| 4 | 區塊標題「一般設定」 | 🗂 新偏好區塊沿用同標題；👤 保留 `Strategy` 時亦沿用 | 標題重用既有字串 | 兩頁各一個同名區塊可接受（頁名已區分）；是否改名＝新字串，交 Copy Gate（D-U1-3） |

## 4. 資料與設定 新順序（手機單欄；桌機只沿 DOM 順序，**不動 grid**）
`標題 → 首屏（資料健康度／下一步／CTA）→ 🔌 連線診斷 → 資料來源與連線 → 一般設定（通知、外觀）→ 各項明細（預設收合）`
| 視窗 | 首屏順序與要求 |
|---|---|
| **390px** | 頂端狀態列（含暗色 toggle）→ 五格導覽 → 標題 → 首屏摘要 → 連線診斷 → 資料來源與連線 → 一般設定 → 各項明細（收合）。單欄、無橫捲 |
| **320px** | 同 390；列內文字自然折行（既有 `overflow-wrap`）、無橫捲；偏好區塊兩列（通知／外觀）各自一行 `label＋⬜ 此項目尚未開放` |
| 設計理由（INFERENCE） | 偏好屬低頻設定：置於診斷與來源之後、明細之前；不擠首屏摘要（R7「首屏摘要固定」）；四軸（未接入，另案）日後預期放在連線診斷之前或之後，**本稿不預占位** |

## 5. 字串清單（只標出，不自擬）
**沿用（既有字串，附出處）**
| 字串 | 出處 |
|---|---|
| 「一般設定」（區塊標題） | `real_canonical.py` L750 |
| `Notifications`／`Display preference`／`Strategy`（欄名，現為英文） | `real_canonical.py` L751–753 |
| 「此項目尚未開放」（原因） | `real_canonical.py` L610 |
| `⬜ 尚未提供`（占位狀態字） | `shared/ui2_contract/text.py`（`TEXT_NOT_PROVIDED`） |
| 頁名「🗂 資料與設定」「👤 我的」 | `shared/ui2_contract/pages.py` |

**需要新字串（只標出，交 Copy Gate；不自擬）**
| # | 位置 | 為何需要 |
|---|---|---|
| N1 | 「通知」「外觀」兩列的中文欄名 | 現為英文 `Notifications`／`Display preference`；是否中文化＝文案決定 |
| N2 | 若「外觀」列要指向實際暗色／收合控制的一句說明（D-U1-2） | 目前無此說明字串 |
| N3 | 👤 我的「風險期限偏好」欄名（若與 `Strategy` 合併或更名；D-U1-1） | R7 用詞「本人風險期限偏好」，現行欄名為 `Strategy` |
| N4 | 兩頁同名「一般設定」若需區分（D-U1-3） | 同名可接受，改名＝新字串 |

## 6. 待裁（Decision Gate）
| 決定 | 方案 | 優點 | 缺點／風險 | 推薦 |
|---|---|---|---|---|
| D-U1-1 `Strategy` 去向 | A 留 👤、暫不改名｜B 併入並改稱「風險期限偏好」（N3） | A 零新字串、不預設與 R7 用詞同義；B 貼 R7 用詞 | B 需 Copy Gate 且須確認二者語意相同（`Strategy` 在現行契約的定義待核） | **A** |
| D-U1-2 外觀實際控制是否在 🗂 提供入口 | A 不搬、不指向（維持狀態列）｜B 🗂「外觀」列加一句指向說明（N2）｜C 在 🗂 另放第二顆暗色 toggle | A 最小、無新字串；B 可發現性較好 | C 兩個 toggle 共用 `ui2_dark`＝Streamlit 重複 key 衝突（FACT：同 key 重複 widget 會報錯）且與 #1422 交疊；B 需新字串 | **A**（B 待 Copy Gate 後再議；**不建議 C**） |
| D-U1-3 兩頁同名區塊 | A 同名｜B 區分命名 | A 零新字串 | B 新字串 | **A** |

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

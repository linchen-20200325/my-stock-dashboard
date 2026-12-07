# CLAUDE.md — 平台入口（my-stock-dashboard）

> 本檔只是平台自動注入用的**短入口**，不含規則本文，也不另列讀序。**唯一現行規則本文＝[`PROJECT_RULES.md`](PROJECT_RULES.md)**（STK-GOV-SINGLE-SOURCE；位階與授權依據見該檔第 0.1 節）。
> 平台注入的是會話啟動時的版本；規則版本有疑義時，以 `origin/main` 的 `PROJECT_RULES.md` 為準（第 36.1 節）。

## 啟動入口

新會話開始任何動作前，先讀 `PROJECT_RULES.md` 第 36.1、36.2、37.9 節與第 40 節 §1，再依角色讀第 36.2 節列出的條款。

| 要查什麼 | 去哪裡 |
|---|---|
| 共用必讀底線、治理指紋、版本變更時怎麼重讀 | `PROJECT_RULES.md` 第 36.1 節 |
| 角色→必要條款（GPT／AI2／UI 寫手／資料寫手／O1／D1／G 權利／C1） | 第 36.2 節 |
| 讀序（GitHub 實況→治理→五檔 SSOT→handoff→歷史） | 第 36.3 節 |
| 位階、射程、舊引用讀法 | 第 0 節（0.1、0.2） |
| 資料真實性最高原則（Fail Loud, Never Fake） | 第 40 節 §1 |
| 派工、複驗、Token 節流與防無效循環 | 第 37 節（37.9 為永久 Token 節流） |
| 客戶交付模式、請示邊界、UI 草稿先行；純安全守衛補強有限自主裁決（唯一權威＝38.4 A-6；原列逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w3b-claude-row`，sha256 `178e13be5b5d4cd7f1f9417a9dfe24232977bf7f8de354b2eaa6b18c749439bf`） | 第 38 節 |
| 動工閘門（沒實際 bug／沒具體需求→不要動）與 GC 範圍 | 第 39 節 |
| Model／Mode／Effort（不足才停手、降級只建議；9.0 為指標） | 第 18 節 |
| 架構分層、例外與待修（動新模組前） | 第 41 節 |
| Merge Gate、獨立 QA | 第 10 節、第 31.2 節 |

## 舊稱謂→現行節（完整對照表見 `PROJECT_RULES.md` 38.7 與各節標題「原 …」）

| 舊稱謂 | 現行落點 |
|---|---|
| 原 `CLAUDE.md` Governance Sync | 第 36 節 |
| 原 §-2／§-2.T | 第 37 節／37.9 |
| 原 §-1.5（v1、v3、A～G） | 第 38 節 |
| 原 §-1 | 第 39 節 |
| 原 §1～§7 | 第 40 節（子號保留為標籤） |
| 原 §8 | 第 41 節（8.x 保留為標籤） |
| 原 `PROCESS.md` §1／§2／§3／§4／§5 | 第 36.3、36.11 節／37.7、39.5／37.4～37.6／第 10、37.7 節／37.8 |

歷史文件（`docs/DECISIONS.md`、`docs/archive/`、`docs/vnext/` 等）內的舊引用不改寫，依上表換算。

B3 前兩檔完整原文（逐字、非現行）：`docs/archive/historical/CLAUDE_MD_PRE_B3_2026-12-06.md`、`docs/archive/historical/PROCESS_MD_PRE_B3_2026-12-06.md`。

## 不覆蓋

本入口與 `PROJECT_RULES.md` 不一致時，**以 `PROJECT_RULES.md` 為準**。本入口不覆蓋產品藍圖、金融語意、資料權利、安全與既有 Gate；裁示原文只在 #1199。

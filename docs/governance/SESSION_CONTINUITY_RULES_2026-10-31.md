# Session Continuity／Quota-Safe 補充規則

Status：現行治理補充。唯一現行規則本文＝`PROJECT_RULES.md`；本檔只保存其中**尚未涵蓋**的兩項義務。Durable checkpoint 的內容與時機（15 欄 Resume Checkpoint、額度風險模式）＝第 20 節；已授權下一步的靜默自主續行＝第 36.13 節；交接期間的出聲限制（Hard Output Gate）＝第 3 節。

## C2. 明確暫停指令優先於自動續行

客戶明示要求因額度或 context 耗盡而存檔、交接、暫停、停止或保護進度時，該指示優先於自動續行：先建立或同步 durable checkpoint（第 20 節），並在客戶恢復前不得開始下一個實作批次。

## C4. 恢復時重新評估 Model×Effort

恢復工作時，依實際下一步重新評估 Minimum Sufficient Effort（第 18 節）。不得僅因前一階段用過高成本模型就沿用；若實際 Model×Effort 已符合建議，不得要求客戶重新確認。

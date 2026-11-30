"""shared/fetch_wait_limits.py — 真取數「呼叫端有限等待」的具名常數（L0；R23.89／R23.90；P-M3a c7279389746）。

⛔ 只放常數與模組層一致性斷言：無 I/O、無時鐘、無執行緒。冷卻與 TTL **引用**既有 SSOT（`shared.fail_cooldown`、`shared.ttls`），不複製數字。

- `FETCH_WAIT_TIMEOUT_S`＝30 秒：呼叫端最長等待。依據＝L1 逐請求逾時 20 秒＋10 秒解析／排程餘裕（P-M3a）。**不是**嚴格實時 deadline，也不是底層
  DNS／HTTP 的取消保證；只保證「呼叫端的等待有上界（約 T＋排程抖動）」。單次提交的使用者等待最多約 30 秒。
- `MAX_LIVE_WORKERS`＝2：**存活工作緒總上限＝進行中＋已放棄但尚未實際退出**（原子涵蓋）。到上限即 fail closed，直到有緒實際退出；兩個永久卡住的緒
  會讓功能停用到程序重啟（刻意保守：寧停用不洩漏）。不得無上限；上限實例須由呼叫端持有單一份，**不得每請求重建**。
- 一致性：`FETCH_WAIT_TIMEOUT_S < FAIL_COOLDOWN_SEC < TTL_30MIN`（與 A 的快取以 `cooldown < ttl` 同風格）；於 import 時檢查，違反即 RuntimeError
  （不用 `assert`：`python -O` 會被剝除）。
"""
from __future__ import annotations

from shared.fail_cooldown import FAIL_COOLDOWN_SEC
from shared.ttls import TTL_30MIN

FETCH_WAIT_TIMEOUT_S: float = 30.0
MAX_LIVE_WORKERS: int = 2

if not (0 < FETCH_WAIT_TIMEOUT_S < FAIL_COOLDOWN_SEC < TTL_30MIN):
    raise RuntimeError("fetch wait limits must satisfy: 0 < timeout < cooldown < ttl")
if type(MAX_LIVE_WORKERS) is not int or MAX_LIVE_WORKERS < 1:
    raise RuntimeError("MAX_LIVE_WORKERS must be a positive int")

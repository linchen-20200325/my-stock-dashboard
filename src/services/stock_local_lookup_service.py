"""src/services/stock_local_lookup_service.py — 「本機日K檔查一檔」編排（L3；P-M2g／GitHub #1199 R23.52～R23.58）。

⛔ 本批**無 production caller**（不接線）：L5 之後才會取 `st.get_option`／`st.context.headers`、建 `LocalProof`、呼叫本檔。

═══ 職責 ═══
收一份 L0 `LocalLookupRequest`（內含 L5 取得的**原始證據** `LocalProof`），在 L3 內**自行重驗全部條件**
（不信任呼叫端布林），通過後才讀「使用者指定的本機資料夾」內的 CSV，經 L1 `parse_local_ohlcv_csv`、L2
`build_stock_research_facts`、L0 `build_quote_view`／`build_local_lookup_result` 組成 `LocalLookupResponse`。
任何失敗只回固定 `reason_code`（L0 `REASON_CODE_SET`），**不 raise、不洩漏路徑／檔名／內容／例外原文**。
**唯一會 raise 的情形**：`request` 本身不是 `LocalLookupRequest`（程式錯誤，固定訊息 TypeError）。
其餘一切（`request.proof` 不是 `LocalProof`、`environ`／`cwd`／`repo_root`／`now` 注入型別不符）**一律回固定碼
`bad_request`，不 raise**（list 與 query 一致；皆在任何檔案系統存取之前判定）。

═══ 層級（CLAUDE.md §8.2）═══
L3。可 import L0（`shared.*`）、L1（`src.data.stock.*`）、L2（`src.compute.strategy.*`）。
⛔ 不 import streamlit／requests／src.ui*／src.ui2／logging；不 print；不落盤、不連網、不快取、無全域可變狀態。
模組層無 I/O 副作用（只有常數）。

═══ 判定順序（固定；先失敗者勝；每次呼叫都重驗，無快取）═══
 0. 型別：`request` 非 `LocalLookupRequest` → TypeError；op 不認得、`request.proof` 非 `LocalProof`
    （含 duck-type／`object.__new__` 缺欄位）、`environ` 非 Mapping、`cwd`／`repo_root` 非 str／PathLike、
    `now` 非 aware datetime → `bad_request`（無檔案系統存取）
 1a. 平台：`os.name`（可注入 `os_name`）不是 `"posix"` → `not_enabled`。理由：非 POSIX 平台（Windows／java…）尚無路徑安全
    測試（無 O_NOFOLLOW／O_DIRECTORY／dir_fd），unknown≠safe，故視為未啟用。**先判平台、再判 env**。
 1b. `UI2_LOCAL_OHLCV_DIR` 缺或空字串 → `not_enabled`（**此前此後皆未碰檔案系統**：連 cwd 都不取）
 2. `proof.bind_address` ∉ {127.0.0.1, localhost, ::1}（None／空／0.0.0.0／其他）→ `bind_not_loopback`
 3. `proof.headers_present` 非 True → `no_request_context`
 4. `proof.request_host` ∉ {127.0.0.1, localhost, ::1}（None 或 `::1:8501` 這類未括號 IPv6 原樣）→ `host_not_loopback`
 5. `proof.proxy_header_names` 非空 → `proxy_headers_present`
 6. 託管負向證據（cwd、cwd resolve 後、repo_root resolve 後任一以 `/mount/src` 開頭，或 `STREAMLIT_SHARING_MODE`／
    `STREAMLIT_RUNTIME_ENV` 任一非空）→ `hosted_runtime`
    （負向證據**只能多拒、不能單獨當隔離**；清單是 NV，見 `HOSTED_*` 常數）
 7. query：`now` 驗證；用 L1 `parse_local_ohlcv_csv(b"", symbol)` 探代號（INVALID_SYMBOL → `bad_request`；
    **不另寫第二套代號規則、不 import 私有符號**；探測不觸及檔案系統）
 8. 目錄：非 str／含 NUL／非絕對／`resolve(strict=True)` 失敗／非目錄 → `dir_invalid`；
    與 repo_root 或 cwd（皆 resolve 後）有祖孫關係（相等／祖先／子孫）→ `dir_inside_repo`。
    **以目錄 fd 為基礎**：resolve 後先 `stat(ctrl)`，再 `os.open(ctrl, O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)`，
    `fstat(fd)` 的 (st_dev, st_ino) 必須等於先前的 stat（否則 `dir_invalid`＝resolve 與 open 之間目錄被替換）；
    Linux 另以 `readlink(/proc/self/fd/<fd>)` 取 fd 的真實路徑，與 repo／cwd 做祖孫檢查（→ `dir_inside_repo`）
    並要求等於 resolve 結果（否則 `dir_invalid`）。**取不到 fd 的真實路徑（無 /proc／非 Linux）→ fail closed `dir_invalid`**
    （unknown≠safe；不退回「只靠 inode 比對」，因為 resolve→stat 之間的替換會讓 stat 與 open 一起看到被換掉的目錄）。
    之後 list 用 `os.scandir(fd)`、query 用 `os.open(name, flags, dir_fd=fd)`（平台支援時；否則退回路徑版）。fd 一律 try/finally 關閉。
 9a. list：非遞迴 scandir；只收「非符號連結的一般檔、小寫 `.csv`、非隱藏、可印字元、合 L0 檔名規則」；
    怪檔名**被過濾**而非使整體失敗（含 `st_nlink > 1` 的硬連結檔：`entry.stat(follow_symlinks=False)` 失敗亦跳過，
    使「被列出的一定能被查」）；排序；合格檔 > `MAX_LIST_FILENAMES` 或掃描項 > `MAX_SCAN_ENTRIES` → `dir_invalid`
    （**不截斷**：截斷會讓使用者以為清單完整，違反 §1；L0 回應無「已截斷」旗標，故 fail loud）
 9b. query：檔名不合規（同 list 規則）→ `file_invalid`；`resolve()` 後在 repo／cwd 內 → `dir_inside_repo`；
    不在受控目錄下、或與 `受控目錄/檔名` 不同（含任何符號連結）→ `file_invalid`；
    `os.open(O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK|O_BINARY，若平台有)` → `fstat` 非一般檔 → `file_not_regular`；
    `st_nlink > 1`（硬連結：可能是 repo 內檔案的另一個名字）→ `file_invalid`；
    `st_size`／實讀 > `MAX_FILE_BYTES` → `file_too_large`；其餘 OSError（含開檔時才發現的符號連結 ELOOP、檔不存在）→ `file_unreadable`
 10. 解析：`parse_local_ohlcv_csv` 非 OK（含 NO_DATA）→ `parse_failed` ＋ MISSING 態 vm（`close=None`；不稱「查無此股」；不補 0）
 11. 組裝：`rows_to_bars_frame` → `build_stock_research_facts(..., basis_verified=False)`（**關鍵字、明傳 False**；本機匯入口徑
     只是使用者聲明）→ `staleness_days(as_of, today=台北日) > STALE_DAYS_DAILY` → `build_quote_view(fetched_at=None)` →
     `build_local_lookup_result(as_of=ISO 字串, source_user_declared=True)`。組裝中的 ValueError／ArithmeticError → `parse_failed`
     ＋ MISSING 態 vm（不以 ok 呈現）；quote 非 OK／STALE（例如收盤超出顯示範圍）亦同。

═══ 取得日 ═══
`fetched_at` 一律 None → 畫面「抓取時間未知」。**不讀 mtime、不用匯入時間、不接受 acquired_on。**

═══ 研究證據（R23.94 U1；選用旁路，預設輸出不變）═══
`run_local_lookup_with_evidence` 回 `(LocalLookupResponse, StockResearchEvidence | None)`：回應與 `run_local_lookup` **逐位元相同**；證據只在**成功的 query**
由**同一次** `imp`／`facts`／`days`（資料日→`staleness_days`）呼叫既有 `build_stock_research_evidence` 取得（`fetched_at=None`＝未知、`source_user_declared=True`；
口徑旗標由 facts 的 `basis_verified=False` 決定，adapter 沒有升格途徑）。**不重算 facts、不第二次解析／取數、不手造 assembly**。
證據組裝失敗（任何 `Exception`，含 RuntimeError／KeyError／OverflowError／MemoryError 等）→ 證據為 `None`、**不阻原價量查詢**（回應與預設逐位元相同）、不帶例外原文、
不記 log（本檔守衛禁用 logging；失敗值＝`None`）；`BaseException` 不吞；證據只存在於本次回傳值，**不存 session／cache／檔／Sheet**。
`run_local_lookup` 本身的簽名與行為不變；L0 `LocalLookupResponse`／VM 尚無承載欄位（由 B 後續接 L0／L5），故以回傳 tuple 旁路交付。

═══ 薄入口：`run_local_lookup_with_research_evidence`（R23.95／R23.96；回傳**既有** `LocalLookupResponse`）═══
簽名與 `run_local_lookup` 完全相同。內部**只呼叫一次** `run_local_lookup_with_evidence`（同次解析、同次 facts；不重讀檔、不重算），再以 L0 純呈現 helper
`with_research_evidence(response.vm, evidence)` 把證據掛成 VM 的可選唯讀欄位 `vm.research_evidence`，放回新的 `LocalLookupResponse`（其餘欄位原樣）。
- **無證據分支逐位元不變**：證據為 None、回應非 ok／無 vm／`vm.has_data` 為 False（list、錯代號、任何失敗、旗標關）→ **回傳原 response 物件本身**。
- **證據分支失敗隔離**：helper 擲 `LocalLookupEvidenceError`／任何 `Exception`（含代號或資料日與證據不符、新鮮度矛盾）→ 回原 response（證據清除、價量保留、無原文）；
  `BaseException` 不吞。只此一處捕捉，**不吞原查詢失敗**。
- **新鮮度未知（`days=None`／負值）**：quote／chip 沿用 `_assemble` 既有行為（無證據輸出不變，仍視為過期）；**證據分支**由 L0 helper 以既有「⬜ 無法判定」取代卡頭，
  不得同時出現「資料正常」「資料過期」（由測試以 helper 實際輸出釘住）。本層不改正式規則。
- 不把 tuple／證據物件交給 L5／session；無持久化、無模組層可變狀態、無 logging（本檔守衛禁用）。

═══ 表頭分流：英文本機日K契約 vs 使用者提交的 11549 單日表（R23.122 方案 B；**對外簽名不變**）═══
`_assemble` 在解析前以**位元組級**偵測表頭（只解碼第一行；允許**一個**開頭 UTF-8 BOM，與兩個解析器的編碼契約一致）：
- **TWSE**：第一行以 `csv.reader(strict=True)` 切欄後，**逐字等於** `TWSE_11549_HEADER` 的 11 個中文欄名且順序相同（不 strip、不模糊、不異體字）
  → 走 L1 `parse_twse_daily_ohlcv_csv`（單日、`fetched_at=None`）→ L3 `assemble_twse_source_facts`（`basis_verified=False`＋`basis_source='unverified'`）
  → 結果卡 VM；證據（若有 sink）由 `build_stock_research_evidence_from_assembly` 單次組裝（來源標籤＝組裝物的來源字串，逐字綁定）。
- **REJECT**（fail loud，回既有 `parse_failed`＋MISSING 態 vm；不兩欄猜格式）：表頭**不是**上述精確 11 欄，但任一欄（去頭尾空白／全形空白／BOM 後）
  **等於** 11 個中文欄名之一（少一欄、多一欄、欄序互換、英文＋中文混合、全形空白填充、第二個 BOM…）。與舊解析器一致地**略過開頭的完全空白行**（R23.125 黃④）：
  空白行之後才出現的混合表頭同樣 REJECT；精確契約是「**第一行**」逐字吻合，故空白行後的精確 11 欄表頭**不**走 TWSE（落入 REJECT，fail loud）。
- **LEGACY**：其餘一切（英文歷史 CSV、任何與 11 欄名無交集的表頭）照舊走 `parse_local_ohlcv_csv`，行為與先前**逐位元相同**（本檔該段未改一行）。
TWSE 路徑的據實限制（R23.123）：
- **來源**：VM 與證據同一個封閉字串 `SOURCE_LABEL_USER_SUBMITTED_11549`（「使用者提交檔｜證交所上市個股日成交資訊（資料集 11549）｜授權 OGDL 第1版｜官方下載路徑未驗證」，≤64 字）。
  「使用者提交」是**取得方式**（非官方直抓、官方下載路徑／發布時間 NV），**不是**價格口徑的使用者聲明：VM 層與證據層的 declared 旗標**一致為 False**，口徑 `unverified`、
  `price_basis_verified` 恆為 False。解析器的既有來源常數與舊 TWSE 組合不動（本分支以 `dataclasses.replace` 只換組裝物的 `source`）。`fetched_at=None`＝抓取時間未知（不讀 mtime）。
- **兩個固定限制句**（L0 `USER_SUBMITTED_11549_LIMITATIONS`）：由本分支附加在證據的 `limitations`（L0 只許此來源含有）；僅單日一根、不補 0；量為檔內「成交股數」欄原值、單位未驗證。
- **口徑句（R23.125 黃①已修）**：L0 `build_local_lookup_result` 內建的 `notes[0]`（「價格口徑由使用者聲明為…」）對本分支不成立（沒有人聲明口徑）；
  `_assemble_twse` 在建完 VM 後**精確**把該句換成既有未驗字樣 `LIMITATION_BASIS_UNVERIFIED`（L2 facts 常數，與 L0 逐字相同），因此 `run_local_lookup`／
  `run_local_lookup_with_evidence`／薄入口成功／**證據組裝失敗回退**的 VM 一律不含「使用者聲明」。舊英文歷史路徑一個字不變（仍寫「由使用者聲明」）。
- 單日一根：MA／乖離／量比等由 facts 如實缺值（證據層原因碼 `insufficient_bars`），不複製成假歷史、不補 0。四價全空列（無成交價）與部分缺值沿用解析器的 fail-closed
  固定碼 → `parse_failed`（灰色缺值 VM，不是紅色錯誤），**不補 0、不宣稱停牌**。成交金額欄**不讀**、不推定單位。

═══ 本機 FinMind 帳號查一檔：`finmind_query`（#1199 R23.136；**本檔內的私有實作**，public surface 仍恰三個、對 `app_ui2` 的入口仍是薄入口一個）═══
同一個薄入口收 L0 新操作 `OP_FINMIND_QUERY`（`symbol` 必填、`filename` 必為 None；沒有檔案，不用虛擬檔名）。**沒有**第二個入口、**沒有**新模組、
**沒有**第二套 `_check_proof`／`_hosted`／loopback 判定——與本機日K檔路徑共用同一組私有 helper。單標的、**手動按需**、本人本機（Linux／loopback／非託管）、
本人免費 FinMind 帳號、**預設關閉**；每次呼叫恰一次 `fetch_stock_latest_ohlcv(strict=True)`（整個 production 只有這一個取數呼叫點），無 cache／落盤／logging／thread／重試／fallback。
**三態互斥（關／CSV／FinMind）**：CSV 旗標 `UI2_LOCAL_OHLCV_DIR` 現行不變；FinMind 旗標 `UI2_LOCAL_FINMIND` 必須**精確**等於 `"1"`；**兩者同時設定→fail closed
（`not_enabled`；不取數、不讀 token；list／query 與 finmind_query 一律拒絕）**。
判定順序（先失敗者勝）：型別（同上）→ 平台（非 posix→`not_enabled`）→ FinMind 旗標（缺／非 `"1"`→`not_enabled`）→ 互斥（CSV 旗標也已設→`not_enabled`）→ cwd 可取（否則 `hosted_runtime`）→
loopback 證明（共用 `_check_proof`）→ 託管負向證據（共用 `_hosted`）→ 代號（L0 `parse_ticker_input`；非法→`bad_request`、**不呼叫 fetch**）→
**token（只讀注入 `environ["FINMIND_TOKEN"]`；缺／空白→`credential_missing`，不發請求；⛔ 不讀 `st.secrets`／`get_finmind_token`／`src.config`；
此前的任何失敗都不會讀 token）**→ 取數（一次）。
L1 結果→回應（R23.138：失敗與缺值回應另帶 L0 封閉細分碼 `finmind_outcome`，L5 **只依它**選畫面字樣；粗粒度 `reason_code` 與 vm 仍依 L0 `FINMIND_OUTCOME_SHAPE`）：
OK→成功（同一次 facts＝VM＋證據；`fetched_at` 轉台北時間 aware）；`no_data`（HTTP 200＋JSON 200＋空 list）→`parse_failed`＋缺值 vm（outcome `no_data`）；
`invalid_data`（含 OK 卻無列、組裝失敗、收盤超出顯示範圍）→`parse_failed`＋缺值 vm（outcome `invalid_data`）——兩者灰色「資料未備」，**不稱查無／停牌／無成交**，且**不給重試提示**；
`fetch_transient`／`fetch_exception`（逾時／5xx／連線／402／429）→`fetch_transient`（outcome `transient`，可稍後再試）；
`fetch_rejected`→`fetch_rejected`（outcome `rejected`；對方拒絕或回應無法辨識，**原因無法判定**，重試無益）；
`fetch_refused`（送出前拒絕：憑證格式／固定官方 host／本機查詢元件不符，**未發請求**）→`credential_missing`＋outcome `refused`（**與缺憑證分述**：缺憑證的 outcome 是 `credential_missing`）；
`invalid_symbol`→`bad_request`（無 outcome）；**fetch 拋例外／回非預期型別／未知狀態／未知 error_code／來源或代號對不上（＝`fetch_error`）→`fetch_transient`＋outcome `fetch_error`**（沿既有紅卡「讀取失敗」，fail closed，不假成功、不猜原因、不帶原文）。**不回顯**遠端訊息／token／URL／例外原文。
口徑與來源：`price_basis_verified=False`、`basis_source='unverified'`；VM 與證據的 `source_user_declared` 一律 False（核准組合 `(SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT, False, False, unverified)`）；
L0 內建口徑句「由使用者聲明為…」在**所有**成功出口（含證據組裝失敗回退）預先精確換成 `LIMITATION_BASIS_UNVERIFIED`；量單位限制句 `LIMITATION_FINMIND_VOLUME_UNIT` 同時列在 VM `notes`
與證據 `limitations`（量為原值、單位未驗證）。

═══ 模式探知（#1199 R23.137；階段 2）═══
L5 需要知道「目前是本機日K檔模式還是本機 FinMind 帳號模式」才能畫對的表單。**同一個薄入口、既有 `list` 操作**：僅 FinMind 旗標（`UI2_LOCAL_FINMIND`＝`"1"`、CSV 旗標未設）時，
`list` 回 `LocalLookupResponse(op=list, ok=True, filenames=(), vm=None, source_kind=SOURCE_KIND_FINMIND_ACCOUNT)`（私有 `_finmind_mode_probe`）。
⛔ **無資料、不取數、不連網、不讀 token、不碰檔案系統**；閘門（旗標／互斥／cwd／loopback 證明／託管負向證據）與 `finmind_query` 同一組私有 helper（無第二套判定），
任一失敗＝同一固定失敗碼（L5 灰字、不取數）。兩旗標同時設定→`not_enabled`（fail closed）；CSV 模式的 `list`／`query` 與其回應**逐位元不變**（`source_kind` 為 None）；
僅 FinMind 旗標時的 CSV `query` 仍 `not_enabled`。
F7（來源列＋抓取時間）：`_assemble_finmind` 把 VM 的抓取時間列換成 L0 `format_taipei_fetched_at_text`（真 `fetched_at`，台北時間，截到分）；證據區同一格式由 L0 `with_research_evidence` 對**僅**本機 FinMind 帳號來源套用。

═══ 據實限制（NV）═══
- **中間目錄元件競態**：檔名以 dir_fd＋O_NOFOLLOW 開啟，fd 取得之後的目錄替換無效。「`Path.resolve()` → `stat(ctrl)`」之間
  的替換會讓 stat 與 open 一起看到被換掉的目錄，inode 比對抓不到，所以**唯一的防線是 Linux `/proc/self/fd` 真實路徑二次檢查**；
  **其餘平台（含 macOS）一律拒絕（`dir_invalid`）**，暫不支援，待實機驗證後再擴（不加入未實測的 F_GETPATH）。
- **Linux 上仍存在的更窄競態**：(a) readlink 比對通過之後，fd 所指的目錄若被 rename 到別處，fd 仍指向同一個 inode，讀到的仍是該目錄原本的內容
  （內容不變，但路徑已不是 ctrl）；(b) 能在受控目錄的上層搬動目錄的惡意者，可在 resolve 之後把**別處（含 repo 外）**的目錄 rename 到 ctrl 路徑，
  此時 readlink 回報的正是 ctrl，本檔看不出來——這種攻擊者本來就擁有受控目錄的寫入權，不在威脅模型內，但**未防**；
  (c) `/proc` 在 chroot／unshare mount namespace 下的路徑可能與 resolve 結果不同 → 只會多拒，不會多放。
- 目錄 fd 比對與 /proc 二次檢查**只在 POSIX**（`os_name == "posix"`）；非 POSIX 一律 `not_enabled`，本檔未於 Windows／macOS 實測。
- 硬連結：`st_nlink > 1` 一律拒（含使用者自己合法的硬連結檔）；`st_nlink == 1` 但內容是 repo 檔的**複製**無從得知。
- 託管標記清單（`HOSTED_*`）是推測的最小集，未對真實託管環境驗證。
- 本機性的**正向**證明只有 L5 提供的 proof 欄位；L3 只重驗欄位值，無法確認 L5 取值本身可信。
"""
from __future__ import annotations

import csv
import os
import stat
from collections.abc import Mapping
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract.local_lookup_request import (
    FINMIND_OUTCOME_CREDENTIAL_MISSING,
    FINMIND_OUTCOME_ERROR,
    FINMIND_OUTCOME_INVALID_DATA,
    FINMIND_OUTCOME_NO_DATA,
    FINMIND_OUTCOME_REFUSED,
    FINMIND_OUTCOME_REJECTED,
    FINMIND_OUTCOME_TRANSIENT,
    OP_FINMIND_QUERY,
    OP_LIST,
    OP_QUERY,
    REASON_BAD_REQUEST,
    REASON_BIND_NOT_LOOPBACK,
    REASON_CREDENTIAL_MISSING,
    REASON_DIR_INSIDE_REPO,
    REASON_DIR_INVALID,
    REASON_FILE_INVALID,
    REASON_FILE_NOT_REGULAR,
    REASON_FILE_TOO_LARGE,
    REASON_FETCH_REJECTED,
    REASON_FETCH_TRANSIENT,
    REASON_FILE_UNREADABLE,
    REASON_HOSTED_RUNTIME,
    REASON_HOST_NOT_LOOPBACK,
    REASON_NOT_ENABLED,
    REASON_NO_REQUEST_CONTEXT,
    REASON_PARSE_FAILED,
    REASON_PROXY_HEADERS_PRESENT,
    SOURCE_KIND_FINMIND_ACCOUNT,
    LocalLookupRequest,
    LocalLookupResponse,
    LocalProof,
)
from shared.ui2_contract.local_lookup_result import (
    TEXT_LIMIT_UNADJUSTED,
    build_local_lookup_result,
    format_taipei_fetched_at_text,
    with_research_evidence,
)
from shared.ui2_contract.quote_view import VALUE_BEARING, build_quote_view
from shared.ui2_contract.stock_research_evidence import (
    LIMITATION_FINMIND_VOLUME_UNIT,
    SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT,
    SOURCE_LABEL_USER_SUBMITTED_11549,
    USER_SUBMITTED_11549_LIMITATIONS,
    StockResearchEvidence,
)
from shared.ui2_contract.target_selection import SelectionStatus, parse_ticker_input
from src.compute.strategy.stock_research_facts import (
    BASIS_SOURCE_UNVERIFIED,
    LIMITATION_BASIS_UNVERIFIED,
    build_stock_research_facts,
)
from src.data.stock.stock_latest_ohlcv import (
    DEFAULT_LOOKBACK_DAYS,
    ERR_FETCH_EXCEPTION,
    ERR_FETCH_REFUSED,
    ERR_FETCH_REJECTED,
    ERR_FETCH_TRANSIENT,
    SOURCE_FINMIND_STOCK_PRICE,
    STATE_FETCH_FAILED,
    STATE_INVALID_DATA,
    STATE_INVALID_SYMBOL,
    STATE_NO_DATA,
    STATE_OK,
    TAIPEI_UTC_OFFSET_HOURS,
    StockLatestOhlcv,
    fetch_stock_latest_ohlcv,
    rows_to_bars_frame,
)
from src.data.stock.stock_local_ohlcv import MAX_FILE_BYTES, parse_local_ohlcv_csv
from src.data.stock.twse_daily_ohlcv import parse_twse_daily_ohlcv_csv
from src.services.stock_research_evidence_adapter import (
    build_stock_research_evidence,
    build_stock_research_evidence_from_assembly,
)
from src.services.stock_research_source_adapter import assemble_twse_source_facts

# ── 具名常數 ────────────────────────────────────────────────────────────
#: 啟用開關＋受控資料夾（絕對路徑）的環境變數名。
ENV_LOCAL_OHLCV_DIR = "UI2_LOCAL_OHLCV_DIR"
#: R23.136：本機 FinMind 帳號查一檔的啟用旗標（值必須**精確**為 "1"；預設關閉）與本人本機環境憑證的環境變數名（只引用名稱；值只在函式內傳給 fetch，不進任何回傳物件）。
#: 三態互斥（關／CSV／FinMind）：與 `UI2_LOCAL_OHLCV_DIR` 同時設定→fail closed。
ENV_LOCAL_FINMIND = "UI2_LOCAL_FINMIND"
FINMIND_ENABLED_VALUE = "1"
ENV_FINMIND_TOKEN = "FINMIND_TOKEN"
#: FinMind 取數視窗（日曆日；沿用 L1 預設，約 13 個月，足夠 240 日均線）與單次請求逾時秒數（L1 嚴格模式另夾上限 30 秒）。
FINMIND_LOOKBACK_DAYS = DEFAULT_LOOKBACK_DAYS
FINMIND_TIMEOUT_SECONDS = 15
#: 視為「本機」的位址／Host（精確比對；`::1:8501` 這類未括號 IPv6 不在其中）。
LOOPBACK_ADDRESSES: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
#: 託管負向證據（NV：推測的最小集，未對真實託管環境驗證；只能多拒，不能單獨當隔離）。
HOSTED_CWD_PREFIXES: tuple[str, ...] = ("/mount/src",)
HOSTED_ENV_MARKERS: tuple[str, ...] = ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV")
#: 清單上限：合格 CSV 檔數超過即 fail loud（不截斷）。
MAX_LIST_FILENAMES = 500
#: 掃描項上限（含非 CSV）：超過即 fail loud；防止對巨大資料夾做無界掃描。
MAX_SCAN_ENTRIES = 5000
#: Windows 保留裝置名（不分大小寫；含附加副檔名如 con.csv 亦保留）。list／query 共用的檔名述詞會拒絕。
WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"})
#: 唯一視為「已有路徑安全測試」的平台。
SUPPORTED_OS_NAME = "posix"
#: 檔名副檔名（小寫精確）。
CSV_SUFFIX = ".csv"
#: 讀檔分塊大小（bytes）。
_READ_CHUNK = 64 * 1024
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))

#: 使用者提交的 11549 單日表（資料集指定 CSV）的**精確** 11 欄中文表頭（順序固定；L3 的分流契約。R23.122 裁示：只有逐字吻合才走 TWSE 路徑）。
TWSE_11549_HEADER: tuple[str, ...] = (
    "日期", "證券代號", "證券名稱", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數")
#: 表頭偵測分類（本檔內部）。
_HEADER_TWSE = "twse"
_HEADER_REJECT = "reject"
_HEADER_LEGACY = "legacy"
_BOM = b"\xef\xbb\xbf"

#: os.open 旗標（平台沒有的旗標為 0；Windows 無 O_NOFOLLOW／O_NONBLOCK，見模組 docstring）。
_OPEN_FLAGS = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
               | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
#: 目錄 fd 的開啟旗標（平台沒有的旗標為 0）。
_DIR_FLAGS = (os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
              | getattr(os, "O_CLOEXEC", 0))
#: 平台是否支援以目錄 fd 開檔／scandir（不支援則退回路徑版；POSIX 之外本來就 `not_enabled`）。
_HAS_DIR_FD = (os.open in os.supports_dir_fd) and (os.scandir in os.supports_fd)
#: `LocalProof` 必備欄位（`object.__new__` 建出的空殼會缺欄位 → `bad_request`，不 raise）。
_PROOF_FIELDS = ("bind_address", "headers_present", "request_host", "proxy_header_names")
#: 本檔內部「通過」哨兵（不外洩）。
_OK = None


def _fail(op: str, code: str, vm=None, *, outcome: str | None = None) -> LocalLookupResponse:
    return LocalLookupResponse(op=op, ok=False, reason_code=code, vm=vm, finmind_outcome=outcome)


# ── A. 啟用與本機正向證明 ────────────────────────────────────────────────
def _hosted(environ: Mapping[str, str], cwd: object, roots: tuple[Path, Path] | None) -> bool:
    candidates = [os.fspath(cwd)]
    if roots is not None:
        candidates += [str(roots[0]), str(roots[1])]                # repo_root／cwd resolve 後
    if any(c.startswith(p) for c in candidates for p in HOSTED_CWD_PREFIXES):
        return True
    for key in HOSTED_ENV_MARKERS:
        v = environ.get(key)
        if v is not None and v != "":
            return True
    return False


def _is_loopback(value: object) -> bool:
    return type(value) is str and value in LOOPBACK_ADDRESSES      # 型別嚴格：非 str（含 list、str 子類別）一律不是本機


def _check_proof(proof: LocalProof) -> str | None:
    if not _is_loopback(proof.bind_address):
        return REASON_BIND_NOT_LOOPBACK
    if proof.headers_present is not True:
        return REASON_NO_REQUEST_CONTEXT
    if not _is_loopback(proof.request_host):
        return REASON_HOST_NOT_LOOPBACK
    if proof.proxy_header_names:
        return REASON_PROXY_HEADERS_PRESENT
    return _OK


# ── B. 受控目錄 ─────────────────────────────────────────────────────────
def _related(a: Path, b: Path) -> bool:
    """相等、a 是 b 的祖先、或 a 是 b 的子孫。"""
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def _resolve_roots(repo_root: object, cwd: object) -> tuple[Path, Path] | None:
    try:
        return Path(repo_root).resolve(), Path(cwd).resolve()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


def _controlled_dir(raw: object, roots: tuple[Path, Path] | None) -> tuple[Path | None, str | None]:
    if not isinstance(raw, str) or "\x00" in raw or not os.path.isabs(raw) or roots is None:
        return None, REASON_DIR_INVALID
    try:
        resolved = Path(raw).resolve(strict=True)
        if not resolved.is_dir():
            return None, REASON_DIR_INVALID
    except (OSError, RuntimeError, ValueError):
        return None, REASON_DIR_INVALID
    if any(_related(resolved, root) for root in roots):
        return None, REASON_DIR_INSIDE_REPO
    return resolved, _OK


# ── 檔名規則（list 與 query 共用：被列出的檔名一定能被查）──────────────────
def _name_ok(name: object) -> bool:
    if type(name) is not str or name in ("", ".", ".."):
        return False
    if name.startswith(".") or not name.endswith(CSV_SUFFIX):
        return False
    if "/" in name or "\\" in name or "\x00" in name:
        return False
    if ":" in name:                                               # Windows ADS／磁碟機代號（C:x.csv）；結尾空白或點已被 endswith(".csv") 涵蓋
        return False
    if name.split(".", 1)[0].rstrip(" ").upper() in WINDOWS_RESERVED_NAMES:   # con.csv、COM1.csv…
        return False
    return all(c.isprintable() for c in name)             # 含孤立 surrogate（非 UTF-8 檔名經 surrogateescape）：不可印 → 拒


# ── C. list ─────────────────────────────────────────────────────────────
def _list_names(dir_fd: int, ctrl: Path) -> tuple[tuple[str, ...] | None, str | None]:
    names: list[str] = []
    scanned = 0
    try:
        with os.scandir(dir_fd if _HAS_DIR_FD else ctrl) as it:
            for entry in it:
                scanned += 1
                if scanned > MAX_SCAN_ENTRIES:
                    return None, REASON_DIR_INVALID
                name = entry.name
                if not _name_ok(name):
                    continue
                try:
                    regular = entry.is_file(follow_symlinks=False)
                    linked = entry.stat(follow_symlinks=False).st_nlink > 1 if regular else False
                except OSError:
                    continue                                      # stat 失敗＝跳過該檔
                if not regular or linked:                         # 硬連結檔 query 必拒 → 不列出
                    continue
                names.append(name)
                if len(names) > MAX_LIST_FILENAMES:
                    return None, REASON_DIR_INVALID
    except OSError:
        return None, REASON_DIR_INVALID
    return tuple(sorted(names)), _OK


# ── 目錄 fd（防 resolve 與 open 之間的目錄元件替換；見模組 docstring「據實限制」）────────────
def _stat_dir(path: Path) -> os.stat_result:
    return os.stat(path)


def _fd_realpath(fd: int) -> str | None:
    """Linux：fd 的真實路徑（`/proc/self/fd/<fd>`）。取不到（非 Linux／無 /proc、`OSError`／`ValueError`），
    或 `readlink` 回的不是 str（bytes／int／None…），一律回 None → 呼叫端 fail closed（`dir_invalid`）。永不 raise。"""
    try:
        out = os.readlink(f"/proc/self/fd/{fd}")
    except (OSError, ValueError):
        return None
    return out if isinstance(out, str) else None


def _open_dir(ctrl: Path, roots: tuple[Path, Path]) -> tuple[int | None, str | None]:
    """開受控目錄 fd 並驗證它就是 resolve 時看到的那個目錄。成功回 fd（呼叫端負責關閉）。"""
    try:
        pre = _stat_dir(ctrl)
        fd = os.open(os.fspath(ctrl), _DIR_FLAGS)
    except OSError:
        return None, REASON_DIR_INVALID
    keep = False
    try:
        try:
            st = os.fstat(fd)
        except OSError:
            return None, REASON_DIR_INVALID
        if not stat.S_ISDIR(st.st_mode) or (st.st_dev, st.st_ino) != (pre.st_dev, pre.st_ino):
            return None, REASON_DIR_INVALID
        real = _fd_realpath(fd)
        if real is None:                                      # 取不到真實路徑：unknown≠safe → fail closed
            return None, REASON_DIR_INVALID
        real_path = Path(real)
        if any(_related(real_path, root) for root in roots):
            return None, REASON_DIR_INSIDE_REPO
        if real_path != ctrl:
            return None, REASON_DIR_INVALID
        keep = True
        return fd, _OK
    finally:
        if not keep:
            os.close(fd)


# ── D. query：開檔與讀取 ─────────────────────────────────────────────────
def _read_bytes(dir_fd: int, ctrl: Path, name: str,
                roots: tuple[Path, Path]) -> tuple[bytes | None, str | None]:
    cand = ctrl / name
    try:
        real = cand.resolve()
    except (OSError, RuntimeError, ValueError):
        return None, REASON_FILE_INVALID
    if any(_related(real, root) for root in roots):
        return None, REASON_DIR_INSIDE_REPO
    if not real.is_relative_to(ctrl) or real != cand:       # 符號連結逃逸（或受控目錄內的任何符號連結）
        return None, REASON_FILE_INVALID
    try:
        if _HAS_DIR_FD:                                      # 不用 exists()/is_file() 再開（TOCTOU）
            fd = os.open(name, _OPEN_FLAGS, dir_fd=dir_fd)   # 相對於已驗證的目錄 fd；O_NOFOLLOW 擋最後一段
        else:
            fd = os.open(os.fspath(cand), _OPEN_FLAGS)
    except OSError:
        return None, REASON_FILE_UNREADABLE                  # 含 ELOOP（開檔時才被換成符號連結）、不存在；不帶 errno 文字
    try:
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                return None, REASON_FILE_NOT_REGULAR
            if st.st_nlink > 1:                              # 硬連結：可能是 repo 內檔案的另一個名字
                return None, REASON_FILE_INVALID
            if st.st_size > MAX_FILE_BYTES:
                return None, REASON_FILE_TOO_LARGE
            chunks: list[bytes] = []
            total = 0
            while total <= MAX_FILE_BYTES:
                block = os.read(fd, min(_READ_CHUNK, MAX_FILE_BYTES + 1 - total))
                if not block:
                    break
                chunks.append(block)
                total += len(block)
        except OSError:
            return None, REASON_FILE_UNREADABLE
    finally:
        os.close(fd)
    if total > MAX_FILE_BYTES:
        return None, REASON_FILE_TOO_LARGE
    return b"".join(chunks), _OK


# ── E. 組裝 ─────────────────────────────────────────────────────────────
def _no_value_vm(symbol: object, source: object):
    """MISSING 態 vm：`close=None`、不補 0、不稱「查無此股」（P-M2g：parse 非 ok → MISSING＋parse_failed）。"""
    quote = build_quote_view(parse_ticker_input(symbol), loaded=True, fetch_error=None, close=None,
                             trade_date=None, fetched_at=None, source=source, is_stale=False)
    return _empty_result(quote)


def _empty_result(quote):
    return build_local_lookup_result(
        quote, open_=None, high=None, low=None, close=None, volume=None, as_of=None, ma20=None, ma240=None,
        bias20_pct=None, vol_ratio5=None, support=None, resistance=None, support_resistance_bars=None,
        source_user_declared=True)


# ── E1. 表頭分流（位元組級；只看第一行；永不 raise）──────────────────────────────
def _header_kind(data: bytes) -> str:
    """`_HEADER_TWSE`：第一行逐字等於 `TWSE_11549_HEADER`；`_HEADER_REJECT`：不是精確 11 欄、但有欄名等於 11 個中文欄名之一（混合／近似／畸形 → fail loud）；
    `_HEADER_LEGACY`：其餘（交給舊的英文本機日K解析器，行為不變）。只解碼第一行；任何解碼／CSV 錯誤 → LEGACY（讓舊路徑以既有固定碼拒絕）。"""
    blank_lead = False                                            # R23.125 黃④：舊解析器會略過**完全空白的行**、把其後第一個非空行當表頭 → 這裡同步略過，否則混合表頭（英文＋中文欄名）藏在空白行後會漏過 REJECT
    rest = data
    if rest.startswith(_BOM):
        rest = rest[len(_BOM):]                                   # 只容許一個 BOM（兩個解析器的共同編碼契約）；第二個 BOM 留在第一欄 → 不吻合
    while True:
        cuts = [i for i in (rest.find(b"\n"), rest.find(b"\r")) if i >= 0]
        line = rest[:min(cuts)] if cuts else rest
        if line or not cuts:
            break
        blank_lead = True
        i = min(cuts)
        rest = rest[i + 2:] if rest[i:i + 2] == b"\r\n" else rest[i + 1:]       # 與 csv 讀行一致：\r\n／\n／\r 各算一個行尾
    try:
        cells = next(csv.reader([line.decode("utf-8")], strict=True), [])
    except (UnicodeDecodeError, csv.Error):
        return _HEADER_LEGACY
    if tuple(cells) == TWSE_11549_HEADER and not blank_lead:      # 精確契約是「第一行」逐字吻合；空白行後的精確表頭不當成 TWSE（若含中文欄名則落入下面的 REJECT）
        return _HEADER_TWSE
    if any(c.strip().strip("\ufeff") in TWSE_11549_HEADER for c in cells):
        return _HEADER_REJECT
    return _HEADER_LEGACY


def _assemble_twse(data: bytes, symbol: str, today: date, evidence_sink: list | None) -> LocalLookupResponse:
    """使用者提交的 11549 單日表（精確 11 欄表頭分支；**本檔唯一**把「使用者聲明」旗標設為 False 的分支）。
    L1 解析（單日、fetched_at 未知）→ L3 組裝（口徑 unverified）→ 結果卡 VM。失敗一律固定碼、不補 0、不帶原文。"""
    res = parse_twse_daily_ohlcv_csv(data, symbol, today=today, fetched_at=None)
    if res.state == STATE_INVALID_SYMBOL:
        return _fail(OP_QUERY, REASON_BAD_REQUEST)
    if res.state != STATE_OK or not res.rows or res.data_date is None:          # no_data／invalid_data（含四價全空＝no_trade_price）：不假成功
        return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(res.symbol, SOURCE_LABEL_USER_SUBMITTED_11549))
    try:
        assembly = assemble_twse_source_facts(res, today=today)
        if assembly is None:
            return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(res.symbol, SOURCE_LABEL_USER_SUBMITTED_11549))
        assembly = replace(assembly, source=SOURCE_LABEL_USER_SUBMITTED_11549)   # 解析器的來源常數保留不動；本分支的來源是「使用者提交檔」（取得方式），VM 與證據同值
        latest, facts, days = res.rows[0], assembly.facts, assembly.staleness_days
        is_stale = days is None or days > STALE_DAYS_DAILY            # 無法判定新鮮度 → 視為過期（同舊路徑）
        quote = build_quote_view(
            parse_ticker_input(res.symbol), loaded=True, fetch_error=None, close=latest.close,
            trade_date=res.data_date.isoformat(), fetched_at=None, source=assembly.source, is_stale=is_stale)
        if quote.state not in VALUE_BEARING:
            return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_empty_result(quote))
        vm = build_local_lookup_result(
            quote, open_=latest.open, high=latest.high, low=latest.low, close=latest.close,
            volume=latest.volume_shares, as_of=res.data_date.isoformat(),
            ma20=facts.ma.get(20), ma240=facts.ma.get(240), bias20_pct=facts.bias20_pct,
            vol_ratio5=facts.volume_ratio5, support=facts.support_20d, resistance=facts.resistance_20d,
            support_resistance_bars=facts.support_resistance_bars, source_user_declared=False)
        # R23.125（黃①）：L0 內建口徑句「由使用者聲明為…」對本分支不成立（使用者提交≠口徑聲明）；在此**一處**換成既有未驗字樣，
        # 使三個入口與「證據組裝失敗回退」的 VM 一律不含「使用者聲明」。只換該句、其餘 notes 與順序不變；舊英文歷史路徑不經此處。
        vm = replace(vm, notes=tuple(LIMITATION_BASIS_UNVERIFIED if n == TEXT_LIMIT_UNADJUSTED else n for n in vm.notes))
    except (ValueError, TypeError, ArithmeticError):
        return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(res.symbol, SOURCE_LABEL_USER_SUBMITTED_11549))
    response = LocalLookupResponse(op=OP_QUERY, ok=True, vm=vm)
    if evidence_sink is not None:
        try:      # 同 `_assemble`：證據是選用旁路，失敗只讓證據缺席；不重算 facts／不第二次解析（沿用同一個組裝物）
            ev = build_stock_research_evidence_from_assembly(
                assembly, source_label=assembly.source, source_user_declared=False)   # 使用者提交≠口徑使用者聲明：與 VM 層一致為 False（L0 核准組合：unverified）
            evidence_sink.append(replace(ev, limitations=ev.limitations + tuple(
                s for s in USER_SUBMITTED_11549_LIMITATIONS if s not in ev.limitations)))   # 兩個固定限制句（L0 只許此來源含有）
        except Exception:    # noqa: BLE001 — 任何 Exception 都只讓證據缺席（回 None）；BaseException 照常傳播
            pass
    return response

def _assemble(data: bytes, symbol: str, today: date, evidence_sink: list | None = None) -> LocalLookupResponse:
    kind = _header_kind(data)
    if kind == _HEADER_TWSE:
        return _assemble_twse(data, symbol, today, evidence_sink)
    if kind == _HEADER_REJECT:                                # 混合／近似／畸形表頭：fail loud（與舊路徑的壞表頭 parse_failed 同形），不猜格式
        probe = parse_local_ohlcv_csv(b"", symbol, today=today)
        if probe.state == STATE_INVALID_SYMBOL:
            return _fail(OP_QUERY, REASON_BAD_REQUEST)
        return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(probe.symbol, probe.source))
    imp = parse_local_ohlcv_csv(data, symbol, today=today)
    if imp.state == STATE_INVALID_SYMBOL:
        return _fail(OP_QUERY, REASON_BAD_REQUEST)
    if imp.state != STATE_OK or imp.latest is None or imp.as_of is None:
        return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(imp.symbol, imp.source))
    try:
        latest = imp.latest
        bars = rows_to_bars_frame(imp.rows)
        # R23.55 SF1：本機匯入口徑只是使用者聲明、系統未驗證 → 必須明傳 basis_verified=False（關鍵字）。
        facts = build_stock_research_facts(bars, as_of=imp.as_of, basis_verified=False)
        days = staleness_days(imp.as_of, today=today)
        is_stale = days is None or days > STALE_DAYS_DAILY    # 無法判定新鮮度 → 視為過期（不假裝新鮮）
        quote = build_quote_view(
            parse_ticker_input(imp.symbol), loaded=True, fetch_error=None, close=latest.close,
            trade_date=imp.as_of.isoformat(), fetched_at=None, source=imp.source, is_stale=is_stale)
        if quote.state not in VALUE_BEARING:                  # 例如收盤超出顯示範圍：不以 ok 呈現
            return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_empty_result(quote))
        vm = build_local_lookup_result(
            quote, open_=latest.open, high=latest.high, low=latest.low, close=latest.close,
            volume=latest.volume_shares, as_of=imp.as_of.isoformat(),
            ma20=facts.ma.get(20), ma240=facts.ma.get(240), bias20_pct=facts.bias20_pct,
            vol_ratio5=facts.volume_ratio5, support=facts.support_20d, resistance=facts.resistance_20d,
            support_resistance_bars=facts.support_resistance_bars, source_user_declared=True)
    except (ValueError, ArithmeticError):
        return _fail(OP_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(imp.symbol, imp.source))
    response = LocalLookupResponse(op=OP_QUERY, ok=True, vm=vm)
    if evidence_sink is not None:
        try:      # 證據在原回應完成之後才組：失敗只讓證據缺席（去敏、不帶原文），絕不影響原價量查詢；沿用同一次 facts／days，不重算
            evidence_sink.append(build_stock_research_evidence(
                facts, symbol=imp.symbol, source_label=imp.source, staleness_days=days, fetched_at=None,
                source_user_declared=True))
        except Exception:    # noqa: BLE001 — 證據是選用旁路：任何 Exception 都只讓證據缺席（回 None＝固定的失敗值），原價量回應已建好、不得連帶遺失；
            pass             # 不帶原文；BaseException（KeyboardInterrupt／SystemExit…）照常傳播。本檔靜態守衛禁用 logging，故不記 log（見模組 docstring）
    return response


# ── E2. 本機 FinMind 帳號查一檔（R23.136；私有實作，共用上面的 `_check_proof`／`_hosted`／`_no_value_vm`）──────────────
def _taipei_seconds(value: datetime) -> datetime:
    """UTC（或任一 aware）時刻 → 台北時區（UTC+8）aware、截到秒（顯示用；同一時刻的真值轉換）。"""
    t = value.astimezone(_TAIPEI_TZ)
    return datetime(t.year, t.month, t.day, t.hour, t.minute, t.second, tzinfo=_TAIPEI_TZ)


def _finmind_missing(symbol: str, outcome: str) -> LocalLookupResponse:
    """無資料（`no_data`）／資料不可信（`invalid_data`）：parse_failed＋缺值 vm（灰色「資料未備」；不稱查無／停牌／無成交；不補 0；不給重試提示）。
    R23.138：`finmind_outcome` 帶封閉細分碼，L5 以它選說明句（兩者畫面同為琥珀「資料未備（非 0）」卡，說明句不同）。"""
    return _fail(OP_FINMIND_QUERY, REASON_PARSE_FAILED, vm=_no_value_vm(symbol, SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT), outcome=outcome)


def _assemble_finmind(result: StockLatestOhlcv, symbol: str, today: date, evidence_sink: list | None) -> LocalLookupResponse:
    """FinMind 成功結果 → 結果卡 VM（＋證據）。同一次 facts（`build_stock_research_facts` 恰算一次，VM 與證據共用）；口徑 unverified、非使用者聲明。"""
    try:
        latest = result.latest
        if result.symbol != symbol or result.source != SOURCE_FINMIND_STOCK_PRICE:
            return _fail(OP_FINMIND_QUERY, REASON_FETCH_TRANSIENT, outcome=FINMIND_OUTCOME_ERROR)   # 回應與請求／來源對不上＝非預期回應（fetch_error）：fail closed，沿既有紅卡
        if latest is None or result.as_of is None or not result.rows:
            return _finmind_missing(symbol, FINMIND_OUTCOME_INVALID_DATA)   # 狀態 ok 卻無列＝資料不可信
        bars = rows_to_bars_frame(result.rows)
        # 口徑：FinMind 欄位單位與還原口徑未驗、也沒有人聲明 → 明傳 basis_verified=False（關鍵字）＋basis_source='unverified'。
        facts = build_stock_research_facts(bars, as_of=result.as_of, basis_verified=False, basis_source=BASIS_SOURCE_UNVERIFIED)
        days = staleness_days(result.as_of, today=today)
        is_stale = days is None or days > STALE_DAYS_DAILY            # 無法判定新鮮度 → 視為過期（不假裝新鮮）
        fetched = None if result.fetched_at is None else _taipei_seconds(result.fetched_at)   # 真值轉換：L1 的 UTC 抓取時間 → 台北時間（同一時刻）
        quote = build_quote_view(
            parse_ticker_input(symbol), loaded=True, fetch_error=None, close=latest.close,
            trade_date=result.as_of.isoformat(), fetched_at=None if fetched is None else fetched.isoformat(),
            source=SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT, is_stale=is_stale)
        if quote.state not in VALUE_BEARING:                             # 例如收盤超出顯示範圍：不以 ok 呈現（資料未通過檢查＝invalid_data）
            return _fail(OP_FINMIND_QUERY, REASON_PARSE_FAILED, vm=_empty_result(quote), outcome=FINMIND_OUTCOME_INVALID_DATA)
        vm = build_local_lookup_result(
            quote, open_=latest.open, high=latest.high, low=latest.low, close=latest.close,
            volume=latest.volume_shares, as_of=result.as_of.isoformat(),
            ma20=facts.ma.get(20), ma240=facts.ma.get(240), bias20_pct=facts.bias20_pct,
            vol_ratio5=facts.volume_ratio5, support=facts.support_20d, resistance=facts.resistance_20d,
            support_resistance_bars=facts.support_resistance_bars, source_user_declared=False)
        # L0 內建口徑句「由使用者聲明為…」對本來源不成立（沒有人聲明口徑）→ 在此**一處**精確換成既有未驗字樣（成功與證據組裝失敗回退的 VM 都不含「使用者聲明」）；
        # 並附量單位限制句（量為原值、單位未驗證）。其餘 notes 與順序不變。
        # R23.137 F7：抓取時間列改為「抓取時間 YYYY-MM-DD HH:MM（台北時間）」（真 `fetched_at`、同一時刻轉台北；未知＝沿用既有「抓取時間未知」）。
        stamp = {} if fetched is None else {"fetched_at_text": format_taipei_fetched_at_text(fetched)}
        vm = replace(vm, notes=tuple(LIMITATION_BASIS_UNVERIFIED if n == TEXT_LIMIT_UNADJUSTED else n for n in vm.notes)
                     + (LIMITATION_FINMIND_VOLUME_UNIT,), **stamp)
    except Exception:                                                  # noqa: BLE001 — 組裝失敗（含畸形結果物件）＝資料不可用（invalid_data）：缺值 vm，不帶原文；BaseException 傳播
        return _finmind_missing(symbol, FINMIND_OUTCOME_INVALID_DATA)
    response = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=True, vm=vm)
    if evidence_sink is not None:
        try:      # 證據是選用旁路：失敗只讓證據缺席，價量照給；沿用同一次 facts／days，不重算、不第二次取數
            ev = build_stock_research_evidence(
                facts, symbol=symbol, source_label=SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT, staleness_days=days,
                fetched_at=fetched, source_user_declared=False)
            evidence_sink.append(replace(ev, limitations=ev.limitations + tuple(
                s for s in (LIMITATION_FINMIND_VOLUME_UNIT,) if s not in ev.limitations)))
        except Exception:    # noqa: BLE001 — 任何 Exception 都只讓證據缺席；BaseException 照常傳播
            pass
    return response


def _finmind_from_result(result: object, symbol: str, today: date, evidence_sink: list | None) -> LocalLookupResponse:
    """L1 結果 → 回應（固定對映；未知一律 fail closed；永不帶遠端文字）。R23.138：失敗與缺值回應都帶封閉細分碼 `finmind_outcome`（L5 只依它選字）。
    對映（A 的 13 碼；`fetch_exception`→transient 沿 A 第二輪）：no_data／invalid_data→缺值 vm；rejected／refused／transient→各自碼；
    **未知狀態／未知 error_code／非預期型別／來源或代號對不上→fetch_error**（紅「讀取失敗」，不猜原因）。"""
    if not isinstance(result, StockLatestOhlcv):
        return _fail(OP_FINMIND_QUERY, REASON_FETCH_TRANSIENT, outcome=FINMIND_OUTCOME_ERROR)
    state = result.state
    if state == STATE_OK:
        return _assemble_finmind(result, symbol, today, evidence_sink)
    if state == STATE_INVALID_SYMBOL:
        return _fail(OP_FINMIND_QUERY, REASON_BAD_REQUEST)
    if state == STATE_FETCH_FAILED:
        code = result.error_code
        if code in (ERR_FETCH_TRANSIENT, ERR_FETCH_EXCEPTION):
            return _fail(OP_FINMIND_QUERY, REASON_FETCH_TRANSIENT, outcome=FINMIND_OUTCOME_TRANSIENT)
        if code == ERR_FETCH_REJECTED:
            return _fail(OP_FINMIND_QUERY, REASON_FETCH_REJECTED, outcome=FINMIND_OUTCOME_REJECTED)
        if code == ERR_FETCH_REFUSED:     # 送出前就被拒（憑證格式／固定官方 host／本機查詢元件不符）：未發請求；與「缺憑證」分述
            return _fail(OP_FINMIND_QUERY, REASON_CREDENTIAL_MISSING, outcome=FINMIND_OUTCOME_REFUSED)
    elif state == STATE_NO_DATA:
        return _finmind_missing(symbol, FINMIND_OUTCOME_NO_DATA)
    elif state == STATE_INVALID_DATA:
        return _finmind_missing(symbol, FINMIND_OUTCOME_INVALID_DATA)
    return _fail(OP_FINMIND_QUERY, REASON_FETCH_TRANSIENT, outcome=FINMIND_OUTCOME_ERROR)   # 未知狀態／未知 error_code：fail closed


def _finmind_lookup(request: LocalLookupRequest, proof: LocalProof, env: Mapping[str, str], now: datetime | None,
                    repo_given: str | None, cwd_given: str | None, evidence_sink: list | None) -> LocalLookupResponse:
    """`finmind_query` 的判定與取數（判定順序見模組 docstring）。呼叫前已通過型別與平台檢查。"""
    op = OP_FINMIND_QUERY
    if env.get(ENV_LOCAL_FINMIND) != FINMIND_ENABLED_VALUE:        # 預設關閉；先於 cwd、先於讀 token、先於任何網路
        return _fail(op, REASON_NOT_ENABLED)
    csv_dir = env.get(ENV_LOCAL_OHLCV_DIR)
    if csv_dir is not None and csv_dir != "":                      # 三態互斥：CSV 旗標也設定 → fail closed（不取數、不讀 token）
        return _fail(op, REASON_NOT_ENABLED)
    try:
        cwd_value = os.getcwd() if cwd_given is None else cwd_given
    except OSError:
        return _fail(op, REASON_HOSTED_RUNTIME)                    # cwd 不可取＝無法排除託管 → fail closed
    reason = _check_proof(proof)
    if reason is not None:
        return _fail(op, reason)
    repo = Path(__file__).resolve().parents[2] if repo_given is None else repo_given
    if _hosted(env, cwd_value, _resolve_roots(repo, cwd_value)):
        return _fail(op, REASON_HOSTED_RUNTIME)
    selection = parse_ticker_input(request.symbol)                 # 代號規則只有 L0 一份（SSOT）
    if selection.status is not SelectionStatus.SELECTED or selection.symbol is None:
        return _fail(op, REASON_BAD_REQUEST)                       # 非法代號：不讀 token、不呼叫 fetch
    symbol = selection.symbol
    raw_token = env.get(ENV_FINMIND_TOKEN)                         # 唯一的 token 讀取點：注入的 environ，且在所有閘門通過之後
    token = raw_token.strip() if isinstance(raw_token, str) else ""
    if not token:
        return _fail(op, REASON_CREDENTIAL_MISSING, outcome=FINMIND_OUTCOME_CREDENTIAL_MISSING)   # 缺憑證：先於任何網路；不冒稱「未啟用」
    now_aware = datetime.now(timezone.utc) if now is None else now
    today = _taipei_today(now_aware)
    try:
        result = fetch_stock_latest_ohlcv(                         # 整個 production 唯一的 FinMind 取數呼叫點；每次查詢恰一次
            symbol, token=token, lookback_days=FINMIND_LOOKBACK_DAYS, today=today, now=now_aware,
            timeout=FINMIND_TIMEOUT_SECONDS, strict=True)
    except Exception:                                              # noqa: BLE001 — 不帶例外原文（也不含 token）；fetch 拋例外＝非預期（fetch_error）→ 沿既有紅卡
        return _fail(op, REASON_FETCH_TRANSIENT, outcome=FINMIND_OUTCOME_ERROR)
    return _finmind_from_result(result, symbol, today, evidence_sink)


def _finmind_mode_probe(proof: LocalProof, env: Mapping[str, str], cwd_given: str | None,
                        repo_given: str | None) -> LocalLookupResponse:
    """R23.137 模式探知（list 操作、僅 FinMind 旗標）：回「目前是本機 FinMind 帳號模式」的**無資料**成功回應（`source_kind`），供 L5 畫對的表單。
    ⛔ **不取數、不連網、不讀 token、不碰檔案系統**（只過旗標／互斥／cwd／loopback 證明／託管負向證據，與 `_finmind_lookup` 同一組私有 helper，無第二套判定）；
    任一閘門失敗＝同一固定失敗碼（L5 灰字、不取數）。呼叫前已通過型別與平台檢查，且 CSV 旗標未設定。"""
    op = OP_LIST
    if env.get(ENV_LOCAL_FINMIND) != FINMIND_ENABLED_VALUE:
        return _fail(op, REASON_NOT_ENABLED)
    csv_dir = env.get(ENV_LOCAL_OHLCV_DIR)
    if csv_dir is not None and csv_dir != "":                      # 三態互斥：CSV 旗標也設定 → fail closed
        return _fail(op, REASON_NOT_ENABLED)
    try:
        cwd_value = os.getcwd() if cwd_given is None else cwd_given
    except OSError:
        return _fail(op, REASON_HOSTED_RUNTIME)
    reason = _check_proof(proof)
    if reason is not None:
        return _fail(op, reason)
    repo = Path(__file__).resolve().parents[2] if repo_given is None else repo_given
    if _hosted(env, cwd_value, _resolve_roots(repo, cwd_value)):
        return _fail(op, REASON_HOSTED_RUNTIME)
    return LocalLookupResponse(op=OP_LIST, ok=True, source_kind=SOURCE_KIND_FINMIND_ACCOUNT)


# ── 公開 API ────────────────────────────────────────────────────────────
def _taipei_today(now: datetime) -> date:
    return now.astimezone(_TAIPEI_TZ).date()


def _is_aware(now: object) -> bool:
    return isinstance(now, datetime) and now.tzinfo is not None and now.utcoffset() is not None


def _fspath_str(value: object) -> str | None:
    """`os.fspath(value)` 且結果必須是 str；bytes／拋例外／非 PathLike → None。只呼叫一次，之後一律用回傳值。"""
    try:
        out = os.fspath(value)                                # type: ignore[arg-type]
    except Exception:                                         # noqa: BLE001 — 任何 __fspath__ 例外都視為型別不符
        return None
    return out if isinstance(out, str) else None


def run_local_lookup(request: LocalLookupRequest, *, environ: Mapping[str, str] | None = None,
                     now: datetime | None = None, repo_root: object = None, cwd: object = None,
                     os_name: str | None = None) -> LocalLookupResponse:
    """見模組 docstring「判定順序」。全部參數皆可注入（測試用）；預設取 `os.environ`／當下／本檔推導的 repo 根／
    `os.getcwd()`／`os.name`。`request` 非 `LocalLookupRequest` 才 raise TypeError；其餘注入型別不符一律回 `bad_request`。"""
    return _run_local_lookup(request, environ=environ, now=now, repo_root=repo_root, cwd=cwd, os_name=os_name,
                             evidence_sink=None)


def run_local_lookup_with_evidence(
        request: LocalLookupRequest, *, environ: Mapping[str, str] | None = None, now: datetime | None = None,
        repo_root: object = None, cwd: object = None,
        os_name: str | None = None) -> tuple[LocalLookupResponse, StockResearchEvidence | None]:
    """同 `run_local_lookup`，另回「本次」研究證據（見模組 docstring「研究證據」）。回應與 `run_local_lookup` 逐位元相同；
    證據只在 `response.ok` 的 query 才可能非 None，且只來自同一次組裝；其餘（list、任何失敗、證據組裝失敗）一律 None。"""
    sink: list = []
    response = _run_local_lookup(request, environ=environ, now=now, repo_root=repo_root, cwd=cwd, os_name=os_name,
                                 evidence_sink=sink)
    evidence = sink[0] if (sink and response.ok and response.op in (OP_QUERY, OP_FINMIND_QUERY)) else None
    return response, evidence


def run_local_lookup_with_research_evidence(
        request: LocalLookupRequest, *, environ: Mapping[str, str] | None = None, now: datetime | None = None,
        repo_root: object = None, cwd: object = None, os_name: str | None = None) -> LocalLookupResponse:
    """薄入口（見模組 docstring「薄入口」）：回傳既有 `LocalLookupResponse`；證據成功時 `vm.research_evidence` 有值，否則回原 response 本身。"""
    response, evidence = run_local_lookup_with_evidence(
        request, environ=environ, now=now, repo_root=repo_root, cwd=cwd, os_name=os_name)
    vm = response.vm
    if evidence is None or not response.ok or vm is None or not vm.has_data:
        return response                                       # 無證據分支：原 response 物件本身（逐位元不變）
    try:
        new_vm = with_research_evidence(vm, evidence)
    except Exception:                                         # noqa: BLE001 — 只在證據分支：證據清除、價量保留、不帶原文；BaseException 照常傳播
        return response
    return LocalLookupResponse(op=response.op, ok=response.ok, reason_code=response.reason_code,
                               filenames=response.filenames, vm=new_vm)


def _run_local_lookup(request: LocalLookupRequest, *, environ: Mapping[str, str] | None, now: datetime | None,
                      repo_root: object, cwd: object, os_name: str | None,
                      evidence_sink: list | None) -> LocalLookupResponse:
    """三個公開入口共用的唯一內部入口。R23.138 G1：`list` 失敗時，若 FinMind 旗標精確為 `"1"`，失敗回應也帶 `source_kind`（受控、無資料），
    讓 L5 知道「這是 FinMind 模式的失敗」而畫 FinMind 灰字（不出現「日K檔」）。**只讀旗標一個名稱**（不讀 token、不取數、不連網、不碰檔案系統）；
    旗標關／僅 CSV 旗標時 `source_kind` 維持 None（回應逐位元同舊）。"""
    response = _run_local_lookup_core(request, environ=environ, now=now, repo_root=repo_root, cwd=cwd, os_name=os_name,
                                      evidence_sink=evidence_sink)
    if response.op == OP_LIST and not response.ok and response.source_kind is None:
        env = os.environ if environ is None else environ
        try:
            finmind_mode = isinstance(env, Mapping) and env.get(ENV_LOCAL_FINMIND) == FINMIND_ENABLED_VALUE
        except Exception:                                     # noqa: BLE001 — 畸形 Mapping：視為非 FinMind 模式（回應不變）
            finmind_mode = False
        if finmind_mode:
            return replace(response, source_kind=SOURCE_KIND_FINMIND_ACCOUNT)
    return response


def _run_local_lookup_core(request: LocalLookupRequest, *, environ: Mapping[str, str] | None, now: datetime | None,
                           repo_root: object, cwd: object, os_name: str | None,
                           evidence_sink: list | None) -> LocalLookupResponse:
    if not isinstance(request, LocalLookupRequest):
        raise TypeError("request 必須是 LocalLookupRequest")
    op = getattr(request, "op", None)
    if op not in (OP_LIST, OP_QUERY, OP_FINMIND_QUERY):
        return _fail(OP_LIST, REASON_BAD_REQUEST)
    proof = getattr(request, "proof", None)
    env = os.environ if environ is None else environ
    cwd_given = None if cwd is None else _fspath_str(cwd)
    repo_given = None if repo_root is None else _fspath_str(repo_root)
    if (not isinstance(proof, LocalProof) or not all(hasattr(proof, f) for f in _PROOF_FIELDS)
            or not isinstance(env, Mapping)
            or (now is not None and not _is_aware(now))
            or (cwd is not None and cwd_given is None)
            or (repo_root is not None and repo_given is None)):
        return _fail(op, REASON_BAD_REQUEST)
    platform = os.name if os_name is None else os_name
    if type(platform) is not str or platform != SUPPORTED_OS_NAME:
        return _fail(op, REASON_NOT_ENABLED)                  # 非 POSIX：尚無路徑安全測試 → 視為未啟用（先於 env 判斷）
    if op == OP_FINMIND_QUERY:                                # R23.136：本機 FinMind 帳號查一檔（私有實作；與下方 CSV 路徑共用 `_check_proof`／`_hosted`）
        return _finmind_lookup(request, proof, env, now, repo_given, cwd_given, evidence_sink)
    raw_dir = env.get(ENV_LOCAL_OHLCV_DIR)
    if raw_dir is None or raw_dir == "":
        if op == OP_LIST and env.get(ENV_LOCAL_FINMIND) == FINMIND_ENABLED_VALUE:
            return _finmind_mode_probe(proof, env, cwd_given, repo_given)   # R23.137：僅 FinMind 旗標的模式探知（無資料、不取數）；query 仍 not_enabled
        return _fail(op, REASON_NOT_ENABLED)                  # 此前未碰任何檔案系統
    if env.get(ENV_LOCAL_FINMIND) == FINMIND_ENABLED_VALUE:
        return _fail(op, REASON_NOT_ENABLED)                  # R23.136 三態互斥：FinMind 旗標也設定 → fail closed（CSV 路徑同樣拒絕）
    try:
        cwd_value = os.getcwd() if cwd_given is None else cwd_given
    except OSError:
        return _fail(op, REASON_DIR_INVALID)                  # cwd 不可取＝無法排除託管／repo 關係 → fail closed
    reason = _check_proof(proof)
    if reason is not None:
        return _fail(op, reason)
    repo = Path(__file__).resolve().parents[2] if repo_given is None else repo_given
    roots = _resolve_roots(repo, cwd_value)
    if _hosted(env, cwd_value, roots):
        return _fail(op, REASON_HOSTED_RUNTIME)

    today: date | None = None
    if op == OP_QUERY:
        today = _taipei_today(datetime.now(timezone.utc) if now is None else now)
        probe = parse_local_ohlcv_csv(b"", request.symbol, today=today)   # 只為代號驗證（SSOT）；不碰檔案系統
        if probe.state == STATE_INVALID_SYMBOL:
            return _fail(op, REASON_BAD_REQUEST)

    ctrl, reason = _controlled_dir(raw_dir, roots)
    if reason is not None or ctrl is None or roots is None:
        return _fail(op, reason or REASON_DIR_INVALID)
    dir_fd, reason = _open_dir(ctrl, roots)
    if reason is not None or dir_fd is None:
        return _fail(op, reason or REASON_DIR_INVALID)
    try:
        if op == OP_LIST:
            names, reason = _list_names(dir_fd, ctrl)
            if reason is not None or names is None:
                return _fail(op, reason or REASON_DIR_INVALID)
            return LocalLookupResponse(op=OP_LIST, ok=True, filenames=names)
        filename = request.filename
        if filename is None or not _name_ok(filename):
            return _fail(op, REASON_FILE_INVALID)
        data, reason = _read_bytes(dir_fd, ctrl, filename, roots)
    finally:
        os.close(dir_fd)
    if reason is not None or data is None:
        return _fail(op, reason or REASON_FILE_UNREADABLE)
    if today is None or request.symbol is None:               # query 必有（L0 保證）；縱深防禦
        return _fail(op, REASON_BAD_REQUEST)
    return _assemble(data, request.symbol, today, evidence_sink)

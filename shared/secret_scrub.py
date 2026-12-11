"""shared/secret_scrub.py — L0：要畫上畫面的錯誤字串，先洗掉金鑰／識別碼／路徑（2026-09-26）。

**純函式，零 I/O、零 streamlit、不 import 任何 L1+。**

═══ 為什麼有這一檔 ═══════════════════════════════════════════════════
上游例外以 `repr(e)` 一路傳到卡片的「為什麼」與「▸ 詳細」摺疊區。實證（2026-09-26，
「💼 我的持股」）：secrets.toml 裡有一個非 UTF-8 位元組時，L3 讀 Sheet 識別碼的 `repr(e)` 是
`UnicodeDecodeError('utf-8', b'<整份 secrets 檔原文>', …)` —— **金鑰原文直接上紅卡**。
全站原本唯一的洗法是 L3 `services/ai_qa_service._scrub_secrets`（私有、只洗 URL query 與
`AIza…` 金鑰），L5 不得跨層取私有符號，而且它不涵蓋上面那一種。故下沉成本檔的公開函式。

═══ 三支，分工不同 ═══════════════════════════════════════════════════
- `scrub_query_secrets()`：**逐字**搬自 `ai_qa_service._scrub_secrets`（regex 一字未改）——
  `ai_qa_service` 改引用它，對任何輸入 **byte-identical**（它原本的行為不在本批改動範圍）。
- `scrub_prose_secrets()`（SEC-r12，2026-09-28）：**問答散文**（使用者的提問、AI 的回答）用這一支。
  ＝ 下一支一字不差（同一份規則表、同一個順序），**只有第 1 類的解碼例外那一條依型別分流**：
  三種 `Unicode*Error` 改為只截 repr 形（型別名＋左括號），散文形（型別名＋冒號）保留後文、照樣過其餘
  每一條規則；`TomlDecodeError` 兩種形都照舊整段截（它的訊息本身會串入內容；批 Q QA）。
  錯誤字串 ⛔ 不要用它。少遮的確切範圍見該函式的 docstring。
- `scrub_secrets()`：要畫上畫面的錯誤字串用這一支。= 第一支 ＋ 下列各類（`_RULES` 的順序即執行順序）：
    1. 會把**原始內容**帶出來的例外 —— `UnicodeDecodeError` 等解碼例外（`repr` 含被解碼的整段位元組）、
       `TomlDecodeError`（訊息會串入已解析的整包內容）、Streamlit 的「Error parsing secrets file at …」——
       `型別名(` 或 `型別名:` 起到字串結尾全部拿掉，**只留型別名**（巢狀 `repr` 的跳脫不固定，⛔ 不賭括號配對）；
    2. PEM 私鑰區塊；
    3. `Authorization` 標頭值、`Bearer <token>`、JWT（`eyJ…`）；
    4. URL 的 `user:pass@` 密碼段；
    5. 秘密欄位的值，三種寫法：TOML／INI 賦值（`client_secret = "…"`，含 bytes repr 裡以 `\\n` 分行、
       跳脫引號）、`key: value`／dict／JSON（`'refresh_token': '…'`、`ValueError('password: …')`）、
       URL query（`password=…`）；欄位名含本 repo 真實的 secrets／環境變數名（`_FIELDS_REPO`）；
    6. 裸露的 Google 憑證字樣（`AIza…`、`ya29.…`、`1//…`、`GOCSPX-…`）、OAuth 授權碼（`4/…`）、
       Telegram bot token（`bot<數字>:<token>` 與裸露的 `<數字>:<token>`）；
    7. Google 文件／Drive 的識別碼路徑段（`/spreadsheets/d/<id>`、發佈網址 `/spreadsheets/d/e/<id>`、
       `/spreadsheets/<id>`、`/files/<id>` …）；
    8. 檔案系統路徑：`file://…`、Windows（磁碟機路徑 `C:\\…`／`C:/…`、UNC `\\\\server\\share\\…`）
       → **整段遮到引號／行尾**（路徑可含空白，結尾界定不了就寧可多遮）；
       POSIX 絕對路徑與 `~/…` → 目錄換成遮罩、保留**檔名**，而且**只在合理起點**才算路徑
       （行首、空白、引號、`(`、`=`、`:` 等分隔之後）—— `元/股/張` 這種中文之間的斜線 ⛔ 不動。
    9. 補洞（SEC-r1／SEC-r2-f1，2026-09-27，`_RULES_POST`，**最後才跑** ⇒ 不會比舊版少遮）：全形 `：`／`＝`、
       `%3D`、「欄位＋遮罩＋說明字＋權杖」、無 `/` 的 `bot<數字>:<token>`、`open?id=`、`//server/…`、
       `@`／`→`／`—` 起點的路徑。
   10. 補洞 S2-f2（2026-09-28，同樣排在 `_RULES_POST` 的最後 ⇒ 不會比舊版少遮）：
       (a) 目錄名含空白的 POSIX 路徑（`/Users/Jane Doe/app/…/secrets.toml` → 目錄整串遮、只留末段）；
           含空白的目錄名只認「≤5 個字、每字 ≤40、⛔ 不含中文與全形標點」（批 S QA N1：路徑後的說明字不吞）；
       (b) 沒有標頭的 PEM／DER base64 本體（`MIIEvQ…`，`M[A-P]` 開頭、合計 ≥60 字，可跨行）→ 整段遮；
           另須通過行結構與 DER 標頭解碼驗證（批 S QA N2：均線／代號清單、搜尋網址、大寫長字不遮）；
       (c) 深層巢狀的秘密欄位：引號前 5～32 個反斜線（`repr` 第 5～7 層、JSON 第 4～6 層）的
           `{'password': …}`／`"password" = …`，以及「`password=` 緊接深層跳脫引號」這種值外露的賦值。
   11. 補洞 批 S3（SEC-r13／SEC-r14／SEC-r17，2026-09-28 派工；2026-10-01 重做；同樣排在 `_RULES_POST` 的最後
       ⇒ 不會比舊版少遮）：
       (a) 方括號取值的 `Authorization`（`headers['Authorization'] = '…'`、`h[b"Authorization"] == …`、`+=`、
           三引號值、`'Bearer ' + tok`／`'Bearer %s' % tok`／`.format(tok)` 串接、`=` 後反斜線續行）→ 值與串接的各段遮掉；
       (b) 目錄名含 tab 的 POSIX 路徑（真 tab，或 `repr` 裡 1～32 個反斜線＋`t`）→ **整條路徑一起判**：
           任一目錄段含 tab，就把整串目錄換成一個遮罩、只留末段；
       (c) 第二道無標頭 DER（`_DER_B64_LOOSE_RE`）：在第 10 類 (b) **之前**的字串上算範圍，再落到全部舊規則跑完的
           結果上**只加遮罩**（第 10 類 (b) 與其後舊規則遮的範圍一字不少，見下方結構保證），以較寬的排版認一次
           （換行寬度 16～39、第一行被前綴折短、行尾空白、只用 CR、JSON 的 `\\/`），並**依宣告長度逐段判**：
           只遮宣告涵蓋到的行、其餘各行另判（後面接著的憑證／憑證鏈各自再判；不是 DER 的長 base64 照原樣）——
           「金鑰後接長 base64」「私鑰＋憑證相接」不再整把外露（SEC-r14；本機以真金鑰實測 EC P-256 20 把／RSA-2048
           10 把＋自簽憑證 × {逐行、行尾空白、CRLF＋行尾空白、只用 CR、JSON `\\/`} × 寬 {64, 76}：金鑰與憑證 0 外露 ——
           **只對這些排版成立**，其餘排版的邊界見下方「批 S3 之後仍然外露」）；一行一把的清單（Ed25519）每一把各自判、最後一把也遮。
           逐行走一次、⛔ 不遞迴（S3 QA F1：舊寫法每段遞迴一層，500 把就 RecursionError）。單獨一行也算一塊
           （JSON `\\/` 讓第一道斷掉的一行金鑰）；Markdown 引用的 `> ` 行首也認。
           ⭐ **不會比舊版少遮的結構保證**（S3 QA 第四輪；`_run_post`）：e23ff2f 的全部規則照原本的順序與程式跑完
           ＝ e23ff2f 的輸出；本類只**在那個輸出上再遮** —— 範圍在第 10 類 (b) 之前的字串上算（看得到標頭），經照抄
           對照表落到輸出上、只遮照抄過來的字；(a)(b) 也排在全部舊規則之後、只把一段換成遮罩。新規則不論怎麼判，
           都不會讓任何舊規則（例如含空白目錄名的路徑）少遮。
           起點也可以是前面規則（路徑等）留下的 `***`；開頭 16 字判不了標頭時，只在「≥3 行同寬 ≥40 字」的整齊
           本體才整段遮（批 S3 QA F1；「3 行」含整塊的最後一行、也含已被前面規則遮成 `***…` 的行，但至少要有一行
           沒遮罩的行定出寬度；「同寬」連 `=`／`==` 補位一起算，補位收尾的最後一行也算滿行）。附帶效果：欄位名後面直接接多行金鑰（`private_key: MIIE…`，SEC-r22 的形態）時，
           第一行被第 5 類遮掉後，其餘整齊的行（≥3 行同寬 ≥40 字）也會一併遮；只剩 1～2 行、或行寬 <40、
           或各行不同寬時仍外露（SEC-r22 其餘形態未處理）。
   12. 補洞 批 S4（SEC-r20／SEC-r21，2026-10-01；排在 `_RULES_NEW` 的最後 ⇒ 只加遮罩，不會比 e23ff2f／bf0ada3 少遮）：
       toml 帶值的訊息**不論前面有沒有型別名**：(a) 重複表 `already exists?{'…` 的 dict → `{` 起到行尾遮；
       (b) 數字轉換失敗 `could not convert string to float: '<值>'`／`invalid literal for int() with base N: '<值>'`
       → 值遮掉，但只在「值後面緊接 toml 位置字尾 `(line N column M char K)`」或「同一段文字有 `TomlDecodeError`」時
       （一般 `float()`／`int()` 錯誤一字不動）。只貼訊息本文、traceback 裡排在型別名之前的 `ValueError` 行、
       散文版 `Unicode*Error` 散文形之後的 toml 訊息，值都不再外露。值的引號也認 HTML 跳脫（`&#x27;`／`&#39;`／`&quot;`）。
       (b) 的條件也在**原始文字**上判一次（批 S4 QA F3）：前面的規則把錨點字面吃掉時（例：`?token=abc\ncould not
       convert …` 經 `repr` 後查詢參數那條把 `abc\ncould` 當值遮掉），記下的「引號＋值＋引號」若仍出現在輸出，整段遮。
   13. 補洞 批 S6（2026-10-02；全部集中在 `_mask_s6`，排在 main 792c7a2 的整條流程〔含第 12 類原始文字那一道〕**之後**，
       各條在同一份輸入上算範圍、最後把聯集換成遮罩 ⇒ 只加遮罩，不會比 e23ff2f／bf0ada3／main 792c7a2 少遮）：
       (a) SEC-r29 (b)：重複表的 dict 用 HTML 跳脫引號（`already exists?{&#x27;…`／`&#39;`／`&quot;`）→ `{` 起到行尾遮；
       (b) SEC-r29 (c)：值的字面被前面的規則改掉一部分（實證：DER 金鑰行緊接訊息，DER 那一條吃掉 `could` 與值裡像金鑰的字）
           → 在輸出裡找「收尾引號＋位置字尾」（沒有字尾時用原文緊接在後的字、或收尾引號＋遮罩；值在字串結尾時認輸出結尾的收尾引號），
           往左逐段比對值剩下的片段，連同中間的遮罩整段遮；比對不上的那一段若以「開頭引號＋值的開頭 ≥2 字」結尾，從開頭引號起一併遮
           （`'SECA ***'` → `***'`；批 S6 QA F2）。工作量有上限（`_TOML_REM_BUDGET`），用完時剩下的錨點把左邊整個視窗遮掉（只會多遮）；
           同一個錨點超過 `_TOML_REM_MAX`（256）處時，其餘各處不逐一比對、改把它們涵蓋的整段遮掉（扣掉錨點本身與
           被切斷的第一段後仍有英數字、或錨點的英數字片段出現在值裡時；否則逐段比對也不可能遮）；
       (c) 批 S6 QA F3：數字轉換的值用 HTML 跳脫引號、超過 4096 字或找不到收尾 → 開頭引號起遮到行尾（條件同第 12 類 (b)）；
           訊息的第一個字已被前面規則換成遮罩（`*** not convert …`）也認。
  遮罩一律沿用既有的 `***`（`MASK`）。**⛔ 不新增任何說明文字** —— 看得到 `***` 就知道有東西被遮。

⚠️ 據實揭露的邊界（**不是**全稱「洗乾淨了」）：
  · 裸露、沒有任何前後文的 Sheet ID（例如一句「找不到 1AbC…」）**分不出來**，不遮 ——
    硬遮任何 44 字元英數串會把一般訊息洗壞；泛用的 `id=` 同理（`open?id=`／`uc?id=` 已由第 9 類遮）；
  · ~~SEC-r1 仍未處理（2026-09-27）：目錄名含空白的 POSIX 路徑、無標頭的 PEM 本體、第 5 層巢狀 `repr`；~~
    → S2-f2（2026-09-28）已補這三種（第 10 類），但各自仍有邊界：
    目錄名裡有連續空白、開頭／結尾是空白、超過 5 個字、單字超過 40 字元、含中文或全形標點（`王 小明`）、
    或含 `'`／`,`／`;`／`:`／`[]{}`／反引號等字元 → 那一段起仍外露（同 d61a1fd；為了不吞說明字）；
    PEM／DER 只認得**從開頭**（`M[A-P]…`）起、開頭 16 字完好、解得出 DER 標頭的本體 —— 只截到中間幾行、
    非 DER 格式（OpenSSH 的 `b3BlbnNzaC1rZXkt…`、PGP）~~、或換行寬度 <40 字的多行本體~~認不出來；
    （~~換行寬度 <40~~ 那半句自批 S3 起不成立：第 11 類 (c) 認得 16～39；**現行邊界見下方「批 S3 之後仍然外露」**）
    貼成一行（空白分隔）時，最後一段若 <16 字又沒有 `=` 補位，分不出是不是說明字 → 那一段（≤15 字）外露；
    引號前的反斜線超過 32 個（`repr` 第 8 層、JSON 第 7 層起）仍外露；
    「`password=` 緊接深層跳脫引號」那一條只往後看 256 字找收尾；
  · 第 10 類 (a) 的反方向（多遮，安全側）：路徑後面 5 個英文字內又出現 `/` 時，中間那段會被當成目錄遮掉
    （`***/x.toml or y/z` → `***/z`；中文說明字不會，見 N1）；(b) 的反方向：`M[A-P]` 開頭、≥60 字、
    開頭剛好解得出合法 DER 標頭的 base64 形字串會被遮（一般文字做成的 base64 極少同時滿足）；
  · 相對路徑（`a/b/c.toml`）不遮；緊貼中文字的絕對路徑（`檔案/home/x`）也不遮（為了不誤遮 `元/股`）；
  · 帶主機名的 URL 路徑（`https://host/a/b`）不當檔案路徑遮；**不帶主機名**的路徑
    （例：requests 的 `…with url: /v4/…`）長得跟檔案路徑一樣，會被遮成 `***/<末段>`；
  · 兩層以上的巢狀 `repr` 裡、值本身又含同種引號時，引號配對可能提早結束（只剩值的後半段外露）；
  · 秘密欄位只認下面 `_FIELDS_*` 列出的名字；不在清單上的欄位名（例：自訂的 `my_api_pw`）不遮。
  · 批 S3 之後仍然外露（據實揭露；皆與舊版相同、不是本批引入）：
    - 沒有結尾斜線、最後一段含空白的路徑（`/Users/Jane Doe`）→ `***/Jane Doe`：末段一律當檔名保留（設計如此，
      同 d61a1fd）—— 使用者名稱會留在畫面上（SEC-r13 (c)）；
    - BER 不定長格式（`30 80` 開頭，例：`openssl cms -stream`、部分 PKCS#12 匯出檔）兩道 DER 規則都認不出
      （DER 不允許不定長，`_der_length` 回 `None`；SEC-r15）；
    - 第 11 類 (c) 仍認不出：換行寬度 <16、第一行只剩 1 個字（`M` 之後就換行）、~~行首縮排超過 16 個空白
      （SEC-r27）~~ 行首縮排／行尾空白超過 256 個空白（批 S4 自 16 調高；SEC-r27）、base64url 編碼；
    - 方括號取值只認 `[…]` 內**直接**是 `Authorization` 字串的寫法（`headers[AUTH_KEY] = …` 這種變數取值不認）；
      值被括號包住（`= ( 'tok' )`）、`=` 後面先換行、`headers.__setitem__('Authorization', 'tok')` 這三種仍外露
      （S3 QA F3；與舊版相同）；
      目錄名 tab 規則只認合理起點（同 `_POSIX_SPACE_DIR_RE`）之後的路徑。
  · 批 S4 之後仍然外露（第 12 類 (b) 的邊界）：數字轉換訊息**既沒有** toml 位置字尾、同一段文字**也沒有**
    `TomlDecodeError`（例：只貼 `could not convert string to float: '<值>'` 這一句、把位置字尾刪掉）→ 分不出是
    toml 還是一般錯誤，值照原樣（為了不改一般錯誤訊息）。
  · 第 12 類 (b) 原始文字那一道的邊界（批 S4 QA F3）：~~只認得**完整、未被改動**的「引號＋值＋引號」——值本身
    被前面規則改掉一部分（例：值裡含路徑或權杖、只遮了一段）、或值沒有收尾引號而同一行後文被改過時，剩下的部分
    照原樣~~（← 批 S6 起部分不成立，有意識的更正、不是漏刪：**有收尾引號**的值被改掉一部分時，第 13 類 (b) 會遮剩下的片段）；
    現行仍外露的：值**沒有收尾引號**而字面被改過、值本身含同種引號（`'1.2 SEC\'q'`）讓收尾提早、錨點（收尾引號＋位置字尾
    ／緊接在後的字）本身也被改掉、或剩下的片段在錨點左邊 `2×len(值)＋64` 字之外；同一段文字超過 64 個不同的值時，
    第 65 個起只靠最後一道（錨點被吃掉就外露）。
  · 第 13 類的邊界：(b) 比對上的片段至少要有一段含英數字才遮；第 13 類 (c) 只在前面規則跑完的輸出上找
    （~~錨點 `could not convert` 被前面規則吃掉時不認~~ ← 批 S6 QA 第二輪起只剩：連 `not convert`／`literal for int`
    也被吃掉時不認；有意識的更正、不是漏刪）。
    值裡含多個同種引號、後面還接著別的引號字（例：DER 金鑰行緊接 `could not convert …: 'SECA <像金鑰的字>' x 'p' 'q' (line …)`）：
    原始文字上值在第一個收尾引號就結束，記下的字面與錨點都對不上剩下的片段 ⇒ `SECA` 仍外露（main 亦然）。
  · 第 13 類的多遮方向（安全側）：(b) 的比對只看字面、不看語意 —— 錨點左邊剛好有值的片段（例：說明文字引用了值的尾巴，
    後面又接著同一個收尾引號＋位置字尾）也會被遮；工作量用完時整個視窗（錨點左邊 `2×len(值)＋64` 字）遮掉；
    同一個錨點出現超過 256 次時，第 257 次的視窗起點到最後一次之間整段遮（條件見第 13 類 (b)）。
  · 批 S3 的多遮方向（安全側）：
    - 方括號取值的裸值（`headers['Authorization'] = token_var`）連變數名一起遮；
    - tab 規則以整條路徑判：`/a/x.toml<tab>note/b` 這種「路徑後面接 tab 再接含 `/` 的字」會被當成目錄遮成 `***/b`；
    - 第 11 類 (c)：一行一個的 base64 清單裡，**任何一行**（不限第一行）以 `M[A-P]` 開頭、開頭 16 字又解得出
      DER 標頭 → 那一行起、宣告長度涵蓋到的幾行被遮；遮罩 `***` 後面接著「≥3 行同寬 ≥40 字」的 base64 形
      字串（雜湊清單等）會整段遮。

⚠️ 效能：~~全部規則都是線性掃描~~（← 批 S6 更正，有意識的更正、不是漏刪：第 13 類 (b) 不是單趟 regex）
    全部 regex 規則都是線性掃描（量測見 `tests/test_v2_silent_fail_b11_hold_misc.py` 的 ReDoS 守衛；
    第 10 類另見 `tests/test_sec_s3_0928.py`，第 11 類另見 `tests/test_sec_s3_batch_s3.py`，第 12／13 類另見
    `tests/test_sec_s4_batch_s4.py`／`tests/test_sec_s6_batch_s6.py`）——
    有「前綴 ＋ 不定長 ＋ 必要結尾」形狀的都設了長度上限或以固定字面錨定起點。
    第 13 類 (b) 每個值掃一次全文找錨點（最多 64 個值 × 2 種錨點），逐段比對的工作量另設每次呼叫的總上限
    （`_TOML_REM_BUDGET`；用完改遮整個視窗，見第 13 類）⇒ 整體約為「64 × 2 × 全文長度」加上一個常數上限。
⚠️ 記憶體（SEC-r13 (d)，據實揭露；**只對量過的輸入形態成立，⛔ 不是上限**）：`re` 對「迴圈本體不是單一字元類別」的
    重複會逐圈留回溯點，峰值隨輸入長度成長。舊規則（批 S3 未改）40 萬字時實測：第 10 類 (c) 深層巢狀的未收尾值
    +47 MB、第 5 類 `'password': '` 未收尾 +93 MB（批 S QA 量到 33～96 MB，同一族）。
    第 11 類的迴圈改用佔有型量詞（`_POSS`），且每個非單一字元類別的迴圈都設圈數上限（值 ≤4096 字、tab 路徑
    ≤256 段、`\\/` ≤1024 個）。40 萬字、本批自選 21 種形態，比 e23ff2f 多出的峰值（`tracemalloc`，量測日 2026-10-01）：
    Python 3.11 實測最大 +1.9 MB（測試上限 5 MB）；以 3.11 模擬一般量詞實測最大 +4.0 MB（測試上限 10 MB）；
    真 Python 3.10.20〔沒有佔有型量詞，退回一般量詞、比對結果相同〕實測最大 +4.83 MB（CI 不跑 3.10，沒有測試上限）。
    圈數上限的代價：超過上限的引號值／串接段／三引號值／`.format(…)` 一律改遮到行尾；超過 256 段的路徑，
    第 257 段起不併進遮罩。
"""
from __future__ import annotations

import re

#: 遮罩字元（沿用 `ai_qa_service._scrub_secrets` 既有的 `***`）。
MASK: str = "***"

# ── 1. 逐字搬自 `services/ai_qa_service.py`（v19.128 修 429 把 ?key=API_KEY 印到 UI）──────
# requests 的 HTTPError str 含完整 URL(含 ?key=<GEMINI_KEY>);直接把 exception 塞進 UI 錯誤字串
# = 金鑰洩漏。⛔ 兩條 regex 一字不改（`ai_qa_service` 引用它們必須 byte-identical）。
QUERY_SECRET_RE = re.compile(r"\b(key|token|api[_-]?key|access[_-]?token)=[^&\s\"'<>]+", re.IGNORECASE)
GOOGLE_API_KEY_RE = re.compile(r"AIza[0-9A-Za-z_\-]{10,}")


def scrub_query_secrets(s) -> str:
    """移除錯誤訊息可能夾帶的金鑰:URL query 的 key=/token=/api_key= 值 + 裸露的 AIza… 金鑰。

    ⛔ 逐字搬自 `ai_qa_service._scrub_secrets`（函式體一字未改），該檔改以本函式為實作。
    """
    out = QUERY_SECRET_RE.sub(lambda m: m.group(1) + "=***", str(s))
    return GOOGLE_API_KEY_RE.sub("AIza***", out)


# ══════════════════════════════════════════════════════════════════
# 2. `scrub_secrets()` 的各類規則
# ══════════════════════════════════════════════════════════════════
_I = re.IGNORECASE
#: 「一個記號的開頭」：前一個字元不是英數／底線，**或**前面是 repr 裡的 `\n`／`\r`／`\t` 跳脫
#: （`b'…\npassword = …'` 的 `password` 前面是字母 `n`，只用 `\b` 會漏掉）。
_TB: str = r"(?:(?<![A-Za-z0-9_])|(?<=\\[nrt]))"
#: 同上，但允許前面是底線（欄位名：`my_password = …` 也算）。
_TB_FIELD: str = r"(?:(?<![A-Za-z0-9])|(?<=\\[nrt]))"

# ── (1) 會帶出原始內容的例外 ─────────────────────────────────────────
_CONTENT_BEARING_EXC_RE = re.compile(
    r"(Unicode(?:Decode|Encode|Translate)Error|TomlDecodeError)[ \t]*[(:].*", re.DOTALL)
#: Streamlit `SecretErrorMessages.error_parsing_file_at_path` 的預設措辭（訊息本文含路徑與 TOML 錯誤）。
_STREAMLIT_PARSE_RE = re.compile(r"(Error parsing secrets file)\b.*", re.DOTALL)
#: SEC-r12（2026-09-28；批 Q QA 依型別分流）：**問答散文版**（`scrub_prose_secrets`）專用的第 1 類。
#: 依型別分流：
#:   · 三種 `Unicode*Error`（`_PROSE_RELAXED_EXC`）→ **只截 repr 形**（型別名＋可有空白＋左括號起到字串結尾；
#:     repr 才帶被解碼／編碼的原始內容）；散文形（型別名＋冒號…）⛔ 不截 —— 它們的 `str()` 只有編碼名、
#:     位置與至多一個字元／位元組值（實測），而使用者引用它們發問、AI 回答寫出它們時，冒號後面是問題本身與解法。
#:   · `TomlDecodeError`（以及放寬清單以外、日後新增進上一條的任何型別）→ **兩種形都照舊整段截**
#:     （同 `scrub_secrets`）：toml 0.10.2 的訊息會串入內容 —— 重複表錯誤串入已解析的整包 dict、
#:     數字轉換失敗（`could not convert string to float: '<值>'`／`invalid literal for int() …: '<值>'`）
#:     帶出出錯那一行的原始值（批 Q QA 以真實 `toml.loads` 重現）；還沒列舉到的訊息也一併擋。
#: 推導：上一條的 pattern 前面加一個「放寬清單＋冒號」的否定前瞻 —— 型別名清單仍只有一份，
#: 不在放寬清單上的型別一律照截（安全側）；推導結果由 `tests/test_sec_r12_r11_prose_scrub.py` 逐字釘住。
#: ⚠️ `_STREAMLIT_PARSE_RE` 散文版**照用、不放寬**（它沒有「型別名＋冒號」這種散文形；見 `scrub_prose_secrets`）。
_PROSE_RELAXED_EXC: str = r"Unicode(?:Decode|Encode|Translate)Error"
_CONTENT_BEARING_EXC_PROSE_RE = re.compile(
    r"(?!" + _PROSE_RELAXED_EXC + r"[ \t]*:)" + _CONTENT_BEARING_EXC_RE.pattern, _CONTENT_BEARING_EXC_RE.flags)

# ── (2) PEM ──────────────────────────────────────────────────────────
_PEM_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)",
    re.DOTALL)

# ── (3) Authorization / Bearer / JWT ─────────────────────────────────
_AUTH_HEADER_RE = re.compile(
    r"(" + _TB + r"Authorization(\\{0,4}[\"'])?[ \t]{0,16}[:=][ \t]{0,16}(?:\\{0,4}[\"'])?)"
    r"((?:Bearer|Basic|Token|Digest|Bot)[ \t]{1,16})?[^\s'\"\\,;}]+", _I)
_BEARER_RE = re.compile(_TB + r"(Bearer)[ \t]{1,16}[A-Za-z0-9\-._~+/]{8,}=*", _I)
_JWT_RE = re.compile(_TB + r"eyJ[A-Za-z0-9_\-]{8,}(?:\.[A-Za-z0-9_\-]*){0,2}")

# ── (4) URL userinfo 密碼段 ────────────────────────────────────────────
#: 只在 `://` 之後才看（固定字面錨定起點 ⇒ 不會對每個字元位置重掃）；長度設上限防回溯。
_USERINFO_RE = re.compile(r"(?<=://)([^\s/:@'\"]{0,256}):[^\s/@'\"]{1,256}@")

# ── (5) 秘密欄位的值 ─────────────────────────────────────────────────
#: 真的是秘密的欄位名（三種寫法都認）。長的放前面（`private_key_id` 先於 `private_key`）。
#: 本 repo 真實用到的 secrets／環境變數名（量測 2026-09-26：grep `st.secrets[…]`／`.secrets.get(…)`／
#: `_safe_secret(…)`／`os.environ…` ＋ 兩份 `secrets.toml.example`）。值是金鑰、帳密、Sheet ID、
#: 聊天對象 ID、或內含 Sheet ID 的發佈網址。⚠️ `[gcp_service_account]`／`[google_oauth]` 是表格名，
#: 值是一整個 dict —— 不列在這裡，靠表內的 `private_key`／`client_secret`… 各欄位擋。
_FIELDS_REPO: str = (
    r"line[_-]?channel[_-]?access[_-]?token|telegram[_-]?bot[_-]?token|telegram[_-]?chat[_-]?id|"
    r"line[_-]?user[_-]?id|gemini[_-]?api[_-]?key(?:[_-]?\d{1,2})?|fred[_-]?api[_-]?key|"
    r"nas[_-]?api[_-]?key|finmind[_-]?token|finmind[_-]?password|finmind[_-]?user|fm[_-]?token|"
    r"stock[_-]?portfolio[_-]?sheet[_-]?id|portfolio[_-]?sheet[_-]?id|"
    r"weekly[_-]?watch[_-]?csv[_-]?url|watchlist[_-]?csv[_-]?url|nas[_-]?proxy[_-]?url|"
    r"proxy[_-]?(?:url|user|pass(?:word)?|host)")
_FIELDS_STRICT: str = (
    _FIELDS_REPO + "|"
    r"refresh[_-]?token|id[_-]?token|access[_-]?token|auth[_-]?token|client[_-]?secret|"
    r"private[_-]?key[_-]?id|private[_-]?key|api[_-]?key|secret|password|passwd")
#: 另外只在「欄位名被引號包住」（dict／JSON）或 TOML 賦值時才認的泛用名。
_FIELDS_QUOTED_EXTRA: str = r"token|spreadsheet[_-]?id|file[_-]?id"
#: URL query：`ai_qa` 那條已涵蓋 key/token/api_key/access_token（`\b` 使它比對不到 `refresh_token=`）。
_EXTRA_QUERY_SECRET_RE = re.compile(
    _TB_FIELD + r"(" + _FIELDS_STRICT + r"|spreadsheet[_-]?id|file[_-]?id|key|token)=[^&\s\"'<>]+", _I)

#: 值的形狀（`key: value` 寫法用）。各分支互斥（反斜線只在 `\\.` 分支出現）⇒ 線性。
#: SEC-r2（2026-09-27）：`neg` 分支 —— 值是 `not set`／`no key` 這類「not／no ＋ 一個英文字」時，
#: **整段**遮成遮罩。原本只遮第一個字（`api_key: not set` → `api_key: *** set`），
#: 畫面讀起來像「金鑰已設定」、方向相反。⛔ 不放行（放行 = 放寬遮罩）；只把遮罩範圍擴大到那個字。
#: 長度皆有上限（`{1,4}`／`{1,32}`）⇒ 線性。
#: ⚠️ 結尾的否定前瞻：那個字後面若還接著英數／`-._:/\\=`（例 `no AIza…`、`not ya29.…`、`no C:\\…`），
#: 它是**真秘密的開頭**、不是說明字 → ⛔ 不走本分支（否則吃掉前綴字母，後面的權杖／路徑規則就對不上）。
#: ⚠️ 所有「一串反斜線」都設上限 `{0,4}`／`{1,4}`，且起點要求前一個字元不是反斜線 ——
#: 不設上限時，100 萬個反斜線的輸入會讓每個起點都回溯整串（實測 O(n²)，跑不完）。
_VALUE: str = (
    r"(?:(?P<dq>\"(?:\\.|[^\"\\\r\n])*\")"
    r"|(?P<sq>'(?:\\.|[^'\\\r\n])*')"
    r"|(?P<eq>(?P<bs>\\{1,4})(?P<qc>[\"'])(?:(?!(?P=bs)(?P=qc))[^\r\n])*(?P=bs)(?P=qc))"
    r"|(?P<open>[\"'\\][^\r\n]*)"
    r"|(?P<neg>(?:not|no)[ \t]{1,4}[A-Za-z]{1,32}(?![A-Za-z0-9_\-.:/\\=]))"
    r"|(?P<bare>[^\s,;&'\"<>(){}\[\]\\]+))")
_COLON_QUOTED_RE = re.compile(
    r"(?P<pre>(?P<fq>(?<!\\)\\{0,4}[\"'])(?:" + _FIELDS_STRICT + "|" + _FIELDS_QUOTED_EXTRA + r")(?P=fq)"
    r"[ \t]{0,16}:[ \t]{0,16})" + _VALUE, _I)
#: 欄位名**沒有**被引號包住（`password: X`、`ValueError('password: X')` —— 前面可以是引號，
#: 只要欄位名後面直接接冒號；`'password': …` 那種由上一條處理，這一條比對不到它）。
_COLON_BARE_RE = re.compile(
    r"(?P<pre>" + _TB_FIELD + r"(?:" + _FIELDS_STRICT + r")[ \t]{0,16}:[ \t]{0,16})" + _VALUE, _I)
#: TOML／INI 賦值：`=` 兩側至少一側有空白，或 `=` 後面緊接引號（純 `a=b` 留給 URL query 那條）。
#: 值 ＝ 三引號字串（到收尾或字串結尾），否則到**這一行的結尾**：真換行、或 repr 裡的 `\n`／`\r`
#: 跳脫（`\\\\` 成對吃掉，所以值裡的字面反斜線不會被誤判成行尾）。
_ASSIGN_RE = re.compile(
    r"(?P<pre>" + _TB_FIELD + r"(?P<fq>(?:(?<!\\)\\{1,4})?[\"']?)(?:" + _FIELDS_STRICT + "|" + _FIELDS_QUOTED_EXTRA
    + r")(?P=fq)(?:[ \t]{1,16}=[ \t]{0,16}|=[ \t]{1,16}|=(?=\\{0,4}[\"'])))"
    r"(?:(?P<tq>\"\"\"|''')[\s\S]*?(?:(?P=tq)|\Z)|(?:\\[^nr\r\n]|[^\\\r\n])*)", _I)

# ── (6) 裸露的 Google 憑證字樣 ────────────────────────────────────────
_GOOGLE_TOKEN_RES: tuple[tuple[re.Pattern, str], ...] = (
    (re.compile(_TB + r"ya29\.[0-9A-Za-z_\-.]{10,}"), "ya29." + MASK),
    (re.compile(r"(?:(?<![0-9A-Za-z/])|(?<=\\[nrt]))1//[0-9A-Za-z_\-]{10,}"), "1//" + MASK),
    (re.compile(_TB + r"GOCSPX-[0-9A-Za-z_\-]{10,}"), "GOCSPX-" + MASK),
    #: OAuth 授權碼（`code=4/0Af…`，實際長度約 70）。前面是英數／斜線就不算（`/v4/…`、`Q4/…`、日期）。
    (re.compile(r"(?:(?<![0-9A-Za-z/._\-])|(?<=\\[nrt]))4/[0-9A-Za-z_\-]{20,}"), "4/" + MASK),
    #: Telegram bot token：`https://api.telegram.org/bot<數字>:<35 字>/…`（本 repo `telegram_notify._API`），
    #: 以及裸露的 `<數字>:<30+ 字>`（`14:30` 這類時間只有兩位，碰不到下限）。
    (re.compile(r"(?:(?<![0-9A-Za-z])|(?<=/bot)|(?<=\\[nrt]))\d{5,12}:[A-Za-z0-9_\-]{30,}"), MASK),
)

# ── (7) Google 文件／Drive 識別碼路徑段 ────────────────────────────────
#: 字元集同 `oauth_state._SHEET_ID_RE`（[A-Za-z0-9_-]）；至少 10 字元 —— 不遮 `/spreadsheets/d/edit`。
#: `/d/e/<id>` 是「發佈到網路」的 CSV 網址（本 repo `WATCHLIST_CSV_URL` 類）。
_DOC_ID_RE = re.compile(
    r"(/(?:(?:spreadsheets|document|presentation|forms|file)/d(?:/e)?|spreadsheets|files|folders)/)"
    r"[A-Za-z0-9_\-]{10,}")

# ── (8) 檔案系統路徑 ─────────────────────────────────────────────────
_FILE_URL_RE = re.compile(r"(file://)(?:[^\s'\"<>]*/)?([^\s/'\"<>]*)")
#: Windows 磁碟機路徑（`\`、repr 的 `\\`、或 `/`）與 UNC：整段遮到引號／行尾（可含空白）。
_WIN_PATH_RE = re.compile(
    r"(?:(?<![0-9A-Za-z])|(?<=\\[nrt]))[A-Za-z]:(?:\\{1,2}|/)[^'\"<>|\r\n]*"
    r"|(?:(?<![\\0-9A-Za-z_])|(?<=\\[nrt]))\\{2,4}[A-Za-z0-9][A-Za-z0-9_.$\-]*\\{1,2}[^'\"<>|\r\n]*")
#: POSIX 路徑的「合理起點」：行首、ASCII 分隔、repr 的 `\n`/`\r`/`\t` 跳脫、全形標點。
#: ⛔ 中文字（及英數）緊貼的斜線不算起點 —— `元/股/張`、`80/20`、`TW/US`、`https://host/a` 都不動。
_PATH_START: str = (r"(?:^|(?<=[\s'\"(\[{=:,;<>|`])|(?<=\\[nrt])"
                    r"|(?<=[：（「『，、；]))")
_PATH_SEG: str = r"[^\s/\\'\"<>|:;,()\[\]{}*?]+"
_POSIX_PATH_RE = re.compile(
    _PATH_START + r"(?:~[A-Za-z0-9_.\-]{0,64})?/(?:" + _PATH_SEG + r"/)+(" + _PATH_SEG + r")?",
    re.MULTILINE)


def _mask_value(m: re.Match) -> str:
    """`key: value` 寫法：保留欄位名與分隔、值換成遮罩；有引號就保留同一種引號。"""
    if m.group("dq"):
        return m.group("pre") + '"' + MASK + '"'
    if m.group("sq"):
        return m.group("pre") + "'" + MASK + "'"
    if m.group("eq"):
        _q = m.group("bs") + m.group("qc")
        return m.group("pre") + _q + MASK + _q
    return m.group("pre") + MASK


#: 恰好兩個 `*`（`***` 遮罩不算粗體標記）。
_BOLD_RE = re.compile(r"(?<!\*)\*\*(?!\*)")
_BOLD_LOOKBACK: int = 512


def _mask_assign(m: re.Match) -> str:
    """TOML／INI 賦值：值換成遮罩。

    SEC-r10（2026-09-27）：值一路吃到行尾，會把同行的**收尾粗體標記**一起吃掉
    （`- **client_secret = abc** — 說明` → `- **client_secret = ***`，粗體沒收尾）。
    只在「欄位名前、同一行裡有一個**未收尾**的 `**`」時，把值裡的第一個 `**` 當收尾標記留下：
    `遮罩 ＋ ** ＋（後面若還有字 → 遮罩；只剩空白 → 原樣）`。
    ⛔ **不放寬**：`**` 與空白以外的字一個都不露（`**` 後面的字仍整段遮）；值是引號字串時，
    `**` 必須在收尾引號之後（引號內的 `**` 可能是秘密本身）→ 否則照舊整段遮。
    """
    _pre, _val = m.group("pre"), m.group(0)[len(m.group("pre")):]
    if m.group("tq") is None:
        _s, _p = m.string, m.start()
        #: 這一行的起點（真換行，或 repr 裡的 `\n`／`\r` 跳脫）。⚠️ 只往回看 `_BOLD_LOOKBACK` 字 ——
        #: 不設上限時，同一行上百萬字、每個賦值都往回掃到行首 ⇒ O(n²)（實測 2MB 跑 100 秒）。
        #: 看不到行首就以視窗起點為準；算錯頂多多留／少留一個 `**`，秘密字元照樣全遮。
        _lo = max(0, _p - _BOLD_LOOKBACK)
        _line0 = max([_s.rfind(_c, _lo, _p) + len(_c) for _c in ("\n", "\r", "\\n", "\\r")
                      if _s.rfind(_c, _lo, _p) >= 0] or [_lo])
        if len(_BOLD_RE.findall(_s, _line0, _p)) % 2 == 1:
            _b = _BOLD_RE.search(_val)
            if _b is not None:
                _a, _rest = _val[:_b.start()].rstrip(" \t"), _val[_b.end():]
                _body = _a.lstrip("\\")
                _q = _body[:1]
                if _body and (_q not in "\"'" or (len(_body) >= 2 and _body.endswith(_q))):
                    _ws = _rest[:len(_rest) - len(_rest.lstrip(" \t"))]
                    return _pre + MASK + "**" + (_rest if _ws == _rest else _ws + MASK)
    return _pre + MASK


#: （規則, 取代）—— 依序套用。
_RULES: tuple[tuple[re.Pattern, object], ...] = (
    (_CONTENT_BEARING_EXC_RE, r"\1"),
    (_STREAMLIT_PARSE_RE, r"\1"),
    (_PEM_RE, MASK),
    (_AUTH_HEADER_RE, lambda m: m.group(1) + (m.group(3) or "") + MASK),
    (_BEARER_RE, lambda m: m.group(1) + " " + MASK),
    (_JWT_RE, MASK),
    (_USERINFO_RE, lambda m: m.group(1) + ":" + MASK + "@"),
    (_ASSIGN_RE, _mask_assign),
    (_COLON_QUOTED_RE, _mask_value),
    (_COLON_BARE_RE, _mask_value),
    (_EXTRA_QUERY_SECRET_RE, lambda m: m.group(1) + "=" + MASK),
)
_RULES_AFTER_QUERY: tuple[tuple[re.Pattern, object], ...] = (
    *_GOOGLE_TOKEN_RES,
    (_DOC_ID_RE, lambda m: m.group(1) + MASK),
    (_FILE_URL_RE, lambda m: m.group(1) + MASK + "/" + m.group(2)),
    (_WIN_PATH_RE, MASK),
    (_POSIX_PATH_RE, lambda m: MASK + "/" + (m.group(1) or "")),
)


# ══════════════════════════════════════════════════════════════════
# 3. 補洞規則（SEC-r1／SEC-r2-f1，2026-09-27）—— **在上面全部跑完之後**才套用
# ══════════════════════════════════════════════════════════════════
#: ⚠️ 為什麼放在最後、而不是塞進上面的規則：新規則若先搶走一段字，原本會由後面規則
#: 「遮到行尾／遮到引號」的較大範圍就對不上，結果反而**遮得比以前少**（語料實測踩過）。
#: 放在最後 ⇒ 輸入就是舊版的輸出，每一條只會把字換成遮罩 ⇒ 不會比舊版少遮。
#: 全形分隔（`password：X`、`password＝X`）—— 同上面三條，只是分隔符換成全形。
_FW_ASSIGN_RE = re.compile(
    r"(?P<pre>" + _TB_FIELD + r"(?P<fq>(?:(?<!\\)\\{1,4})?[\"']?)(?:" + _FIELDS_STRICT + "|" + _FIELDS_QUOTED_EXTRA
    + r")(?P=fq)[ \t]{0,16}＝[ \t]{0,16})"
    r"(?:(?P<tq>\"\"\"|''')[\s\S]*?(?:(?P=tq)|\Z)|(?:\\[^nr\r\n]|[^\\\r\n])*)", _I)
_FW_COLON_QUOTED_RE = re.compile(
    r"(?P<pre>(?P<fq>(?<!\\)\\{0,4}[\"'])(?:" + _FIELDS_STRICT + "|" + _FIELDS_QUOTED_EXTRA + r")(?P=fq)"
    r"[ \t]{0,16}：[ \t]{0,16})" + _VALUE, _I)
_FW_COLON_BARE_RE = re.compile(
    r"(?P<pre>" + _TB_FIELD + "(?:" + _FIELDS_STRICT + r")[ \t]{0,16}：[ \t]{0,16})" + _VALUE, _I)
#: URL 編碼的等號（`password%3Dhunter2`）。
_PCT_QUERY_SECRET_RE = re.compile(
    _TB_FIELD + r"(" + _FIELDS_STRICT + r"|spreadsheet[_-]?id|file[_-]?id|key|token)(%3[Dd])[^&\s\"'<>]+", _I)
#: SEC-r2-f1：`password: no bot123456789:<token>` —— 舊版只把第一個說明字遮掉（`password: *** bot…`），
#: 後面的權杖外露。「欄位名＋分隔＋遮罩」之後 ≤3 個短英文字，再接一個「像權杖」的字串
#: （16～256 字、含數字）→ 整段併進遮罩。長度皆有上限 ⇒ 線性。
_CRED_AFTER_MASK_RE = re.compile(
    r"(" + _TB_FIELD + r"(?:" + _FIELDS_STRICT + r")[\"']?[ \t]{0,16}[:：=＝][ \t]{0,16}[\"']?)"
    + re.escape(MASK) + r"(?!\*)[ \t]{1,4}(?:[A-Za-z]{1,16}[ \t]{1,4}){0,3}"
    r"(?=[A-Za-z0-9_\-.:+/=]{0,256}\d)[A-Za-z0-9_\-.:+/=]{16,256}(?![A-Za-z0-9_\-.:+/=])", _I)
#: 不帶 `/` 的 `bot<數字>:<token>`（舊版只認 `/bot` 與前面非英數兩種起點；`/bot` 仍由舊規則負責）。
_TG_BOT_PREFIX_RE = re.compile(r"(?<=[Bb][Oo][Tt])(?<!/[Bb][Oo][Tt])[0-9]{5,12}:[0-9A-Za-z_\-]{30,}")
#: Drive 的 `open?id=<id>`／`uc?id=<id>`（只認這兩個固定字面，`id=` 本身太泛用）。
_DRIVE_OPEN_ID_RE = re.compile(r"(?<![A-Za-z0-9_])((?:open|uc)\?id=)[A-Za-z0-9_\-]{10,}")
#: 正斜線 UNC `//server/share/…` → 同 POSIX：目錄遮、留末段。起點**不含** `:`／`/`
#: （`https://host/…` 的 `//` 前面是 `:`，⛔ 不動）。
_FWD_UNC_RE = re.compile(
    r"(?:^|(?<=[\s'\"(\[{=,;<>|`@])|(?<=\\[nrt])|(?<=[：（「『，、；→—]))"
    r"//[A-Za-z0-9][A-Za-z0-9_.$\-]{0,255}(?:/" + _PATH_SEG + r"){0,64}/(" + _PATH_SEG + r")?",
    re.MULTILINE)
#: `@`／`→`／`—` 之後的 POSIX 路徑（`see @/home/…`、`→/etc/…`）。
_POSIX_PATH_EXTRA_RE = re.compile(
    r"(?<=[@→—])(?:~[0-9A-Za-z_.\-]{0,64})?/(?:" + _PATH_SEG + r"/)+(" + _PATH_SEG + r")?")

# ── 補洞 S2-f2（2026-09-28）：三種少遮形態 —— 同樣排在最後，輸入就是上面全部跑完的輸出 ──
#: (c) 深層巢狀 `repr`／JSON 的 `{'password': …}`：每多包一層，引號前的反斜線變成 2n+1 個
#: （0、1、3、7、15、31…）。上面的規則只認 ≤4 個 ⇒ 7 個起（`repr` 第 5 層、JSON 第 4 層）整段外露。
#: 本條只認「5～32 個反斜線＋引號」包住的欄位名（上限 32 ⇒ 多涵蓋 3 層；再深仍外露，見檔頭邊界），
#: 分隔 `:`／`：`／`=`／`＝`；值 ＝ 同一串「反斜線＋引號」包住的字串，找不到收尾就遮到行尾。
#: 收尾必須是**剛好**同長的反斜線串（前一個字不是反斜線）—— 值裡更深一層的引號（反斜線更多）不算收尾。
#: 線性：起點要求前一個字不是反斜線、反斜線串長度有上限；值掃到收尾或行尾就整段吃掉，不會重掃。
_DEEP_QUOTED_FIELD_RE = re.compile(
    r"(?P<pre>(?<!\\)(?P<bs>\\{5,32})(?P<qc>[\"'])(?:" + _FIELDS_STRICT + "|" + _FIELDS_QUOTED_EXTRA
    + r"|authorization)(?P=bs)(?P=qc)[ \t]{0,16}[:：=＝][ \t]{0,16})"
    r"(?:(?P<eq>(?P=bs)(?P=qc)(?:(?!(?<!\\)(?P=bs)(?P=qc))[^\r\n])*(?<!\\)(?P=bs)(?P=qc))|[^\r\n]*)", _I)
#: (c) 同一類的 `password=\\\\\\\'x\\\\\\\'`（欄位名不加引號、`=` 兩側無空白、值的引號是深層跳脫）：
#: `_ASSIGN_RE` 的前瞻只認 ≤4 個反斜線 → 落到 URL query 那條，它只吃到引號前（`password=***'x…`），值外露。
#: 本條認「欄位＝遮罩＋引號」之後、256 字內以「5～32 個反斜線＋同一種引號」收尾的那一段 → 併進遮罩。
#: 256 字上限 ⇒ 每個起點最多掃 256 字 ⇒ 線性。
_DEEP_ASSIGN_TAIL_RE = re.compile(
    r"(" + _TB_FIELD + r"(?:" + _FIELDS_STRICT + r"|spreadsheet[_-]?id|file[_-]?id|key|token)(?:=|%3[Dd]))"
    + re.escape(MASK) + r"(?P<qc>[\"'])[^\r\n]{0,256}?(?<!\\)\\{5,32}(?P=qc)", _I)
#: (b) 沒有 `-----BEGIN …-----` 標頭的 PEM／DER base64 本體（`MIIEvQIBADANBgkq…`）。
#: DER 一律以 SEQUENCE（0x30）開頭 ⇒ base64 第一個字必為 `M`、第二個字落在 `A`～`P`。
#: 可跨行：真換行、`repr`／JSON 的 `\n` 跳脫（反斜線 ≤32 個）、或貼成一行時「空白＋下一段」。
#: base64 字元合計 ≥ `_DER_B64_MIN` 才遮；整段換成一個遮罩。另有兩道結構判別（批 S QA N2，2026-09-28），
#: 排除「`M[A-P]` 開頭、湊滿 60 字」的一般文字（均線／代號清單、搜尋網址、大寫長字、文字做成的 base64）：
#:   (i) 行結構（寫在規則裡）：多行時，除了最後一行，每行都要 ≥ `_DER_B64_LINE_MIN` 字
#:       —— 一行太短就停在那裡，後面不再接（`MAR\nAAPL\n…` 只比對到 `MAR`）。
#:       行內有前面規則留下的遮罩 `***` → 原本多長已不可知，一律算夠長（實作時實際踩過：以 `/` 開頭的那一行
#:       先被路徑規則遮成 `***/…`、只剩幾個字，本體就在那裡斷掉、後面各行外露）；
#:   (ii) 解碼驗證（`_looks_like_der`）：第一行開頭解得出 DER 的 SEQUENCE 標頭，見該函式。
#: ⚠️ 本體裡**已經被前面規則換成遮罩的片段**（`***`）也算本體的一部分：base64 含 `/`，某一行剛好以 `/`
#: 開頭（每行約 1/64）時，前面的路徑規則會先把它遮成 `***/…`；不把 `***` 收進來，本體就在那裡斷掉、
#: 後面各行外露（`1//…`、`4/…`、`eyJ…`、`AIza…` 同理）。
#: 空白續行（貼成一行）的最後一段須「≥16 個 base64 字」、「前 16 字內有 `***`」（`4/***`、`1//***`）、
#: 或「短段以 `=` 補位收尾」—— 否則當成後面的說明字，不吃。
#: 線性：每一輪的開頭（換行／反斜線／空白）都不在本體字元（base64 或 `***`）裡 ⇒ 切法唯一，沒有回溯分岔；
#: 空白續行的前瞻最多看 18 字。
_DER_B64_MIN: int = 60
_DER_B64_LINE_MIN: int = 40
_B64_CHUNK: str = r"(?:[A-Za-z0-9+/]|\*\*\*)"
_B64_NL: str = r"(?:\r?\n|(?:\\{1,32}r)?\\{1,32}n)[ \t]{0,16}"
_B64_SP: str = r"[ \t]{1,4}"
_B64_SP_LAST: str = _B64_SP + r"(?=[A-Za-z0-9+/]{16}|[A-Za-z0-9+/]{0,15}\*\*\*|[A-Za-z0-9+/]{1,15}=)"


def _b64_long_line(n: int) -> str:
    """「夠長的一行」：開頭連續 ≥n 個 base64 字，或行內有遮罩；之後同一行剩下的字照收。"""
    return r"(?:[A-Za-z0-9+/]{%d,}|[A-Za-z0-9+/]*\*\*\*)" % n + _B64_CHUNK + r"*"


_DER_B64_RE = re.compile(
    r"(?:(?<![A-Za-z0-9+/])|(?<=\\[nrt]))M[A-P]"
    r"(?:" + _b64_long_line(_DER_B64_LINE_MIN - 2)                              # 第一行夠長，才准接下一行
    + r"(?:(?:" + _B64_NL + "|" + _B64_SP + r")" + _b64_long_line(_DER_B64_LINE_MIN) + r")*"
    r"(?:" + _B64_NL + _B64_CHUNK + r"+|" + _B64_SP_LAST + _B64_CHUNK + r"+)?"   # 最後一行可以短
    r"|" + _B64_CHUNK + r"*)"                                                   # 或只有一行
    r"={0,2}")
#: 把比對到的本體切成一行一行（真換行、跳脫換行、空白）。
_B64_LINE_SPLIT_RE = re.compile(r"(?:\r?\n|(?:\\+r)?\\+n)[ \t]*|[ \t]+")
_B64_HEAD_RE = re.compile(r"[A-Za-z0-9+/]*")
#: (ii) 只解第一行開頭 16 個 base64 字（12 位元組）：外層標籤＋長度（≤6）＋內層標籤＋長度（≤6）剛好判得完。
_B64_HEAD_CHARS: int = 16
_B64_VALUE: dict[str, int] = {
    _c: _i for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/")}
#: 第一個內層元素的標籤：INTEGER（私鑰的版本號）、OID（PKCS#7）、SEQUENCE（加密私鑰、憑證）。
_DER_INNER_TAGS: frozenset[int] = frozenset({0x02, 0x06, 0x30})
#: (a) 目錄名含空白的 POSIX 路徑（`/Users/Jane Doe/app/.streamlit/secrets.toml`）：舊版路徑段不收空白，
#: 只遮到第一個空白（`***/Jane Doe/app/.streamlit/secrets.toml`）。本條在「路徑遮罩 `***` 之後」
#: 或「合理起點」（同 `_PATH_START`，另加 `@`／`→`／`—`）接一串**以 `/` 收尾**的目錄段，整串併進遮罩、
#: 只留末段（末段不吃空白：`***/x.toml 讀取失敗` 不動）。目錄段兩種：
#:   · 不含空白 → 同舊規則的 `_PATH_SEG`（什麼字都收，行為與舊版路徑規則一致）；
#:   · 含空白 → 2～5 個「字」、單一半形空白隔開；每個字 ≤ `_SP_DIR_WORD_MAX` 字元，而且
#:     ⛔ 不收 CJK 字元、全形標點（`_CJK_PUNCT`）與反引號（批 S QA N1，2026-09-28）——
#:     否則一整句中文說明（`… 顯示殖利率 4.5%，配息 3 元/股`）會被算成一個「字」、當成目錄名吞掉。
#:     字可以含 `(`／`)`（`Dropbox (Personal)`、`Program Files (x86)`）；末段仍用 `_PATH_SEG`，
#:     所以 `(see /a/b)` 的 `)` 照舊不算進路徑。`@`／`→`／`—` 不算字（它們是上面 `_POSIX_PATH_EXTRA_RE`
#:     的路徑起點：`x.toml @/home/…` 的 `@` 後面是另一條路徑，⛔ 不是「`x.toml @`」這個目錄名）。
#: ⚠️ 只在「某個目錄段真的含空白」時才遮（`_mask_space_dirs`）；沒有空白的路徑原樣交還 ——
#: 那是上面各條路徑規則的職責，本條 ⛔ 不重複遮（否則拔掉舊規則也看不出外露，舊規則的守衛就失效）。
#: 線性：兩種目錄段互斥（有沒有空白），段內「空白＋字」與段尾的 `/` 開頭互斥，每個字有長度上限；
#: 比對一律成功並吃掉整段，不會重掃。
#: CJK 字元與全形標點：一般標點與箭頭（含 `—`／`→`／`…`／彎引號）、CJK 部首～統一表意文字（含假名、注音、
#: `、。「」` 等全形標點）、韓文、相容表意文字、直排／小型／全形字形（`，：；（）％` 等）、擴充 B 以後。
_CJK_PUNCT: str = (r"\u2000-\u206F\u2190-\u21FF\u2E80-\u9FFF\uA960-\uA97F\uAC00-\uD7AF\uF900-\uFAFF"
                   r"\uFE10-\uFE1F\uFE30-\uFE6F\uFF00-\uFFEF\U00020000-\U0003FFFF")
_SP_DIR_WORD_MAX: int = 40
_SP_DIR_WORD: str = r"[^\s/\\'\"<>|:;,\[\]{}*?@`" + _CJK_PUNCT + r"]{1,%d}" % _SP_DIR_WORD_MAX
_SP_DIR_MULTI: str = _SP_DIR_WORD + r"(?: " + _SP_DIR_WORD + r"){1,4}"
_POSIX_SPACE_DIR_RE = re.compile(
    r"(?:(?:(?<![*A-Za-z0-9_])|(?<=\\[nrt]))" + re.escape(MASK) + r"|(?:" + _PATH_START
    + r"|(?<=[@→—]))(?:~[A-Za-z0-9_.\-]{0,64})?)"
    r"/(?:(?:" + _PATH_SEG + r"|" + _SP_DIR_MULTI + r")/)+(" + _PATH_SEG + r")?", re.MULTILINE)


def _mask_deep_value(m: re.Match) -> str:
    """`_DEEP_QUOTED_FIELD_RE`：保留欄位名與分隔；值有收尾 → 保留同一串反斜線＋引號，否則遮到行尾。"""
    if m.group("eq"):
        _q = m.group("bs") + m.group("qc")
        return m.group("pre") + _q + MASK + _q
    return m.group("pre") + MASK


def _der_length(b: bytes, i: int) -> tuple[int, int] | None:
    """讀 `b[i]` 起的 DER 長度欄位 → `(內容長度, 長度欄位之後的位置)`。

    不合 DER 的一律 `None`：不定長（`0x80`）、超過 4 位元組、位元組不夠、非最短編碼
    （長格式卻 <0x80，或有前導 0）。
    """
    if i >= len(b):
        return None
    if b[i] < 0x80:
        return b[i], i + 1
    _n = b[i] & 0x7F
    if not 1 <= _n <= 4 or i + 1 + _n > len(b):
        return None
    _v = int.from_bytes(b[i + 1:i + 1 + _n], "big")
    if b[i + 1] == 0 or _v < 0x80:
        return None
    return _v, i + 1 + _n


def _looks_like_der(head_b64: str, seen: int) -> bool:
    """(ii) 解碼驗證：`head_b64`（第一行開頭的 base64）解得出 DER 的 SEQUENCE 標頭嗎？

    條件全部成立才算：首位元組 `0x30`；長度欄位合 DER；**宣告的總長 ≥ 實際看到的長度 `seen`**
    （截斷的本體可以，宣告得比看到的還短就不是）；第一個內層元素的標籤在 `_DER_INNER_TAGS`，
    而且它的長度欄位合 DER、裝得進外層。只解開頭 `_B64_HEAD_CHARS` 個字（12 位元組）就判得完；
    不到這麼長 → 判不了 → 不是。
    自己查表解碼（本檔只准 import `re`）：`head_b64` 只含 base64 字元（`_B64_HEAD_RE` 取出）⇒ 查表不會落空。
    """
    if len(head_b64) < _B64_HEAD_CHARS:
        return False
    _b = bytearray()
    for _i in range(0, _B64_HEAD_CHARS, 4):
        _v = 0
        for _c in head_b64[_i:_i + 4]:
            _v = (_v << 6) | _B64_VALUE[_c]
        _b += _v.to_bytes(3, "big")
    if _b[0] != 0x30:
        return False
    _outer = _der_length(_b, 1)
    if _outer is None:
        return False
    _total = _outer[1] + _outer[0]
    _pos = _outer[1]
    if _total < seen or _pos >= len(_b) or _b[_pos] not in _DER_INNER_TAGS:
        return False
    _inner = _der_length(_b, _pos + 1)
    return _inner is not None and _inner[1] + _inner[0] <= _total


def _mask_der_b64(m: re.Match) -> str:
    """`_DER_B64_RE`：base64 字元（不算換行／跳脫／空白／`=`／遮罩）合計 ≥ `_DER_B64_MIN`，
    而且通過 (ii) 解碼驗證 → 整段遮；否則原樣。

    「實際看到的長度」＝最後一行以外各行解碼後的位元組數（只有一行就算那一行）——
    最後一行可能是被一起吃進來的說明字（例如金鑰後面換行接著 `What`）；拿它來比，
    會讓「宣告長度 < 實際長度」把真金鑰判成不是、整段外露。
    """
    _body = m.group(0)
    _lines = _B64_LINE_SPLIT_RE.split(_body.rstrip("="))
    _counts = [len(_l.replace("*", "")) for _l in _lines]
    if sum(_counts) < _DER_B64_MIN:
        return _body
    _seen = sum(_counts[:-1] if len(_counts) > 1 else _counts) * 3 // 4
    return MASK if _looks_like_der(_B64_HEAD_RE.match(_lines[0]).group(0), _seen) else _body


def _mask_space_dirs(m: re.Match) -> str:
    """`_POSIX_SPACE_DIR_RE`：目錄段含空白 → 目錄整串換成遮罩、留末段；否則原樣（末段本身不含空白）。"""
    _body = m.group(0)
    return MASK + "/" + (m.group(1) or "") if " " in _body else _body


# ── 補洞 批 S3（SEC-r13／SEC-r14／SEC-r17，2026-09-28；重做 2026-10-01）：同樣排在最後 ⇒ 不會比舊版少遮 ──
#: 佔有型量詞（`*+`／`++`，Python 3.11 起）：只用在「迴圈本體與迴圈之後的字面互斥」的位置（回溯不會
#: 找到別的切法 ⇒ 比對結果相同），作用是讓 `re` 不必為每一圈留回溯點 —— 40 萬字輸入的記憶體峰值
#: 不隨長度膨脹（量測見 `tests/test_sec_s3_batch_s3.py`）。Python 3.10 編譯 `*+` 會直接報錯
#: （使用者本機的 MCP server 未釘版本）→ 以**實際編譯**探測（本檔只准 import `re`，不讀 `sys.version_info`），
#: 不支援就退回一般量詞：比對結果相同，只是記憶體峰值較高。
try:
    re.compile(r"a*+")
    _POSS: str = "+"
except re.error:  # pragma: no cover —— Python 3.10 以前
    _POSS = ""
#: SEC-r13 (a) 方括號取值的 `Authorization`（`headers['Authorization'] = '…'`、`h[b"Authorization"] == …`）：
#: `_AUTH_HEADER_RE` 要求欄位名後面直接接 `:`／`=`，中間夾了 `]` 就比對不到。
#: 起點是固定字面 `[`；欄位名與值的引號前都可有 Python 字串前綴（`b`／`r`／`u`／`f`、兩字組合），
#: 前綴只在**緊接引號**時才算（`[ b'…` 不收 `b` 以外的字 ⇒ `headers[name]` 這類一般取值不動）。
#: 分隔 `=`／`==`／`!=`；值同 `_VALUE`（引號字串只遮引號內、找不到收尾就遮到行尾、裸值遮到空白）。
_STR_PFX: str = r"(?:[bBrRuUfF]{1,2}(?=\\{0,4}[\"']))?"
#: 值：同 `_VALUE` 的引號／跳脫引號／未收尾／裸值四種（不收 `neg`：方括號取值不會寫成「not set」），
#: 但引號字串的迴圈用 `_POSS`（佔有型量詞，見下）—— 40 萬字的未收尾值不再逐字留回溯點。
_AUTH_VALUE: str = (
    #: 三引號（S3 QA F3）：4096 字內找得到收尾就到收尾，否則遮到行尾（超過上限也一樣 —— 檔頭所說的「遮到行尾」）。
    r"(?:(?P<tq3>\"\"\"(?:[^\r\n]{0,4096}?\"\"\"|[^\r\n]*)|'''(?:[^\r\n]{0,4096}?'''|[^\r\n]*))"
    r"|(?P<dq>\"(?:\\.|[^\"\\\r\n]){0,4096}" + _POSS + r"\")"
    r"|(?P<sq>'(?:\\.|[^'\\\r\n]){0,4096}" + _POSS + r"')"
    r"|(?P<eq>(?P<bs>\\{1,4})(?P<qc>[\"'])(?:(?!(?P=bs)(?P=qc))[^\r\n]){0,4096}" + _POSS + r"(?P=bs)(?P=qc))"
    r"|(?P<open>[\"'\\][^\r\n]*)"
    r"|(?P<bare>[^\s,;&'\"<>(){}\[\]\\]+))")
#: 反斜線續行（`\` ＋ 換行）。
#: `repr` 裡的續行是「反斜線（跳脫後變多個）＋ `\n` 跳脫」，也收（S3 QA 第五輪 2；反斜線串有上限）。
_PY_CONT: str = r"(?:\\{1,32}(?:\r?\n|n)[ \t]{0,16})?"
#: 串接的一段：引號字串／括號（4096 字內收尾；否則遮到行尾）、或識別字（可接 ≤8 層 `[…]` 取值）。
_AUTH_OPERAND: str = (
    r"(?:'[^'\r\n]{0,4096}'|'[^\r\n]*|\"[^\"\r\n]{0,4096}\"|\"[^\r\n]*"
    r"|\([^)\r\n]{0,4096}\)|\([^\r\n]*|[A-Za-z0-9_.]{1,256}(?:\[[^\]\r\n]{0,256}\]){0,8})")
_AUTH_SUBSCRIPT_RE = re.compile(
    r"(?P<pre>\[[ \t]{0,16}" + _STR_PFX + r"(?P<fq>(?<!\\)\\{0,4}[\"'])Authorization(?P=fq)[ \t]{0,16}\]"
    r"[ \t]{0,16}(?:[=!]=|\+=|=)[ \t]{0,16}" + _PY_CONT + _STR_PFX + r")" + _AUTH_VALUE
    #: S3 QA F3／第三輪 2(c)／第四輪：值後面再用 `+`／`%` 串接的各段（`'Bearer ' + 'tok'`、`'Bearer %s' % tok`、
    #: `% ('a', tok)`、`% tok['x']`，運算子前後可有反斜線續行）與 `.format(…)` 也遮。每段有長度上限，超過遮到行尾。
    + r"(?P<cat>(?:[ \t]{0,16}" + _PY_CONT + r"[+%][ \t]{0,16}" + _PY_CONT + _STR_PFX + _AUTH_OPERAND
    + r"|\.format(?:\([^)\r\n]{0,4096}\)|\([^\r\n]*)){1,16})?", _I)


def _mask_auth_subscript(m: re.Match) -> str:
    """`_AUTH_SUBSCRIPT_RE`：同 `_mask_value`；後面有串接時，串接的部分（含運算子）整段換成一個遮罩。"""
    return _mask_value(m) + (MASK if m.group("cat") else "")

#: SEC-r13 (b) 目錄名含 tab 的 POSIX 路徑（`/home/u/my<tab>dir/secrets.toml`；`repr` 裡是 `\t`，
#: 每多包一層 `repr` 反斜線變多 → 收 1～32 個反斜線＋`t`）：舊路徑段不收空白與反斜線，只遮到 tab 之前。
#: ⚠️ **整條路徑一起判**：只要比對到的目錄段裡**任一段**含 tab，就把整串目錄換成一個遮罩、只留末段
#: （同 `_POSIX_SPACE_DIR_RE` 的處置）；沒有任何目錄段含 tab → 原樣交還（那是舊路徑規則的職責）。
#: 起點同 `_POSIX_SPACE_DIR_RE`（前面規則留下的 `***`、`_PATH_START`、`@`／`→`／`—`）；目錄段也收
#: `_POSIX_SPACE_DIR_RE` 的「含空白的目錄名」（tab 與空白目錄夾在同一條路徑裡時，兩條規則各遮一半會留下中間那段）。
#: 線性：段內「路徑字元串」與「tab」互斥（`_PATH_SEG` 不收空白與反斜線），反斜線串有上限。
_TAB_ESC: str = r"(?:\t|\\{1,32}t)"
_TAB_SEG: str = r"(?:" + _TAB_ESC + r")?" + _PATH_SEG + r"(?:" + _TAB_ESC + _PATH_SEG + r"){0,64}" + _POSS
_POSIX_TAB_DIR_RE = re.compile(
    r"(?:(?:(?<![*A-Za-z0-9_])|(?<=\\[nrt]))" + re.escape(MASK) + r"|(?:" + _PATH_START
    + r"|(?<=[@→—]))(?:~[A-Za-z0-9_.\-]{0,64})?)"
    r"/(?P<dirs>(?:(?:" + _TAB_SEG + "|" + _SP_DIR_MULTI + r")/){1,256}" + _POSS + r")(" + _PATH_SEG + r")?", re.MULTILINE)
_TAB_IN_DIR_RE = re.compile(r"\t|\\{1,32}t")


def _mask_tab_dirs(m: re.Match) -> str:
    """`_POSIX_TAB_DIR_RE`：任一目錄段含 tab → 目錄整串換成遮罩、留末段；否則原樣。"""
    if _TAB_IN_DIR_RE.search(m.group("dirs")) is None:
        return m.group(0)
    return MASK + "/" + (m.group(2) or "")


#: SEC-r14／SEC-r17 第二道無標頭 DER（`_DER_B64_LOOSE_RE`）：與上面 `_DER_B64_RE` 在**同一份輸入**上各自判
#: （`_run_post`：在舊規則的結果上再遮），用較寬的排版再認一次，並**依宣告長度逐段判**：
#:   · 排版：換行寬度 ≥ `_DER_LOOSE_LINE_MIN`（16）字、第一行被前綴折短（第一行只要 `M[A-P]` 起頭即可）、
#:     行尾空白、只用 CR 換行、JSON 的 `\/` 跳脫、行首縮排 ≤256 個空白（批 S4 SEC-r27 自 16 調高）；
#:   · 判法：開頭 16 個 base64 字（跨行串起來）解得出 DER 標頭（`_der_head_total`，條件同 `_looks_like_der`、
#:     但**不比「宣告 ≥ 實際」**）→ 只遮**宣告長度涵蓋到的那幾行**（含涵蓋終點所在的那一整行），
#:     其餘各行**另判**（例如後面接著的憑證／憑證鏈各自從 `M[A-P]` 再判一次；不是 DER 的長 base64 照原樣）——
#:     「金鑰後接長 base64」「私鑰＋憑證相接」不再因為「宣告 < 實際」整把外露（SEC-r14）；
#:     宣告長度比看到的還長（截短的本體）→ 看到的整段都遮；
#:   · 開頭 16 字內已有前面規則留下的遮罩（判不了標頭）→ 只有在「≥3 行、同寬 ≥40 字」的整齊本體時整段遮
#:     （批 S3 QA F1：前兩行先被路徑等規則遮成 `***…`、第一行又短於 16 字時整把外露）—— **只加遮罩**；
#:   · 共同下限：涵蓋到的 base64 字合計 ≥ `_DER_B64_MIN`（宣告只涵蓋第一行也算：一行的 Ed25519 金鑰後面接著
#:     別的 base64 時，第一道規則因「宣告 < 實際」放行，這裡只遮那一行）；中間各行（第一行與涵蓋終點那行以外、
#:     沒有遮罩的行）必須同寬 —— 一般文字（清單、說明）幾乎不會同時滿足「同寬多行」與「解得出 DER 標頭」。
#: 線性：每行用單一字元類別吃（`\/` 與換行以反斜線後一字區分），行數有上限；逐段判是對比對結果的後處理。
_DER_LOOSE_LINE_MIN: int = 16
_DER_LOOSE_TIDY_MIN: int = 40
_DERL_RUN: str = r"[A-Za-z0-9+/*]*(?:\\/[A-Za-z0-9+/*]*){0,1024}" + _POSS
_DERL_LINE: str = (r"(?=(?:[A-Za-z0-9+/*]|\\/){%d}|(?:[A-Za-z0-9+/]|\\/){0,4096}\*\*\*)" % _DER_LOOSE_LINE_MIN
                   + _DERL_RUN)
#: 換行：行尾空白、真換行／只用 CR／`repr`・JSON 的跳脫換行、行首縮排；另收 Markdown 引用的 `> `（最多 8 層，S3 QA 第三輪 2(a)）。
#: 批 S4（SEC-r27，2026-10-01）：行尾空白與行首縮排的上限 16 → `_DERL_INDENT_MAX`（256）。縮排 17 個以上空白時，
#: 換行之後的空白吃不完、下一行接不上，整塊只剩第一行（實測 17／20 個空白：24 行外露 23 行）。
#: 線性：空白串前後都是互斥的字面（換行、`>`、base64 字元），用 `_POSS`；失敗的一圈最多回看 256 個空白。
_DERL_INDENT_MAX: int = 256
#: 批 S4 QA（SEC-r27 修正，2026-10-01）：bf0ada3 的上限 16 那一道**照跑**、範圍與 256 那一道取聯集。
#: 理由：上限放寬後，一塊可能多接進後面的短行（例：`AIza***` 收尾的行之後隔 20 個空白接 `MIIpassword`），
#: 「涵蓋終點那一行含遮罩 → 視為涵蓋到宣告長度」不再落在最後一行 ⇒ 那一塊整段不遮 —— 比 bf0ada3 少遮。
#: 取聯集 ⇒ 結構上必定 ⊇ bf0ada3。文字裡沒有連續 ≥17 個空白／tab 時兩道比對結果相同 → 只跑 256 那一道（純效能）。
_DERL_INDENT_MAX_BF0: int = 16


def _derl_nl(cap: int) -> str:
    return (r"[ \t]{0,%d}" % cap + _POSS + r"(?:\r\n|\r|\n|(?:\\{1,32}r)?\\{1,32}n)"
            r"[ \t]{0,%d}" % cap + _POSS + r"(?:>[ \t]{0,4}){0,8}")


def _derl_loose_re(nl: str) -> re.Pattern:
    return re.compile(
        r"(?:(?<![A-Za-z0-9+/*])|(?<=\\[nrt]))(?:M[A-P]|\*\*\*)" + _DERL_RUN
        + r"(?:" + nl + _DERL_LINE + r"){0,4096}" + _POSS
        + r"(?:" + nl + r"(?:[A-Za-z0-9+/]|\\/){1,15}(?![A-Za-z0-9+/*\\]))?={0,2}")


_DERL_NL: str = _derl_nl(_DERL_INDENT_MAX)
_DER_B64_LOOSE_RE = _derl_loose_re(_DERL_NL)
_DERL_NL_RE = re.compile(_DERL_NL)
_DER_B64_LOOSE_BF0_RE = _derl_loose_re(_derl_nl(_DERL_INDENT_MAX_BF0))
_DERL_NL_BF0_RE = re.compile(_derl_nl(_DERL_INDENT_MAX_BF0))
_LONG_BLANK_RE = re.compile(r"[ \t]{%d}" % (_DERL_INDENT_MAX_BF0 + 1))


def _der_head_total(head_b64: str) -> int | None:
    """開頭 16 個 base64 字解得出 DER 標頭 → 宣告的總長（位元組，含外層標籤與長度欄位）；否則 `None`。

    條件同 `_looks_like_der`（首位元組 `0x30`、長度欄位合 DER、內層標籤在 `_DER_INNER_TAGS` 且裝得進外層），
    只是**不比「宣告 ≥ 實際看到的長度」** —— 那一項由 `_der_loose_block` 改成「只遮宣告涵蓋的行」。
    """
    if len(head_b64) < _B64_HEAD_CHARS:
        return None
    _b = bytearray()
    for _i in range(0, _B64_HEAD_CHARS, 4):
        _v = 0
        for _c in head_b64[_i:_i + 4]:
            _v = (_v << 6) | _B64_VALUE[_c]
        _b += _v.to_bytes(3, "big")
    if _b[0] != 0x30:
        return None
    _outer = _der_length(_b, 1)
    if _outer is None:
        return None
    _total, _pos = _outer[1] + _outer[0], _outer[1]
    if _pos >= len(_b) or _b[_pos] not in _DER_INNER_TAGS:
        return None
    _inner = _der_length(_b, _pos + 1)
    return _total if _inner is not None and _inner[1] + _inner[0] <= _total else None


def _is_der_start(line: str) -> bool:
    return line.startswith(MASK) or (line[:1] == "M" and "A" <= line[1:2] <= "P")


def _der_loose_block(m: re.Match, nl_re: re.Pattern = _DERL_NL_RE) -> list[tuple[int, int]]:
    """`_DER_B64_LOOSE_RE` 比對到的一整塊 → 要遮的範圍（相對 `body`）。⛔ 不遞迴：逐行往下走一次。

    每個可能的起點（`M[A-P]` 或 `***` 開頭的行）各自判一段：解得出標頭 → 宣告涵蓋到的行；判不了標頭
    （開頭 16 字內有遮罩）→ 只在整齊本體時遮；判完跳到該段之後繼續。涵蓋終點以二分搜尋前綴和找，
    「中間各行同寬」以事先算好的「同寬延伸到哪一行」查表 ⇒ 每個起點 O(log n)，整塊 O(n log n)。

    本函式只算範圍、不改字串；範圍怎麼落到輸出上見 `_run_post`（不會比舊版少遮的結構保證在那裡）。
    """
    body = m.group(0)
    _ends, _starts = [], [0]
    for _sep in nl_re.finditer(body):
        _ends.append(_sep.start())
        _starts.append(_sep.end())
    _ends.append(len(body))
    _raw = [body[_a:_b].replace("\\/", "/") for _a, _b in zip(_starts, _ends)]
    _lines = [_l.rstrip("=") for _l in _raw]
    _n = len(_lines)
    _masked = ["*" in _l for _l in _lines]
    _len = [len(_l) for _l in _lines]          # base64 字數（不含 `=` 補位）：算涵蓋長度用
    #: 行寬（含 `=` 補位）：判「同寬」用 —— 補位的最後一行與其他滿行同寬（S3 QA 第六輪：用去掉 `=` 的長度判，
    #: 以 `==` 收尾的那一行看起來比較短，剛好 3 行時整段外露）。
    _wid = [len(_l) for _l in _raw]
    _ps, _mc = [0] * (_n + 1), [0] * (_n + 1)
    for _x in range(_n):
        _ps[_x + 1] = _ps[_x] + (0 if _masked[_x] else _len[_x])
        _mc[_x + 1] = _mc[_x] + _masked[_x]
    #: `_run[x]`：從第 x 行起，「沒有遮罩的行都同寬」一路延伸到哪一行（有遮罩的行不論寬度）；`_pw[x]`：那個寬度。
    _run, _pw, _np = [0] * _n, [None] * _n, [_n] * (_n + 1)
    for _x in range(_n - 1, -1, -1):
        _np[_x] = _np[_x + 1] if _masked[_x] else _x
        _nx_pw = _pw[_x + 1] if _x + 1 < _n else None
        _nx_run = _run[_x + 1] if _x + 1 < _n else _x
        if _masked[_x]:
            _run[_x], _pw[_x] = _nx_run, _nx_pw
        elif _nx_pw is None or _nx_pw == _wid[_x]:
            _run[_x], _pw[_x] = _nx_run, _wid[_x]
        else:
            _run[_x], _pw[_x] = _np[_x + 1] - 1, _wid[_x]
    _out: list[tuple[int, int]] = []
    _i = 0
    while _i < _n:
        if not _is_der_start(_lines[_i]):
            _i += 1
            continue
        #: 被前面規則遮掉的行，原本多寬已不可知 → 以附近（本行起 4 行內）沒遮罩的行的**最大**寬度估：
        #: 中間行一定是滿行（最寬），首行可能被前綴折短、末行可能是短行；高估只會讓涵蓋提早一點結束在
        #: 「本來就該是最後一行」的那行，低估才會吃進下一段的第一行（S3 QA F2 實例）。
        _near = [_wid[_x] for _x in range(_i, min(_i + 4, _n)) if not _masked[_x]]
        _w = max(_near) if _near else (_pw[_i] or _wid[_i])
        _head, _x = "", _i
        while _x < _n and len(_head) < _B64_HEAD_CHARS:
            _seg, _star, _ = _lines[_x].partition("*")
            _head += _seg
            if _star:
                break
            _x += 1
        _head = _head[:_B64_HEAD_CHARS]
        if len(_head) < _B64_HEAD_CHARS:
            #: 判不了標頭（批 S3 QA F1）：從下一行起「≥3 行、同寬 ≥40」的整齊本體 → 連同最後一行短行一起遮。
            #: 「≥3 行」數的是同寬延伸到的每一行 —— 已被前面規則遮成 `***…` 的行也算（原本多寬已不可知，同行寬估計），
            #: 但至少要有一行沒遮罩的行定出寬度（S3 QA 第五輪：原本少算最後一行與遮罩行，剛好 3 行時整段外露）。
            #: （除了「開頭 16 字內有遮罩」，只有本行就是整塊最後一行時才會不到 16 字 —— 下一行起的行都 ≥16 字。）
            if _i + 1 >= _n:
                _i += 1
                continue
            _re = _run[_i + 1]
            _rows = _re - _i
            _plain = _rows - (_mc[_re + 1] - _mc[_i + 1])
            if _rows < 3 or _plain < 1 or _w < _DER_LOOSE_TIDY_MIN:
                _i += 1
                continue
            _k = _re + 1 if _re + 1 < _n and not _masked[_re + 1] and _wid[_re + 1] < _w else _re
            _out.append((_starts[_i], _ends[_k]))
            _i += 1
            continue
        _total = _der_head_total(_head)
        if _total is None:
            _i += 1
            continue
        _need = -(-_total * 4 // 3)

        def _cum(_k: int) -> int:
            return _ps[_k + 1] - _ps[_i] + _w * (_mc[_k + 1] - _mc[_i])

        _lo, _hi = _i, _n - 1
        if _cum(_hi) >= _need:
            while _lo < _hi:
                _mid = (_lo + _hi) // 2
                if _cum(_mid) >= _need:
                    _hi = _mid
                else:
                    _lo = _mid + 1
        _k = _hi
        #: 涵蓋終點那一行含遮罩（前面規則已遮掉的尾巴，例如被當成 UNC 路徑遮掉的 `\\n…`）→ 原本多長不可知，
        #: 視為涵蓋到宣告長度（S3 QA 第五輪 2：兩層 `repr` 的 Ed25519 第一行外露）。
        _seen = _need if _masked[_k] else _cum(_k)
        if min(_seen, _need) < _DER_B64_MIN or (_k - 1 >= _i + 1 and _run[_i + 1] < _k - 1):
            _i += 1
            continue
        _out.append((_starts[_i], _ends[_k]))
        #: 下一個起點從**下一行**找（不是跳到涵蓋終點之後）：涵蓋終點若因行寬估錯而吃進下一段的第一行，
        #: 那一段仍會從它自己的第一行再判一次；重疊的範圍在 `_mask_orig_spans` 合併。每行至多當一次起點 ⇒ 仍是 O(n log n)。
        _i += 1
    return _out


def _der_loose_spans(text: str) -> list[tuple[int, int]]:
    """第二道無標頭 DER：在 `text` 上算出要遮的範圍（不改字串）。不到 `_DER_B64_MIN` 字、又沒有遮罩的塊必定判不成，
    直接略過（純效能；含遮罩的塊原本多長不可知，照判）。"""
    _spans: list[tuple[int, int]] = []
    _passes = [(_DER_B64_LOOSE_RE, _DERL_NL_RE)]
    if _DERL_INDENT_MAX != _DERL_INDENT_MAX_BF0 and _LONG_BLANK_RE.search(text):
        _passes.append((_DER_B64_LOOSE_BF0_RE, _DERL_NL_BF0_RE))     # bf0ada3 那一道（見 `_DERL_INDENT_MAX_BF0`）
    for _rx, _nl in _passes:
        for _m in _rx.finditer(text):
            if _m.end() - _m.start() >= _DER_B64_MIN or MASK in _m.group(0):
                _spans.extend((_m.start() + _a, _m.start() + _b) for _a, _b in _der_loose_block(_m, _nl))
    return _spans


def _sub_tracked(rx, rep, text: str, segs: list[tuple[int, int, int]]) -> tuple[str, list[tuple[int, int, int]]]:
    """＝ `rx.sub(rep, text)`（`rep` 為函式），另外把「哪些字是從基準字串照抄來的」對照表 `segs` 換算到輸出上。

    `segs`：一串 `(輸出起, 輸出迄, 基準起)`，依位置排序；不在任何一段裡的字是規則產生的（遮罩、保留的檔名等）。
    取代結果與原文相同的比對視同照抄。
    """
    _out: list[str] = []
    _new: list[tuple[int, int, int]] = []
    _olen, _pos, _k = 0, 0, 0

    def _carry(_a: int, _b: int) -> None:
        nonlocal _olen, _k
        while _k < len(segs) and segs[_k][1] <= _a:
            _k += 1
        _j = _k
        while _j < len(segs) and segs[_j][0] < _b:
            _lo, _hi = max(_a, segs[_j][0]), min(_b, segs[_j][1])
            if _lo < _hi:
                _new.append((_olen + _lo - _a, _olen + _hi - _a, segs[_j][2] + _lo - segs[_j][0]))
            _j += 1
        _out.append(text[_a:_b])
        _olen += _b - _a

    for _m in rx.finditer(text):
        _r = rep(_m)
        if _r == _m.group(0):
            continue
        _carry(_pos, _m.start())
        _out.append(_r)
        _olen += len(_r)
        _pos = _m.end()
    _carry(_pos, len(text))
    return "".join(_out), _new


def _mask_orig_spans(out: str, segs: list[tuple[int, int, int]], spans: list[tuple[int, int]]) -> str:
    """把「基準字串上的範圍」`spans` 落到 `out` 上：只遮 `out` 裡**照抄自基準、且落在範圍內**的字（換成一個遮罩）；
    規則產生的字（遮罩、保留的檔名）一律不動 ⇒ 結果必定是「`out` 把若干段換成遮罩」。"""
    if not spans:
        return out
    _spans = sorted(spans)
    _merged: list[list[int]] = []
    for _a, _b in _spans:
        if _merged and _a <= _merged[-1][1]:
            _merged[-1][1] = max(_merged[-1][1], _b)
        else:
            _merged.append([_a, _b])
    _hits: list[list[int]] = []
    _s = 0
    for _ca, _cb, _oa in segs:
        _ob = _oa + (_cb - _ca)
        while _s < len(_merged) and _merged[_s][1] <= _oa:
            _s += 1
        _t = _s
        while _t < len(_merged) and _merged[_t][0] < _ob:
            _lo, _hi = max(_oa, _merged[_t][0]), min(_ob, _merged[_t][1])
            if _lo < _hi:
                _a, _b = _ca + _lo - _oa, _ca + _hi - _oa
                if _hits and _a <= _hits[-1][1]:
                    _hits[-1][1] = max(_hits[-1][1], _b)
                else:
                    _hits.append([_a, _b])
            _t += 1
    if not _hits:
        return out
    _parts, _pos = [], 0
    for _a, _b in _hits:
        _parts += [out[_pos:_a], MASK]
        _pos = _b
    _parts.append(out[_pos:])
    return "".join(_parts)


# ── 補洞 批 S4（SEC-r20／SEC-r21，2026-10-01）：toml 帶值的訊息，不論前面有沒有型別名 —— 同樣排在最後 ⇒ 只加遮罩 ──
#: toml 0.10.2 有兩種訊息會把 secrets 的**原始值**串進訊息本文（見 `_CONTENT_BEARING_EXC_PROSE_RE` 的註解）：
#: 重複表（`What? <表名> already exists?{<已解析的整包 dict>} (line …)`）與數字轉換失敗
#: （`could not convert string to float: '<值>'`／`invalid literal for int() with base 0: '<值>'`）。
#: 第 1 類只在**型別名**（`TomlDecodeError`）之後整段截 —— 只貼訊息本文、或訊息排在型別名之前時認不出來：
#:   SEC-r21 (i) 只貼訊息本文；(ii) traceback 裡串接的 `ValueError: could not convert …: '<值>'` 排在
#:   `TomlDecodeError` 之前；SEC-r20 散文版先出現 `Unicode*Error` 散文形（不截）、後面接不帶型別名的訊息。
#: (a) 重複表：`already exists?{` 後面緊接引號（dict 的第一個鍵）是 toml 專屬的形狀 → **一律**把 `{` 起到行尾換成遮罩
#:     （dict 的 repr 不含真換行；引號前可有 ≤4 個反斜線＝外面又包了一層 `repr`）。
#: (b) 數字轉換：同樣的句子也是一般 `float()`／`int()` 的錯誤（`_PLAIN` 釘住 `ValueError('invalid literal for int()
#:     with base 10: 'x'')` 一字不動），故**只在兩種情形**遮引號內的值（連引號整段換成遮罩）：值後面緊接 toml 的
#:     位置字尾 `(line N column M char K)`，或同一段文字裡出現 `TomlDecodeError`。值找不到收尾 → 遮到行尾。
#: 線性：兩條都以固定字面錨定起點；值的迴圈有上限（4096 字）並用 `_POSS`，超過上限遮到行尾。
_TOML_EXISTS_DICT_RE = re.compile(r"(already exists\?)\{(?=\\{0,4}['\"])[^\r\n]*")
#: 批 S6（SEC-r29 (b)，2026-10-02）：dict 的引號是 HTML 跳脫形（`&#x27;`／`&#39;`／`&quot;`，與 (b) 認的同一組；網頁上
#: 複製下來的訊息）→ 上一條認不出、整包 dict 外露。另立一條（⛔ 不放寬上一條：放寬後它會先把 `{` 起到行尾換掉，排在後面的
#: 數字轉換那一條就看不到原本會遮到行尾的引號 ⇒ 少遮；批 S6 實作組自測抓到）。~~排在 `_RULES_NEW` **最後**~~ ← 批 S6 QA 修正輪
#: 改在 `_mask_s6` 跑（main 整條流程之後），有意識的更正、不是漏刪：排在 `_RULES_NEW` 時它改掉原始文字那一道要找的字面尾巴
#: ⇒ 比 main 少遮（批 S6 QA 第一組 G1）。⇒ 只加遮罩。
_TOML_EXISTS_DICT_HTML_RE = re.compile(r"(already exists\?)\{(?=\\{0,4}(?:&#x27;|&#39;|&quot;))[^\r\n]*")
_TOML_POS: str = r"[ \t]{0,4}\(line \d{1,9} column \d{1,9} char \d{1,12}\)"
_TOML_CONV_RE = re.compile(
    r"(?P<pre>(?:could not convert string to float|invalid literal for int\(\) with base \d{1,2}):[ \t]{0,4}b?)"
    r"(?:'(?:\\.|[^'\\\r\n]){0,4096}" + _POSS + r"'|\"(?:\\.|[^\"\\\r\n]){0,4096}" + _POSS + r"\""
    r"|(?P<bs>\\{1,4})(?P<qc>[\"'])(?:(?!(?P=bs)(?P=qc))[^\r\n]){0,4096}" + _POSS + r"(?P=bs)(?P=qc)"
    #: 批 S4 QA F3：HTML 跳脫的引號（`&#x27;`／`&#39;`／`&quot;`；網頁上複製下來的訊息）。
    r"|(?P<he>&#x27;|&#39;|&quot;)(?:(?!(?P=he))[^\r\n]){0,4096}" + _POSS + r"(?P=he)"
    r"|[\"'\\][^\r\n]*)"
    r"(?P<suf>" + _TOML_POS + r")?")
_TOML_TYPE_NAME: str = "TomlDecodeError"
_TOML_POS_RE = re.compile(_TOML_POS)


#: 批 S4 QA F3（2026-10-01）：前面的規則可能把 toml 訊息的錨點字面吃掉（例：`?token=abc\ncould not convert …` 在
#: `repr` 後是同一行，查詢參數那一條把 `abc\ncould` 當成值遮掉 ⇒ 最後一道找不到 `could not convert`，值外露；main 亦然）。
#: 補法：在**原始文字**上先找一次（同一套條件），記下要遮的「引號＋值＋引號」字面；全部規則跑完後，輸出裡還看得到的
#: 同一段字面整段換成遮罩 ⇒ 只加遮罩。上限 `_TOML_ORIG_MAX` 個不同的值（線性：每個值一次 `str.replace`）。
_TOML_ORIG_MAX: int = 64
#: 批 S6（SEC-r29 (c)，2026-10-02）：前面的規則（實證：DER 那一條）除了吃掉錨點，還把**值的一部分**（或開頭引號的反斜線）
#: 一起遮掉 —— 例：DER 金鑰行緊接訊息、值是「像金鑰的字＋空白＋秘密」時，輸出是 `*** not convert …: '*** <秘密>' (line …)`；
#: 整段 repr 兩次時 `\\\'` 的反斜線被吃掉。「引號＋值＋引號」字面已不完整 ⇒ 上面那一道找不到，秘密外露（main 亦然）。
#: 補法（只加遮罩）：在輸出裡找「收尾引號＋同一個位置字尾」（強錨點；沒有字尾時改用原文緊接在後的 ≤16 字、再試「收尾引號＋遮罩」），
#: 從它往左逐段比對：
#: 以遮罩切段，最靠近錨點的一段必須是「開頭引號＋值」的**結尾**，再往左每一段都必須依序出現在它左邊；比對得上的那幾段
#: 連同中間的遮罩整段換成遮罩。第一個比對不上的段落：若它的**結尾**正是「開頭引號＋值」的開頭 ≥2 字（例：
#: `*** not convert …: 'SECA ***' (line …)` 裡的 `'SECA `；批 S6 QA F2）→ 從那個開頭引號起一併遮；否則（訊息的其他文字）停手、不動。
#: 至少要有一段比對上的文字含英數字才遮（只剩引號、空白、遮罩 → 不動）。
#: 工作量上限（批 S6 QA F1）：每個值的每個錨點只看錨點左邊 `2×len(值)＋_TOML_REM_PAD` 字；每個錨點字串最多逐一比對 `_TOML_REM_MAX` 個位置，
#: 更多的位置不逐一比對：從第一個多出來的位置的視窗起點到最後一個位置整段遮（條件見程式註解；只會多遮）；
#: 一次呼叫全部的值合計最多 `_TOML_REM_BUDGET` 個工作單位（掃過的字數；每一圈 Python 迴圈另計 `_TOML_REM_STEP`）。
#: 用完時，剩下的每個錨點**不再比對**，直接把它左邊整個視窗遮掉（逐段比對時遮的範圍一定在這個視窗內 ⇒ 只會多遮、不會少遮）。
#: 視窗裡沒有任何英數字時直接略過（不可能比對上）—— 滿滿 `***` 的視窗不再逐段跑（批 S6 QA F1 的重現）；這個判斷查分塊索引
#: （`_has_alnum`），不逐字掃視窗。最靠近錨點那一段先單獨判（不是值的結尾就不整窗切段）。
_TOML_REM_PAD: int = 64
_TOML_REM_MAX: int = 256
_TOML_REM_BUDGET: int = 1 << 26
_TOML_REM_STEP: int = 1024
_ALNUM_RE = re.compile(r"[^\W_]")
_ALNUM_RUN_RE = re.compile(r"[^\W_]+")
#: 批 S6 QA 第二輪（F1 再發）：「視窗裡有沒有英數字」改查分塊索引（每 `_ALNUM_BLOCK` 字一格、整次呼叫只建一次）⇒ 每個錨點
#: 只看兩端零頭（各 < `_ALNUM_BLOCK` 字）＋索引，⛔ 不再逐字掃整個視窗（舊寫法 64 個值 × 256 個錨點 × 8k 字的視窗 ≈ 1 秒）。
_ALNUM_BLOCK: int = 256


def _has_alnum(out: str, w0: int, p: int, idx: list) -> bool:
    """`out[w0:p]` 裡有沒有英數字（與 `_ALNUM_RE.search(out, w0, p) is not None` 相同）；`idx[0]` 是延後建立的分塊索引。"""
    _b = _ALNUM_BLOCK
    if p - w0 <= 2 * _b:
        return _ALNUM_RE.search(out, w0, p) is not None
    if idx[0] is None:
        idx[0] = bytearray(_ALNUM_RE.search(out, _i, _i + _b) is not None for _i in range(0, len(out), _b))
    _b0, _b1 = -(-w0 // _b), p // _b                        # 視窗完整涵蓋的格子 [_b0, _b1)
    return (idx[0].find(1, _b0, _b1) >= 0 or _ALNUM_RE.search(out, w0, _b0 * _b) is not None
            or _ALNUM_RE.search(out, _b1 * _b, p) is not None)
#: 批 S6 QA F3（2026-10-02）：數字轉換訊息的值用 HTML 跳脫引號、而且**超過 4096 字或找不到收尾**時，`_TOML_CONV_RE` 的
#: HTML 分支比對不到、最後一個分支又只認 `'`／`"`／`\` 開頭 ⇒ 整段外露（main 亦然）。檔頭說「超過上限遮到行尾」，
#: 這一條讓 HTML 引號也照做：開頭引號起遮到行尾（條件同 `_mask_toml_conv_for`：同段有 `TomlDecodeError`，或行內有位置字尾）。
#: 前瞻只排除「4096 字內找得到收尾」的情形（那一種由 `_TOML_CONV_RE` 處理）；前瞻每個起點最多看 4096 字 ⇒ 有上限。
#: 批 S6 QA 第二輪：第一個字已被前面的規則換成遮罩（`?token=abc\ncould …` 經 `repr` 後查詢參數那一條吃掉 `abc\ncould`）
#: 也認（`*** not convert …`／`*** literal for int() …`）—— 找不到收尾的 HTML 引號值，原始文字那一道沒有完整字面可找。
_TOML_CONV_HTML_LONG_RE = re.compile(
    r"(?P<pre>(?:could not convert string to float|invalid literal for int\(\) with base \d{1,2}"
    r"|\*\*\* not convert string to float|\*\*\* literal for int\(\) with base \d{1,2}):[ \t]{0,4}b?)"
    r"(?P<he>&#x27;|&#39;|&quot;)(?!(?:(?!(?P=he))[^\r\n]){0,4096}(?P=he))[^\r\n]*")


def _toml_orig_values(text: str) -> list[tuple[str, str, str, bool]]:
    """原始文字上要遮的 toml 值：（「引號＋值＋引號」字面, 收尾引號字面（找不到收尾為空字串）, 錨點後半（見下）, 有沒有位置字尾）。"""
    if not any(_n in text for _n in _POST_NEEDLES[_TOML_CONV_RE]):
        return []
    _rep = _mask_toml_conv_for(text)
    _out: list[tuple[str, str, str, bool]] = []
    _seen: set[str] = set()
    for _m in _TOML_CONV_RE.finditer(text):
        if _rep(_m) == _m.group(0):
            continue                                        # 一般 float()／int() 錯誤：同最後一道，不動
        _tok = text[_m.end("pre"):_m.start("suf") if _m.group("suf") is not None else _m.end()]
        if len(_tok) >= 3 and MASK not in _tok and _tok not in _seen:
            _seen.add(_tok)
            _close = ((_m.group("bs") or "") + (_m.group("qc") or "")) or _m.group("he") or ""
            if not _close and _tok[0] in "'\"" and len(_tok) >= 2 and _tok[-1] == _tok[0]:
                _close = _tok[0]
            #: 錨點的後半：位置字尾；沒有字尾（同段有 `TomlDecodeError`）時用原文裡緊接在後的 ≤16 字（到字串結尾則為空）。
            _ctx = _m.group("suf") or text[_m.end():_m.end() + 16]
            _out.append((_tok, _close if _tok.endswith(_close) else "", _ctx, _m.group("suf") is not None))
            if len(_out) >= _TOML_ORIG_MAX:
                break
    return _out


def _open_part_len(head: str, sg: str, budget: list[int]) -> int:
    """`sg` 的結尾若等於 `head[:j]`（j ≥ 2；值的開頭引號起的前 j 字），回傳最大的 j；沒有 → 0；工作量用完 → -1
    （呼叫端據此改遮整個視窗；批 S6 QA 第三組 B1：舊寫法用完時回 0，被當成「沒有開頭片段」⇒ 比正常結果少遮）。

    ⛔ 不限 j ≤ lim（與右邊已比對上的片段重疊時也認，只會多遮）。由左往右找第一個候選 ⇒ 最大的 j（最多遮）。
    """
    _i = sg.find(head[0])
    while 0 <= _i <= len(sg) - 2:
        budget[0] -= len(sg) - _i + _TOML_REM_STEP
        if head.startswith(sg[_i:]):
            return len(sg) - _i
        if budget[0] < 0:
            return -1
        _i = sg.find(head[0], _i + 1)
    return 0


def _toml_remnant_spans(head: str, close: str, ctx: str, out: str, budget: list[int],
                        idx: list | None = None) -> list[tuple[int, int]]:
    """批 S6（SEC-r29 (c)）：值的字面被前面的規則改掉一部分之後，剩下的片段在 `out` 裡要遮的範圍（見 `_TOML_REM_PAD` 上方註解）。

    錨點 ＝ 收尾引號＋`ctx`（位置字尾，或原文緊接在後的字）；`ctx` 為空（值在字串結尾）→ 只認輸出結尾的收尾引號。
    `budget` 是整次呼叫共用的工作量（見 `_TOML_REM_BUDGET`）；`idx` ＝ [英數字分塊索引（見 `_has_alnum`）, 錨點位置快取]，整次呼叫共用。
    """
    if idx is None:
        idx = [None, {}]
    if not close or len(head) <= len(close):
        return []
    _cap = 2 * len(head) + _TOML_REM_PAD
    _spans: list[tuple[int, int]] = []
    if ctx:
        _anchor = close + ctx
        _cached = idx[1].get(_anchor)
        if _cached is None:
            #: 錨點位置整次呼叫只找一次（不同的值常共用同一個錨點，例如「收尾引號＋遮罩」）。
            _ps: list[int] = []
            _p = out.find(_anchor)
            while _p >= 0 and len(_ps) < _TOML_REM_MAX:
                _ps.append(_p)
                _p = out.find(_anchor, _p + len(_anchor))
            #: 超過 `_TOML_REM_MAX` 個：其餘錨點不逐一比對，記下第一個與最後一個（批 S6 QA 第三組 B3）。
            _cached = idx[1][_anchor] = (_ps, (_p, out.rfind(_anchor)) if _p >= 0 else None)
        _ps, _more = _cached
        if _more is not None:
            #: 其餘錨點的視窗都落在「第一個多出來的錨點的視窗起點」到「最後一個錨點」之間。逐段比對要遮，至少要有一段
            #: 比對上的文字含英數字 ⇒ 這一段（扣掉錨點本身的字）有英數字、或錨點的英數字片段出現在值裡，就整段遮（只會多遮）。
            #: 視窗起點被切斷時，起點到第一個遮罩之間是「被切斷的第一段」，逐段比對不會比它 ⇒ 不必看。
            _a, _b = max(0, _more[0] - _cap), _more[1]
            _s0 = out.find(MASK, _a, _b) if _a > 0 else _a
            #: 同一個錨點、同一個起點的判斷整次呼叫只做一次（長度相同的值共用）；這一趟是 C 層單次掃描，按 1/8 計工作量。
            _sk = ("stretch", _anchor, _s0)
            _hs = idx[1].get(_sk)
            if _hs is None:
                budget[0] -= (_b - _a) // 8
                _hs = idx[1][_sk] = _ALNUM_RE.search(out[_s0 if _s0 >= 0 else _b:_b].replace(_anchor, "")) is not None
            if (_hs
                    or any(_t in head for _t in _ALNUM_RUN_RE.findall(_anchor))):
                _spans.append((_a, _b))
    else:
        _ps = [len(out) - len(close)] if out.endswith(close) else []
    for _p in _ps:
        _w0 = max(0, _p - _cap)
        if budget[0] < 0:
            #: 工作量用完：這個錨點起的每個視窗都落在 [_w0, 最後一個錨點] 之內 ⇒ 整段遮掉（只會多遮），不再逐一處理。
            _spans.append((_w0, _ps[-1]))
            break
        budget[0] -= 64
        _key = (_w0, _p)
        _ha = idx[1].get(_key)
        if _ha is None:
            _ha = idx[1][_key] = _has_alnum(out, _w0, _p, idx)
        if not _ha:
            continue
        #: 先只取最後一段（最靠近錨點）判：前一個字不是 `*` 時，`rfind` 找到的遮罩與 `split` 的切點相同；不是值的結尾 → 不必整窗切。
        _j0 = out.rfind(MASK, _w0, _p)
        if _j0 < 0 or out[_j0 - 1:_j0] != "*" or _j0 == _w0:
            _l0 = out[(_j0 + len(MASK)) if _j0 >= 0 else _w0:_p]
            budget[0] -= len(_l0)
            if not head.endswith(_l0) or (_j0 < 0 and _w0 > 0):
                continue
        budget[0] -= 2 * (_p - _w0)
        _segs = out[_w0:_p].split(MASK)
        _n = len(_segs)
        _last = _segs[-1]
        if (_n == 1 and _w0 > 0) or not head.endswith(_last):
            continue
        _lim, _hit = len(head) - len(_last), _ALNUM_RE.search(_last) is not None
        _kp, _sp = _n - 1, _p - len(_last)                  # 最左邊比對上的非空段（或最後一段）的序號與起點
        _f, _open = -1, -1                                  # 第一個比對不上的段；開頭片段的起點
        _over = False
        #: 只走非空段（空段＝相鄰的遮罩，一定比對得上）；每一段的起點由「右邊那一段的起點 − 遮罩長度 × 間隔 − 本段長度」推回。
        budget[0] -= 8 * _n                                 # 下一行挑非空段：每段一圈
        for _k in [_k for _k in range(_n - 2, -1, -1) if _segs[_k]]:
            _sg = _segs[_k]
            budget[0] -= _lim + _TOML_REM_STEP
            if budget[0] < 0:
                _over = True
                break
            _end = _sp - len(MASK) * (_kp - _k)
            if _k == 0 and _w0 > 0:                         # 被視窗切斷的第一段：不比對
                _f = 0
                break
            _at = head.rfind(_sg, 0, _lim)
            if _at < 0:
                _j = _open_part_len(head, _sg, budget)
                if _j < 0:
                    _over = True
                    break
                if _j:
                    _open = _end - _j
                    _hit = _hit or _ALNUM_RE.search(head, 0, _j) is not None
                _f = _k
                break
            _lim, _kp, _sp = _at, _k, _end - len(_sg)
            _hit = _hit or _ALNUM_RE.search(_sg) is not None
        if _over:
            _spans.append((_w0, _p))
            continue
        if not _hit:
            continue
        #: 比對上的範圍從第 `_f + 1` 段起；它前面若是遮罩（`_f ≥ 0`）一併併進來（`***` 與 `***` 不連成 `******`）。
        _start = _sp - len(MASK) * (_kp - _f) if _f >= 0 else _w0
        _spans.append((min(_start, _open) if _open >= 0 else _start, _p))
    return _spans


def _mask_spans(out: str, spans: list[tuple[int, int]]) -> str:
    """把 `spans`（可重疊、可相接）的聯集逐段換成一個遮罩。"""
    if not spans:
        return out
    _parts, _q, _cur = [], 0, None
    for _a, _b in sorted(spans):
        if _a >= _b:
            continue
        if _cur is not None and _a <= _cur[1]:
            _cur = (_cur[0], max(_cur[1], _b))              # 與前一段重疊或相接：併成一段
            continue
        if _cur is not None:
            _parts += [out[_q:_cur[0]], MASK]
            _q = _cur[1]
        _cur = (_a, _b)
    if _cur is not None:
        _parts += [out[_q:_cur[0]], MASK]
        _q = _cur[1]
    _parts.append(out[_q:])
    return "".join(_parts)


def _mask_s6(orig_vals: list[tuple[str, str, str, bool]], out: str) -> str:
    """批 S6 新增的遮罩，全部排在 main 792c7a2 的整條流程（含原始文字那一道）**之後**：

    各條都在**同一份輸入**（＝ main 的輸出）上算範圍，最後把聯集換成遮罩 ⇒ 只會在 main 的輸出上多遮，
    而且彼此不會因為誰先改寫字串而少遮（批 S6 QA 第一組 G1：舊寫法把 HTML 引號重複表那一條排在原始文字那一道之前，
    它改掉了字面的尾巴、原始文字那一道就找不到 ⇒ 比 main 少遮）。
      · SEC-r29 (c)：剩餘片段（`_toml_remnant_spans`）；
      · SEC-r29 (b)：重複表 dict 用 HTML 跳脫引號（`_TOML_EXISTS_DICT_HTML_RE`，`{` 起到行尾）；
      · 批 S6 QA F3：數字轉換的 HTML 引號值超過上限或找不到收尾（`_TOML_CONV_HTML_LONG_RE`，開頭引號起到行尾）。
    """
    _spans: list[tuple[int, int]] = []
    _budget, _idx = [_TOML_REM_BUDGET], [None, {}]
    for _tok, _close, _ctx, _has_suf in orig_vals:
        _head = _tok[:len(_tok) - len(_close)]
        _spans += _toml_remnant_spans(_head, _close, _ctx, out, _budget, _idx)
        if not _has_suf:
            #: 沒有位置字尾時，緊接在後的原文本身也可能被遮掉（實證：`\nTomlDecodeError` 整段換成遮罩）→ 再以「收尾引號＋遮罩」當錨點。
            _spans += _toml_remnant_spans(_head, _close, MASK, out, _budget, _idx)
    if any(_n in out for _n in _POST_NEEDLES[_TOML_EXISTS_DICT_HTML_RE]):
        _spans += [(_m.end(1), _m.end()) for _m in _TOML_EXISTS_DICT_HTML_RE.finditer(out)]
    if "convert string to float" in out or "literal for int" in out:
        _named = _TOML_TYPE_NAME in out
        _spans += [(_m.start("he"), _m.end()) for _m in _TOML_CONV_HTML_LONG_RE.finditer(out)
                   if _named or _TOML_POS_RE.search(_m.group(0), len(_m.group("pre"))) is not None]
    return _mask_spans(out, _spans)


def _mask_toml_orig(orig_vals: list[tuple[str, str, str, bool]], out: str) -> str:
    for _tok, _close, _ctx, _has_suf in orig_vals:
        if _tok in out:
            out = out.replace(_tok, MASK)
    return _mask_s6(orig_vals, out)


def _mask_toml_conv_for(text: str):
    """`_TOML_CONV_RE` 的取代函式工廠：先看一次整段文字有沒有 `TomlDecodeError`（整段只掃一次 ⇒ 線性；
    在每個比對裡各掃一次會變成 O(n²)），回傳真正的取代函式。

    取代規則：同一段文字有 `TomlDecodeError`、或比對到的那一段有 toml 位置字尾 → 值換成遮罩；否則原樣（一般錯誤訊息）。
    位置字尾在比對到的那一段裡找（值有收尾時是 `suf` 群組；值超過上限或找不到收尾時，比對一路吃到行尾、字尾也在裡面）。
    """
    _named = _TOML_TYPE_NAME in text

    def _rep(m: re.Match) -> str:
        if not _named and _TOML_POS_RE.search(m.group(0), len(m.group("pre"))) is None:
            return m.group(0)
        return m.group("pre") + MASK + (m.group("suf") or "")
    return _rep


#: ⚠️ 下面三組的分工就是「不會比 e23ff2f 少遮」的**結構保證**（S3 QA 第四輪：前三輪的少遮全是同一族 ——
#: 新規則先改寫了字串，後面的舊規則就認不出原本認得的東西）：
#:   · `_RULES_POST` ＋ `_RULES_POST_TRACKED` ＝ e23ff2f 的 `_RULES_POST`（同樣的規則、同樣的順序、同樣的程式）
#:     ⇒ 跑完的結果 ＝ e23ff2f 的輸出，一字不差；
#:   · 新規則只准**在那個結果上再遮**：第二道 DER 在**舊的 DER 規則之前的字串**（`t0`）上算範圍（看得到標頭），
#:     再經 `_sub_tracked` 的對照表落到結果上，只遮照抄過來的字（`_mask_orig_spans`）；`_RULES_NEW` 的每一條
#:     都是「把一段換成遮罩」的改寫，排在全部舊規則之後。
#:   ⇒ 新規則不論怎麼判，都只能在 e23ff2f 的輸出上**多遮**，不可能讓任何舊規則少遮。
_RULES_POST: tuple[tuple[re.Pattern, object], ...] = (
    (_FW_ASSIGN_RE, _mask_assign),
    (_FW_COLON_QUOTED_RE, _mask_value),
    (_FW_COLON_BARE_RE, _mask_value),
    (_PCT_QUERY_SECRET_RE, lambda m: m.group(1) + m.group(2) + MASK),
    (_CRED_AFTER_MASK_RE, lambda m: m.group(1) + MASK),
    (_TG_BOT_PREFIX_RE, MASK),
    (_DRIVE_OPEN_ID_RE, lambda m: m.group(1) + MASK),
    (_FWD_UNC_RE, lambda m: MASK + "/" + (m.group(1) or "")),
    (_POSIX_PATH_EXTRA_RE, lambda m: MASK + "/" + (m.group(1) or "")),
    (_DEEP_QUOTED_FIELD_RE, _mask_deep_value),
    (_DEEP_ASSIGN_TAIL_RE, lambda m: m.group(1) + MASK),
)
#: e23ff2f `_RULES_POST` 的最後兩條（順序不變）；跑的時候記下照抄對照表，供第二道 DER 落範圍。
_RULES_POST_TRACKED: tuple[tuple[re.Pattern, object], ...] = (
    (_DER_B64_RE, _mask_der_b64),
    (_POSIX_SPACE_DIR_RE, _mask_space_dirs),
)
#: 批 S3 新規則：排在全部舊規則之後，每條都只把一段換成遮罩。
#: A-6（G1 預審 SHOULD-2）：HTTP header 名型金鑰（`X-API-KEY`／`X-Auth-Token`／`X-Goog-Api-Key`／`Ocp-Apim-Subscription-Key`…）。
#: 舊規則的欄位名只認 `api_key` 等本名（引號形要求欄位名緊接引號），前綴 `X-` 使 `{'X-API-KEY': '…'}` 對不上 ⇒ 另立一條只多遮。
#: 小寫變數名：批 S6 的「全大寫 str 常數與 main 逐字相同」凍結不受影響；規則放 `_RULES_NEW`（只加遮罩，不會比 e23ff2f／bf0ada3 少遮）。
_hdr_names: str = (r"x[_-]?api[_-]?key|x[_-]?api[_-]?token|x[_-]?auth[_-]?token|x[_-]?access[_-]?token|x[_-]?goog[_-]?api[_-]?key|"
                   r"ocp[_-]?apim[_-]?subscription[_-]?key")
_HDR_COLON_QUOTED_RE = re.compile(
    r"(?P<pre>(?P<fq>(?<!\\)\\{0,4}[\"'])(?:" + _hdr_names + r")(?P=fq)[ \t]{0,16}:[ \t]{0,16})" + _VALUE, _I)
_HDR_COLON_BARE_RE = re.compile(
    r"(?P<pre>" + _TB_FIELD + r"(?:" + _hdr_names + r")[ \t]{0,16}:[ \t]{0,16})" + _VALUE, _I)
_HDR_ASSIGN_RE = re.compile(
    r"(?P<pre>" + _TB_FIELD + r"(?:" + _hdr_names + r")[ \t]{0,16}=[ \t]{0,16})" + _VALUE, _I)
_RULES_NEW: tuple[tuple[re.Pattern, object], ...] = (
    #: A-6：header 名型金鑰（見上）。
    (_HDR_COLON_QUOTED_RE, _mask_value),
    (_HDR_COLON_BARE_RE, _mask_value),
    (_HDR_ASSIGN_RE, _mask_value),
    (_POSIX_TAB_DIR_RE, _mask_tab_dirs),
    (_AUTH_SUBSCRIPT_RE, _mask_auth_subscript),
    #: 批 S4（SEC-r20／SEC-r21）。
    (_TOML_EXISTS_DICT_RE, lambda m: m.group(1) + MASK),
    (_TOML_CONV_RE, _mask_toml_conv_for),
)
#: 取代函式是「工廠」的規則：`rep(text)` 先看一次整段文字，再回傳真正的取代函式（見 `_mask_toml_conv_for`）。
_TEXT_AWARE_RULES: frozenset[re.Pattern] = frozenset({_TOML_CONV_RE})
#: 預先過濾：字串裡連必要字面都沒有，就不必讓該條規則掃一遍（純效能；有字面才跑，行為不變）。
_POST_NEEDLES: dict[re.Pattern, tuple[str, ...]] = {
    _FW_ASSIGN_RE: ("＝",), _FW_COLON_QUOTED_RE: ("：",), _FW_COLON_BARE_RE: ("：",),
    _PCT_QUERY_SECRET_RE: ("%3",), _CRED_AFTER_MASK_RE: (MASK,), _DRIVE_OPEN_ID_RE: ("id=",),
    _FWD_UNC_RE: ("//",), _POSIX_PATH_EXTRA_RE: ("@", "→", "—"),
    _DEEP_QUOTED_FIELD_RE: ("\\" * 5,), _DEEP_ASSIGN_TAIL_RE: (MASK + "'", MASK + '"'),
    _DER_B64_RE: ("M",), _POSIX_SPACE_DIR_RE: ("/",),
    _POSIX_TAB_DIR_RE: ("\t", "\\t"), _AUTH_SUBSCRIPT_RE: ("]",),
    _TOML_EXISTS_DICT_RE: ("already exists?{",), _TOML_CONV_RE: ("could not convert", "invalid literal for int"),
    _TOML_EXISTS_DICT_HTML_RE: ("already exists?{",),
}


def _run_post(out: str) -> str:
    """`_RULES_POST` → `_RULES_POST_TRACKED`（記對照表）→ 第二道 DER 落範圍 → `_RULES_NEW`。分工見上方註解。"""
    for _re, _rep in _RULES_POST:
        _needles = _POST_NEEDLES.get(_re)
        if _needles is None or any(_n in out for _n in _needles):
            out = _re.sub(_rep, out)
    _t0, _segs = out, [(0, len(out), 0)]
    for _re, _rep in _RULES_POST_TRACKED:
        if any(_n in out for _n in _POST_NEEDLES[_re]):
            out, _segs = _sub_tracked(_re, _rep, out, _segs)
    if "M" in _t0 or MASK in _t0:
        out = _mask_orig_spans(out, _segs, _der_loose_spans(_t0))
    for _re, _rep in _RULES_NEW:
        _needles = _POST_NEEDLES.get(_re)      # A-6：header 名規則不分大小寫、無固定字面 ⇒ 不設 needle（None＝照跑；線性掃描）
        if _needles is None or any(_n in out for _n in _needles):
            out = _re.sub(_rep(out) if _re in _TEXT_AWARE_RULES else _rep, out)
    return out


def scrub_secrets(text) -> str:
    """要畫上畫面的錯誤字串 → 洗掉金鑰／識別碼／路徑後的字串（純函式）。

    `None` → 空字串（⛔ 不印成 `"None"`）；其餘先 `str()`。各類的定義與邊界見檔頭。
    沒有命中任何一類的字串**原樣回傳**（逐字不動）。
    """
    if text is None:
        return ""
    out = str(text)
    _toml_vals = _toml_orig_values(out)                     # 批 S4 QA F3：原始文字上的 toml 值（見 `_TOML_ORIG_MAX`）
    for _re, _rep in _RULES:
        out = _re.sub(_rep, out)
    out = scrub_query_secrets(out)
    for _re, _rep in _RULES_AFTER_QUERY:
        out = _re.sub(_rep, out)
    return _mask_toml_orig(_toml_vals, _run_post(out))


def scrub_prose_secrets(text) -> str:
    """SEC-r12（2026-09-28）：**問答散文**（使用者的提問、AI 的回答）→ 洗掉金鑰／識別碼／路徑（純函式）。

    ⛔ **錯誤字串不要用這一支**（仍用 `scrub_secrets`）。

    與 `scrub_secrets` **完全相同** —— 同一份 `_RULES`／`_RULES_AFTER_QUERY`／`_RULES_POST`（執行時才讀，
    與 `scrub_secrets` 讀的是同一批物件）、同一個順序、同一個 `scrub_query_secrets` —— **只差一條**：
    第 1 類的解碼例外那一條（`_CONTENT_BEARING_EXC_RE`）換成 `_CONTENT_BEARING_EXC_PROSE_RE`，**依型別分流**：
      · 三種 `Unicode*Error`（`_PROSE_RELAXED_EXC`）：**只截 repr 形**（左括號）；散文形（冒號）**保留後文**；
      · `TomlDecodeError`（與放寬清單以外的任何型別）：兩種形都照舊整段截，同 `scrub_secrets`。
    實證（SEC-r12）：提問「為什麼出現 型別名＋冒號＋錯誤訊息，怎麼解？」原本在畫面、紀錄、送出三處都被截成
    「為什麼出現 型別名」；AI 回答「你看到的是 型別名＋冒號＋…解法：…」整段解法消失。
    分流理由（批 Q QA，2026-09-28）：`Unicode*Error` 只有 repr 形帶原始內容；`TomlDecodeError` 的訊息本身就會
    串入內容（重複表錯誤串入已解析的整包 dict、數字轉換失敗帶出那一行的原始值），詳見該 regex 的註解。

    ⚠️ 據實揭露（比 `scrub_secrets` 少遮的**確切範圍**，只限 `Unicode*Error` 的散文形）：
      只有一種輸入會不同 ——「**第一個**命中第 1 類的位置是 `Unicode*Error` 的散文形（型別名＋可有空白＋冒號）」；
      其餘輸入逐字相同（那一條在這些輸入上取代結果相同 ⇒ 之後每一步吃到的字串都一樣）。
      不同的那一種：輸出 ＝ `scrub_secrets` 把「那些 `Unicode*Error` 散文形的型別名」當成普通字時的輸出 ——
      (a) 冒號起到下一個照截的位置（repr 形、或任何 `TomlDecodeError`；沒有就到字串結尾）⛔ 不再整段拿掉，
          改由其餘每一條規則處理（金鑰、帳密、路徑、Sheet ID、權杖照遮），但**不在任何規則裡的內容會留在畫面上**
          （例：引用的 `UnicodeDecodeError` 訊息裡的一般文字）；
      (b) 原本靠「字串在型別名處結束」才遮得到的**前文**也跟著不遮，兩種例子：
          · 與型別名黏在一起、中間沒有分隔、合計超過長度上限的權杖串（`_CRED_AFTER_MASK_RE` 有 256 字上限）；
          · `no`／`not` 後面緊黏型別名的純字母（例 `password: no hunterUnicodeDecodeError: …` → 露出
            `hunter`：錯誤字串那支截在型別名處，`no hunterUnicodeDecodeError` 整段算否定片語、整段遮；
            散文版後面還接著冒號，否定片語那個分支不成立，只遮得到 `no`）。
      （本實作組自測：`tests/test_sec_r12_r11_prose_scrub.py` 以 AST、語料、蛻變關係三種方式驗證。
       批 Q 獨立 QA（2026-09-28，PASS-with-notes）驗的是分流之前的版本；分流與 (b) 第二例依其意見修，尚未經 QA 複驗。）
    ⚠️ 代價（據實揭露）：`TomlDecodeError` 的散文形照舊整段截 —— 引用 toml 錯誤訊息發問、AI 回答寫出
      「TomlDecodeError: …」時，冒號後面（含問題本身與解法）仍會被截掉，與 `scrub_secrets` 相同。
    ⚠️ Streamlit「Error parsing secrets file …」那一條（第 1 類的另一條）**照舊截斷**：它沒有散文形可放，
      放寬它 ＝ 多開一個少遮的口（其訊息本文會串入已解析的 TOML 內容）→ 本批不做；問答裡引用那句
      Streamlit 訊息時仍會被截（已知邊界）。
    """
    if text is None:
        return ""
    out = str(text)
    _toml_vals = _toml_orig_values(out)                     # 批 S4 QA F3（同 `scrub_secrets`）
    for _re, _rep in _RULES:
        out = (_CONTENT_BEARING_EXC_PROSE_RE if _re is _CONTENT_BEARING_EXC_RE else _re).sub(_rep, out)
    out = scrub_query_secrets(out)
    for _re, _rep in _RULES_AFTER_QUERY:
        out = _re.sub(_rep, out)
    return _mask_toml_orig(_toml_vals, _run_post(out))

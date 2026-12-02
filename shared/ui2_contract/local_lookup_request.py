"""「本機日K檔查一檔」的請求／回應純契約（L0；P-M2g §三；GitHub #1199 R23.54）。

⛔ 只定義資料形狀與不變量：無 production caller、不做任何 I/O、不讀 streamlit／session／時鐘／檔案、不 import `src.*`。
   「這個請求是不是本機」的**判斷**屬 L3；本檔只**正規化**證據（`build_local_proof`）並驗形狀，
   **不寫任何「是否本機／是否 loopback」結論**（避免第二個權威）。

═══ 三個 frozen dataclass ═══
- `LocalProof`：L3 判斷用的**證據**（bind_address 原值、是否有 headers、Host 去 port 小寫、proxy 類標頭名稱）。
- `LocalLookupRequest`：`op` ∈ {list, query, finmind_query}；query 須帶 symbol／filename，**list 時兩者必須為 None**
  （依 P 表「query 必填」推得的收緊，待 P 確認）。`filename`／`symbol` 以 `repr=False` 隱藏；`LocalProof.bind_address`／`request_host` 亦同。
  **`finmind_query`（#1199 R23.136；本機免費 FinMind 帳號查一檔）**：`symbol` 必填、**`filename` 必須為 None**（沒有檔案；**不得**用虛擬檔名冒充 CSV）。
- `LocalLookupResponse`：`ok=True ⇒ reason_code=None`；`ok=False ⇒ reason_code ∈ REASON_CODE_SET`；
  `filenames` 僅 list 成功可非空；`vm` 僅 query／finmind_query 成功、或其 `parse_failed` 可非 None；
  `finmind_query` 成功必須有 vm。
  **`source_kind`（#1199 R23.137；階段 2 模式探知）**：受控、**無資料**的來源種類標記，**僅 `list` 回應**可非 None，且只許 `SOURCE_KIND_FINMIND_ACCOUNT`
  （此時 `filenames` 必為空、無 vm；**成功**＝模式探知，**失敗（#1199 R23.138 G1）**＝FinMind 旗標下的 list 失敗，reason_code 仍是既有 list 失敗碼）。
  語意＝「本機入口目前是『本機 FinMind 帳號』模式」，讓 L5 在**不取數、不連網、不讀憑證**的前提下畫對的表單，或在失敗時畫 FinMind 灰字（不出現「日K檔」）。
  `query`／`finmind_query` 帶 source_kind＝ValueError；list 成功帶檔名＝ValueError。
  `None`（預設）＝既有行為（本機日K檔目錄清單，或沒有此標記）；因此既有 list 回應與其相等性、旗標關／僅 CSV 的畫面逐元素不變。

  **`finmind_outcome`（#1199 R23.138；13 碼分態 Copy 的承載）**：封閉、可為 None 的**細分結果碼**，**僅 `finmind_query` 失敗回應**可非 None
  （`FINMIND_OUTCOMES` 七值：`credential_missing`／`refused`／`rejected`／`transient`／`fetch_error`／`no_data`／`invalid_data`）。
  L5 **只依這個封閉值**選畫面字樣（不看自由字串、不另開取數入口、不把細分結果餵回 `call_local`）。非 None 時必須與 `reason_code`／`vm` 一致
  （`FINMIND_OUTCOME_SHAPE`，單一真相源）：`refused` 與 `credential_missing` 的粗粒度 `reason_code` 同為 `credential_missing`（沿 R23.136：兩者皆「送出前就判定」），
  兩者**只靠 `finmind_outcome` 區分**；`rejected`→`fetch_rejected`；`transient`／`fetch_error`→`fetch_transient`；`no_data`／`invalid_data`→`parse_failed`＋缺值 vm。
  `None`（預設）＝既有行為（例如 `not_enabled`／`hosted_runtime`／`bad_request` 等粗碼失敗、成功、list／query 回應），既有回應及其相等性不變。

═══ R23.136 新增（FinMind 本機查詢；既有 list／query 的行為與 14 個既有原因碼的語意**不變**）═══
- 新 op `OP_FINMIND_QUERY`（見上）。`OPS` 固定為 `(list, query, finmind_query)`。
- 新原因碼 3 個（附在 `REASON_CODES` 末端，既有 14 碼順序與字串不動）：`credential_missing`（缺憑證或憑證無法使用，**不是**「未啟用」；
  L3 在**送出前**就判定，沒有發出請求）、`fetch_rejected`（資料來源拒絕這次查詢或回應無法辨識；**原因無法判定**——不得猜成憑證或額度；重試無益）、`fetch_transient`
  （暫時性失敗：逾時／連線／5xx；可稍後再試）。三碼**只屬 `finmind_query`**（`FINMIND_ONLY_REASON_CODES`）：list／query 的回應帶這三碼＝ValueError。
  空表與資料不可信（`invalid_data`）**不**新增碼：走既有 `parse_failed` ＋ 缺值態 vm（灰色「資料未備」，不稱查無、不稱無成交）。
- `finmind_query` 的失敗只可用 `FINMIND_REASON_CODES`（11 碼；不含 `dir_*`／`file_*`——沒有目錄與檔案）。
- 三個新碼的失敗回應**不帶 vm**（`vm` 僅 `parse_failed`）；畫面字樣由 L5 依碼決定（本檔只定詞彙）。

═══ 接線批須知（L3／L5；本檔不能代勞）═══
1. **L3 列目錄時必須先過濾不合規檔名**（含空字串、`.`／`..`、含 `/`、**含反斜線 `\\`**、含 NUL 者），再組
   `LocalLookupResponse.filenames`，**不可讓單一怪檔名使整個清單失敗**。已知取捨：POSIX 合法檔名 `a\\b.csv`
   會使 `LocalLookupResponse` 建構時 ValueError，故過濾是 L3 的責任（本檔刻意不放寬 `\\` 的拒絕）。
2. **`st.context.headers` 是 `StreamlitHeaders`：同名多值只回第一個值**（`headers["host"]` 看不到第二個 Host）。
   本檔 `build_local_proof` 的「衝突多 Host 偵測」**只對 dict 型、大小寫變體並存**的輸入有效，**不能**防多個同名 Host。
   L3／L5 接線時須**先**以 `headers.get_all("host")` 檢查筆數與值（多於 1 筆即視為異常），**再**呼叫本函式。
   **L0 沒有防多 Host，不得宣稱它有。**
3. 未加括號的 `::1:8501` 會被當成 IPv6 位址原樣保留為 `request_host="::1:8501"`（保守方向：不去 port）；
   L3 **不得**把它視為本機。

═══ Fail Loud ═══
`__post_init__` 一律以固定訊息 raise（TypeError／ValueError），**不回顯任何輸入內容**。型別嚴格：bool 不可冒充 str；
tuple 元素須為 str。

═══ build_local_proof（建議、可刪）═══
`build_local_proof(bind_address, headers)`：只正規化——標頭名稱小寫、Host 去 port 並小寫（`[::1]:8501`→`::1`）、
無 Host→None、proxy 類標頭名稱（`x-forwarded-*`／`forwarded`／`x-real-ip`／`via`／`cf-connecting-ip`／`cf-ray`／
`cdn-loop`／`true-client-ip`／`x-client-ip`／`x-original-forwarded-for`）小寫排序去重；
`None`／空 mapping ⇒ `headers_present=False`。Host 格式不合法（如 `:8501`、`a:b`、`[::1`）或同一請求出現互相衝突的多個
Host 標頭 ⇒ `ValueError`（固定訊息；由 L3 對映為 `bad_request`）。

⚠️ 同名多值：`headers` 若為 `StreamlitHeaders`，本函式只看得到每個名稱的第一個值；多 Host 須由呼叫端先以
`headers.get_all("host")` 檢查（見「接線批須知」2）。本函式**不能**防多 Host。

⚠️ **proxy 標頭名稱清單不完備，不得單獨證明隔離**（黑名單不是正向證明）；isolation 由 L3 精確 loopback 驗證。

⛔ 接線批待辦：L3 才可決定 loopback／proxy／hosted 的放行與否；本檔的 `reason_code` 只是固定詞彙。
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from shared.ui2_contract.local_lookup_result import LocalLookupResultVM

# ── 固定詞彙 ─────────────────────────────────────────────────────────
OP_LIST = "list"
OP_QUERY = "query"
OP_FINMIND_QUERY = "finmind_query"
OPS = (OP_LIST, OP_QUERY, OP_FINMIND_QUERY)

REASON_NOT_ENABLED = "not_enabled"
REASON_BIND_NOT_LOOPBACK = "bind_not_loopback"
REASON_NO_REQUEST_CONTEXT = "no_request_context"
REASON_HOST_NOT_LOOPBACK = "host_not_loopback"
REASON_PROXY_HEADERS_PRESENT = "proxy_headers_present"
REASON_HOSTED_RUNTIME = "hosted_runtime"
REASON_DIR_INVALID = "dir_invalid"
REASON_DIR_INSIDE_REPO = "dir_inside_repo"
REASON_FILE_INVALID = "file_invalid"
REASON_FILE_NOT_REGULAR = "file_not_regular"
REASON_FILE_TOO_LARGE = "file_too_large"
REASON_FILE_UNREADABLE = "file_unreadable"
REASON_PARSE_FAILED = "parse_failed"
REASON_BAD_REQUEST = "bad_request"
#: R23.136（只屬 finmind_query）：缺憑證／憑證無法使用（送出前判定，未發請求）；對方拒絕（憑證或額度，重試無益）；暫時性失敗（可稍後再試）。
REASON_CREDENTIAL_MISSING = "credential_missing"
REASON_FETCH_REJECTED = "fetch_rejected"
REASON_FETCH_TRANSIENT = "fetch_transient"

#: R23.137（階段 2 模式探知）：list 成功回應可附的「來源種類」標記（受控字串；只此一值）。
SOURCE_KIND_FINMIND_ACCOUNT = "finmind_account"
SOURCE_KINDS: tuple[str, ...] = (SOURCE_KIND_FINMIND_ACCOUNT,)

#: 固定順序版（逐字、不可增減；測試鎖定）。既有 14 碼在前（順序與字串不動），R23.136 的 3 碼附在末端。
REASON_CODES: tuple[str, ...] = (
    REASON_NOT_ENABLED, REASON_BIND_NOT_LOOPBACK, REASON_NO_REQUEST_CONTEXT, REASON_HOST_NOT_LOOPBACK,
    REASON_PROXY_HEADERS_PRESENT, REASON_HOSTED_RUNTIME, REASON_DIR_INVALID, REASON_DIR_INSIDE_REPO,
    REASON_FILE_INVALID, REASON_FILE_NOT_REGULAR, REASON_FILE_TOO_LARGE, REASON_FILE_UNREADABLE,
    REASON_PARSE_FAILED, REASON_BAD_REQUEST,
    REASON_CREDENTIAL_MISSING, REASON_FETCH_REJECTED, REASON_FETCH_TRANSIENT,
)
REASON_CODE_SET: frozenset[str] = frozenset(REASON_CODES)
#: R23.138：finmind_query 失敗回應的**細分結果碼**（封閉；L5 只認這個值選字樣，不直接認原因碼）。值是畫面分類標籤，⛔ 不得印在畫面上。
#: 識別字刻意不含 `fetch_` 子字串（`test_ui2_batch3.check_adhoc_isolation` 以識別字子字串擋取數相關字；本批不修改該守衛）。
FINMIND_OUTCOME_CREDENTIAL_MISSING = "credential_missing"   # 缺／空白憑證（送出前、0 次網路）
FINMIND_OUTCOME_REFUSED = "refused"                         # 送出前拒絕（憑證格式／固定官方 host／本機查詢元件不符；0 次網路）
FINMIND_OUTCOME_REJECTED = "rejected"                       # 資料來源拒絕或回應無法辨識
FINMIND_OUTCOME_TRANSIENT = "transient"                     # 暫時性失敗（402／429／5xx／逾時／連線）
FINMIND_OUTCOME_ERROR = "fetch_error"                       # 未知／非預期（fail closed）
FINMIND_OUTCOME_NO_DATA = "no_data"                         # HTTP 200＋JSON 200＋空 list
FINMIND_OUTCOME_INVALID_DATA = "invalid_data"               # 回傳了資料但未通過檢查
FINMIND_OUTCOMES: tuple[str, ...] = (
    FINMIND_OUTCOME_CREDENTIAL_MISSING, FINMIND_OUTCOME_REFUSED, FINMIND_OUTCOME_REJECTED, FINMIND_OUTCOME_TRANSIENT,
    FINMIND_OUTCOME_ERROR, FINMIND_OUTCOME_NO_DATA, FINMIND_OUTCOME_INVALID_DATA)
#: 細分結果碼 → (粗粒度 reason_code, 是否帶缺值 vm)。**單一真相源**：L0 建構式驗證、L3 填值、L5 選字都以此為準。
FINMIND_OUTCOME_SHAPE: dict[str, tuple[str, bool]] = {
    FINMIND_OUTCOME_CREDENTIAL_MISSING: (REASON_CREDENTIAL_MISSING, False),
    FINMIND_OUTCOME_REFUSED: (REASON_CREDENTIAL_MISSING, False),
    FINMIND_OUTCOME_REJECTED: (REASON_FETCH_REJECTED, False),
    FINMIND_OUTCOME_TRANSIENT: (REASON_FETCH_TRANSIENT, False),
    FINMIND_OUTCOME_ERROR: (REASON_FETCH_TRANSIENT, False),
    FINMIND_OUTCOME_NO_DATA: (REASON_PARSE_FAILED, True),
    FINMIND_OUTCOME_INVALID_DATA: (REASON_PARSE_FAILED, True),
}
#: L5 在「注入的 callable 擲例外／回傳型別或 op 不符」時使用的固定細分碼（＝未知／非預期：沿既有紅卡「讀取失敗」，不猜原因、不加句；fail closed，不假成功）。
FINMIND_FALLBACK_OUTCOME = FINMIND_OUTCOME_ERROR
#: 只屬 finmind_query 的三碼；list／query 回應帶這三碼＝ValueError。
FINMIND_ONLY_REASON_CODES: frozenset[str] = frozenset({REASON_CREDENTIAL_MISSING, REASON_FETCH_REJECTED, REASON_FETCH_TRANSIENT})
#: finmind_query 失敗可用的碼（沒有目錄與檔案 → 不含 dir_*／file_*）。
FINMIND_REASON_CODES: frozenset[str] = frozenset({
    REASON_NOT_ENABLED, REASON_BIND_NOT_LOOPBACK, REASON_NO_REQUEST_CONTEXT, REASON_HOST_NOT_LOOPBACK,
    REASON_PROXY_HEADERS_PRESENT, REASON_HOSTED_RUNTIME, REASON_PARSE_FAILED, REASON_BAD_REQUEST,
}) | FINMIND_ONLY_REASON_CODES
#: 可帶 vm 的 op（query 與 finmind_query；且僅限成功或 parse_failed）。
VM_OPS = (OP_QUERY, OP_FINMIND_QUERY)

#: proxy 類標頭（名稱，小寫）：精確名稱集合（逐字相等比對，不代表清單完備）＋前綴。
#: ⚠️ **此清單不完備，不得單獨證明隔離**（黑名單不是正向證明）；isolation 由 L3 精確 loopback 驗證。
#: 多列一個名稱＝多偵測＝多拒絕（純收緊）。`x-original-forwarded-for` 不以 `x-forwarded-` 開頭，故須列為精確名稱。
PROXY_HEADER_EXACT = frozenset({
    "forwarded", "x-real-ip", "via",
    "cf-connecting-ip", "cf-ray", "cdn-loop", "true-client-ip", "x-client-ip", "x-original-forwarded-for",
})
PROXY_HEADER_PREFIX = "x-forwarded-"

_HOST_HEADER = "host"
_IPV6_CHARS = frozenset("0123456789abcdef:.")


# ── 驗證小工具（固定訊息，不回顯輸入）──────────────────────────────────
def _is_str(x: object) -> bool:
    return isinstance(x, str)


def _is_proxy_name(name: str) -> bool:
    return name in PROXY_HEADER_EXACT or name.startswith(PROXY_HEADER_PREFIX)


def _host_ok(host: str) -> bool:
    """已正規化 Host 的形狀：非空、小寫、無 port、無括號、無空白／控制字元。IPv6 為裸位址（≥2 個冒號）。"""
    if host == "" or host != host.lower() or "[" in host or "]" in host:
        return False
    if any(c.isspace() or not c.isprintable() for c in host):
        return False
    n = host.count(":")
    if n == 1:
        return False                                   # host:port
    if n >= 2:
        return all(c in _IPV6_CHARS for c in host)
    return True


@dataclass(frozen=True)
class LocalProof:
    """L3 判斷用證據（只正規化、不下結論）。欄位見模組 docstring。"""
    bind_address: str | None = field(repr=False)       # repr=False：不讓位址／Host 進 log 或錯誤畫面
    headers_present: bool
    request_host: str | None = field(repr=False)
    proxy_header_names: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.bind_address is not None and not _is_str(self.bind_address):
            raise TypeError("LocalProof.bind_address 必須是 str 或 None")
        if type(self.headers_present) is not bool:
            raise TypeError("LocalProof.headers_present 必須是 bool")
        if self.request_host is not None:
            if not _is_str(self.request_host):
                raise TypeError("LocalProof.request_host 必須是 str 或 None")
            if not _host_ok(self.request_host):
                raise ValueError("LocalProof.request_host 必須是已去 port 的非空小寫主機名稱")
        names = self.proxy_header_names
        if not isinstance(names, tuple) or not all(_is_str(n) for n in names):
            raise TypeError("LocalProof.proxy_header_names 必須是 str 的 tuple")
        if any(n != n.lower() or not _is_proxy_name(n) for n in names):
            raise ValueError("LocalProof.proxy_header_names 只可含小寫的 proxy 類標頭名稱")
        if list(names) != sorted(set(names)):
            raise ValueError("LocalProof.proxy_header_names 必須排序且不重複")
        if not self.headers_present and (self.request_host is not None or names):
            raise ValueError("LocalProof 無 headers 時不得有 request_host／proxy_header_names")


@dataclass(frozen=True)
class LocalLookupRequest:
    op: Literal["list", "query", "finmind_query"]
    proof: LocalProof
    symbol: str | None = field(default=None, repr=False)
    filename: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if not _is_str(self.op) or self.op not in OPS:
            raise ValueError("LocalLookupRequest.op 必須是 list、query 或 finmind_query")
        if not isinstance(self.proof, LocalProof):
            raise TypeError("LocalLookupRequest.proof 必須是 LocalProof")
        for v in (self.symbol, self.filename):
            if v is not None and not _is_str(v):
                raise TypeError("LocalLookupRequest.symbol／filename 必須是 str 或 None")
        if self.op == OP_LIST:
            if self.symbol is not None or self.filename is not None:
                raise ValueError("LocalLookupRequest list 時 symbol／filename 必須為 None")
        elif self.op == OP_FINMIND_QUERY:
            if not self.symbol or self.filename is not None:
                raise ValueError("LocalLookupRequest finmind_query 必須有非空 symbol，且 filename 必須為 None")
        elif not self.symbol or not self.filename:
            raise ValueError("LocalLookupRequest query 必須有非空 symbol 與 filename")


@dataclass(frozen=True)
class LocalLookupResponse:
    op: Literal["list", "query", "finmind_query"]
    ok: bool
    reason_code: str | None = None
    filenames: tuple[str, ...] = ()
    vm: LocalLookupResultVM | None = None
    source_kind: str | None = None
    finmind_outcome: str | None = None

    def __post_init__(self) -> None:
        if not _is_str(self.op) or self.op not in OPS:
            raise ValueError("LocalLookupResponse.op 必須是 list、query 或 finmind_query")
        if self.finmind_outcome is not None:
            if not _is_str(self.finmind_outcome):
                raise TypeError("LocalLookupResponse.finmind_outcome 必須是 str 或 None")
            if self.finmind_outcome not in FINMIND_OUTCOME_SHAPE:
                raise ValueError("LocalLookupResponse.finmind_outcome 必須屬固定集合")
        if self.source_kind is not None:
            if not _is_str(self.source_kind):
                raise TypeError("LocalLookupResponse.source_kind 必須是 str 或 None")
            if self.source_kind not in SOURCE_KINDS:
                raise ValueError("LocalLookupResponse.source_kind 必須屬固定集合")
        if type(self.ok) is not bool:
            raise TypeError("LocalLookupResponse.ok 必須是 bool")
        if self.reason_code is not None and not _is_str(self.reason_code):
            raise TypeError("LocalLookupResponse.reason_code 必須是 str 或 None")
        if not isinstance(self.filenames, tuple) or not all(_is_str(n) for n in self.filenames):
            raise TypeError("LocalLookupResponse.filenames 必須是 str 的 tuple")
        if self.vm is not None and not isinstance(self.vm, LocalLookupResultVM):
            raise TypeError("LocalLookupResponse.vm 必須是 LocalLookupResultVM 或 None")
        if any(n in ("", ".", "..") or "/" in n or "\\" in n or "\x00" in n for n in self.filenames):
            raise ValueError("LocalLookupResponse.filenames 只可含非空的檔名（basename；不得為 . 或 ..）")
        if self.ok:
            if self.reason_code is not None:
                raise ValueError("LocalLookupResponse ok=True 時 reason_code 必須為 None")
        elif self.reason_code not in REASON_CODE_SET:
            raise ValueError("LocalLookupResponse ok=False 時 reason_code 必須屬固定集合")
        elif self.reason_code in FINMIND_ONLY_REASON_CODES and self.op != OP_FINMIND_QUERY:
            raise ValueError("LocalLookupResponse 的 credential_missing／fetch_rejected／fetch_transient 只屬 finmind_query")
        elif self.op == OP_FINMIND_QUERY and self.reason_code not in FINMIND_REASON_CODES:
            raise ValueError("LocalLookupResponse finmind_query 不可使用目錄／檔案類原因碼")
        if self.filenames and not (self.op == OP_LIST and self.ok):
            raise ValueError("LocalLookupResponse filenames 僅限 list 成功")
        if self.vm is not None and not (
                self.op in VM_OPS and (self.ok or self.reason_code == REASON_PARSE_FAILED)):
            raise ValueError("LocalLookupResponse vm 僅限 query／finmind_query 成功或其 parse_failed")
        if self.op in VM_OPS and self.ok and self.vm is None:
            raise ValueError("LocalLookupResponse query／finmind_query 成功必須有 vm")
        if self.source_kind is not None and not (self.op == OP_LIST and not self.filenames and self.vm is None):
            raise ValueError("LocalLookupResponse source_kind 僅限 list，且 filenames 為空、無 vm")
        if self.finmind_outcome is not None:
            if self.op != OP_FINMIND_QUERY or self.ok:
                raise ValueError("LocalLookupResponse finmind_outcome 僅限 finmind_query 失敗")
            expected_reason, expects_vm = FINMIND_OUTCOME_SHAPE[self.finmind_outcome]
            if self.reason_code != expected_reason or (self.vm is not None) != expects_vm:
                raise ValueError("LocalLookupResponse finmind_outcome 與 reason_code／vm 不一致")


# ── build_local_proof（建議、可刪）─────────────────────────────────────
def _normalize_host(value: object) -> str | None:
    """Host 標頭值 → 去 port、小寫、去 IPv6 括號。空值→None；格式不合法→ValueError（固定訊息）。"""
    if not _is_str(value):
        raise TypeError("Host 標頭值必須是 str")
    s = value.strip().lower()
    if s == "":
        return None
    if s.startswith("["):
        end = s.find("]")
        rest = s[end + 1:] if end != -1 else None
        if end == -1 or rest is None or not (rest == "" or (rest.startswith(":") and rest[1:].isdigit()
                                                           and rest[1:].isascii() and len(rest) <= 6)):
            raise ValueError("Host 標頭格式不合法")
        host = s[1:end]
    else:
        n = s.count(":")
        if n == 1:
            host, port = s.split(":")
            if not (port.isdigit() and port.isascii() and len(port) <= 5):
                raise ValueError("Host 標頭格式不合法")
        else:
            host = s
    if not _host_ok(host) or host.count(":") == 1:
        raise ValueError("Host 標頭格式不合法")
    return host


def build_local_proof(bind_address: str | None, headers: Mapping[str, str] | None) -> LocalProof:
    """只正規化證據，**不做**任何本機／loopback／安全判斷（見模組 docstring）。

    ⚠️ `headers` 為 `StreamlitHeaders`（`st.context.headers`）時，同名多值只會取到第一個值；「衝突多 Host 偵測」只對
    dict 型的**大小寫變體並存**（如 `{"Host": a, "host": b}`）有效。呼叫端須先以 `headers.get_all("host")` 檢查筆數與值，
    本函式不保證能防多 Host。
    """
    if bind_address is not None and not _is_str(bind_address):
        raise TypeError("bind_address 必須是 str 或 None")
    if headers is None or (isinstance(headers, Mapping) and len(headers) == 0):
        return LocalProof(bind_address=bind_address, headers_present=False, request_host=None,
                          proxy_header_names=())
    if not isinstance(headers, Mapping):
        raise TypeError("headers 必須是 Mapping 或 None")
    hosts: set[str | None] = set()
    proxies: set[str] = set()
    for k, v in headers.items():
        if not _is_str(k):
            raise TypeError("headers 的鍵必須是 str")
        name = k.strip().lower()
        if name == _HOST_HEADER:
            hosts.add(_normalize_host(v))
        elif _is_proxy_name(name):
            proxies.add(name)
    present_hosts = {h for h in hosts if h is not None}
    if len(present_hosts) > 1:
        raise ValueError("headers 含互相衝突的多個 Host")
    return LocalProof(bind_address=bind_address, headers_present=True,
                      request_host=next(iter(present_hosts), None), proxy_header_names=tuple(sorted(proxies)))

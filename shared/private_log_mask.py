"""shared/private_log_mask.py — L0：公開 repo 的 Actions 日誌不得外洩「使用者持股／觀察清單成員」（A-6 單調加嚴）。

**只用標準庫；零 I/O 副作用（僅在 `with` 內暫換 `sys.stdout`／`sys.stderr`）、零 streamlit、不 import 任何 L1+。**

═══ 為什麼 ═══════════════════════════════════════════════════════════════
`scripts/push_holdings_daily.py` 在公開 repo 的 GitHub Actions 跑；共用 fetcher 會把逐檔代碼／中文名印進日誌
（`[FinMind/zhname] OK 2330.TW = 台積電`、`[Proxy] … 2330.TW`、持股跨來源去重清單…）。日誌公開 ＝ 持股成員外洩。
不逐一改共用 fetcher（面太大、日後新增 print 又漏），改在**入口層**把本次持股／觀察清單的代碼與名稱遮罩。

═══ 行為（Fail-Loud 不得因遮罩消失）══════════════════════════════════════════
- 只做**文字替換**（命中詞 → `****`）：行數、錯誤類別名、例外訊息其餘字樣、計數（「持股 N 檔」）全部保留；
- 輸出**整段緩衝到離開 `with`／例外／SIGTERM 才依「最終詞集」一次遮罩輸出**（名稱要等 `resolve_holding_names` 查回來才知道；
  逐行即時輸出會讓「代碼＋剛查到的名稱」那一行洩漏）。`PrivateLogMask.release()`（詞集完整後呼叫）起改**逐行寫透**（已登錄詞集即時遮罩＋每行 flush），SIGKILL／OOM 時之後的日誌仍可見；
  緩衝超過 `MAX_BUFFER_CHARS` 時用當下詞集先行遮罩輸出，不無限吃記憶體；
- 未捕捉例外的 traceback 也走遮罩串流輸出，退出碼不變（Exception→1、SystemExit 原碼、KeyboardInterrupt→130）。

═══ 範圍限制（據實，NV＝未驗）═══════════════════════════════════════════════
- 只攔 Python 層 `sys.stdout`／`sys.stderr`（含 `print`、未事先綁定串流的 `logging`／`warnings`）；子行程與 C 層直寫 fd、
  程式啟動前就綁定了舊串流物件的 handler 不在範圍；
- 短 ASCII 詞（長度 < 3，如 1～2 字母美股代號）不遮：會誤傷一般英文字（`T`、`GE`）；中文名長度 ≥ 2 才遮；
- 詞集只含「本次登錄的」代碼／名稱；沒登錄的第三方名稱不會被推測遮罩。
"""
from __future__ import annotations

import re
import signal
import sys
import traceback
from typing import Callable, Iterable

from shared.secret_scrub import scrub_secrets  # A-6：traceback／SystemExit 訊息先洗金鑰（同為 L0，且只依賴 stdlib）

MASK = "****"
MAX_BUFFER_CHARS = 5_000_000
_TW_SUFFIXES = (".TW", ".TWO")
_CJK = re.compile(r"[぀-ヿ㐀-鿿豈-﫿]")


def _is_ascii(s: str) -> bool:
    return all(ord(c) < 128 for c in s)


def _variants(term: str) -> set[str]:
    """代碼的寫法變體：原樣、去 .TW／.TWO、補 .TW／.TWO（日誌常見 `2330.TW`、`/chart/2330.TW`、`2330`）。"""
    t = term.strip()
    if not t:
        return set()
    base = t
    for suf in _TW_SUFFIXES:
        if t.upper().endswith(suf):
            base = t[: -len(suf)]
            break
    if not _keep(base):                      # 以「去尾碼後的本體」判斷長度：`T`＋`.TW` 不得因加了尾碼就過門檻
        return set()
    out = {t, base}
    if _is_ascii(t) and "." not in t:
        out.update({t + ".TW", t + ".TWO"})
    return {v for v in out if v}


def _keep(term: str) -> bool:
    """過短不遮（誤傷一般字）：ASCII 需 ≥ 3 字元、含中日韓字需 ≥ 2 字元。"""
    if _is_ascii(term):
        return len(term) >= 3
    return len(term) >= 2


class PrivateLogMask:
    """持股／觀察清單成員的日誌遮罩器。`register()` 可隨時追加；`mask_text()` 為純函式（對目前詞集）。"""

    def __init__(self, terms: Iterable[str] = ()) -> None:
        self._terms: set[str] = set()
        self._rx: re.Pattern | None = None
        self._streams: list = []          # 由 `mask_private_logs` 掛上；`release()` 用
        self.register(terms)

    @property
    def terms(self) -> frozenset[str]:
        return frozenset(self._terms)

    def register(self, terms: Iterable[object]) -> None:
        """追加詞（代碼或名稱）。非字串／空白／過短者靜默略過（遮罩是附加防線，不得讓推播因此失敗）。"""
        changed = False
        for raw in terms or ():
            if not isinstance(raw, str):
                continue
            for v in _variants(raw):
                if _keep(v) and v not in self._terms:
                    self._terms.add(v)
                    changed = True
        if changed:
            self._rx = None

    def release(self) -> None:
        """詞集已完整（代碼＋名稱都登錄後）呼叫：先把已緩衝內容遮罩輸出，之後改**逐行寫透**（已登錄詞集即時遮罩）。
        長耗時的逐檔段落日誌因此在 SIGKILL／OOM 時仍可見（Fail-Loud 可見性）。登錄前的短段仍整段緩衝。
        未在 `mask_private_logs` 內呼叫＝無作用。"""
        for st in list(self._streams):
            st.release()

    def _regex(self) -> re.Pattern | None:
        if self._rx is None and self._terms:
            parts = []
            for t in sorted(self._terms, key=len, reverse=True):    # 長詞先配（2330.TW 先於 2330）
                body = re.escape(t)
                if _is_ascii(t):    # 邊界：不吃較長英數字；也不吃含非零小數的價格（`2330.5`、`12.9987`）；`2330.0`／`2330.00`（pandas 讀 CSV 的 float 代號）仍遮
                    body = rf"(?<![A-Za-z0-9])(?<!\d\.){body}(?![A-Za-z0-9])(?!\.\d*[1-9])"
                parts.append(body)
            self._rx = re.compile("|".join(parts), re.IGNORECASE)
        return self._rx

    def mask_text(self, text: object) -> str:
        s = text if isinstance(text, str) else str(text)
        rx = self._regex()
        return rx.sub(MASK, s) if rx is not None else s


class _BufferedMaskedStream:
    """暫時取代 `sys.stdout`／`sys.stderr`：先緩衝，`drain()` 時用最終詞集遮罩後寫回真串流。"""

    def __init__(self, real, mask: PrivateLogMask) -> None:
        self._real = real
        self._mask = mask
        self._buf: list[str] = []
        self._size = 0
        self._through = False             # release() 後：逐行寫透
        self._partial = ""                # 寫透模式下尚未收到換行的片段（詞可能跨 write，故等整行）

    def release(self) -> None:
        self.drain()
        self._through = True

    def write(self, s) -> int:
        s = s if isinstance(s, str) else str(s)
        if self._through:
            self._partial += s
            if "\n" in self._partial:
                head, _, self._partial = self._partial.rpartition("\n")
                self._real.write(self._mask.mask_text(head + "\n"))
                try:
                    self._real.flush()                        # 管線（非 tty）預設區塊緩衝：必須 flush，SIGKILL 時才看得到
                except Exception:                             # noqa: BLE001
                    pass
            elif len(self._partial) > 65_536:                 # 超長無換行：用當下詞集輸出，不無限累積
                self._real.write(self._mask.mask_text(self._partial))
                self._partial = ""
            return len(s)
        self._buf.append(s)
        self._size += len(s)
        if self._size > MAX_BUFFER_CHARS:
            self.drain()
        return len(s)

    def flush(self) -> None:                       # 刻意不輸出（等最終詞集）；drain() 才真正寫
        return None

    def drain(self) -> None:
        if self._partial:
            self._buf.append(self._partial)
            self._partial = ""
        if self._buf:
            text = "".join(self._buf)
            self._buf.clear()
            self._size = 0
            self._real.write(self._mask.mask_text(text))
        try:
            self._real.flush()
        except Exception:                          # noqa: BLE001 — 真串流已關閉等情況不得蓋掉原錯誤
            pass

    def isatty(self) -> bool:
        return False

    @property
    def encoding(self) -> str:
        return getattr(self._real, "encoding", None) or "utf-8"

    def __getattr__(self, name):                   # 其餘屬性（buffer／fileno…）轉給真串流
        return getattr(self._real, name)


class mask_private_logs:
    """`with mask_private_logs(mask):` ——範圍內的 stdout／stderr 全部經遮罩後才輸出；離開時一定 drain。"""

    def __init__(self, mask: PrivateLogMask) -> None:
        self.mask = mask
        self._out: _BufferedMaskedStream | None = None
        self._err: _BufferedMaskedStream | None = None
        self._orig: tuple = ()
        self._sig = None

    def __enter__(self) -> PrivateLogMask:
        self._orig = (sys.stdout, sys.stderr)
        self._out = _BufferedMaskedStream(sys.stdout, self.mask)
        self._err = _BufferedMaskedStream(sys.stderr, self.mask)
        sys.stdout, sys.stderr = self._out, self._err
        self.mask._streams = [self._out, self._err]
        try:                                       # SIGTERM（workflow 取消／逾時）→ 走正常例外路徑，才能 drain
            self._sig = signal.signal(signal.SIGTERM, _raise_on_sigterm)
        except (ValueError, OSError):              # 非主執行緒等：略過（仍有 finally drain）
            self._sig = None
        return self.mask

    def __exit__(self, exc_type, exc, tb) -> bool:
        try:
            if self._sig is not None:
                signal.signal(signal.SIGTERM, self._sig)
        finally:
            self.mask._streams = []
            sys.stdout, sys.stderr = self._orig
            assert self._out is not None and self._err is not None
            self._out.drain()
            self._err.drain()
        return False


def _raise_on_sigterm(signum, frame) -> None:      # pragma: no cover — 由整合測試以 os.kill 驗證
    raise SystemExit(128 + signum)


def run_masked(fn: Callable[[], int], mask: PrivateLogMask) -> int:
    """在遮罩下執行 `fn()`，回傳退出碼。未捕捉例外：traceback 經遮罩串流輸出（類別名與訊息保留），退出碼 1；
    SystemExit 傳回其碼；KeyboardInterrupt → 130。⛔ 不吞例外：一律有非 0 碼與可見的錯誤列。"""
    rc = 1
    with mask_private_logs(mask):
        try:
            r = fn()
            rc = 0 if r is None else int(r)
        except SystemExit as e:
            code = e.code
            if code is None:
                rc = 0
            elif isinstance(code, int):
                rc = code
            else:
                print(scrub_secrets(str(code)), file=sys.stderr)
                rc = 1
        except KeyboardInterrupt:
            print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
            rc = 130
        except BaseException:                      # noqa: BLE001 — 要把 traceback 印進遮罩串流，再以非 0 退出
            print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
            rc = 1
    return rc

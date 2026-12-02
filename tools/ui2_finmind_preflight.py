"""本機啟動預檢：確認 Streamlit「實際有效」的 secrets 來源恰好只有一個本人專用的空 TOML（fail closed）。

用途：本人在本機以自己的憑證做受控的單次查詢前，要確保 Streamlit 不會把舊的 secrets 檔
（`~/.streamlit/secrets.toml`、`<cwd>/.streamlit/secrets.toml`、`<主腳本目錄>/.streamlit/secrets.toml`）
載入並「提升」進 `os.environ`，蓋掉本人在 shell 設的值，或替本機 opt-in 閘門額外打開旗標。
本檔只做**啟動前的核對**；不取數、不連外、不讀任何真 secrets，也不改 app／L3。

機制：以 `streamlit.web.bootstrap.run` 掛鉤。Streamlit 在 `_main_run` 內先解析完「旗標 > 環境變數 > 專案 config >
使用者 config > 預設」，才呼叫 `bootstrap.run`；本檔包住它，在伺服器起來之前核對 `config.get_option("secrets.files")`
——也就是 Streamlit 之後要用的那個值，而不是我方自以為設了什麼。核對不過 → exit 3、伺服器不起、
stderr 單行 JSON（`PREFLIGHT {...}`），**永不輸出檔案內容、鍵名或值**。

用法（必須有 `--` 分隔；`--dedicated` 為絕對路徑、非空白、副檔名 `.toml`、無符號連結、檔案必須是空的且無任何寫入位，
例如 `chmod 400`；`server.address` 必須明示為 loopback，未設一律拒絕）::

    python tools/ui2_finmind_preflight.py --dedicated "$D/secrets.toml" --inject -- \\
        run app_ui2.py --server.address 127.0.0.1 --server.port 8501 --server.headless true

  --inject   在 `run` 之後補上 `--secrets.files <dedicated>`（旗標優先序最高）。**建議一律加**：只靠環境變數
             `STREAMLIT_SECRETS_FILES` 時，環境變數**名稱打錯**或值為**空字串**會被 Streamlit 靜默忽略而退回預設三層；
             值為 JSON list／逗號串則被兩版 Streamlit 當成「單一（無效）路徑」整串收下（解析失敗、不載入任何 secrets，
             並非退回預設）。無論哪種，有效清單都不會恰等於專用檔，預檢一律拒絕。
             不加 `--inject` 時，有效清單仍須由本人的環境變數／config 自行產生，且同樣必須恰等於專用檔。
             `--inject` 又自行再加一個 `--secrets.files` → 有效清單變兩項 → 拒絕。

拒絕條件（任一成立即 exit 3；全部以「有效配置」為準）：
  - 已安裝的 `streamlit.__version__` 不是已驗的 `1.56.0`／`1.59.2`（精確字串相等；1.57／1.58／1.59 其他修訂、1.60、dev 版、
    缺屬性、非 str 皆拒絕，`UNVERIFIED_STREAMLIT_VERSION`）。在任何 Streamlit 啟動動作之前檢查：未驗版本的 `bootstrap` 掛鉤
    可能被上游改動完全繞過（伺服器照起、舊值送出、零 PREFLIGHT 輸出）。不改全站 requirements、不自動安裝。
  - 子命令不是 `run`（含 `config`、`hello`、旗標先於子命令）；缺 `--` 分隔；未知／不支援的預檢參數（例如已移除的 `--no-promote`）
  - 走 `run_asgi_app`（st.App／ASGI）或 `bootstrap` 其他 `run*` 啟動路徑（不同的 secrets 啟動序，未證明）
  - 有效清單讀不到／API 缺（`tomllib` 缺＝Python < 3.11；`streamlit.config` API 缺）／不是非空的 str list／tuple
  - 有效清單不恰好等於 `[專用檔]`（含預設三層、兩項、JSON list、逗號、打錯名、空字串、指向不存在檔）
  - 專用檔路徑非絕對、副檔名非 `.toml`、含空白（環境變數以空白分隔）、非正規化路徑（含符號連結目錄／`..`）
  - 專用檔為符號連結、不存在、非一般檔、不可讀、過大、不可解析、頂層非空（任何鍵或表格）
  - 專用檔「可寫」：以 `fstat` 的權限位判斷，owner／group／other 任一寫入位（S_IWUSR|S_IWGRP|S_IWOTH）被設即拒絕
    （`DEDICATED_FILE_WRITABLE`）；只接受無任何寫入位的檔（0400／0440／0444 …）。刻意不用 `os.access(W_OK)`——
    容器／root 下 root 對 0400 檔 `os.access` 仍回 True，會失準。權限位先以 `lstat` 在開檔前取得（非 root 下 0000／0200 檔
    無法開啟，仍要報出可寫），開檔後以 `fstat` 對同一 inode 複核；兩者 (dev, ino) 不同＝檢查期間被換檔 → `DEDICATED_CHANGED_DURING_CHECK`。
    0000／0200 在 root 下可讀、非 root 下 → `DEDICATED_UNREADABLE`（結果依執行身分而異，屬預期）。
  - 有效 `server.address` 不是明示的 `127.0.0.1`／`localhost`／`::1`（精確字串、str 型別；未設＝None、空字串、`0.0.0.0`、`::`、
    主機名、內網 IP、含空白、大小寫不同、`server.address` 讀取例外）→ `SERVER_ADDRESS_NOT_LOOPBACK`（與 L3 的 loopback 白名單同一組字面值；
    L3 對 None 本就拒絕，故預檢也要求「明示」）。

隱私：只有專用檔會被開啟（唯一的 `os.open` 在 `_inspect_dedicated`，且僅當有效清單恰等於專用檔）；有效清單裡的
其他檔（本人的舊 secrets）絕不開啟。**輸出不回顯任何未驗證輸入**：`--dedicated` 原值、有效清單條目、argv 其他位置、
`server.address`（非 loopback 字面值時）、config 來源路徑，一律只回遮罩（型別／是否為絕對 .toml 路徑／長度區間／是否等於專用檔的
布林／`<masked>`）；只有三個 loopback 字面值、已驗的版本字串（須符合版本格式，否則遮罩）、Streamlit 自己的固定字樣會原樣回顯。
click 的用法錯誤（不存在的腳本路徑、未知旗標、無效值）訊息會回顯 argv，故以 `standalone_mode=False` 攔截、只回例外型別名
（`STREAMLIT_STARTUP_ERROR:<型別>`），不印 traceback。輸出不含檔案內容／鍵名／值。

⚠️ NV／限制（僅證「啟動當下」，**不宣稱防運行中覆蓋**）：
  - 可寫檢查同樣只證啟動當下：檔案擁有者（及 root）仍可 `chmod` 後改檔，無寫入位不防運行中覆蓋。
  - loopback 檢查只核對啟動當下的有效 `server.address`；不證明實際 socket 綁定、也不防啟動後 config 重解析改掉它。
  - 預檢只在 `bootstrap.run` 前核對一次；`lstat`→`open`→`fstat` 的 inode 比對與 `O_NOFOLLOW` 只保護「檢查期間」，
    **不是**啟動後持續保護。啟動後若專用檔被改成含鍵、被刪除後重建、被換成符號連結，Streamlit 的輪詢監看會
    重載並可能把新內容提升進 `os.environ`；本檔不防。`chmod 400` 只防誤改（同使用者仍可改權限），防線強度 NV。
  - 啟動後 Streamlit 重解析 config／環境導致 `secrets.files` 改變、舊 session、長駐程序的環境變數被他處修改，皆 NV。
  - 有效配置來源（旗標或環境變數）無法由 `get_where_defined` 區分（兩者回報同一字串），故不宣稱「由旗標釘住」。
  - 僅驗 Linux、Streamlit 1.56.0／1.59.2；macOS／Windows、其他 Streamlit 版本 NV。不涵蓋任何真取數／真 token／Cloud。
  - 不使用也不依賴 Streamlit 私有 API（例如 `_maybe_set_environment_variable`）；`--no-promote` 已移除。

**通過判準（旁證）**：stderr 必須出現單行 `PREFLIGHT {...,"decision": "ALLOW",...}`。**沒有看到這一行＝視同未通過，立即停止**
（輸出語意，不是程式化偵測：未驗版本若繞過掛鉤，伺服器可能照起且完全沒有 PREFLIGHT 行——所以版本另以白名單 fail closed，見上）。

結束碼：0＝ALLOW 後 Streamlit 正常結束；3＝REFUSE（含用法錯誤、內部例外一律視為拒絕）。
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import re
import stat
import sys
from typing import NoReturn

EXIT_REFUSE = 3
MAX_DEDICATED_BYTES = 64 * 1024     # 空的 TOML 不需要大；過大直接視為非空，避免把大檔讀進記憶體
WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
#: 與 L3 的 loopback 白名單同一組字面值；精確字串比對，不 strip、不轉小寫
LOOPBACK_ADDRESSES = ("127.0.0.1", "localhost", "::1")

#: 每筆 ALLOW 輸出都帶的靜態限制說明（機器可讀；與模組 docstring 的 NV 段對應）
NV_CODES = (
    "STARTUP_ONLY_NOT_RUNTIME_PROTECTION",
    "DEDICATED_FILE_CHANGE_AFTER_START_NOT_PREVENTED",
    "CONFIG_OR_ENV_REPARSE_AFTER_START_NOT_PREVENTED",
    "SOURCE_FLAG_VS_ENV_NOT_DISTINGUISHABLE",
    "WRITE_BIT_CHECK_DOES_NOT_STOP_OWNER_CHMOD_THEN_EDIT",
    "NO_PREFLIGHT_ALLOW_LINE_MEANS_NOT_PASSED",
)


def _emit(d: dict) -> None:
    try:
        sys.stderr.write("PREFLIGHT " + json.dumps(d, ensure_ascii=True, sort_keys=True) + "\n")
        sys.stderr.flush()
    except Exception:  # noqa: BLE001  輸出失敗不得改變判定（拒絕仍 exit 3）
        pass


def _refuse(reasons: list[str], rep: dict | None = None) -> NoReturn:
    d = dict(rep or {})
    d.update({"decision": "REFUSE", "reasons": list(reasons), "nv": list(NV_CODES)})
    _emit(d)
    sys.exit(EXIT_REFUSE)


def _len_class(n: int) -> str:
    return "0" if n == 0 else "1-50" if n <= 50 else "51-100" if n <= 100 else "101-200" if n <= 200 else ">200"


def _shape(s: object, dedicated: object = None) -> dict:
    """未驗證輸入（--dedicated、有效清單條目）的**遮罩**：只回型別／是否為絕對 .toml 路徑／長度區間／是否等於專用檔的布林，
    絕不回字串本身（防誤放進這些位置的 token 被印出）。"""
    if not isinstance(s, str):
        return {"type": type(s).__name__}
    d = {"type": "str", "abs_toml": bool(os.path.isabs(s) and s.endswith(".toml")), "len_class": _len_class(len(s))}
    if dedicated is not None:
        d["equals_dedicated"] = isinstance(dedicated, str) and s == dedicated
    return d


#: Streamlit 自己的固定字樣（非使用者輸入）；其餘 where_defined（可能是 config 檔路徑）一律遮罩
_KNOWN_WHERE = ("<default>", "command-line argument or environment variable")
_VERSION_ECHO_RE = re.compile(r"^\d+(\.\d+){1,3}([A-Za-z0-9.+-]{0,20})?$")
#: 只允許已驗的 Streamlit 版本（精確字串相等）；未驗版本的 bootstrap 掛鉤可能被完全繞過（見 docstring）
VERIFIED_STREAMLIT_VERSIONS = ("1.56.0", "1.59.2")


def _version_echo(v: object) -> str:
    return v if (type(v) is str and _VERSION_ECHO_RE.fullmatch(v)) else "<masked>"


def _streamlit_version_reasons(mod: object = None) -> tuple[list[str], str]:
    """啟動任何 Streamlit 動作之前核對已安裝版本。回傳 (拒絕原因, 可回顯的版本字串)。"""
    try:
        if mod is None:
            import streamlit as mod  # noqa: PLW0127
        v = getattr(mod, "__version__", None)
    except Exception as e:  # noqa: BLE001
        return ["STREAMLIT_API_UNAVAILABLE:" + type(e).__name__], "<masked>"
    if type(v) is str and v in VERIFIED_STREAMLIT_VERSIONS:
        return [], v
    return ["UNVERIFIED_STREAMLIT_VERSION"], _version_echo(v)


def _dedicated_shape_reasons(dedicated: object) -> list[str]:
    r: list[str] = []
    if not (isinstance(dedicated, str) and dedicated and os.path.isabs(dedicated) and dedicated.endswith(".toml")):
        r.append("DEDICATED_NOT_ABS_TOML")
    if isinstance(dedicated, str) and any(c.isspace() for c in dedicated):
        r.append("DEDICATED_PATH_HAS_WHITESPACE")          # 環境變數 STREAMLIT_SECRETS_FILES 以空白分隔
    if isinstance(dedicated, str) and "\x00" in dedicated:
        r.append("DEDICATED_PATH_HAS_NUL")
    return r


def _inspect_dedicated(path: str) -> tuple[list[str], dict]:
    """唯一會開啟檔案的地方；只開 `path`（呼叫端保證它就是有效清單唯一的一項）。回傳 (拒絕原因, 報告欄位)。"""
    reasons: list[str] = []
    info: dict = {}
    try:
        if os.path.islink(path):
            return ["DEDICATED_IS_SYMLINK"], info
        if os.path.realpath(path) != path:
            reasons.append("DEDICATED_PATH_NOT_CANONICAL")  # 含符號連結目錄／`..`／`//`
        pre = None
        try:
            pre = os.lstat(path)                               # 開檔「之前」先取權限位：不可讀（非 root 的 0000／0200）也要把「可寫」原因一併報出
        except OSError:
            pass                                               # 不存在／不可搜尋：交給下面的 os.open 以一致的原因碼回報
        if pre is not None:
            info["dedicated_mode_octal"] = oct(stat.S_IMODE(pre.st_mode))
            if pre.st_mode & WRITE_BITS:
                reasons.append("DEDICATED_FILE_WRITABLE")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)
        try:
            fd = os.open(path, flags)
        except FileNotFoundError:
            return reasons + ["DEDICATED_NOT_FOUND"], info
        except PermissionError:
            return reasons + ["DEDICATED_UNREADABLE"], info
        except OSError as e:
            if e.errno == errno.ELOOP:
                return reasons + ["DEDICATED_IS_SYMLINK"], info
            return reasons + ["DEDICATED_OPEN_FAILED:" + errno.errorcode.get(e.errno or 0, "UNKNOWN")], info
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                return reasons + ["DEDICATED_NOT_REGULAR_FILE"], info
            info["dedicated_size_bytes"] = st.st_size
            info["dedicated_mode_octal"] = oct(stat.S_IMODE(st.st_mode))   # 資訊欄位
            if pre is not None and (pre.st_dev, pre.st_ino) != (st.st_dev, st.st_ino):
                return reasons + ["DEDICATED_CHANGED_DURING_CHECK"], info  # lstat 與開檔之間被換檔（TOCTOU）：無法證明，拒絕
            if st.st_mode & WRITE_BITS and "DEDICATED_FILE_WRITABLE" not in reasons:   # fstat 對同一 inode 複核；權限位（非 os.access：root 對 0400 檔 access(W_OK) 仍為 True）
                reasons.append("DEDICATED_FILE_WRITABLE")                  # 不 return：其餘檢查照跑，一次報全
            if st.st_size > MAX_DEDICATED_BYTES:
                return reasons + ["DEDICATED_TOO_LARGE_NOT_EMPTY"], info
            chunks = []
            remaining = MAX_DEDICATED_BYTES + 1
            while remaining > 0:
                b = os.read(fd, min(remaining, 8192))
                if not b:
                    break
                chunks.append(b)
                remaining -= len(b)
            data = b"".join(chunks)
        finally:
            os.close(fd)
        if len(data) > MAX_DEDICATED_BYTES:
            return reasons + ["DEDICATED_TOO_LARGE_NOT_EMPTY"], info
        try:
            import tomllib                                    # Python >= 3.11（專案 CI＝3.11）；缺 → 無法證明 → 拒絕
        except ImportError:
            return reasons + ["TOMLLIB_UNAVAILABLE"], info
        try:
            parsed = tomllib.loads(data.decode("utf-8"))
        except Exception as e:  # noqa: BLE001  只回例外型別名，絕不回訊息（訊息可能含檔案片段）
            return reasons + ["DEDICATED_UNPARSEABLE:" + type(e).__name__], info
        info["dedicated_top_level_key_count"] = len(parsed)   # 只回數量，不回鍵名
        if parsed:
            reasons.append("DEDICATED_FILE_NOT_EMPTY")        # 頂層 str／int／float 會被提升進 os.environ
        return reasons, info
    except Exception as e:  # noqa: BLE001
        return reasons + ["DEDICATED_INSPECT_ERROR:" + type(e).__name__], info


def check(dedicated: object, cfg: object = None) -> tuple[dict, list[str]]:
    """核對有效 `secrets.files`。回傳 (報告 dict, 拒絕原因 list)；原因為空＝ALLOW。`cfg` 僅供測試注入假 config。"""
    rep: dict = {"dedicated": _shape(dedicated)}
    reasons = _dedicated_shape_reasons(dedicated)
    try:
        if cfg is None:
            from streamlit import config as cfg  # noqa: PLW0127
        files = cfg.get_option("secrets.files")                # type: ignore[attr-defined]
        where = cfg.get_where_defined("secrets.files")         # type: ignore[attr-defined]
        address = cfg.get_option("server.address")             # type: ignore[attr-defined]
    except Exception as e:  # noqa: BLE001  API／選項缺 ⇒ 無法證明 ⇒ 拒絕
        rep["effective_secrets_files"] = None
        return rep, reasons + ["CONFIG_API_UNAVAILABLE:" + type(e).__name__]
    rep["server_address"] = address if (type(address) is str and address in LOOPBACK_ADDRESSES) else ("<masked>" if address is not None else None)
    if not (type(address) is str and address in LOOPBACK_ADDRESSES):
        reasons.append("SERVER_ADDRESS_NOT_LOOPBACK")            # None（未明示）／空／0.0.0.0／::／主機名／內網 IP／含空白 皆拒絕
    rep["where_defined"] = where if (type(where) is str and where in _KNOWN_WHERE) else "<masked>"
    if not (isinstance(files, (list, tuple)) and len(files) > 0 and all(isinstance(f, str) for f in files)):
        rep["effective_secrets_files"] = None
        rep["effective_type"] = type(files).__name__
        return rep, reasons + ["EFFECTIVE_LIST_NOT_A_NONEMPTY_STR_LIST"]
    rep["effective_count"] = len(files)
    rep["effective_secrets_files"] = [_shape(f, dedicated) for f in files]
    exact = isinstance(dedicated, str) and list(files) == [dedicated]   # 恰一項、逐字等於專用檔（擋預設層／兩項／JSON／逗號／打錯名／空字串）
    if not exact:
        reasons.append("EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")
    if exact and not reasons:                                  # 只有在有效清單恰等於專用檔且路徑形狀合格時才開啟它；其他檔絕不開啟
        r2, info = _inspect_dedicated(str(dedicated))
        rep.update(info)
        reasons += r2
    return rep, reasons


def install(dedicated: str) -> None:
    """包住 `bootstrap.run`（核對後才放行）與其他 `run*` 啟動路徑（一律拒絕）。"""
    from streamlit.web import bootstrap, cli
    if not callable(getattr(bootstrap, "run", None)):
        _refuse(["BOOTSTRAP_RUN_MISSING"])
    if getattr(cli, "bootstrap", None) is not bootstrap:    # cli 必須經由這個模組物件呼叫 run，否則掛鉤不會被走到
        _refuse(["HOOK_NOT_EFFECTIVE:cli.bootstrap_is_not_bootstrap"])
    real_run = bootstrap.run

    def guarded_run(*a, **k):
        try:
            rep, reasons = check(dedicated)
        except Exception as e:  # noqa: BLE001  任何內部例外 ⇒ 拒絕
            _refuse(["PREFLIGHT_INTERNAL_ERROR:" + type(e).__name__])
            return None
        if reasons:
            _refuse(reasons, rep)
        rep.update({"decision": "ALLOW", "reasons": [], "scope": "startup_only", "nv": list(NV_CODES),
                    "streamlit_version": _streamlit_version_reasons()[1]})
        _emit(rep)
        return real_run(*a, **k)

    def make_refuser(name: str):
        def refuser(*a, **k):
            _refuse(["UNSUPPORTED_START_PATH:" + name])
        return refuser

    for name in sorted(dir(bootstrap)):
        if name != "run" and name.startswith("run") and callable(getattr(bootstrap, name)):
            setattr(bootstrap, name, make_refuser(name))
    setattr(bootstrap, "run", guarded_run)
    if bootstrap.run is not guarded_run:
        _refuse(["HOOK_NOT_INSTALLED"])


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # 用法錯誤一律視為拒絕（伺服器不起）
        _refuse(["USAGE_ERROR"])


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        _refuse(["MISSING_ARGS_SEPARATOR"])
    i = argv.index("--")
    pre, rest = argv[:i], argv[i + 1:]                       # 只吃第一個 `--`；其後（含腳本參數用的 `--`）原樣交給 Streamlit
    ap = _Parser(add_help=False, allow_abbrev=False)
    ap.add_argument("--dedicated", required=True)
    ap.add_argument("--inject", action="store_true")
    a = ap.parse_args(pre)
    vreasons, vecho = _streamlit_version_reasons()           # 任何 Streamlit 啟動動作之前；未驗版本 → 拒絕（不 install、不呼叫 cli）
    if vreasons:
        _refuse(vreasons, {"streamlit_version": vecho, "verified_streamlit_versions": list(VERIFIED_STREAMLIT_VERSIONS)})
    if rest[:1] != ["run"]:                                  # 只支援 `streamlit run ...`；config／hello／旗標先於子命令一律拒絕
        _refuse(["ONLY_RUN_SUBCOMMAND_SUPPORTED"])
    if a.inject:
        rest = rest[:1] + ["--secrets.files", a.dedicated] + rest[1:]
    try:
        install(a.dedicated)
        from streamlit.web import cli
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        _refuse(["STREAMLIT_API_UNAVAILABLE:" + type(e).__name__])
    sys.argv = ["streamlit"] + rest
    try:
        # standalone_mode=False：click 的用法錯誤（不存在的腳本路徑、未知旗標、無效值）不會由 click 自己印出（其訊息會回顯 argv），
        # 而是丟出例外，由下面以固定原因碼處理；SystemExit（含我們的拒絕）原樣通過。
        rv = cli.main(args=rest, prog_name="streamlit", standalone_mode=False)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001  只回例外型別名，不回訊息、不印 traceback（可能含未驗證輸入）
        _refuse(["STREAMLIT_STARTUP_ERROR:" + type(e).__name__])
    sys.exit(rv if isinstance(rv, int) else 0)


if __name__ == "__main__":
    main()

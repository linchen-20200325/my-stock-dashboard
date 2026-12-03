"""src/services/m1b_m2_freshness_fact_service.py — 央行貨幣供給資料集「資料月／新鮮度／來源狀態」事實層（M5 切片 S1）。

單一職責：把本地快取檔 `finmind_m1m2.parquet` 的 **日期欄與來源欄**（僅此兩欄）＋ L1
`compute_cache_staleness` 的判定，折成一個 frozen `M1b2FreshnessFact`（全部欄位型別只有 str／bool／None）。
**只回「這份快取有多舊、來源是否可驗」的事實，不回任何數量。**

⛔ 零數值（R23.187 硬性）：
- 只以 `pd.read_parquet(path, columns=[...])` 投影讀取日期欄與來源欄；任何情況不全欄讀、不呼叫 `load_parquet_safe`；
- 一律傳「非 None」的資料框給 L1，L1 只會再讀 metadata；
- 不讀 session_state、不用舊鏈彙整函式、不寫任何檔、不連網、不用 streamlit、不快取；
- 本檔不含任何使用者可見字串（文案由 Copy 後續決定；reason 為內部碼）；不含任何具體日期或數量字面值。

狀態（單一窮舉字典 `_REASON_STATE`；只有四態）：
  in_rule        L1 判定未過期（含緩衝期內；是否在緩衝內由 `in_buffer` 另報）
  stale          L1 判定落後至少一個發布期
  missing        缺檔／零列（檔案本身沒有資料可判）
  undeterminable 檔存在但無法讀取／契約異常／日期異常／來源不可驗／新鮮度判不出來

判定順序（先到先贏）：
  1 檔案不存在 → missing(file_absent)
  2 檔存在但無法讀取 → undeterminable(file_unreadable)；日期欄不存在 → undeterminable(date_column_absent)
  3 零列 → missing(no_rows)
  4 日期全不可解析 → undeterminable(date_unparsable)；部分不可解析 → undeterminable(date_invalid_row)
  5 最新日晚於 today → undeterminable(future_date)；最新日有多列 → undeterminable(latest_date_duplicate)
  6 無來源欄 → undeterminable(source_column_absent)；最新列來源空白 → undeterminable(source_blank)；
    任一列來源非央行前綴 → undeterminable(source_unverified)
  7 其餘交 L1：新鮮度判不出來／與月頻期數判定矛盾 → undeterminable；落後 → stale；否則 in_rule

`today` 一律由呼叫端傳入核心函式（核心不碰時鐘）；薄包裝在 `today=None` 時取一次台北今日。
無法解析的 today → ValueError（呼叫端程式錯誤，不偽裝成資料問題）。
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

import shared.macro_compute as _mc
from shared.staleness import monthly_release_status
from src.data.macro.macro_cache_reader import compute_cache_staleness, read_cache_metadata

# ── 常數（結構性；不含任何具體日期或數量）──────────────────────────────────────
_DATASET = "finmind_m1m2"
_PARQUET_NAME = "finmind_m1m2.parquet"
_INDICATOR = "m1b_m2"
#: 央行來源前綴（嚴格比對；任一列不符 ⇒ 來源不可驗）。
_CBC_SOURCE_PREFIX = "CBC:PXWeb:EF15M01:"
#: 找不到 metadata 時傳給 L1 的不存在目錄名（L1 對缺檔 metadata 回空，不改任何新鮮度判定）。
_NO_META_DIR_NAME = "_no_such_cache_dir_"

# ── 狀態碼 ────────────────────────────────────────────────────────────────────
STATE_IN_RULE = "in_rule"
STATE_STALE = "stale"
STATE_MISSING = "missing"
STATE_UNDETERMINABLE = "undeterminable"
STATES: frozenset = frozenset({STATE_IN_RULE, STATE_STALE, STATE_MISSING, STATE_UNDETERMINABLE})

# ── reason 碼（內部碼，⛔ 非使用者可見文案）──────────────────────────────────────
REASON_IN_RULE = "in_rule"
REASON_STALE = "stale"
REASON_FILE_ABSENT = "file_absent"
REASON_NO_ROWS = "no_rows"
REASON_FILE_UNREADABLE = "file_unreadable"
REASON_DATE_COLUMN_ABSENT = "date_column_absent"
REASON_DATE_UNPARSABLE = "date_unparsable"
REASON_DATE_INVALID_ROW = "date_invalid_row"
REASON_FUTURE_DATE = "future_date"
REASON_LATEST_DATE_DUPLICATE = "latest_date_duplicate"
REASON_SOURCE_COLUMN_ABSENT = "source_column_absent"
REASON_SOURCE_BLANK = "source_blank"
REASON_SOURCE_UNVERIFIED = "source_unverified"
REASON_FRESHNESS_UNDETERMINED = "freshness_undetermined"
REASON_L1_FAILURE = "l1_failure"

#: reason → state 單一對照表（⛔ 不在他處另寫一份；測試窮舉每個 REASON_* 都在此）。
_REASON_STATE: dict = {
    REASON_IN_RULE: STATE_IN_RULE,
    REASON_STALE: STATE_STALE,
    REASON_FILE_ABSENT: STATE_MISSING,
    REASON_NO_ROWS: STATE_MISSING,
    REASON_FILE_UNREADABLE: STATE_UNDETERMINABLE,
    REASON_DATE_COLUMN_ABSENT: STATE_UNDETERMINABLE,
    REASON_DATE_UNPARSABLE: STATE_UNDETERMINABLE,
    REASON_DATE_INVALID_ROW: STATE_UNDETERMINABLE,
    REASON_FUTURE_DATE: STATE_UNDETERMINABLE,
    REASON_LATEST_DATE_DUPLICATE: STATE_UNDETERMINABLE,
    REASON_SOURCE_COLUMN_ABSENT: STATE_UNDETERMINABLE,
    REASON_SOURCE_BLANK: STATE_UNDETERMINABLE,
    REASON_SOURCE_UNVERIFIED: STATE_UNDETERMINABLE,
    REASON_FRESHNESS_UNDETERMINED: STATE_UNDETERMINABLE,
    REASON_L1_FAILURE: STATE_UNDETERMINABLE,
}

SOURCE_KIND_CBC = "cbc_ef15m01"
SOURCE_KIND_BLANK = "blank"
SOURCE_KIND_OTHER = "other"
SOURCE_KIND_COLUMN_ABSENT = "column_absent"
SOURCE_KINDS: frozenset = frozenset({SOURCE_KIND_CBC, SOURCE_KIND_BLANK, SOURCE_KIND_OTHER,
                                     SOURCE_KIND_COLUMN_ABSENT, ""})

#: L1 上游狀態合法字串（原樣轉述；其餘一律折成 UNDETERMINED）。
_UPSTREAM_STATES: frozenset = frozenset({"", "NO_NEW_DATA", "FETCH_FAILED", "UNDETERMINED"})

#: 只有這兩態可以帶資料月。
_DATED_STATES = frozenset({STATE_IN_RULE, STATE_STALE})

#: reason → 必須對應的 source_kind（未列者不限）。
_REASON_SOURCE_KIND: dict = {
    REASON_IN_RULE: SOURCE_KIND_CBC,
    REASON_STALE: SOURCE_KIND_CBC,
    REASON_SOURCE_COLUMN_ABSENT: SOURCE_KIND_COLUMN_ABSENT,
    REASON_SOURCE_BLANK: SOURCE_KIND_BLANK,
    REASON_SOURCE_UNVERIFIED: SOURCE_KIND_OTHER,
}


@dataclass(frozen=True)
class M1b2FreshnessFact:
    """資料月／新鮮度／來源狀態事實（唯讀；欄位型別僅 str／bool／None；⛔ 無任何數值欄）。

    Attributes:
        state: 四態之一（見 `STATES`）。
        reason: 內部原因碼（⛔ 非使用者可見文案）。
        data_month: 資料月 "YYYY-MM"；只有 in_rule／stale 才有，其餘 None。
        as_of: 資料月月初 "YYYY-MM-01"；同上。
        in_buffer: state 為 in_rule 且下一期已逾原定發布日、仍在緩衝內。
        source_kind: 來源種類（不帶原始來源字串）。
        upstream_state: L1 轉述的上游最近一次抓取三態（原樣）；無問題或不明 → ""。
            ⛔ NO_NEW_DATA 不等於資料最新，也不改 state。
        meta_present: 該資料集的 metadata 條目存在且可讀；缺或壞 → False（不改新鮮度狀態）。
    """

    state: str
    reason: str
    data_month: str | None = None
    as_of: str | None = None
    in_buffer: bool = False
    source_kind: str = ""
    upstream_state: str = ""
    meta_present: bool = False

    def __post_init__(self) -> None:
        if _REASON_STATE.get(self.reason) != self.state or self.state not in STATES:
            raise ValueError(f"M1b2FreshnessFact: reason={self.reason!r} 與 state={self.state!r} 不一致")
        if self.source_kind not in SOURCE_KINDS:
            raise ValueError(f"M1b2FreshnessFact: 未知 source_kind={self.source_kind!r}")
        if self.upstream_state not in _UPSTREAM_STATES:
            raise ValueError(f"M1b2FreshnessFact: 未知 upstream_state={self.upstream_state!r}")
        _need_kind = _REASON_SOURCE_KIND.get(self.reason)
        if _need_kind is not None and self.source_kind != _need_kind:
            raise ValueError(f"M1b2FreshnessFact: reason={self.reason!r} 要求 source_kind={_need_kind!r}")
        if self.state in _DATED_STATES:
            if self.as_of is None or self.data_month is None or self.as_of[:7] != self.data_month:
                raise ValueError("M1b2FreshnessFact: in_rule／stale 必須帶一致的 as_of 與 data_month")
        elif self.as_of is not None or self.data_month is not None:
            raise ValueError("M1b2FreshnessFact: 只有 in_rule／stale 可帶資料月（fail closed）")
        if self.in_buffer and self.state != STATE_IN_RULE:
            raise ValueError("M1b2FreshnessFact: in_buffer 只在 in_rule 成立")


# ── 小工具 ────────────────────────────────────────────────────────────────────
def _default_cache_dir() -> Path:
    """repo root 的 data_cache 絕對路徑（避免 CWD 相對路徑陷阱）。"""
    return Path(__file__).resolve().parents[2] / "data_cache"


#: 台北時區（SSOT：`shared.macro_compute`，固定 UTC+8、無日光節約）；tz-aware 的 today 先轉到此時區再取日期。
_TAIPEI_TZ = _mc._TW_TZ_DL


def _parse_iso_text(s: str):
    """嚴格 ISO 解析：整串必須是 `YYYY-MM-DD`，或其後接合法時間的 ISO datetime 字串；
    前後空白、尾綴垃圾、空字串、基本格式（無連字號）一律 ValueError。回 date 或 datetime。"""
    _head = s[:10]
    if len(_head) != 10 or _head.count("-") != 2 or not _head.replace("-", "").isdigit():
        raise ValueError(f"非 ISO 日期字串：{s!r}")
    if len(s) == 10:
        return _dt.date.fromisoformat(s)
    return _dt.datetime.fromisoformat(s)


def _parse_today(v) -> _dt.date:
    """呼叫端注入的 today → 台北日期。只收 date／datetime（含 Timestamp）／嚴格 ISO 字串；其餘 → ValueError。

    tz-aware 的 datetime（含帶偏移的字串）先轉台北時區再取日期；naive 視為已是台北時間。
    """
    if v is pd.NaT:
        raise ValueError(f"today 無法解析為日期：{v!r}")
    if isinstance(v, str):
        try:
            v = _parse_iso_text(v)
        except ValueError:
            raise ValueError(f"today 無法解析為日期（只收 date／datetime／嚴格 ISO 字串）：{v!r}") from None
    if isinstance(v, _dt.datetime):
        if v.tzinfo is not None and v.utcoffset() is not None:
            v = v.astimezone(_TAIPEI_TZ)
        return v.date()
    if isinstance(v, _dt.date):
        return v
    raise ValueError(f"today 無法解析為日期（只收 date／datetime／嚴格 ISO 字串）：{v!r}")


def _to_date(v) -> _dt.date | None:
    """日期欄單一格 → date；解析不出 → None（⛔ 不把整數當時間戳、不用今天代替）。字串標準同 `_parse_today`。"""
    if v is None or v is pd.NaT:
        return None
    if isinstance(v, str):
        try:
            v = _parse_iso_text(v)
        except ValueError:
            return None
    if isinstance(v, _dt.datetime):
        return v.date()
    if isinstance(v, _dt.date):
        return v
    return None


def _month_start(d: _dt.date) -> _dt.date:
    return d.replace(day=1)


def _read_projection(path: Path):
    """投影讀取日期欄與來源欄。回 (狀態碼, 資料框|None, 來源欄存在)。

    ⛔ 任何呼叫的 `columns` 都非 None 且只含日期欄／來源欄（或空清單探測檔頭）；不全欄讀。
    日期必須是「欄位」：date 若被存成 pandas index（讀回後不在 columns），視為日期欄不存在。
    cache_dir 本身是一般檔案、或路徑是懸空 symlink ⇒ 設定／部署錯誤 ⇒ 無法讀取（不是普通缺檔）。
    """
    try:
        _parent = path.parent
        if _parent.exists() and not _parent.is_dir():      # cache_dir 是一般檔案
            return "unreadable", None, False
        if _parent.is_symlink() and not _parent.exists():  # cache_dir 是懸空 symlink
            return "unreadable", None, False
        if path.is_symlink() and not path.exists():        # 快取檔是懸空 symlink
            return "unreadable", None, False
        if not path.exists():
            return "absent", None, False
        if not path.is_file():                     # 目錄等非一般檔：pandas 會當成分區資料集，不可放行
            return "unreadable", None, False
    except OSError:
        return "unreadable", None, False
    try:
        _df = pd.read_parquet(path, columns=["date", "source"])
    except Exception:  # noqa: BLE001 — 缺欄或壞檔都走下面的分流
        _df = None
    if _df is not None:
        if "date" not in _df.columns:              # 日期被存成 index（或其他形式）⇒ 契約異常
            return "date_absent", None, False
        return "ok", _df, "source" in _df.columns
    try:
        pd.read_parquet(path, columns=[])          # 只讀檔頭／schema：能開 ⇒ 檔案本身可讀
    except Exception:  # noqa: BLE001
        return "unreadable", None, False
    try:
        _df = pd.read_parquet(path, columns=["date"])
    except Exception:  # noqa: BLE001 — 檔可讀但沒有日期欄（或該欄資料頁無法讀）
        return "date_absent", None, False
    if "date" not in _df.columns:
        return "date_absent", None, False
    return "ok", _df, False


def _inspect(path: Path, today: _dt.date):
    """檔案內容檢查。回 (reason 或 ""，最新日，source_kind，乾淨日期清單)。reason 非空 ⇒ 已判定無需看 L1 新鮮度。"""
    _status, _df, _has_source = _read_projection(path)
    _kind = "" if _has_source or _status != "ok" else SOURCE_KIND_COLUMN_ABSENT
    if _status == "absent":
        return REASON_FILE_ABSENT, None, "", []
    if _status == "unreadable":
        return REASON_FILE_UNREADABLE, None, "", []
    if _status == "date_absent":
        return REASON_DATE_COLUMN_ABSENT, None, "", []
    _raw_dates = _df["date"].tolist()
    if len(_raw_dates) == 0:
        return REASON_NO_ROWS, None, _kind, []
    _dates = [_to_date(x) for x in _raw_dates]
    _good = [d for d in _dates if d is not None]
    if not _good:
        return REASON_DATE_UNPARSABLE, None, _kind, []
    if len(_good) != len(_dates):
        return REASON_DATE_INVALID_ROW, None, _kind, []
    _latest = max(_good)
    if _latest > today:
        return REASON_FUTURE_DATE, None, _kind, []
    if _good.count(_latest) > 1:
        return REASON_LATEST_DATE_DUPLICATE, None, _kind, []
    if not _has_source:
        return REASON_SOURCE_COLUMN_ABSENT, None, SOURCE_KIND_COLUMN_ABSENT, []
    _sources = _df["source"].tolist()
    _latest_src = _sources[_dates.index(_latest)]
    if not (isinstance(_latest_src, str) and _latest_src.strip()):
        return REASON_SOURCE_BLANK, None, SOURCE_KIND_BLANK, []
    if not all(isinstance(x, str) and x.startswith(_CBC_SOURCE_PREFIX) for x in _sources):
        return REASON_SOURCE_UNVERIFIED, None, SOURCE_KIND_OTHER, []
    return "", _latest, SOURCE_KIND_CBC, _good


def _meta_entry_present(cache_dir: Path) -> bool:
    """metadata 條目存在且是非空 dict（缺檔／壞檔／形狀不對 → False）。"""
    try:
        _datasets = (read_cache_metadata(cache_dir) or {}).get("datasets")
        _entry = _datasets.get(_DATASET) if isinstance(_datasets, dict) else None
        return isinstance(_entry, dict) and bool(_entry)
    except Exception:  # noqa: BLE001 — 讀不懂就當不存在
        return False


def _run_l1(cache_dir: Path, frame, today: _dt.date):
    """呼叫 L1（資料框永遠非 None，L1 只再讀 metadata）。回 (結果 dict 或 None，meta_present)。

    metadata 條目缺或壞：改指向不存在的目錄，L1 視為沒有 metadata（上游狀態為空），不影響新鮮度判定。
    """
    _present = _meta_entry_present(cache_dir)
    _dirs = ([cache_dir] if _present else []) + [cache_dir / _NO_META_DIR_NAME]
    for _d in _dirs:
        try:
            _res = compute_cache_staleness(_DATASET, cache_dir=_d, df=frame, today=today)
        except Exception:  # noqa: BLE001 — L1 對壞 metadata 可能丟例外；換無 metadata 重試
            continue
        if isinstance(_res, dict):
            return _res, (_present and _d is cache_dir)
    return None, False


def _freshness_reason(res, latest: _dt.date, today: _dt.date):
    """L1 結果 → (reason, in_buffer)。與月頻期數判定矛盾一律判不出（fail closed）。"""
    if res is None:
        return REASON_L1_FAILURE, False
    _is_stale = res.get("is_stale")
    if not isinstance(_is_stale, bool):
        return REASON_FRESHNESS_UNDETERMINED, False
    _pair = monthly_release_status(_month_start(latest), indicator=_INDICATOR, today=today)
    _behind, _late_days = _pair[0], _pair[1]
    if _behind is None:
        return REASON_FRESHNESS_UNDETERMINED, False
    if _is_stale and _behind >= 1:
        return REASON_STALE, False
    if (not _is_stale) and _behind <= 0:
        return REASON_IN_RULE, bool(_late_days is not None and _late_days > 0)
    return REASON_FRESHNESS_UNDETERMINED, False


def evaluate_freshness_fact(*, today, cache_dir) -> M1b2FreshnessFact:
    """核心判定：不碰時鐘（`today` 必傳）；只讀 `cache_dir` 下的快取檔投影與 metadata；無副作用。"""
    _today = _parse_today(today)
    _dir = Path(cache_dir)
    _reason, _latest, _kind, _dates = _inspect(_dir / _PARQUET_NAME, _today)
    _res, _meta_present = _run_l1(_dir, pd.DataFrame({"date": _dates}), _today)
    _in_buffer = False
    if _reason == "":
        _reason, _in_buffer = _freshness_reason(_res, _latest, _today)
    _upstream = str((_res or {}).get("upstream_state") or "")
    if _upstream not in _UPSTREAM_STATES:
        _upstream = "UNDETERMINED"
    _state = _REASON_STATE[_reason]
    if _state in _DATED_STATES:
        _as_of = _month_start(_latest)
        _as_of_s, _month_s = _as_of.isoformat(), _as_of.isoformat()[:7]
    else:
        _as_of_s, _month_s = None, None
    return M1b2FreshnessFact(
        state=_state,
        reason=_reason,
        data_month=_month_s,
        as_of=_as_of_s,
        in_buffer=_in_buffer,
        source_kind=_kind,
        upstream_state=_upstream,
        meta_present=_meta_present,
    )


def get_m1b_m2_freshness_fact(*, today=None, cache_dir=None) -> M1b2FreshnessFact:
    """薄包裝：`today=None` 時取一次台北今日；`cache_dir=None` 時用 repo root 絕對路徑。

    Args:
        today: 基準日（測試注入）；無法解析（非 date／datetime／ISO 字串）→ ValueError。
        cache_dir: 快取目錄（測試注入 tmp_path）。
    """
    _today = _parse_today(today) if today is not None else _parse_today(_mc.tw_now())
    _dir = Path(cache_dir) if cache_dir is not None else _default_cache_dir()
    return evaluate_freshness_fact(today=_today, cache_dir=_dir)

"""src/services/decision_digest_station_stamp.py — 戰情表列 → 資料日戳（AB1B 候選 B；L3 純函式；**零 production caller**）。

依據：GPT #1199 c7574516879 Q7（逐條對應見 `tests/test_decision_digest_station_stamp.py`）：
  1. 不以產生時間代 as_of：⛔ 不用 generated_at／今天／read_at／`price_evaluated_on`；缺就是缺。
  2. 逐指標保留各自日期：`row_dates` 逐列回各自有效資料日。
  3. 需共同最晚可用截止時，以**最舊必要輸入日**作保守覆蓋標記（非所有觀測同日）：委派既有 `conservative_as_of`（最小值）。
  4. 缺必要日 → 整體不可判：任一必要列沒有有效資料日 → `stamp=None`，`undeterminable` 列代號，不以其餘列頂替。
  5. 補值列（`ffilled_last is True`）用 `ffilled_from`（補值沿用的那一天），不用 `price_as_of`（那是補值後最後一根 K 的日期）。
  6. `SourceStamp` 為單一權威日戳型別；不新增日戳型別、不動 `ActionSourceStamp`／Digest v1／coverage 凍結契約。

⚠️ 「哪些列是必要」（持有 only？含觀察清單？）屬 R7-S10 **未決**：本函式只給 `required` 述詞介面，預設＝傳入的全部列；
   本函式**不宣稱**任何 Required 範圍。
⚠️ 不做 FRESH／PIT 判定（留給 `assemble_digest` 既有規則）；`fetched_at` 一律 None（不以讀取時刻代）。
⛔ 不接任何 caller；不改 station／digest／ActionSourceStamp。純函式：無 I/O、無時鐘、無 streamlit。
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any, Optional

from shared.price_asof_label import (KEY_FFILLED_FROM, KEY_FFILLED_LAST, KEY_PRICE_AS_OF,
                                     KEY_PRICE_SRC, SOURCE_DISPLAY)
from src.services.decision_digest_assembly import conservative_as_of
from src.services.decision_digest_builder import SourceStamp

#: 戰情表列的代號鍵（與 `dividend_station_service` 列契約一致）。
KEY_TICKER = "代號"
#: 本函式產生的 SourceStamp.source 前綴（不假冒任何官方來源）。
SOURCE_PREFIX = "station_rows"


@dataclass(frozen=True)
class StationStampResult:
    """`stamp`：整體保守覆蓋日戳（None＝整體不可判）；`row_dates`：逐列 (代號, 有效資料日|None)（全部列，依輸入順序）；
    `undeterminable`：必要列中缺有效資料日者；`reason`：`stamp is None` 時的原因（人話；否則 None）。"""
    stamp: Optional[SourceStamp]
    row_dates: tuple
    undeterminable: tuple
    reason: Optional[str]


def _strict_date(v: Any) -> Optional[date]:
    """恰為 `datetime.date`（排除 datetime 及任何子類、bool、str、數字）才算日期；否則 None。"""
    return v if type(v) is date else None


def _row_has_error(row: Mapping) -> bool:
    detail = row.get("_detail")
    return isinstance(detail, Mapping) and bool(detail.get("error"))


def _effective_date(row: Mapping) -> Optional[date]:
    """列的有效資料日；判不出 → None（fail-closed）。"""
    if _row_has_error(row):
        return None
    flag = row.get(KEY_FFILLED_LAST, False)
    if type(flag) is not bool:
        return None                                   # 補值旗標形態不對 → 無從判斷用哪一天
    if flag:
        return _strict_date(row.get(KEY_FFILLED_FROM))    # 補值列：用補值沿用的那一天
    return _strict_date(row.get(KEY_PRICE_AS_OF))


def station_stamp_from_rows(rows: Iterable[Mapping], *,
                            required: Optional[Callable[[Mapping], bool]] = None) -> StationStampResult:
    """戰情表列 → `StationStampResult`（規則見模組 docstring）。

    - `rows`：戰情表列（Mapping）；非 Mapping 列 → `TypeError`；缺／空代號或重複代號 → `ValueError`（Fail Loud，不猜）。
    - `required`：必要列述詞（預設全部列）；其回傳值須為 bool，否則 `TypeError`。
    """
    if isinstance(rows, (str, bytes, Mapping)) or not isinstance(rows, Iterable):
        raise TypeError(f"rows 必須是 Mapping 的可迭代物件：{type(rows).__name__}")
    if required is not None and not callable(required):
        raise TypeError(f"required 必須是 callable 或 None：{type(required).__name__}")
    row_dates: list = []
    req_dates: dict = {}
    req_srcs: set = set()
    undeterminable: list = []
    seen: set = set()
    n_required = 0
    for r in rows:
        if not isinstance(r, Mapping):
            raise TypeError(f"列必須是 Mapping：{type(r).__name__}")
        tk = r.get(KEY_TICKER)
        if type(tk) is not str or not tk.strip():
            raise ValueError(f"列缺少非空字串「{KEY_TICKER}」：{tk!r}")
        tk = tk.strip()
        if tk in seen:
            raise ValueError(f"重複代號：{tk!r}（不依輸入順序猜哪一列）")
        seen.add(tk)
        eff = _effective_date(r)
        row_dates.append((tk, eff))
        is_req = True if required is None else required(r)
        if type(is_req) is not bool:
            raise TypeError(f"required 述詞必須回 bool：{type(is_req).__name__}")
        if not is_req:
            continue
        n_required += 1
        if eff is None:
            undeterminable.append(tk)
            continue
        src = r.get(KEY_PRICE_SRC)
        disp = SOURCE_DISPLAY.get(src) if type(src) is str else None
        if disp:
            req_srcs.add(disp)
        req_dates[tk] = eff
    rd = tuple(row_dates)
    if n_required == 0:
        return StationStampResult(None, rd, (), "沒有必要列：無從宣稱覆蓋日（不以今天或讀取時刻代）")
    if undeterminable:
        return StationStampResult(None, rd, tuple(undeterminable),
                                  f"必要列缺有效資料日：{', '.join(undeterminable)}（整體不可判，不以其餘列頂替）")
    source = SOURCE_PREFIX + (f"({'+'.join(sorted(req_srcs))})" if req_srcs else "")
    as_of = conservative_as_of({tk: SourceStamp(source, d) for tk, d in req_dates.items()})
    assert as_of is not None                      # 必要列非空且皆有日期 → 不可能 None（防禦）
    return StationStampResult(SourceStamp(source, as_of), rd, (), None)


__all__ = ["StationStampResult", "station_stamp_from_rows", "KEY_TICKER", "SOURCE_PREFIX"]

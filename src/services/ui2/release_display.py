"""資料發布時效「顯示層」純函式（L3；無 I/O、無時鐘——`now` 一律由呼叫端注入）。

把 `shared.release_contract` 的判定（`ReleaseJudgement`）與四量（`FreshnessDimensions`）轉成客戶可見字句：
- 兩軸獨立（M4）：來源軸（隔離／取數失敗／未評／取數狀態未核）與發布時效軸各自顯示，⛔ 不由一軸推論另一軸、⛔ 不產生過期結論。
- 四量獨立（M3）：資料日距今／發布至取得延遲／已錯過預期發布／快取保存期限各一句；None＝「尚未提供」。
  ⛔ 補 0；⛔ 負值冒充（負值＝「尚未提供」）；真 0 與「尚未提供」分開顯示。
- 旗標 `RELEASE_AXIS_DRAFT` 預設關：關＝呼叫端不呼叫本模組＝畫面逐位元不變。字樣為 GPT 已核定句（`release_text.py`）。
"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from shared.release_contract import FreshnessDimensions, ReleaseGap, ReleaseJudgement, ReleaseState, Ttl
from shared.ui2_contract import release_text as T

RELEASE_AXIS_DRAFT: bool = False

_TAIPEI = ZoneInfo("Asia/Taipei")
_STATE_TEXT_KEYS = frozenset(T.RELEASE_STATE_TEXT)


def release_state_text(state: ReleaseState) -> str:
    """七碼 → 人話；未知碼 fail closed（ValueError，⛔ 默默落成某一態）。"""
    key = state.value if isinstance(state, ReleaseState) else state
    if key not in _STATE_TEXT_KEYS:
        raise ValueError(f"未知發布狀態碼：{state!r}")
    return T.RELEASE_STATE_TEXT[key]


def release_state_lines(j: ReleaseJudgement | None) -> tuple[str, ...]:
    """判定 → 顯示句（來源軸已知原因全保留，順序固定；再接發布時效軸）。
    `j is None`（呼叫端沒有任何發布證據）→ 一句「發布狀態：無法判定」（M2：未提供證據＝無法判定，⛔ 推估）。"""
    if j is None:
        return (f"{T.LABEL_RELEASE_STATE}：{T.RELEASE_STATE_TEXT['undetermined']}",)
    if not isinstance(j, ReleaseJudgement):
        raise TypeError(f"j 必須是 ReleaseJudgement 或 None：{type(j)!r}")
    out = [f"{T.LABEL_RELEASE_STATE}：{release_state_text(s)}" for s in j.source_states]
    out.append(f"{T.LABEL_RELEASE_AXIS}：{release_state_text(j.release)}")
    return tuple(out)


def _nonneg_int(v: object) -> int | None:
    return v if (isinstance(v, int) and not isinstance(v, bool) and v >= 0) else None


def _age_line(d: FreshnessDimensions) -> str:
    """資料日距今：曆日／已核交易日／平日各自標單位，有幾個就列幾個；全無＝尚未提供。"""
    parts = []
    for val, fmt in ((d.age_calendar_days, T.FMT_AGE_CALENDAR), (d.age_trading_days, T.FMT_AGE_TRADING),
                     (d.age_weekdays, T.FMT_AGE_WEEKDAY)):
        n = _nonneg_int(val)
        if n is not None:
            parts.append(fmt.format(n=n))
    return "／".join(parts) if parts else f"{T.LABELS_QUANTITY['age']}：{T.NOT_PROVEN}"


def _delay_line(d: FreshnessDimensions) -> str:
    td = d.acquisition_delay
    if not isinstance(td, timedelta) or td < timedelta(0):
        return f"{T.LABELS_QUANTITY['delay']}：{T.NOT_PROVEN}"
    secs = td.days * 86400 + td.seconds                              # timedelta 已拆為整秒；微秒不顯示（⛔ 以微秒冒真零見下）
    if secs == 0 and td.microseconds == 0:
        return T.FMT_DELAY_HOURS.format(n=0)                           # 真零：顯示 0
    if secs < 3600:
        return T.FMT_DELAY_UNDER_HOUR                                  # 正值不足一小時：「未滿 1 小時」，⛔ 0 小時
    if secs < 86400:
        return T.FMT_DELAY_HOURS.format(n=secs // 3600)
    return T.FMT_DELAY_DAYS_HOURS.format(d=secs // 86400, h=(secs % 86400) // 3600)


def _missed_line(d: FreshnessDimensions) -> str:
    g = d.release_gap
    if not isinstance(g, ReleaseGap):
        return f"{T.LABELS_QUANTITY['missed']}：{T.NOT_PROVEN}"      # None＝無法判定（⛔ 當成 0 期）
    line = T.FMT_MISSED.format(n=len(g.missing))                      # 真 0 期（判得出且無缺口）與尚未提供分開
    if g.missing and isinstance(g.earliest_deadline, datetime) and g.earliest_deadline.tzinfo is not None:
        when = g.earliest_deadline.astimezone(_TAIPEI).strftime("%Y-%m-%d %H:%M")
        line += T.FMT_MISSED_DEADLINE.format(when=when)
    return line


def _ttl_line(d: FreshnessDimensions) -> str:
    t = d.ttl
    if not (isinstance(t, Ttl) and t.unit in T.FMT_TTL and _nonneg_int(t.value) is not None):
        return f"{T.LABELS_QUANTITY['ttl']}：{T.NOT_PROVEN}"
    return T.FMT_TTL[t.unit].format(n=t.value)


def quantity_lines(d: FreshnessDimensions | None) -> tuple[str, ...]:
    """四量各一句（固定順序：距今／延遲／已錯過／TTL）。`d is None`＝四句皆「尚未提供」。"""
    if d is None:
        return tuple(f"{T.LABELS_QUANTITY[k]}：{T.NOT_PROVEN}" for k in ("age", "delay", "missed", "ttl"))
    if not isinstance(d, FreshnessDimensions):
        raise TypeError(f"d 必須是 FreshnessDimensions 或 None：{type(d)!r}")
    return (_age_line(d), _delay_line(d), _missed_line(d), _ttl_line(d))


def release_axis_lines(j: ReleaseJudgement | None, d: FreshnessDimensions | None) -> tuple[str, ...]:
    """明細列的發布時效附句：狀態句（兩軸）＋四量句。純函式；⛔ 讀時鐘、⛔ 補值。"""
    return release_state_lines(j) + quantity_lines(d)

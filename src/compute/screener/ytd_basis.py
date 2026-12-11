"""src/compute/screener/ytd_basis.py — 季財報快照損益欄「口徑」標註與單季候選欄(L2 純函式,向量化)。

背景(GPT Q39 採 (i),#1199 c7581270667【12/11 Q39及靜默權責最新裁定】;BACKLOG PQ-C4-2):
  `data_cache/fundamentals` 的損益欄(revenue / gross_profit / op_income / net_income / eps)
  為**年初至今累計**(MOPS t163sb04;AUD-C4 2026-10-15 查證)。因此初篩的三率三升與 EPS>0
  實為「年初至今累計」口徑,非「本季」。本模組**只標註、不改篩選**:

  - `ytd_basis(df)`:逐列回 basis 代碼。
      `ytd_cumulative` 僅在「該列自帶的 `source` 標記可核」時成立:
        source == `MOPS:t163sb04:{market}:Y{roc_year}S{season:02d}`
        (表名、市場、會計年度、季別與列上欄位逐一相符)。
      其餘(缺 source/欄位、格式不符、年度或季別不符)一律 `unverified`(N/A,不硬標累計)。
    ⚠️ 不得以相鄰季營收比例推定逐列口徑(Q39 禁止);幣別／合併口徑快照內**無欄位可核**
       → NV,本函式不宣稱已核,僅標示「來源標記一致」。
  - `single_quarter_candidates(all_quarters)`:單季**候選**欄(不進篩選)。
      同年度相鄰累計**金額**差分後再算三率(禁止差分比率);Q1 同口徑(單季=累計);
      缺前季／任一端 NaN／該列 basis 非 ytd_cumulative／單季營收 ≤ 0 → NaN(N/A);
      EPS 單季**不輸出**(加權股數／拆股／重編未證,Q39 禁止直接差分 EPS),僅 Q1 沿用累計值。
  單季候選欄一律帶 `sq_` 前綴,與既有累計欄並存,不改既有欄。

§1:缺值 N/A,不補 0、不前值填補。§4.4:分母 ≤0 → NaN。純函式、零 I/O。
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

BASIS_YTD = "ytd_cumulative"
BASIS_UNVERIFIED = "unverified"

_SOURCE_RE = re.compile(r"^MOPS:t163sb04:(sii|otc):Y(\d+)S(\d{2})$")

#: 需要單季化的損益**金額**欄(EPS 不在此列)。
_FLOW_COLS = ("revenue", "gross_profit", "op_income", "net_income")
_KEY = ["stock_id", "roc_year", "season"]


def ytd_basis(df: pd.DataFrame) -> pd.Series:
    """逐列口徑標註(index 對齊輸入)。缺欄／空表 → 全 `unverified`(或空 Series)。"""
    if df is None:
        return pd.Series(dtype=object)
    if df.empty:
        return pd.Series([], index=df.index, dtype=object)
    need = ("source", "market", "roc_year", "season")
    if any(c not in df.columns for c in need):
        return pd.Series(BASIS_UNVERIFIED, index=df.index, dtype=object)
    parts = df["source"].astype("string").str.extract(_SOURCE_RE)
    parts.columns = ["m", "y", "s"]
    y = pd.to_numeric(parts["y"], errors="coerce")
    s = pd.to_numeric(parts["s"], errors="coerce")
    ok = (
        parts["m"].notna()
        & (parts["m"] == df["market"].astype("string"))
        & (y == pd.to_numeric(df["roc_year"], errors="coerce"))
        & (s == pd.to_numeric(df["season"], errors="coerce"))
    ).fillna(False).astype(bool)
    return pd.Series(np.where(ok.to_numpy(), BASIS_YTD, BASIS_UNVERIFIED),
                     index=df.index, dtype=object)


def single_quarter_candidates(all_quarters: pd.DataFrame) -> pd.DataFrame:
    """全季 long-form → 單季候選欄(每列一檔一季;只含候選欄,不改輸入、不進篩選)。

    回欄:stock_id, roc_year, season, basis,
          sq_revenue, sq_gross_profit, sq_op_income, sq_net_income(單季金額),
          sq_gross_margin, sq_op_margin, sq_net_margin(單季金額相除;非差分比率),
          sq_eps(僅 Q1 = 累計 EPS;Q2–Q4 一律 NaN)。
    季別不在 1..4、roc_year/season 非數值、鍵重複 → ValueError(fail loud)。
    """
    cols = [*_KEY, "basis", *(f"sq_{c}" for c in _FLOW_COLS),
            "sq_gross_margin", "sq_op_margin", "sq_net_margin", "sq_eps"]
    if all_quarters is None or all_quarters.empty:
        return pd.DataFrame(columns=cols)
    missing = [c for c in (*_KEY, *_FLOW_COLS, "eps") if c not in all_quarters.columns]
    if missing:
        raise ValueError(f"single_quarter_candidates 缺必備欄:{missing}")
    df = all_quarters.copy()
    df["stock_id"] = df["stock_id"].astype(str).str.strip()
    season = pd.to_numeric(df["season"], errors="coerce")
    year = pd.to_numeric(df["roc_year"], errors="coerce")
    if not season.isin([1, 2, 3, 4]).all():
        raise ValueError("single_quarter_candidates season 須為 1..4")
    if year.isna().any():
        raise ValueError("single_quarter_candidates roc_year 有缺值／非數值")
    df["season"], df["roc_year"] = season.astype(int), year.astype(int)
    if df.duplicated(subset=_KEY).any():
        raise ValueError("single_quarter_candidates 鍵 (stock_id, roc_year, season) 有重複")

    basis = ytd_basis(df)
    ok = (basis == BASIS_YTD).to_numpy()
    cum = df[list(_FLOW_COLS)].apply(pd.to_numeric, errors="coerce")
    cum = cum.where(pd.Series(ok, index=df.index), np.nan)   # 未核口徑 → 不參與(N/A)

    prev = df[_KEY].copy()
    prev["season"] = prev["season"] + 1                       # 把本列接成「下一季的前季」
    prev_cum = cum.copy()
    prev_cum.columns = [f"prev_{c}" for c in _FLOW_COLS]
    prev = pd.concat([prev, prev_cum], axis=1)
    prev = prev[prev["season"] <= 4]                          # 不跨年
    merged = df[_KEY].merge(prev, on=_KEY, how="left")
    merged.index = df.index

    out = df[_KEY].copy()
    out["basis"] = basis
    is_q1 = (df["season"] == 1).to_numpy()
    for c in _FLOW_COLS:
        sq = np.where(is_q1, cum[c].to_numpy(), cum[c].to_numpy() - merged[f"prev_{c}"].to_numpy())
        out[f"sq_{c}"] = sq
    # 單季營收 ≤ 0 → 口徑斷層或不可算:三金額與三率皆 N/A(不補 0)
    bad = ~(out["sq_revenue"] > 0)
    for c in _FLOW_COLS:
        out.loc[bad, f"sq_{c}"] = np.nan
    rev = out["sq_revenue"]
    out["sq_gross_margin"] = out["sq_gross_profit"] / rev
    out["sq_op_margin"] = out["sq_op_income"] / rev
    out["sq_net_margin"] = out["sq_net_income"] / rev
    eps = pd.to_numeric(df["eps"], errors="coerce").to_numpy()
    out["sq_eps"] = np.where(is_q1 & ok, eps, np.nan)
    return out[cols].reset_index(drop=True)

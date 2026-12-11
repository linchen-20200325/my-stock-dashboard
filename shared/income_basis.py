"""shared/income_basis.py — 季財報快照損益欄「口徑」逐列標註(L0,純函式;Q39／PQ-C4-2)。

快照損益欄(revenue / gross_profit / op_income / net_income / eps)為**年初至今累計**(MOPS t163sb04;AUD-C4 查證)。
`ytd_basis(df)` 逐列回 `ytd_cumulative`／`unverified`:僅在列上自帶 `source` 標記
`MOPS:t163sb04:{market}:Y{roc_year}S{season:02d}` 與 market／roc_year／season 逐一相符時才標累計;
其餘一律 `unverified`(不硬標;**不得以相鄰季比例推定**)。幣別／合併口徑快照內無欄位可核＝NV。
⚠️ **`ytd_cumulative` ＝「來源標記與列欄位自洽」，不是對該列為累計的獨立證明**（標記為來源自述；
「MOPS t163sb04 損益欄為累計」之結論來自 AUD-C4 的查證，與本標註並列、不由本函式驗證）。
與 Q39「逐列確證」的關係:未能獨立證明者不得標確證——本標註只用於「不硬標」的反向防線
(標記不符一律 `unverified`);下游不得把 `ytd_cumulative` 當作驗證結論引用。
放 L0 供 scripts(L1)匯出與 L2 初篩共用(L1 不得 import L2)。零 I/O、不 log。
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

BASIS_YTD = "ytd_cumulative"
BASIS_UNVERIFIED = "unverified"

_SOURCE_RE = re.compile(r"^MOPS:t163sb04:(sii|otc):Y(\d+)S(\d{2})$")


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

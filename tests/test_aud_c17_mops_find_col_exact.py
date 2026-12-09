"""AUD-C17：`mops_bulk_fetcher._find_col` 先精確、後子字串（且後備排除「繼續營業單位」子項前綴）。

缺陷：MOPS 損益表同表含「繼續營業單位本期淨利（淨損）」（子項）與「本期淨利（淨損）」（合計）；舊版純子字串比對
讓 key「本期淨利（淨損）」先命中子項欄 → NI 取錯欄（與 EPS 正負號相反，BACKLOG AUD-C17：138 列／86 檔）。
欄名僅用 repo 內已有證據（BACKLOG AUD-C17、tests/test_mops_bulk_fetcher.py fixture、data_loader.py:1413 清單）；
未臆造其他 MOPS 欄名。本 PR **不重抓快照、不提交 data_cache**（屬另列 Gate）。
"""
from __future__ import annotations

from io import StringIO

import pandas as pd
import pytest

import src.data.stock.mops_bulk_fetcher as M

_SUB = "繼續營業單位本期淨利（淨損）"
_TOT = "本期淨利（淨損）"
_EPS = "基本每股盈餘（元）"


def _legacy_find_col(cols, keys):
    """修前實作（逐字）：純子字串、依 keys 優先序。負控用。"""
    for key in keys:
        for c in cols:
            if key in c:
                return c
    return None


NI_KEYS = M._IS_FIELD_MAP["net_income"]
EPS_KEYS = M._IS_FIELD_MAP["eps"]


def test_正控_同表含子項與合計_取合計():
    cols = ["公司代號", "營業收入", _SUB, _TOT, _EPS]
    assert M._find_col(cols, NI_KEYS) == _TOT


def test_負控_舊實作在同輸入取到子項欄():
    cols = ["公司代號", "營業收入", _SUB, _TOT, _EPS]
    assert _legacy_find_col(cols, NI_KEYS) == _SUB          # 缺陷重現
    assert M._find_col(cols, NI_KEYS) != _legacy_find_col(cols, NI_KEYS)


def test_欄序相反也取合計():
    assert M._find_col([_TOT, _SUB], NI_KEYS) == _TOT


def test_EPS_同理_精確優先():
    cols = ["公司代號", "稀釋每股盈餘", _EPS]
    assert M._find_col(cols, EPS_KEYS) == _EPS
    assert M._find_col(["基本每股盈餘（元）（重編）", _EPS], EPS_KEYS) == _EPS   # 精確勝過較早的子字串欄


def test_全形半形括號與空白正規化後相等():
    assert M._find_col(["本期淨利(淨損)"], [_TOT]) == "本期淨利(淨損)"
    assert M._find_col(["本期 淨利（淨損）"], [_TOT]) == "本期 淨利（淨損）"


def test_無精確欄時後備行為不變_子字串仍可命中():
    assert M._find_col(["公司代號", "本期淨利（淨損）合計"], NI_KEYS) == "本期淨利（淨損）合計"
    assert M._find_col(["稅後淨利"], NI_KEYS) == "稅後淨利"
    assert M._find_col(["公司代號", "公司 代號"], ["公司代號", "公司 代號", "代號"]) == "公司代號"


def test_後備排除繼續營業單位子項_合計缺席時回None不取子項():
    assert M._find_col([_SUB], NI_KEYS) is None              # 寧可缺欄（NA）也不取錯欄
    assert _legacy_find_col([_SUB], NI_KEYS) == _SUB         # 舊實作會取子項


def test_key明確要子項時照常命中():
    assert M._find_col(["公司代號", _SUB], ["繼續營業單位本期淨利"]) == _SUB


@pytest.mark.parametrize("cols,keys", [([], ["x"]), (["a", "b"], ["z"]), (["a"], [])])
def test_找不到回None_不臆值(cols, keys):
    assert M._find_col(cols, keys) is None


def test_端到端_解析彙總表_NI取合計欄():
    html = f"""<table><tr><th>公司代號</th><th>公司名稱</th><th>營業收入</th><th>{_SUB}</th><th>{_TOT}</th><th>{_EPS}</th></tr>
<tr><td>2330</td><td>X</td><td>1,000</td><td>-50</td><td>30</td><td>1.5</td></tr></table>"""
    df = M._parse_mops_aggregate(html, M._IS_FIELD_MAP)
    row = df.iloc[0]
    assert row["net_income"] == 30 and row["eps"] == 1.5     # 修前 net_income 會是 -50（與 EPS 正負號相反）

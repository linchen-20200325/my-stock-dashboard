# -*- coding: utf-8 -*-
"""STK-CI-SUNDAY-FIX 七天守衛：查詢頁測試夾具的「最新一根」日期不得隨執行當天（星期幾）而壞掉。

背景：`test_ui2_finmind_local_event_lookup.py`／`test_ui2_m2_lookup_integration.py` 的夾具原本以 `_today() - 1 日`
當「最新一根」。台北週日時那是週六；產品的預期最新交易日（`shared.staleness.expected_latest_trading_day`）是週五，
`staleness_days` ＝ -1（負值）→ 產品依既有設計輸出「新鮮度未知 → 無法判定」，斷言（資料正常／正向 chip）全紅。
產品行為正確，錯在夾具造了週末 K 棒。

本檔把 `_today` 固定在連續七天（週一～週日，各一個真實日期），不依賴機器時鐘，驗證：
  (1) 兩檔夾具實際產生的最新一根日期「不是週末、不晚於昨天」；
  (2) 它距產品預期最新交易日的 staleness 不為負、且 ≤ STALE_DAYS_DAILY（仍是新鮮）；
  (3) 「仍新鮮（today-2）」「過期（today-40）」兩個語意在七天下都不翻轉；
  (4) 負控：舊算式 `today-1` 在週日／週一會被同一個違規判定抓到（證明守衛有牙齒；不真的改回舊檔）。
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest

import tests.test_ui2_finmind_local_event_lookup as fm_mod
import tests.test_ui2_m2_lookup_integration as m2_mod
from shared.staleness import STALE_DAYS_DAILY, expected_latest_trading_day, staleness_days

# 連續七天，涵蓋週一～週日（2026-12-07 為週一）。固定日期，不看機器時鐘。
SEVEN_DAYS = [date(2026, 12, 7) + timedelta(days=i) for i in range(7)]
SEVEN_IDS = [f"{d.isoformat()}-{d.strftime('%a')}" for d in SEVEN_DAYS]
assert sorted(d.weekday() for d in SEVEN_DAYS) == list(range(7))   # 模組載入期自檢：確實是週一到週日各一


def _violations(last: date, today: date) -> list[str]:
    """夾具「最新一根」日期的違規清單；空＝合格。"""
    out: list[str] = []
    if last.weekday() >= 5:
        out.append("last_bar_is_weekend")
    if last > today - timedelta(days=1):
        out.append("last_bar_later_than_yesterday")
    days = staleness_days(last, today=today)
    if days is None or days < 0:
        out.append("staleness_negative_or_unknown")
    elif days > STALE_DAYS_DAILY:
        out.append("not_fresh")
    return out


@pytest.fixture
def frozen(request, monkeypatch):
    today: date = request.param
    monkeypatch.setattr(fm_mod, "_today", lambda: today)
    monkeypatch.setattr(m2_mod, "_today", lambda: today)
    return today


@pytest.mark.parametrize("frozen", SEVEN_DAYS, ids=SEVEN_IDS, indirect=True)
def test_fixture_last_bar_is_valid_for_every_weekday(frozen):
    today = frozen
    # 兩檔的 helper 本身
    assert fm_mod._last_bar_day() == m2_mod._last_bar_day()
    # 兩檔實際產生資料的夾具（不是只測 helper）
    csv_last = m2_mod._csv().decode("utf-8").strip().splitlines()[-1].split(",")[1]
    fm_last = fm_mod._rows(30)[-1]["date"]
    assert csv_last == fm_last == m2_mod._last_bar_day().isoformat()
    last = date.fromisoformat(csv_last)
    assert _violations(last, today) == [], (today, today.strftime("%a"), last)


@pytest.mark.parametrize("frozen", SEVEN_DAYS, ids=SEVEN_IDS, indirect=True)
def test_still_fresh_and_expired_fixtures_do_not_flip_on_any_weekday(frozen):
    today = frozen
    fresh_end = today - timedelta(days=2)          # m2 檔「仍新鮮」夾具（test_query_iso_date_and_loaded_chip_positive）
    expired_end = today - timedelta(days=40)       # m2 檔「過期」夾具（test_stale_data_is_warning_not_ok）
    fresh = staleness_days(fresh_end, today=today)
    expired = staleness_days(expired_end, today=today)
    assert fresh is not None and 0 <= fresh <= STALE_DAYS_DAILY, (today.strftime("%a"), fresh)
    assert expired is not None and expired > STALE_DAYS_DAILY, (today.strftime("%a"), expired)


def test_default_end_of_csv_fixture_follows_the_patched_today(monkeypatch):
    """`_csv()` 預設 end 走 helper 的是被 patch 的 `_today`（週日→週五、週一→週五），不是機器時鐘。"""
    monkeypatch.setattr(m2_mod, "_today", lambda: date(2026, 12, 13))     # 週日
    assert m2_mod._last_bar_day() == date(2026, 12, 11)                   # 週五
    monkeypatch.setattr(m2_mod, "_today", lambda: date(2026, 12, 7))      # 週一
    assert m2_mod._last_bar_day() == date(2026, 12, 4)                    # 前週五


# ── 負控：舊算式必須被同一個違規判定抓到（不改回任何檔案，只直接呼叫舊算式）──
@pytest.mark.parametrize("today,expect", [
    (date(2026, 12, 13), {"last_bar_is_weekend", "staleness_negative_or_unknown"}),   # 週日：昨天＝週六、staleness＝-1
    (date(2026, 12, 7), {"last_bar_is_weekend"}),                                     # 週一：昨天＝週日
], ids=["sunday", "monday"])
def test_negative_control_old_today_minus_1_formula_is_caught(today, expect):
    old_last = today - timedelta(days=1)
    got = set(_violations(old_last, today))
    assert expect <= got, (today.strftime("%a"), got)
    # 新算式在同一天則乾淨
    assert _violations(expected_latest_trading_day(today=today - timedelta(days=1)), today) == []


@pytest.mark.parametrize("today", [date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 12)],
                         ids=["tue", "wed", "thu", "fri", "sat"])
def test_old_formula_was_only_wrong_on_sunday_and_monday(today):
    """範圍說明：週二～週六舊算式本來就沒事（昨天是平日）；問題只出現在週日／週一 → 守衛的負控只需涵蓋這兩天。"""
    assert _violations(today - timedelta(days=1), today) == []

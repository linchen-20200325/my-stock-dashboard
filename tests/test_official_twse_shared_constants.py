"""tests/test_official_twse_shared_constants.py — L0 `shared/official_twse_cache_constants.py`（台北時區）與既有三檔同值副本的「等值＋不漂移」測試。

producer／fact service／store 現各自有一份同值常數（受既有 import 形狀鎖拘束，尚不能改引用 shared；見 shared 檔頭說明）。
本檔釘住：shared 的值＝各副本的值；shared 是零依賴純常數；改 shared 的值，等值探針必須轉紅。
"""
from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import shared.official_twse_cache_constants as shared_const
import src.data.stock.official_cache_store as store
import src.services.official_twse_cache_fact_service as fact
import src.services.official_market_day_service as market_day
import src.services.official_pmi_cache_fact_service as pmi_fact
import src.services.official_pmi_cache_producer as pmi_producer
import src.services.official_twse_cache_producer as producer
from tests._official_twse_testkit import drop_mutant, load_mutant

ROOT = Path(__file__).resolve().parent.parent
SHARED_REL = "shared/official_twse_cache_constants.py"


class TestSharedValuesEqualTheExistingCopies:
    def test_the_offset_and_timezone(self):
        assert shared_const.TAIPEI_UTC_OFFSET_HOURS == 8 == producer.TAIPEI_UTC_OFFSET_HOURS
        assert shared_const.TAIPEI_TZ == timezone(timedelta(hours=8))
        assert shared_const.TAIPEI_TZ.utcoffset(None) == producer._TAIPEI_TZ.utcoffset(None) == fact._TAIPEI_TZ.utcoffset(None) == timedelta(hours=8)
        assert shared_const.TAIPEI_TZ == producer._TAIPEI_TZ == fact._TAIPEI_TZ

    def test_the_same_instant_lands_on_the_same_taipei_day_in_all_three(self):
        instant = datetime(2030, 3, 5, 16, 0, tzinfo=timezone.utc)
        days = {instant.astimezone(tz).date().isoformat() for tz in (shared_const.TAIPEI_TZ, producer._TAIPEI_TZ, fact._TAIPEI_TZ)}
        assert days == {"2030-03-06"}

    def test_the_other_copies_keep_their_values_for_the_record(self):
        assert producer.PUBLISH_AFTER_TAIPEI_HOUR == 17 and producer.FIRST_WEEKEND_WEEKDAY == 5 and store.LEDGER_MAX_ENTRIES == 30


# 範圍外三份台北偏移副本（受各自 import 形狀鎖／守衛拘束，本檔只讀、不改它們）：以等值測試釘住，不讓它們與 shared 悄悄漂移。
_OUT_OF_SCOPE_COPIES = {"official_market_day_service": market_day, "official_pmi_cache_fact_service": pmi_fact,
                        "official_pmi_cache_producer": pmi_producer}
_BOUNDARY_INSTANTS = (datetime(2030, 3, 5, 15, 59, 59, tzinfo=timezone.utc), datetime(2030, 3, 5, 16, 0, 0, tzinfo=timezone.utc),
                      datetime(2030, 12, 31, 15, 59, 59, tzinfo=timezone.utc), datetime(2030, 12, 31, 16, 0, 0, tzinfo=timezone.utc))


class TestOutOfScopeCopiesStayEqualToShared:
    @pytest.mark.parametrize("name", sorted(_OUT_OF_SCOPE_COPIES))
    def test_the_offset_hours_and_utcoffset_equal_shared(self, name):
        mod = _OUT_OF_SCOPE_COPIES[name]
        assert mod.TAIPEI_UTC_OFFSET_HOURS == shared_const.TAIPEI_UTC_OFFSET_HOURS == 8
        assert mod._TAIPEI_TZ.utcoffset(None) == shared_const.TAIPEI_TZ.utcoffset(None) == timedelta(hours=8)
        assert mod._TAIPEI_TZ == shared_const.TAIPEI_TZ

    @pytest.mark.parametrize("name", sorted(_OUT_OF_SCOPE_COPIES))
    def test_the_same_utc_instant_lands_on_the_same_taipei_day_including_the_1600_boundary(self, name):
        mod = _OUT_OF_SCOPE_COPIES[name]
        for instant in _BOUNDARY_INSTANTS:
            assert instant.astimezone(mod._TAIPEI_TZ).date() == instant.astimezone(shared_const.TAIPEI_TZ).date(), (name, instant)
        # 日界本身：15:59:59 仍是前一個台北日，16:00:00 起算下一個台北日
        before, after = _BOUNDARY_INSTANTS[0], _BOUNDARY_INSTANTS[1]
        assert before.astimezone(mod._TAIPEI_TZ).date().isoformat() == "2030-03-05"
        assert after.astimezone(mod._TAIPEI_TZ).date().isoformat() == "2030-03-06"

    def test_the_three_copies_agree_with_each_other(self):
        offsets = {m._TAIPEI_TZ.utcoffset(None) for m in _OUT_OF_SCOPE_COPIES.values()}
        assert offsets == {shared_const.TAIPEI_TZ.utcoffset(None)}


class TestSharedFileIsAPureConstantsModule:
    def test_imports_only_datetime_and_future(self):
        tree = ast.parse((ROOT / SHARED_REL).read_text(encoding="utf-8"))
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import)
                                                                                      for a in n.names}
        assert mods == {"__future__", "datetime"}

    def test_no_function_or_class_definitions_and_no_calls_beyond_the_timezone(self):
        tree = ast.parse((ROOT / SHARED_REL).read_text(encoding="utf-8"))
        assert not [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))]
        calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert calls == {"timezone", "timedelta"}


class TestChangingASharedValueTurnsTheEquivalenceProbeRed:
    @pytest.mark.parametrize("label,old,new", [("offset_8_to_9", "TAIPEI_UTC_OFFSET_HOURS = 8", "TAIPEI_UTC_OFFSET_HOURS = 9")])
    def test_a_mutated_value_is_detected(self, label, old, new):
        name = f"shared_const_mutant_{label}"
        mod = load_mutant(SHARED_REL, old, new, name=name)
        try:
            assert (mod.TAIPEI_UTC_OFFSET_HOURS == producer.TAIPEI_UTC_OFFSET_HOURS
                    and mod.TAIPEI_TZ.utcoffset(None) == producer._TAIPEI_TZ.utcoffset(None)) is False
        finally:
            drop_mutant(name)

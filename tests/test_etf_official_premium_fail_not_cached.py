"""T12-f：`fetch_etf_official_premium` 暫時性失敗不得被 st.cache_data 凍成 15 分鐘（§1.A-3 (a)(b)）。

暫時性失敗（代理＋直連皆失敗／HTTP≠200／例外／回應結構非預期）→ 回 None 但不入快取，冷卻期內不重打上游、
冷卻過後重試；確定性無值（非台股代號／未設代理／無此代號／無可用值）照舊快取 None。
"""
from __future__ import annotations

import pytest

import src.data.etf.etf_fetch as ef
import src.data.proxy.proxy_helper as ph

_BLOCKS = [{'msgArray': [{'a': '0050', 'b': '元大台灣50', 'e': '109.45', 'f': '109.58',
                          'g': '-0.12', 'i': '20261211', 'j': '13:30:00'}]}, {}]
_GOOD = {'a1': _BLOCKS}


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setattr(ph, 'get_proxy_config', lambda: {'http': 'x', 'https': 'x'})
    ef.fetch_etf_official_premium.clear()
    yield
    ef.fetch_etf_official_premium.clear()


class _Upstream:
    """第一個值＝初始回應；`.heal()` 後改回第二個值。一次 fetch 會對代理＋直連各打一次，故不以呼叫序號切換。"""

    def __init__(self, seq):
        self.seq, self.i, self.calls = list(seq), 0, 0

    def heal(self):
        self.i = min(self.i + 1, len(self.seq) - 1)

    def __call__(self, *a, **k):
        self.calls += 1
        v = self.seq[self.i]
        if isinstance(v, Exception):
            raise v
        return v


def _expire_cooldown(monkeypatch):
    monkeypatch.setattr(ef._etf_official_premium_fail_cooldown, 'seconds', 0.0)
    monkeypatch.setattr(ef._etf_official_premium_absent_cooldown, 'seconds', 0.0)


@pytest.mark.parametrize('bad', [
    (None, 403),                          # HTTP≠200
    ConnectionError('boom'),              # 例外（代理＋直連皆拋）
    ({'a1': 'not-a-list'}, 200),          # 回應結構非預期
])
def test_transient_failure_not_cached_and_retried_after_cooldown(monkeypatch, bad):
    up = _Upstream([bad, (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    n1 = up.calls
    # 冷卻期內：不重打上游（§1.A-3 (b)），仍回 None（失敗旗標照帶＝仍 None，不被說成有值）
    assert ef.fetch_etf_official_premium('0050.TW') is None
    assert up.calls == n1
    # 冷卻過後：重試並取得值（舊行為＝15 分鐘內一律回快取的 None）
    up.heal()
    _expire_cooldown(monkeypatch)
    out = ef.fetch_etf_official_premium('0050.TW')
    assert out is not None and out['premium_pct'] == pytest.approx(-0.12)
    assert up.calls > n1


def test_success_is_cached(monkeypatch):
    up = _Upstream([(_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW')['source'] == 'TWSE-MIS:all_etf'
    n = up.calls
    _expire_cooldown(monkeypatch)
    assert ef.fetch_etf_official_premium('0050.TW') is not None
    assert up.calls == n


import datetime as _dtm

_SAT = _dtm.date(2026, 12, 12)   # 台北週六（合法非交易日，純日期可證）
_MON = _dtm.date(2026, 12, 14)   # 台北週一

_BLANK_ROW = {'a1': [{'msgArray': [{'a': '0050', 'e': '', 'f': '', 'g': '', 'i': '', 'j': ''}]}]}
_PARTIAL_ROW = {'a1': [{'msgArray': [{'a': '0050', 'e': '', 'f': '109.58', 'g': '', 'i': '20261211', 'j': '13:30:00'}]}]}


def _heal_case(monkeypatch, bad, today, expect_cached: bool):
    """第一次回 bad，之後（heal）回完整可用資料；冷卻過期後再呼叫：
    expect_cached → 仍回 None 且不重打上游；否則 → 取到值（證明沒被凍結）。"""
    monkeypatch.setattr(ef, '_tw_today_for_mis', lambda: today)
    up = _Upstream([(bad, 200), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    n = up.calls
    up.heal()
    _expire_cooldown(monkeypatch)
    out = ef.fetch_etf_official_premium('0050.TW')
    if expect_cached:
        assert out is None and up.calls == n
    else:
        assert out is not None and out['premium_pct'] == pytest.approx(-0.12) and up.calls > n


def test_ticker_absent_from_blocks_not_cached_without_completeness_evidence(monkeypatch):
    """GPT 04:15Z：找不到代號≠確定性無值（來源無回應完整性標記）→ 不入快取、冷卻後重試。"""
    other = {'a1': [{'msgArray': [{'a': '0051', 'e': '1', 'f': '1', 'g': '0', 'i': '20261211'}]}, {}]}
    _heal_case(monkeypatch, other, _MON, expect_cached=False)


def test_empty_array_not_cached(monkeypatch):
    _heal_case(monkeypatch, {'a1': []}, _MON, expect_cached=False)


def test_partial_fields_weekday_not_cached(monkeypatch):
    _heal_case(monkeypatch, _PARTIAL_ROW, _MON, expect_cached=False)


def test_blank_row_weekday_not_cached(monkeypatch):
    _heal_case(monkeypatch, _BLANK_ROW, _MON, expect_cached=False)


def test_blank_row_on_taipei_weekend_is_deterministic_cached_none(monkeypatch):
    """合法市場狀態證據（台北週末＝非交易日）＋來源有此代號的列但無值 → 確定性無值，照舊快取。"""
    _heal_case(monkeypatch, _BLANK_ROW, _SAT, expect_cached=True)


def test_absent_ticker_on_weekend_still_not_cached(monkeypatch):
    """週末只證明「非交易日」，不證明回應完整；找不到代號仍不推定確定性無值。"""
    _heal_case(monkeypatch, {'a1': [{'msgArray': []}]}, _SAT, expect_cached=False)


def test_no_proxy_and_non_tw_code_are_cached_none(monkeypatch):
    up = _Upstream([(_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('SPY') is None
    monkeypatch.setattr(ph, 'get_proxy_config', lambda: None)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    assert up.calls == 0


def test_clear_clears_both_layers(monkeypatch):
    up = _Upstream([(None, 403), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    up.heal()
    ef.fetch_etf_official_premium.clear()          # 冷卻紀錄一併清除 → 立即可重試
    assert ef.fetch_etf_official_premium('0050.TW') is not None


# ── O1 S1（M3）：回應結構合法但列內容導致解析中途拋例外 → 暫時性失敗，不入快取 ────────
def test_parse_exception_in_row_scan_is_transient_not_cached(monkeypatch):
    bad = {'a1': [{'msgArray': [123, None]}]}      # `_m.get` 對 int 拋 AttributeError（落在解析 except 分支）
    up = _Upstream([(bad, 200), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    n1 = up.calls
    assert ef.fetch_etf_official_premium('0050.TW') is None      # 冷卻內不重打
    assert up.calls == n1
    up.heal()
    _expire_cooldown(monkeypatch)
    out = ef.fetch_etf_official_premium('0050.TW')                # 若被快取成 None，這裡會是 None
    assert out is not None and out['premium_pct'] == pytest.approx(-0.12)


# ── O1 N1（M5）：成功須呼叫 success() 記帳（世代遞增＋清失敗紀錄）────────────────
def test_success_accounting_advances_generation_and_clears_failure_record(monkeypatch):
    cd = ef._etf_official_premium_fail_cooldown
    key = ('0050.TW', '6')
    up = _Upstream([(None, 403), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None        # 失敗：記錄冷卻
    assert cd.begin(key)[0] is not ef._FC_NO_HIT                   # 冷卻內有命中
    up.heal()
    _expire_cooldown(monkeypatch)
    gen_before = cd.begin(key)[1]
    assert ef.fetch_etf_official_premium('0050.TW') is not None    # 成功 → success(key)
    gen_after = cd.begin(key)[1]
    assert gen_after != gen_before                                  # 世代遞增（防競態的成功記帳）
    monkeypatch.undo()                                              # 還原 seconds，確認失敗紀錄已被清除
    assert cd.begin(key)[0] is ef._FC_NO_HIT


# ── O1 S1：`_tw_today_for_mis` 真函式（只 patch shared.macro_compute.tw_now）──────────
_TPE = _dtm.timezone(_dtm.timedelta(hours=8))


@pytest.mark.parametrize('now, weekend', [
    (_dtm.datetime(2026, 12, 12, 1, 0, tzinfo=_TPE), True),      # 台北週六 01:00（＝UTC 週五 17:00）
    (_dtm.datetime(2026, 12, 11, 23, 59, tzinfo=_TPE), False),   # 台北週五 23:59
    (_dtm.datetime(2026, 12, 13, 23, 59, tzinfo=_TPE), True),    # 台北週日 23:59
    (_dtm.datetime(2026, 12, 14, 0, 0, tzinfo=_TPE), False),     # 台北週一 00:00
])
def test_tw_today_for_mis_real_function_uses_taipei_date(monkeypatch, now, weekend):
    import shared.macro_compute as mc
    monkeypatch.setattr(mc, 'tw_now', lambda: now)
    assert (ef._tw_today_for_mis().weekday() >= 5) is weekend
    assert ef._tw_today_for_mis() == now.date()


def test_weekend_cache_decision_end_to_end_with_real_helper(monkeypatch):
    """真 helper：台北週六 01:00（UTC 仍是週五）→ 有列無值走確定性快取；台北週一 00:00 → 不快取。"""
    import shared.macro_compute as mc
    for now, cached in ((_dtm.datetime(2026, 12, 12, 1, 0, tzinfo=_TPE), True),     # 週六
                        (_dtm.datetime(2026, 12, 13, 23, 59, tzinfo=_TPE), True),   # 週日
                        (_dtm.datetime(2026, 12, 11, 23, 59, tzinfo=_TPE), False),  # 週五（不得當週末）
                        (_dtm.datetime(2026, 12, 14, 0, 0, tzinfo=_TPE), False)):   # 週一
        ef.fetch_etf_official_premium.clear()
        monkeypatch.setattr(mc, 'tw_now', lambda _n=now: _n)
        up = _Upstream([(_BLANK_ROW, 200), (_GOOD, 200)])
        monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
        assert ef.fetch_etf_official_premium('0050.TW') is None
        n = up.calls
        up.heal()
        _expire_cooldown(monkeypatch)
        out = ef.fetch_etf_official_premium('0050.TW')
        assert (out is None and up.calls == n) if cached else (out is not None and up.calls > n)


# ── D1／O1 SHOULD：UTC／台北週界（只 patch shared.macro_compute.tw_now）──────────────
_UTC = _dtm.timezone.utc


@pytest.mark.parametrize('now, weekend', [
    (_dtm.datetime(2026, 12, 11, 16, 0, tzinfo=_UTC), True),     # UTC 週五 16:00＝台北週六 00:00
    (_dtm.datetime(2026, 12, 11, 16, 30, tzinfo=_UTC), True),    # UTC 週五 16:30＝台北週六 00:30
    (_dtm.datetime(2026, 12, 11, 15, 59, tzinfo=_UTC), False),   # UTC 週五 15:59＝台北週五 23:59
    (_dtm.datetime(2026, 12, 13, 16, 30, tzinfo=_UTC), False),   # UTC 週日 16:30＝台北週一 00:30
    (_dtm.datetime(2026, 12, 13, 15, 59, tzinfo=_UTC), True),    # UTC 週日 15:59＝台北週日 23:59
])
def test_tw_today_for_mis_utc_edges(monkeypatch, now, weekend):
    import shared.macro_compute as mc
    # tw_now 回台北 aware：把 UTC 時刻換成台北時區（與真實 tw_now 同語意）
    monkeypatch.setattr(mc, 'tw_now', lambda: now.astimezone(_TPE))
    assert (ef._tw_today_for_mis().weekday() >= 5) is weekend


@pytest.mark.parametrize('now', [_dtm.datetime(2026, 12, 11, 16, 30, tzinfo=_UTC),
                                 _dtm.datetime(2026, 12, 13, 15, 59, tzinfo=_UTC)])
def test_weekend_blank_row_cached_via_utc_edge_real_helper(monkeypatch, now):
    import shared.macro_compute as mc
    monkeypatch.setattr(mc, 'tw_now', lambda: now.astimezone(_TPE))
    up = _Upstream([(_BLANK_ROW, 200), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    n = up.calls
    up.heal()
    _expire_cooldown(monkeypatch)
    assert ef.fetch_etf_official_premium('0050.TW') is None and up.calls == n


# ── D1 NIT1：週末但「部分欄位／缺鍵」→ 暫時性（只有結構完整而值皆空才是確定性無值）──────
@pytest.mark.parametrize('bad', [
    _PARTIAL_ROW,                                                                   # f 有值、其餘空
    {'a1': [{'msgArray': [{'a': '0050', 'e': '', 'f': '', 'g': ''}]}]},             # 缺 i 鍵
    {'a1': [{'msgArray': [{'a': '0050'}]}]},                                        # 只有代號
])
def test_weekend_partial_or_missing_keys_not_deterministic(monkeypatch, bad):
    _heal_case(monkeypatch, bad, _SAT, expect_cached=False)


# ── D1 NIT2：找不到代號冷卻 900s（TTL_15MIN 量級），其餘暫時性 180s ─────────────────
def _fake_clock(monkeypatch):
    import types
    import shared.fail_cooldown as fc
    clock = {'t': 1000.0}
    monkeypatch.setattr(fc, 'time', types.SimpleNamespace(monotonic=lambda: clock['t']))
    return clock


def test_cooldown_lengths_absent_900_vs_transient_180():
    assert ef._etf_official_premium_absent_cooldown.seconds == float(ef.TTL_15MIN) == 900.0
    assert ef._etf_official_premium_fail_cooldown.seconds == 180.0


def test_absent_ticker_cooldown_is_900s(monkeypatch):
    clock = _fake_clock(monkeypatch)
    monkeypatch.setattr(ef, '_tw_today_for_mis', lambda: _MON)
    up = _Upstream([({'a1': [{'msgArray': []}]}, 200), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    n = up.calls
    up.heal()
    clock['t'] += 300                                   # 300s：仍在 900s 內，不重打（180s 冷卻若誤用會重打）
    assert ef.fetch_etf_official_premium('0050.TW') is None and up.calls == n
    clock['t'] += 601                                   # 901s：過期 → 重試取值
    out = ef.fetch_etf_official_premium('0050.TW')
    assert out is not None and up.calls > n


def test_other_transient_cooldown_stays_180s(monkeypatch):
    clock = _fake_clock(monkeypatch)
    up = _Upstream([(None, 403), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    n = up.calls
    up.heal()
    clock['t'] += 100
    assert ef.fetch_etf_official_premium('0050.TW') is None and up.calls == n   # 180s 內不重打
    clock['t'] += 100                                                            # 200s：過期
    assert ef.fetch_etf_official_premium('0050.TW') is not None and up.calls > n


def test_clear_clears_absent_cooldown_too(monkeypatch):
    monkeypatch.setattr(ef, '_tw_today_for_mis', lambda: _MON)
    up = _Upstream([({'a1': [{'msgArray': []}]}, 200), (_GOOD, 200)])
    monkeypatch.setattr(ef, '_fetch_all_etf_json', up)
    assert ef.fetch_etf_official_premium('0050.TW') is None
    up.heal()
    ef.fetch_etf_official_premium.clear()
    assert ef.fetch_etf_official_premium('0050.TW') is not None

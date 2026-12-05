"""tests/test_official_twse_cache_fact.py — L3 讀取層 `official_twse_cache_fact_service`（本地快取重驗）的行為與突變測試。

零真實網路（autouse socket 全攔）；測試資料全為假造。讀取層**每次都重算 sha256 並重新解析官方原文**：
快取檔被竄改（內容、摘要、資料日、筆數、來源、時間戳）任何一處，都必須判 `invalid`（固定原因碼），**不補值、不用 0、不沿用舊值**。
"""
from __future__ import annotations

import ast
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

import pytest

import src.services.official_twse_cache_fact_service as fact_mod
from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, DATASET_FMTQIK, SCHEMA_FMTQIK_CACHE, URL_FMTQIK_RECORDED,
)
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK
from src.services.official_twse_cache_fact_service import (
    FACT_INVALID, FACT_MISSING, FACT_OK, OfficialCloseFact, get_official_close_fact,
)
from src.services.official_twse_cache_producer import run_fmtqik_cache_update
from tests._official_twse_testkit import (  # noqa: F401  (autouse fixtures)
    DEFAULT_BODY, NOW_UTC, FakeTransport, block_network, body_of, client_fetch, drop_mutant, isolate_default_cache_dir, load_mutant, row,
)

FACT_REL = "src/services/official_twse_cache_fact_service.py"
ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2030, 3, 5)
VERBATIM_BODY = (b'[\r\n  {"Date": "1190304", "TradeVolume": "1000", "TradeValue": "2000", "Transaction": "30", "TAIEX": "40000.50", '
                 b'"Change": "-10.25"},\r\n  {"Date":"1190305","TradeVolume":1000,"TradeValue":2000,"Transaction":30,"TAIEX":40010.70,'
                 b'"Change":10.2}\r\n]\r\n')


def _produce(tmp_path, body: bytes = DEFAULT_BODY):
    r = run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=body)))
    assert r.wrote_cache is True
    return r


def _cache_path(tmp_path) -> Path:
    return tmp_path / CACHE_FILENAME_FMTQIK


def _load(tmp_path) -> dict:
    return json.loads(_cache_path(tmp_path).read_text(encoding="utf-8"))


def _store(tmp_path, data: dict) -> None:
    _cache_path(tmp_path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _body_path(tmp_path) -> Path:
    return tmp_path / BODY_FILENAME_FMTQIK


def _body(tmp_path) -> bytes:
    return _body_path(tmp_path).read_bytes()


def _store_body(tmp_path, raw: bytes) -> None:
    _body_path(tmp_path).write_bytes(raw)


def _read(tmp_path, today: date = TODAY) -> OfficialCloseFact:
    return get_official_close_fact(cache_dir=tmp_path, today=today)


def _consistent(body: bytes, *, as_of: str, n_rows: int, fetched_at: str = "2030-03-05T10:00:00+00:00") -> dict:
    """手工組一份「內部自洽」的中繼檔（sha／長度與 body 相符），用來單獨測某一個欄位的比對。"""
    return {"schema": SCHEMA_FMTQIK_CACHE, "endpoint_id": ENDPOINT_FMTQIK, "source": SOURCE_FMTQIK, "dataset": DATASET_FMTQIK,
            "url": URL_FMTQIK_RECORDED, "fetched_at": fetched_at, "as_of": as_of, "n_rows": n_rows,
            "body_sha256": hashlib.sha256(body).hexdigest(), "body_bytes": len(body), "body_file": BODY_FILENAME_FMTQIK}


def _store_consistent(tmp_path, body: bytes, **kw) -> None:
    """原文檔（原樣位元組）＋自洽的中繼檔，一起寫。"""
    _store_body(tmp_path, body)
    _store(tmp_path, _consistent(body, **kw))


# ═════════════════════ 缺檔／正常 ═════════════════════
class TestMissingAndOk:
    def test_no_cache_file_is_missing_never_a_value(self, tmp_path):
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result, f.ok) == (FACT_MISSING, fact_mod.REASON_CACHE_MISSING, None, False)
        assert (f.source, f.dataset, f.url, f.fetched_at) == (None, None, None, None)

    def test_a_produced_cache_reads_back_ok_with_the_reparsed_rows(self, tmp_path):
        _produce(tmp_path)
        f = _read(tmp_path)
        assert (f.state, f.reason, f.ok) == (FACT_OK, None, True)
        assert f.result.as_of == date(2030, 3, 5) and len(f.result.rows) == 2
        last = f.result.rows[-1]
        assert (last.date, last.taiex_close_points, last.change_points, last.taiex_close_raw_text) == (date(2030, 3, 5), 40010.75, 10.25, "40010.75")
        assert (f.source, f.dataset, f.url, f.fetched_at) == (SOURCE_FMTQIK, DATASET_FMTQIK, URL_FMTQIK_RECORDED, NOW_UTC.isoformat())

    def test_verbatim_body_with_crlf_and_json_numbers_reads_ok(self, tmp_path):
        _produce(tmp_path, VERBATIM_BODY)
        f = _read(tmp_path)
        assert f.ok and f.result.rows[0].taiex_close_raw_text == "40000.50" and f.result.rows[-1].taiex_close_raw_text == "40010.70"

    def test_reading_writes_nothing(self, tmp_path):
        _produce(tmp_path)
        before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
        _read(tmp_path)
        _read(tmp_path)
        assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before

    def test_every_call_reverifies_no_memory_cache(self, tmp_path):
        _produce(tmp_path)
        assert _read(tmp_path).ok
        _store_body(tmp_path, _body(tmp_path).replace(b"40010.75", b"40011.75"))
        assert _read(tmp_path).reason == fact_mod.REASON_SHA256_MISMATCH      # 剛剛還 OK，改檔後立刻不 OK

    def test_the_default_dir_is_used_when_not_injected(self):
        run_fmtqik_cache_update(now=NOW_UTC, fetch=client_fetch(FakeTransport()))
        assert get_official_close_fact(today=TODAY).ok

    def test_today_none_reads_the_clock_through_the_thin_wrapper_only(self, tmp_path, monkeypatch):
        _produce(tmp_path)
        monkeypatch.setattr(fact_mod, "_current_taipei_today", lambda: TODAY)
        assert get_official_close_fact(cache_dir=tmp_path).ok
        monkeypatch.setattr(fact_mod, "_current_taipei_today", lambda: date(2030, 3, 4))   # 時鐘回到 fetched_at 之前
        assert get_official_close_fact(cache_dir=tmp_path).reason == fact_mod.REASON_FETCHED_IN_FUTURE

    @pytest.mark.parametrize("bad", [datetime(2030, 3, 5, 18, 0), "2030-03-05", 20300305, None.__class__])
    def test_today_must_be_a_plain_date(self, tmp_path, bad):
        with pytest.raises(ValueError):
            get_official_close_fact(cache_dir=tmp_path, today=bad)        # type: ignore[arg-type]


# ═════════════════════ 竄改／損壞 → invalid（不補值）═════════════════════
def _swap(data: dict, **kw) -> dict:
    out = dict(data)
    out.update(kw)
    return out


class TestTamperIsInvalid:
    @pytest.mark.parametrize("label,mutate,reason", [
        ("sha_replaced", lambda d: _swap(d, body_sha256="0" * 64), fact_mod.REASON_SHA256_MISMATCH),
        ("sha_uppercased", lambda d: _swap(d, body_sha256=d["body_sha256"].upper()), fact_mod.REASON_SHA256_MISMATCH),
        ("sha_truncated", lambda d: _swap(d, body_sha256=d["body_sha256"][:40]), fact_mod.REASON_SHA256_MISMATCH),
        ("sha_not_a_string", lambda d: _swap(d, body_sha256=123), fact_mod.REASON_BAD_FIELD_TYPE),
        ("body_file_not_a_string", lambda d: _swap(d, body_file=["x"]), fact_mod.REASON_BAD_FIELD_TYPE),
        ("body_file_other_name", lambda d: _swap(d, body_file="other.json"), fact_mod.REASON_BODY_FILE_MISMATCH),
        ("body_file_path_traversal", lambda d: _swap(d, body_file="../twse_fmtqik.body.json"), fact_mod.REASON_BODY_FILE_MISMATCH),
        ("body_file_points_at_the_meta_itself", lambda d: _swap(d, body_file=CACHE_FILENAME_FMTQIK), fact_mod.REASON_BODY_FILE_MISMATCH),
        ("body_bytes_claims_more", lambda d: _swap(d, body_bytes=d["body_bytes"] + 1), fact_mod.REASON_BODY_BYTES_MISMATCH),
        ("body_bytes_claims_zero", lambda d: _swap(d, body_bytes=0), fact_mod.REASON_BODY_BYTES_MISMATCH),
        ("body_bytes_is_a_bool", lambda d: _swap(d, body_bytes=True), fact_mod.REASON_BAD_FIELD_TYPE),
        ("body_bytes_is_a_string", lambda d: _swap(d, body_bytes="10"), fact_mod.REASON_BAD_FIELD_TYPE),
        ("body_text_still_embedded", lambda d: _swap(d, body_text="[]"), fact_mod.REASON_BAD_SCHEMA),
        ("old_schema_v1_with_embedded_body", lambda d: {**{k: v for k, v in d.items() if k not in ("body_bytes", "body_file")},
                                                       "schema": "official-twse-fmtqik-cache/1", "body_text": "[]"}, fact_mod.REASON_BAD_SCHEMA),
        ("schema_changed", lambda d: _swap(d, schema="other/9"), fact_mod.REASON_SCHEMA_MISMATCH),
        ("endpoint_changed", lambda d: _swap(d, endpoint_id="mi_5mins_hist"), fact_mod.REASON_ENDPOINT_MISMATCH),
        ("source_changed", lambda d: _swap(d, source="TWSE:openapi/other"), fact_mod.REASON_SOURCE_MISMATCH),
        ("dataset_changed", lambda d: _swap(d, dataset="data.gov.tw:dataset:11755"), fact_mod.REASON_DATASET_MISMATCH),
        ("url_changed", lambda d: _swap(d, url="https://example.invalid/x"), fact_mod.REASON_URL_MISMATCH),
        ("extra_key", lambda d: _swap(d, extra="x"), fact_mod.REASON_BAD_SCHEMA),
        ("missing_key", lambda d: {k: v for k, v in d.items() if k != "as_of"}, fact_mod.REASON_BAD_SCHEMA),
        ("as_of_claims_a_different_day", lambda d: _swap(d, as_of="2030-03-04"), fact_mod.REASON_AS_OF_MISMATCH),
        ("as_of_not_iso", lambda d: _swap(d, as_of="20300305"), fact_mod.REASON_AS_OF_MISMATCH),
        ("n_rows_claims_more", lambda d: _swap(d, n_rows=99), fact_mod.REASON_N_ROWS_MISMATCH),
        ("n_rows_is_a_bool", lambda d: _swap(d, n_rows=True), fact_mod.REASON_BAD_FIELD_TYPE),
        ("n_rows_is_a_string", lambda d: _swap(d, n_rows="2"), fact_mod.REASON_BAD_FIELD_TYPE),
        ("fetched_at_garbage", lambda d: _swap(d, fetched_at="yesterday"), fact_mod.REASON_BAD_FETCHED_AT),
        ("fetched_at_naive", lambda d: _swap(d, fetched_at="2030-03-05T10:00:00"), fact_mod.REASON_BAD_FETCHED_AT),
        ("fetched_at_not_a_string", lambda d: _swap(d, fetched_at=1), fact_mod.REASON_BAD_FIELD_TYPE),
        ("fetched_at_after_today", lambda d: _swap(d, fetched_at="2031-01-01T00:00:00+00:00"), fact_mod.REASON_FETCHED_IN_FUTURE),
    ])
    def test_each_single_field_tamper_is_invalid_with_a_fixed_reason(self, tmp_path, label, mutate, reason):
        _produce(tmp_path)
        _store(tmp_path, mutate(_load(tmp_path)))
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result, f.ok) == (FACT_INVALID, reason, None, False), label
        assert (f.source, f.dataset, f.url, f.fetched_at) == (None, None, None, None)

    def test_a_consistently_forged_body_is_still_caught_by_the_reparse_of_as_of_and_n_rows(self, tmp_path):
        """攻擊者連 body 與 sha 一起改成自洽：只要 as_of／n_rows 沒跟著改，重新解析就會抓到。"""
        _produce(tmp_path)
        forged = body_of([row("1190305", taiex="99999.5")])
        _store_body(tmp_path, forged)
        _store(tmp_path, _swap(_load(tmp_path), body_sha256=hashlib.sha256(forged).hexdigest(), body_bytes=len(forged)))
        assert _read(tmp_path).reason == fact_mod.REASON_N_ROWS_MISMATCH       # 原檔宣稱 2 筆，重新解析只有 1 筆

    @pytest.mark.parametrize("raw", [b"{garbage", b"", b"[]", b'"x"', b"\xff\xfe", b'{"a": NaN}', b'{"a": 1, "a": 2}'])
    def test_unreadable_or_non_object_cache_is_invalid(self, tmp_path, raw):
        _cache_path(tmp_path).write_bytes(raw)
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result) == (FACT_INVALID, fact_mod.REASON_CACHE_UNREADABLE, None)

    def test_a_directory_in_place_of_the_cache_is_invalid_not_missing(self, tmp_path):
        _cache_path(tmp_path).mkdir()
        assert _read(tmp_path).state == FACT_INVALID

    @pytest.mark.parametrize("body,reason", [
        (b"[]", "parse_no_data"),
        (b"not json", "parse_invalid_data"),
        (body_of([row("1190305", taiex="")]), "parse_invalid_data"),               # 缺值：絕不變 0
        (body_of([row("1190305", vol="0")]), "parse_invalid_data"),
        (body_of([row("1190305"), row("1190304")]), "parse_invalid_data"),
        (body_of([row("1190306")]), "parse_invalid_data"),                         # 資料日晚於「今天」
    ])
    def test_a_self_consistent_but_unparseable_cache_is_invalid(self, tmp_path, body, reason):
        _store_consistent(tmp_path, body, as_of="2030-03-05", n_rows=1)
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result) == (FACT_INVALID, reason, None)

    def test_invalid_never_carries_a_value(self, tmp_path):
        _produce(tmp_path)
        _store(tmp_path, _swap(_load(tmp_path), body_sha256="0" * 64))
        f = _read(tmp_path)
        assert f.result is None and f.ok is False
        assert not [a for a in ("close", "points", "rows", "as_of") if getattr(f, a, None) is not None]

    def test_today_earlier_than_the_data_makes_it_invalid_not_ok(self, tmp_path):
        _produce(tmp_path)
        f = _read(tmp_path, today=date(2030, 3, 4))
        assert f.state == FACT_INVALID                                            # 時鐘倒退不得讓未來資料看起來有效


# ═════════════════════ 資料日（as_of）不得晚於抓取日（皆以台北日曆日比）═════════════════════
class TestAsOfNotAfterFetchDay:
    """`as_of`（資料日）在 `fetched_at`（抓取時間）的台北日之後＝不可能（還沒發生的資料不能已被抓到）→ `invalid`。"""
    AFTER = fact_mod.REASON_AS_OF_AFTER_FETCH

    def _check(self, tmp_path, *, row_date: str, as_of: str, fetched_at: str, today: date = TODAY):
        _store_consistent(tmp_path, body_of([row(row_date)]), as_of=as_of, n_rows=1, fetched_at=fetched_at)
        return _read(tmp_path, today=today)

    def test_same_taipei_day_is_ok(self, tmp_path):
        f = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-05T10:00:00+00:00")
        assert (f.state, f.reason) == (FACT_OK, None)

    def test_as_of_one_day_before_the_fetch_day_is_ok(self, tmp_path):
        f = self._check(tmp_path, row_date="1190304", as_of="2030-03-04", fetched_at="2030-03-05T10:00:00+00:00")
        assert (f.state, f.reason) == (FACT_OK, None)

    def test_as_of_one_day_after_the_fetch_day_is_invalid(self, tmp_path):
        f = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-04T10:00:00+00:00")
        assert (f.state, f.reason, f.result) == (FACT_INVALID, self.AFTER, None)

    def test_utc_cross_day_fetch_time_is_converted_to_the_taipei_day(self, tmp_path):
        """fetched_at 的 UTC 日是 03-04，但台北已是 03-05 01:00：as_of 03-05 是合法的（不得用 UTC 日比）。"""
        f = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-04T17:00:00+00:00")
        assert (f.state, f.reason) == (FACT_OK, None)

    def test_the_taipei_day_boundary_is_exact(self, tmp_path):
        """UTC 03-04 15:59 ＝ 台北 03-04 23:59（as_of 03-05 在抓取日之後 → invalid）；UTC 16:00 ＝ 台北 03-05 00:00（OK）。"""
        late = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-04T15:59:00+00:00")
        assert (late.state, late.reason) == (FACT_INVALID, self.AFTER)
        edge = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-04T16:00:00+00:00")
        assert edge.state == FACT_OK

    def test_a_non_utc_offset_in_the_file_is_converted_too(self, tmp_path):
        f = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-05T00:30:00+08:00")
        assert f.state == FACT_OK

    def test_a_fetch_just_after_taipei_midnight_with_an_earlier_data_day_is_ok(self, tmp_path):
        """fetched_at 台北 03-06 00:30（UTC 03-05 16:30），資料日 03-05：早一天，OK（today 需 ≥ 03-06）。"""
        f = self._check(tmp_path, row_date="1190305", as_of="2030-03-05", fetched_at="2030-03-05T16:30:00+00:00", today=date(2030, 3, 6))
        assert f.state == FACT_OK

    def test_the_producer_never_writes_such_a_cache(self, tmp_path):
        _produce(tmp_path)
        assert _read(tmp_path).ok


# ═════════════════════ 原文檔（原樣位元組）與中繼檔的一致性 ═════════════════════
class TestBodyFileConsistency:
    def test_the_body_file_is_the_raw_bytes_and_the_meta_has_no_body_text(self, tmp_path):
        _produce(tmp_path, VERBATIM_BODY)
        assert _body(tmp_path) == VERBATIM_BODY                                  # CRLF、縮排、JSON 數字樣式逐位元組保留
        meta = _load(tmp_path)
        assert "body_text" not in meta and meta["body_file"] == BODY_FILENAME_FMTQIK
        assert (meta["body_sha256"], meta["body_bytes"]) == (hashlib.sha256(VERBATIM_BODY).hexdigest(), len(VERBATIM_BODY))
        assert _read(tmp_path).ok

    def test_body_edited_keeping_the_meta_is_a_sha_mismatch(self, tmp_path):
        _produce(tmp_path)
        _store_body(tmp_path, _body(tmp_path).replace(b"40010.75", b"50010.75"))
        assert _read(tmp_path).reason == fact_mod.REASON_SHA256_MISMATCH

    def test_a_single_trailing_byte_changes_the_verdict(self, tmp_path):
        _produce(tmp_path)
        _store_body(tmp_path, _body(tmp_path) + b" ")
        assert _read(tmp_path).reason == fact_mod.REASON_SHA256_MISMATCH

    def test_missing_body_file_is_invalid_not_missing_and_never_a_value(self, tmp_path):
        _produce(tmp_path)
        _body_path(tmp_path).unlink()
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result) == (FACT_INVALID, fact_mod.REASON_BODY_MISSING, None)

    def test_unreadable_body_file_is_invalid(self, tmp_path):
        _produce(tmp_path)
        _body_path(tmp_path).unlink()
        _body_path(tmp_path).mkdir()
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result) == (FACT_INVALID, fact_mod.REASON_BODY_UNREADABLE, None)

    def test_a_missing_meta_with_a_body_present_is_missing_not_ok(self, tmp_path):
        _produce(tmp_path)
        _cache_path(tmp_path).unlink()
        assert _read(tmp_path).state == FACT_MISSING

    def test_new_body_with_old_meta_is_invalid_never_ok(self, tmp_path):
        """「原文已換、中繼沒跟上」：舊中繼＋新原文（內容自洽、能解析）→ sha256_mismatch，**不會**把新 body 當成舊 meta 而回 ok。"""
        _produce(tmp_path)
        old_meta = _load(tmp_path)
        new_body = body_of([row("1190304"), row("1190305", taiex="40099.5", change="88.75")])
        _store_body(tmp_path, new_body)
        assert _load(tmp_path) == old_meta
        f = _read(tmp_path)
        assert (f.state, f.reason, f.result) == (FACT_INVALID, fact_mod.REASON_SHA256_MISMATCH, None)

    def test_new_meta_with_old_body_is_invalid_never_ok(self, tmp_path):
        """反方向：新中繼（對應另一份原文）＋舊原文 → sha256_mismatch。"""
        _produce(tmp_path)
        old_body = _body(tmp_path)
        new_body = body_of([row("1190304"), row("1190305", taiex="40099.5", change="88.75")])
        _store(tmp_path, _consistent(new_body, as_of="2030-03-05", n_rows=2))
        assert _body(tmp_path) == old_body
        assert _read(tmp_path).reason == fact_mod.REASON_SHA256_MISMATCH

    def test_same_length_different_body_is_still_a_sha_mismatch_not_a_bytes_mismatch(self, tmp_path):
        _produce(tmp_path)
        raw = _body(tmp_path)
        _store_body(tmp_path, raw.replace(b"40010.75", b"40010.76"))
        assert len(_body(tmp_path)) == len(raw) and _read(tmp_path).reason == fact_mod.REASON_SHA256_MISMATCH

    def test_the_body_file_name_comes_from_the_constant_never_from_the_meta(self, tmp_path):
        """meta 的 body_file 指向另一個（內容有效的）檔案：不得被拿去開檔（路徑注入）。"""
        _produce(tmp_path)
        (tmp_path / "decoy.json").write_bytes(_body(tmp_path))
        _store(tmp_path, _swap(_load(tmp_path), body_file="decoy.json"))
        assert _read(tmp_path).reason == fact_mod.REASON_BODY_FILE_MISMATCH
        _body_path(tmp_path).unlink()                                            # 真原文檔不在：仍是檔名不符，而不是去讀 decoy
        assert _read(tmp_path).reason == fact_mod.REASON_BODY_FILE_MISMATCH


class TestFactInvariants:
    def test_constructor_rejects_inconsistent_facts(self):
        for kw in ({"state": FACT_OK}, {"state": FACT_OK, "result": 1, "reason": "x"}, {"state": FACT_INVALID},
                   {"state": FACT_MISSING, "reason": "x", "result": 1}, {"state": "weird", "reason": "x"}):
            with pytest.raises(ValueError):
                OfficialCloseFact(**kw)

    def test_fact_is_frozen(self, tmp_path):
        f = _read(tmp_path)
        with pytest.raises(Exception):
            f.state = FACT_OK                                                       # type: ignore[misc]


# ═════════════════════ 範圍守衛（不接 UI2、不連網、不碰 client／producer）═════════════════════
def _imports(rel: str) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(ast.parse((ROOT / rel).read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
    return out


class TestScope:
    def test_import_set_is_pinned_no_client_no_producer_no_network(self):
        assert _imports(FACT_REL) == {"__future__", "hashlib", "re", "dataclasses", "datetime", "typing",
                                      "src.data.stock.official_cache_store", "src.data.stock.twse_market_day"}

    def test_the_parser_names_used_are_exactly_the_allowlist(self):
        names: set[str] = set()
        for n in ast.walk(ast.parse((ROOT / FACT_REL).read_text(encoding="utf-8"))):
            if isinstance(n, ast.ImportFrom) and n.module == "src.data.stock.twse_market_day":
                names |= {a.name for a in n.names}
                assert all(a.asname is None for a in n.names)
        assert names == {"ENDPOINT_FMTQIK", "SOURCE_FMTQIK", "parse_fmtqik"}

    def test_the_text_has_none_of_the_client_side_tokens(self):
        text = (ROOT / FACT_REL).read_text(encoding="utf-8")
        for t in ("twse_openapi_client", "fetch_endpoint", "OpenApiFetch", "TwseMarketDayResult", "result_from_fetch", "pair_facts_and_ohlc",
                  "parse_mi_5mins_hist", "MI_5MINS_HIST", "official_twse_cache_producer", "requests", "streamlit", "session_state"):
            assert t not in text, t

    def test_the_core_does_not_touch_the_clock_and_never_prints_or_writes(self):
        tree = ast.parse((ROOT / FACT_REL).read_text(encoding="utf-8"))
        clock_fns = {fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
                     for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("now", "utcnow", "today")}
        assert clock_fns == {"_current_taipei_today"}
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        attrs = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert not names & {"print", "open"} and not attrs & {"write_text", "write_bytes", "write_cache_atomic", "append_ledger"}

    def test_the_fact_service_is_not_wired_into_ui2(self):
        for base in ("src/ui2", "src/services/ui2"):
            for p in (ROOT / base).rglob("*.py"):
                assert "official_twse_cache" not in p.read_text(encoding="utf-8", errors="replace"), p
        assert "official_twse_cache" not in (ROOT / "app_ui2.py").read_text(encoding="utf-8")

    def test_no_production_date_or_value_literals(self):
        import re
        text = (ROOT / FACT_REL).read_text(encoding="utf-8")
        assert re.search(r"\b20[0-9]{2}-[01][0-9]-[0-3][0-9]\b", text) is None
        assert re.search(r"\b1[0-9]{2}[01][0-9][0-3][0-9]\b", text) is None


# ═════════════════════ 突變：拿掉防線，場景必須轉紅 ═════════════════════
def _sha_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _store_body(tmp_path, _body(tmp_path).replace(b"40010.75", b"50010.75"))
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _new_body_old_meta_check(mod, tmp_path) -> bool:
    """新原文（自洽、可解析、as_of／n_rows 與舊中繼相同）＋舊中繼：只有 sha 比對能抓到。"""
    _produce(tmp_path)
    _store_body(tmp_path, _body(tmp_path).replace(b"40010.75", b"40011.75"))             # 同長度：只有 sha 比對抓得到（長度、as_of、n_rows 都相同）
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _body_missing_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _body_path(tmp_path).unlink()
    f = mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY)
    return f.ok is False and (f.state, f.reason) == (FACT_INVALID, "body_missing")


def _body_bytes_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _store(tmp_path, _swap(_load(tmp_path), body_bytes=1))
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _body_file_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    (tmp_path / "decoy.json").write_bytes(_body(tmp_path))
    _store(tmp_path, _swap(_load(tmp_path), body_file="decoy.json"))                       # 真原文檔仍在、內容有效：只有「檔名檢查」能擋
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _as_of_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _store(tmp_path, _swap(_load(tmp_path), as_of="2030-03-04"))
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _n_rows_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _store(tmp_path, _swap(_load(tmp_path), n_rows=99))
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _reparse_check(mod, tmp_path) -> bool:
    _store_consistent(tmp_path, body_of([row("1190305", taiex="")]), as_of="2030-03-05", n_rows=1)
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _source_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _store(tmp_path, _swap(_load(tmp_path), source="elsewhere"))
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _future_check(mod, tmp_path) -> bool:
    """資料列本身在「今天」之前（重新解析會通過），但 fetched_at（台北 2030-03-05）晚於「今天」（2030-03-04）：只有 fetched_at 檢查能抓到。"""
    _store_consistent(tmp_path, body_of([row("1190304")]), as_of="2030-03-04", n_rows=1)
    return mod.get_official_close_fact(cache_dir=tmp_path, today=date(2030, 3, 4)).ok is False


def _as_of_after_fetch_check(mod, tmp_path) -> bool:
    """資料列與宣稱自洽、fetched_at 也不在未來，**只有** as_of（03-05）晚於抓取台北日（03-04）：只有該檢查能抓到。"""
    _store_consistent(tmp_path, body_of([row("1190305")]), as_of="2030-03-05", n_rows=1, fetched_at="2030-03-04T10:00:00+00:00")
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


def _corrupt_check(mod, tmp_path) -> bool:
    _cache_path(tmp_path).write_bytes(b"{garbage")
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).state == FACT_INVALID


def _missing_check(mod, tmp_path) -> bool:
    f = mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY)
    return f.state == FACT_MISSING and f.result is None


def _schema_check(mod, tmp_path) -> bool:
    _produce(tmp_path)
    _store(tmp_path, _swap(_load(tmp_path), extra="x"))
    return mod.get_official_close_fact(cache_dir=tmp_path, today=TODAY).ok is False


_FACT_SCENARIOS = {"sha": _sha_check, "new_body_old_meta": _new_body_old_meta_check, "body_missing": _body_missing_check,
                   "body_bytes": _body_bytes_check, "body_file": _body_file_check, "as_of": _as_of_check, "n_rows": _n_rows_check, "reparse": _reparse_check, "source": _source_check,
                   "future": _future_check, "as_of_after_fetch": _as_of_after_fetch_check, "corrupt": _corrupt_check, "missing": _missing_check, "schema": _schema_check}


class TestFactMutations:
    @pytest.mark.parametrize("scenario", sorted(_FACT_SCENARIOS))
    def test_the_real_reader_passes_every_scenario(self, tmp_path, scenario):
        assert _FACT_SCENARIOS[scenario](fact_mod, tmp_path) is True

    @pytest.mark.parametrize("label,scenario,old,new", [
        ("sha_not_rechecked", "sha", "hashlib.sha256(body).hexdigest() != claimed_sha", "False"),
        ("sha_not_rechecked_new_body_old_meta", "new_body_old_meta", "hashlib.sha256(body).hexdigest() != claimed_sha", "False"),
        ("body_missing_not_detected", "body_missing", "    if body_read.state == READ_MISSING:\n", "    if False:\n"),
        ("body_bytes_not_checked", "body_bytes", "    if body_bytes != len(body):\n", "    if False:\n"),
        ("body_file_name_from_the_meta", "body_file", '    if data["body_file"] != BODY_FILENAME_FMTQIK:', "    if False:"),
        ("sha_regex_and_compare_dropped", "sha", '    if _SHA256_RE.fullmatch(claimed_sha) is None or hashlib.sha256(body).hexdigest() != claimed_sha:\n',
         "    if False:\n"),
        ("as_of_trusted_from_file", "as_of", '    if data["as_of"] != result.as_of.isoformat():\n', "    if False:\n"),
        ("n_rows_trusted_from_file", "n_rows", "    if n_rows != result.n_rows_received:\n", "    if False:\n"),
        ("reparse_result_ignored", "reparse", "    if result.error_code is not None:\n", "    if False:\n"),
        ("source_not_compared", "source", '("source", SOURCE_FMTQIK, REASON_SOURCE_MISMATCH),', ""),
        ("as_of_after_fetch_allowed", "as_of_after_fetch", "    if result.as_of > fetched_day:\n", "    if False:\n"),
        ("future_fetch_allowed", "future", "    if fetched_day > today:\n", "    if False:\n"),
        ("corrupt_treated_as_missing", "corrupt", "    if read.state == READ_CORRUPT or read.data is None:\n        return _invalid(REASON_CACHE_UNREADABLE)\n",
         "    if read.state == READ_CORRUPT or read.data is None:\n        return OfficialCloseFact(state=FACT_MISSING, reason=REASON_CACHE_MISSING)\n"),
        ("missing_treated_as_invalid", "missing", "        return OfficialCloseFact(state=FACT_MISSING, reason=REASON_CACHE_MISSING)\n",
         "        return _invalid(REASON_CACHE_MISSING)\n"),
        ("extra_keys_tolerated", "schema", "    if set(data.keys()) != _EXPECTED_KEYS:\n", "    if not set(data.keys()) >= _EXPECTED_KEYS:\n"),
    ])
    def test_removing_a_defence_turns_the_scenario_red(self, tmp_path, label, scenario, old, new):
        name = f"fact_mutant_{label}"
        mod = load_mutant(FACT_REL, old, new, name=name)
        try:
            try:
                ok = _FACT_SCENARIOS[scenario](mod, tmp_path)
            except Exception:                                  # 防線被拿掉後連場景本身都炸＝同樣是「紅」
                ok = False
            assert ok is False, label
        finally:
            drop_mutant(name)

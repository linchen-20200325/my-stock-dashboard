"""tests/test_market_day_local_service.py — `src/services/market_day_local_service.py`（O-1a「大盤當日資料」L3 薄入口）。

⚠️ 本檔所有回應主體／數字都是**合成，非官方真資料**（日期、指數、點數皆自創，只為驗證契約與行為）。
⛔ 全離線：autouse fixture 封鎖 socket／`requests` 並記錄任何嘗試，測試結束時斷言為 0（證明「零連線」）。
涵蓋：結果碼↔VM 態、memo（同日不重發／跨台北日重發／失敗不入／原抓取時間）、併發、隔離（旗標／POSIX／loopback／託管）、
與既有本機服務隔離 helper 的對拍、環境變數讀取白名單、L1 單次嘗試（403／429 不重試）、AST 守衛（import／公開面／可變狀態／零引用）。
"""
from __future__ import annotations

import ast
import dataclasses
import itertools
import json
import os
import socket
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests
from requests.adapters import HTTPAdapter

from shared.ui2_contract import market_day as md
from shared.ui2_contract.local_lookup_request import LocalProof
from src.data.stock import twse_market_day as tmd
from src.data.stock import twse_openapi_client as client
from src.services import market_day_local_service as svc

ROOT = Path(__file__).resolve().parent.parent
SVC_REL = "src/services/market_day_local_service.py"
L0_REL = "shared/ui2_contract/market_day.py"
UTC = timezone.utc
#: 合成「現在」：2026-12-01 06:30 UTC ＝ 台北 14:30（週二）。
NOW = datetime(2026, 12, 1, 6, 30, tzinfo=UTC)
ENV_ON = {svc.ENV_LOCAL_MARKET_DAY: "1"}
URL_FMTQIK = "https://openapi.twse.com.tw/v1/exchangeReport/FMTQIK"


# ───────────────────────── 合成資料與假物件 ─────────────────────────
def row(date: str, close: str = "20000.10", change: str = "10.20", vol: str = "1000000", val: str = "2000000", n: str = "300") -> dict:
    """合成 FMTQIK 一列（官方欄名；數字自創）。"""
    return {"Date": date, "TradeVolume": vol, "TradeValue": val, "Transaction": n, "TAIEX": close, "Change": change}


R_FRI = row("1151127", close="19900.50", change="-30.25")     # 2026-11-27（週五）
R_MON = row("1151130", close="19950.75", change="50.25")      # 2026-11-30（週一）
R_TUE = row("1151201", close="20123.45", change="-0.00")     # 2026-12-01（週二）


def body(*rows: dict) -> bytes:
    return json.dumps(list(rows)).encode("utf-8")


GOOD = body(R_FRI, R_MON, R_TUE)


class FakeResp:
    def __init__(self, status=200, data=GOOD, content_type="application/json; charset=utf-8"):
        self.status_code = status
        self.headers = {"Content-Type": content_type, "Content-Length": str(len(data))}
        self._data = data

    def iter_content(self, chunk_size=1):
        yield self._data

    def close(self):
        pass


class Transport:
    """假 transport（計次）；`status`／`data` 可變。thread-safe 到足以計次（list.append 為原子）。"""

    def __init__(self, status=200, data=GOOD, delay=0.0):
        self.status, self.data, self.delay, self.calls = status, data, delay, []

    def __call__(self, url, *, headers, timeout):
        self.calls.append((url, dict(headers), timeout))
        if self.delay:
            time.sleep(self.delay)
        return FakeResp(self.status, self.data)


def good_proof(**kw) -> LocalProof:
    base = dict(bind_address="127.0.0.1", headers_present=True, request_host="localhost", proxy_header_names=())
    base.update(kw)
    return LocalProof(**base)


@pytest.fixture(autouse=True)
def _offline_and_clean(monkeypatch):
    attempts: list[str] = []

    def _rec(name):
        def _boom(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return _boom

    monkeypatch.setattr(HTTPAdapter, "send", _rec("HTTPAdapter.send"))
    monkeypatch.setattr(requests.Session, "request", _rec("Session.request"))
    monkeypatch.setattr(socket.socket, "connect", _rec("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", _rec("connect_ex"))
    monkeypatch.setattr(socket, "create_connection", _rec("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _rec("getaddrinfo"))
    client._DEFAULT_COOLDOWN.clear()
    svc._PROCESS_MEMO.clear()
    yield
    client._DEFAULT_COOLDOWN.clear()
    svc._PROCESS_MEMO.clear()
    assert attempts == [], f"測試期間出現連網嘗試：{attempts}"


def call(*, env=None, proof=None, now=NOW, fetch=None, memo=None, os_name="posix", cwd=str(ROOT), repo_root=str(ROOT)):
    return svc.run_market_day_local_read(
        good_proof() if proof is None else proof, environ=ENV_ON if env is None else env, now=now, repo_root=repo_root, cwd=cwd,
        os_name=os_name, fetch=fetch, memo=memo if memo is not None else svc.MarketDayMemo())


def result_of(data=GOOD, *, at=NOW, today=None):
    return tmd.parse_fmtqik(data, today=(today or (at.astimezone(timezone(timedelta(hours=8))).date())), fetched_at=at)


class CountingFetch:
    """注入用 fetch：計次；`results` 依序回傳（用完重複最後一個）。"""

    def __init__(self, *results, delay=0.0, exc=None):
        self.results, self.calls, self.delay, self.exc = list(results), [], delay, exc
        self._lock = threading.Lock()

    def __call__(self, *, now_utc, today):
        with self._lock:
            self.calls.append((now_utc, today))
            i = min(len(self.calls) - 1, len(self.results) - 1)
        if self.delay:
            time.sleep(self.delay)
        if self.exc is not None:
            raise self.exc
        r = self.results[i]
        return r(now_utc, today) if callable(r) else r


# ═════════════════════ 結果碼 ↔ VM 態（每碼一正向）═════════════════════
class TestOutcomeCodes:
    def test_ok_takes_the_latest_row_and_formats_official_values(self):
        f = CountingFetch(result_of())
        out = call(fetch=f)
        assert out.code == "ok" and out.vm.state is md.MarketDayState.OK and len(f.calls) == 1
        vm = out.vm
        assert (vm.close_text, vm.change_text, vm.as_of) == ("20,123.45", "0.00", "2026-12-01")      # rows[-1]；-0.00 → 0.00（零）
        assert vm.fetched_at_text == "抓取時間 2026-12-01 14:30（台北時間）"
        assert vm.source_text == md.MARKET_DAY_SOURCE_TEXT and vm.notice is None and vm.from_memo is False
        assert f.calls[0] == (NOW, datetime(2026, 12, 1).date())

    def test_rows_are_never_reordered_or_first_row_taken(self):
        out = call(fetch=CountingFetch(result_of(body(R_FRI, R_MON))))
        assert out.vm.close_text == "19,950.75" and out.vm.as_of == "2026-11-30"          # 最新（最後）列，不是 rows[0]
        assert out.vm.close_text != "19,900.50"

    @pytest.mark.parametrize("change,want", [("-30.25", "-30.25"), ("50.25", "+50.25"), ("0", "0.00"), ("+7.00", "+7.00"), ("-0.00", "0.00")])
    def test_change_keeps_the_official_sign_and_never_adds_direction_words(self, change, want):
        out = call(fetch=CountingFetch(result_of(body(row("1151201", change=change)))))
        assert out.vm.change_text == want
        assert "漲" not in out.vm.change_text and "跌" not in out.vm.change_text

    def test_memo_hit_has_original_fetched_at_and_never_calls_fetch_again(self):
        memo = svc.MarketDayMemo()
        f = CountingFetch(result_of())
        first = call(fetch=f, memo=memo)
        later = NOW + timedelta(hours=3)
        second = call(fetch=f, memo=memo, now=later)
        assert (first.code, second.code) == ("ok", "memo_hit") and len(f.calls) == 1
        assert second.vm.from_memo is True and second.vm.notice == md.MEMO_NOTE
        assert second.vm.fetched_at_text == first.vm.fetched_at_text == "抓取時間 2026-12-01 14:30（台北時間）"   # 原時間，非「剛取得」
        assert (second.vm.close_text, second.vm.change_text, second.vm.as_of) == (first.vm.close_text, first.vm.change_text, first.vm.as_of)

    def test_no_data_from_an_empty_official_list(self):
        out = call(fetch=CountingFetch(result_of(b"[]")))
        assert out.code == "no_data" and out.vm.state is md.MarketDayState.MISSING and out.vm.notice == md.NOTICE_MISSING

    @pytest.mark.parametrize("bad", [
        body(row("1151201", vol="0")),                         # 零成交量（解析器 fail closed）
        body(row("1151201", close="--")),
        body(row("1151201", close="-5")),
        body(R_MON, R_TUE, R_FRI),                              # 非遞增
        b"{not json",
        b'{"a": 1}',
        body({"Date": "1151201"}),                              # 缺鍵
        body(R_FRI, row("1151201", close="N/A")),               # 整窗 invalid：好列也不輸出
    ])
    def test_invalid_data_is_missing_not_failed_and_never_says_retry(self, bad):
        out = call(fetch=CountingFetch(result_of(bad)))
        assert out.code == "invalid_data" and out.vm.state is md.MarketDayState.MISSING
        assert "再試" not in out.vm.notice and out.vm.close_text is None and out.vm.change_text is None

    def test_three_decimal_official_value_is_invalid_data_not_rounded(self):
        out = call(fetch=CountingFetch(result_of(body(row("1151201", close="20123.455")))))
        assert out.code == "invalid_data" and out.vm.close_text is None

    @pytest.mark.parametrize("status,code,notice", [
        (403, "rejected", md.NOTICE_REJECTED), (404, "rejected", md.NOTICE_REJECTED), (302, "rejected", md.NOTICE_REJECTED),
        (429, "transient", md.NOTICE_TRANSIENT), (500, "transient", md.NOTICE_TRANSIENT), (503, "transient", md.NOTICE_TRANSIENT),
    ])
    def test_fetch_failures_map_to_failed_with_distinct_sentences(self, monkeypatch, status, code, notice):
        t = Transport(status=status)
        monkeypatch.setattr(client, "_default_transport", t)
        out = call()                                           # 預設路徑：真 L1 `fetch_endpoint`＋假 transport
        assert out.code == code and out.vm.state is md.MarketDayState.FAILED and out.vm.notice == notice
        assert len(t.calls) == 1 and t.calls[0][0] == URL_FMTQIK
        assert out.vm.state is not md.MarketDayState.NOT_ENABLED and "未啟用" not in out.vm.notice

    def test_refused_is_failed_and_not_reported_as_not_enabled(self, monkeypatch):
        monkeypatch.setattr(client, "requests", None)           # L1：缺 requests → refused（不發請求）
        out = call()
        assert out.code == "refused" and out.vm.state is md.MarketDayState.FAILED
        assert out.vm.notice == md.NOTICE_REFUSED and "未啟用" not in out.vm.notice

    def test_no_row_dropped_vm_cannot_carry_numbers_in_a_failed_state(self, monkeypatch):
        monkeypatch.setattr(client, "_default_transport", Transport(status=500))
        vm = call().vm
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text, vm.source_text) == (None,) * 5

    @pytest.mark.parametrize("exc", [RuntimeError("boom-REMOTE-MARKER"), ValueError("x"), OSError("y"), KeyError("k")])
    def test_fetch_exception_is_fetch_error_without_leaking_text(self, exc):
        out = call(fetch=CountingFetch(result_of(), exc=exc))
        assert out.code == "fetch_error" and out.vm.state is md.MarketDayState.FAILED
        assert out.vm.notice == md.NOTICE_FETCH_ERROR and "MARKER" not in repr(out)

    @pytest.mark.parametrize("weird", [None, 1, "x", {}, object(), [result_of()]])
    def test_fetch_returning_a_wrong_type_is_fetch_error(self, weird):
        out = call(fetch=CountingFetch(weird))
        assert out.code == "fetch_error"

    def test_fetch_returning_the_other_endpoint_result_is_fetch_error(self):
        other = tmd.parse_mi_5mins_hist(b"[]", today=datetime(2026, 12, 1).date(), fetched_at=NOW)
        assert call(fetch=CountingFetch(other)).code == "fetch_error"

    @pytest.mark.parametrize("kw", [
        dict(proof=object()), dict(proof=None.__class__), dict(env=["x"]), dict(env="1"),
        dict(now=datetime(2026, 12, 1, 6, 30)), dict(now="2026-12-01"), dict(now=0),
        dict(cwd=123), dict(cwd=b"/x"), dict(repo_root=1.5), dict(fetch="not callable"), dict(memo={}),
    ])
    def test_bad_request_for_wrong_types_never_raises(self, kw):
        f = CountingFetch(result_of())
        base = dict(fetch=f)
        base.update(kw)
        if "proof" in kw:
            out = svc.run_market_day_local_read(kw["proof"], environ=ENV_ON, now=NOW, os_name="posix", fetch=f)
        elif "env" in kw:
            out = svc.run_market_day_local_read(good_proof(), environ=kw["env"], now=NOW, os_name="posix", fetch=f)
        else:
            out = svc.run_market_day_local_read(
                good_proof(), environ=ENV_ON, now=kw.get("now", NOW), cwd=kw.get("cwd"), repo_root=kw.get("repo_root"),
                os_name="posix", fetch=kw.get("fetch", f), memo=kw.get("memo"))
        assert out.code == "bad_request" and out.vm.state is md.MarketDayState.FAILED and f.calls == []

    def test_proof_without_fields_is_bad_request(self):
        shell = object.__new__(LocalProof)                      # 缺全部欄位的空殼
        f = CountingFetch(result_of())
        out = svc.run_market_day_local_read(shell, environ=ENV_ON, now=NOW, os_name="posix", fetch=f)
        assert out.code == "bad_request" and f.calls == []

    def test_every_code_is_covered_by_a_vm_and_the_closed_set_is_exactly_this(self):
        assert svc.ALL_CODES == ("ok", "memo_hit", "disabled", "proof_failed", "hosted", "no_data", "invalid_data",
                                 "rejected", "refused", "transient", "fetch_error", "bad_request")
        assert set(svc.ALL_CODES) - {"ok", "memo_hit"} == set(md.ALL_REASONS)


# ═════════════════════ 隔離：旗標／平台／loopback／託管（先失敗者勝；fetch 絕不被呼叫）═════════════════════
class TestIsolation:
    @pytest.mark.parametrize("env", [{}, {svc.ENV_LOCAL_MARKET_DAY: ""}, {svc.ENV_LOCAL_MARKET_DAY: "0"}, {svc.ENV_LOCAL_MARKET_DAY: "true"},
                                     {svc.ENV_LOCAL_MARKET_DAY: " 1"}, {svc.ENV_LOCAL_MARKET_DAY: "1 "}, {svc.ENV_LOCAL_MARKET_DAY: "11"},
                                     {svc.ENV_LOCAL_MARKET_DAY: "yes"}, {"UI2_LOCAL_OHLCV_DIR": "/tmp/x"}, {"UI2_LOCAL_FINMIND": "1"}])
    def test_flag_must_be_exactly_one_default_off(self, env):
        f = CountingFetch(result_of())
        out = call(env=env, fetch=f)
        assert out.code == "disabled" and out.vm.state is md.MarketDayState.NOT_ENABLED and f.calls == []

    @pytest.mark.parametrize("os_name", ["nt", "java", "", "POSIX", None.__class__, b"posix"])
    def test_non_posix_is_disabled_even_with_the_flag(self, os_name):
        f = CountingFetch(result_of())
        out = call(os_name=os_name, fetch=f)
        assert out.code == "disabled" and f.calls == []

    @pytest.mark.parametrize("proof_kw", [
        dict(bind_address=None), dict(bind_address="0.0.0.0"), dict(bind_address="192.168.1.5"), dict(bind_address=""),
        dict(headers_present=False, request_host=None), dict(request_host="example.com"), dict(request_host="0.0.0.0"), dict(request_host=None),
        dict(proxy_header_names=("x-forwarded-for",)), dict(proxy_header_names=("forwarded",)),
    ])
    def test_non_loopback_evidence_is_proof_failed_and_never_fetches(self, proof_kw):
        f = CountingFetch(result_of())
        try:
            proof = good_proof(**proof_kw)
        except (ValueError, TypeError):
            pytest.skip("LocalProof 本身拒絕此組合（更早一層）")
        out = call(proof=proof, fetch=f)
        assert out.code == "proof_failed" and out.vm.state is md.MarketDayState.NOT_ENABLED and f.calls == []

    @pytest.mark.parametrize("cwd,env_extra", [
        ("/mount/src/app", {}), ("/mount/src", {}), ("/mount/src/x/y", {}),
        (str(ROOT), {"STREAMLIT_SHARING_MODE": "1"}), (str(ROOT), {"STREAMLIT_RUNTIME_ENV": "cloud"}),
        (str(ROOT), {"STREAMLIT_SHARING_MODE": "0"}),
    ])
    def test_hosted_markers_are_hosted_and_never_fetch(self, cwd, env_extra):
        f = CountingFetch(result_of())
        out = call(env={**ENV_ON, **env_extra}, cwd=cwd, fetch=f)
        assert out.code == "hosted" and out.vm.state is md.MarketDayState.NOT_ENABLED and f.calls == []

    def test_empty_hosted_marker_values_do_not_count(self):
        out = call(env={**ENV_ON, "STREAMLIT_SHARING_MODE": "", "STREAMLIT_RUNTIME_ENV": ""}, fetch=CountingFetch(result_of()))
        assert out.code == "ok"

    def test_repo_root_under_mount_src_is_hosted(self):
        assert call(repo_root="/mount/src/app", fetch=CountingFetch(result_of())).code == "hosted"

    def test_unobtainable_cwd_fails_closed_as_hosted(self, monkeypatch):
        def boom():
            raise FileNotFoundError("gone")
        monkeypatch.setattr(os, "getcwd", boom)
        f = CountingFetch(result_of())
        out = svc.run_market_day_local_read(good_proof(), environ=ENV_ON, now=NOW, repo_root=str(ROOT), os_name="posix", fetch=f)
        assert out.code == "hosted" and f.calls == []

    def test_first_failing_condition_wins_order(self):
        bad_proof = good_proof(bind_address="0.0.0.0")
        f = CountingFetch(result_of())
        assert call(env={}, proof=bad_proof, cwd="/mount/src/a", os_name="nt", fetch=f).code == "disabled"        # 平台先於一切
        assert call(env={}, proof=bad_proof, cwd="/mount/src/a", fetch=f).code == "disabled"                       # 旗標先於證據
        assert call(proof=bad_proof, cwd="/mount/src/a", fetch=f).code == "proof_failed"                           # 證據先於託管
        assert f.calls == []

    def test_environ_reads_are_limited_to_the_flag_and_two_hosted_markers_and_never_a_token(self):
        class SpyEnv(dict):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                self.read: list[str] = []

            def get(self, key, default=None):
                self.read.append(key)
                return super().get(key, default)

            def __getitem__(self, key):
                self.read.append(key)
                return super().__getitem__(key)

            def __contains__(self, key):
                self.read.append(key)
                return super().__contains__(key)

        env = SpyEnv(ENV_ON)
        out = call(env=env, fetch=CountingFetch(result_of()))
        assert out.code == "ok"
        assert set(env.read) <= {svc.ENV_LOCAL_MARKET_DAY, *svc.HOSTED_ENV_MARKERS}, env.read
        assert not any("TOKEN" in k.upper() or "KEY" in k.upper() for k in env.read)
        env2 = SpyEnv()                                         # 旗標關：只讀旗標一個名稱
        call(env=env2, fetch=CountingFetch(result_of()))
        assert env2.read == [svc.ENV_LOCAL_MARKET_DAY]

    def test_flag_name_does_not_reuse_the_other_features_flag_strings(self):
        assert svc.ENV_LOCAL_MARKET_DAY == "UI2_LOCAL_MARKET_DAY"
        text = (ROOT / SVC_REL).read_text(encoding="utf-8") + (ROOT / L0_REL).read_text(encoding="utf-8")
        for banned in ("UI2_LOCAL_OHLCV_DIR", "UI2_LOCAL_FINMIND", "run_local_lookup", "stock_local_lookup_service", "MI_5MINS_HIST"):
            assert banned not in text, banned


# ═════════════════════ 隔離 helper 對拍（與既有本機服務逐一相同；≥100 組）═════════════════════
class TestIsolationParityWithTheExistingLocalService:
    @pytest.fixture()
    def old(self):
        from src.services import stock_local_lookup_service as o
        return o

    def test_constants_are_equal(self, old):
        assert svc.LOOPBACK_ADDRESSES == old.LOOPBACK_ADDRESSES
        assert svc.HOSTED_CWD_PREFIXES == old.HOSTED_CWD_PREFIXES
        assert svc.HOSTED_ENV_MARKERS == old.HOSTED_ENV_MARKERS
        assert svc.SUPPORTED_OS_NAME == old.SUPPORTED_OS_NAME

    def test_hosted_parity_over_a_grid(self, old, tmp_path):
        cwds = ["/mount/src/app", "/mount/src", "/mount/srcx", "/mount", "/mount/src/", str(tmp_path), str(ROOT), "/home/user", "/tmp", "relative/x"]
        repos = ["/mount/src/app", str(tmp_path), str(ROOT), "/opt/x", "/mount/src"]
        envs = [{}, {"STREAMLIT_SHARING_MODE": "1"}, {"STREAMLIT_SHARING_MODE": ""}, {"STREAMLIT_RUNTIME_ENV": "x"},
                {"STREAMLIT_RUNTIME_ENV": "", "STREAMLIT_SHARING_MODE": ""}, {"OTHER": "1"}]
        n = 0
        for cwd, repo, env in itertools.product(cwds, repos, envs):
            r_old = old._resolve_roots(repo, cwd)
            r_new = svc._resolve_roots(repo, cwd)
            assert r_old == r_new, (cwd, repo)
            assert old._hosted(env, cwd, r_old) == svc._hosted(env, cwd, r_new), (cwd, repo, env)
            n += 1
        assert n >= 100 and n == len(cwds) * len(repos) * len(envs)

    def test_hosted_parity_when_roots_cannot_be_resolved(self, old):
        for cwd in ("/mount/src/a", "/ok"):
            assert old._hosted({}, cwd, None) == svc._hosted({}, cwd, None)

    def test_loopback_proof_parity_over_a_grid(self, old):
        addrs = ["127.0.0.1", "localhost", "::1", "0.0.0.0", "", None, "LOCALHOST", "127.0.0.2", "::1:8501", " localhost"]
        hosts = ["127.0.0.1", "localhost", "::1", "example.com", None, "0.0.0.0", "10.0.0.1"]
        proxies = [(), ("x-forwarded-for",), ("forwarded", "x-forwarded-for"), ("via",)]
        n = built = 0
        for a, hp, h, px in itertools.product(addrs, [True, False], hosts, proxies):
            n += 1
            try:
                p = LocalProof(bind_address=a, headers_present=hp, request_host=h, proxy_header_names=px)
            except (ValueError, TypeError):
                continue
            built += 1
            assert (old._check_proof(p) is None) == svc._loopback_proof_ok(p), (a, hp, h, px)
        assert built >= 100, built

    def test_loopback_proof_parity_with_str_subclasses_and_non_str_values(self, old):
        class S(str):
            pass

        for a, h in itertools.product([S("127.0.0.1"), S("localhost"), ["127.0.0.1"], 5, b"localhost"], [S("localhost"), "localhost", ("x",)]):
            p = object.__new__(LocalProof)
            for k, v in (("bind_address", a), ("headers_present", True), ("request_host", h), ("proxy_header_names", ())):
                object.__setattr__(p, k, v)
            assert (old._check_proof(p) is None) == svc._loopback_proof_ok(p), (a, h)
        p = object.__new__(LocalProof)
        for k, v in (("bind_address", "127.0.0.1"), ("headers_present", 1), ("request_host", "localhost"), ("proxy_header_names", ())):
            object.__setattr__(p, k, v)                         # 非 bool 的 True
        assert (old._check_proof(p) is None) == svc._loopback_proof_ok(p) is False

    def test_end_to_end_order_parity_with_the_old_service(self, old, tmp_path):
        """同一組（旗標／證據／cwd）下，舊服務是否在「隔離」處失敗、失敗於哪類，與本服務逐一一致（舊服務以其 list 操作探測）。"""
        datadir = tmp_path / "data"
        datadir.mkdir()
        wd = tmp_path / "wd"
        wd.mkdir()
        repo = tmp_path / "repo"
        repo.mkdir()
        proofs = [good_proof(), good_proof(bind_address="0.0.0.0"), good_proof(bind_address=None), good_proof(request_host="example.com"),
                  good_proof(request_host=None), good_proof(proxy_header_names=("x-forwarded-for",)),
                  good_proof(headers_present=False, request_host=None)]
        cwds = [str(wd), "/mount/src/app"]
        flags = [True, False]
        platforms = ["posix", "nt"]
        hosted_env = [{}, {"STREAMLIT_SHARING_MODE": "1"}]
        n = 0
        for proof, cwd, flag, plat, henv in itertools.product(proofs, cwds, flags, platforms, hosted_env):
            n += 1
            env_old = dict(henv)
            env_new = dict(henv)
            if flag:
                env_old["UI2_LOCAL_OHLCV_DIR"] = str(datadir)
                env_new[svc.ENV_LOCAL_MARKET_DAY] = "1"
            req = old.LocalLookupRequest(op="list", proof=proof)
            r_old = old.run_local_lookup(req, environ=env_old, now=NOW, repo_root=str(repo), cwd=cwd, os_name=plat)
            f = CountingFetch(result_of())
            r_new = svc.run_market_day_local_read(proof, environ=env_new, now=NOW, repo_root=str(repo), cwd=cwd, os_name=plat,
                                                  fetch=f, memo=svc.MarketDayMemo())
            if r_old.ok:
                expect_old = "pass"
            elif r_old.reason_code == "not_enabled":
                expect_old = "disabled"
            elif r_old.reason_code in ("bind_not_loopback", "no_request_context", "host_not_loopback", "proxy_headers_present"):
                expect_old = "proof_failed"
            elif r_old.reason_code == "hosted_runtime":
                expect_old = "hosted"
            else:
                pytest.fail(f"舊服務出現未預期碼：{r_old.reason_code}")
            expect_new = "pass" if r_new.code == "ok" else r_new.code
            assert expect_old == expect_new, (proof, cwd, flag, plat, henv, r_old.reason_code, r_new.code)
            assert (len(f.calls) == 1) == (expect_new == "pass")
        assert n >= 100, n


# ═════════════════════ memo／限頻／併發 ═════════════════════
class TestMemoAndRateBoundary:
    def test_same_taipei_day_second_press_sends_no_second_request(self, monkeypatch):
        t = Transport()
        monkeypatch.setattr(client, "_default_transport", t)
        memo = svc.MarketDayMemo()
        a = call(memo=memo)
        b = call(memo=memo, now=NOW + timedelta(minutes=5))
        c = call(memo=memo, now=NOW + timedelta(hours=8))
        assert [a.code, b.code, c.code] == ["ok", "memo_hit", "memo_hit"] and len(t.calls) == 1 and len(memo) == 1

    def test_taipei_midnight_boundary_requests_again(self):
        f = CountingFetch(result_of(at=datetime(2026, 12, 1, 15, 59, 59, tzinfo=UTC)),
                          lambda n, t: result_of(body(R_FRI, R_MON, R_TUE, row("1151202", close="20200.00", change="76.55")), at=n, today=t))
        memo = svc.MarketDayMemo()
        before = call(fetch=f, memo=memo, now=datetime(2026, 12, 1, 15, 59, 59, tzinfo=UTC))      # 台北 12/01 23:59:59
        same = call(fetch=f, memo=memo, now=datetime(2026, 12, 1, 15, 59, 59, tzinfo=UTC))
        after = call(fetch=f, memo=memo, now=datetime(2026, 12, 1, 16, 0, 1, tzinfo=UTC))          # 台北 12/02 00:00:01
        assert [before.code, same.code, after.code] == ["ok", "memo_hit", "ok"] and len(f.calls) == 2
        assert after.vm.as_of == "2026-12-02" and after.vm.close_text == "20,200.00"
        assert len(memo) == 1                                    # 換日即取代，記憶體有界

    def test_memo_key_is_endpoint_and_taipei_date(self):
        memo = svc.MarketDayMemo()
        call(fetch=CountingFetch(result_of()), memo=memo)
        assert list(memo._data) == [("fmtqik", "2026-12-01")]
        assert memo.get(("fmtqik", "2026-12-02")) is None and memo.get(("fmtqik", "2026-12-01")) is not None

    def test_utc_date_differs_from_taipei_date_uses_taipei(self):
        memo = svc.MarketDayMemo()
        late_utc = datetime(2026, 12, 1, 20, 0, tzinfo=UTC)         # UTC 12/01 20:00 ＝ 台北 12/02 04:00
        call(fetch=CountingFetch(result_of(at=late_utc, today=datetime(2026, 12, 2).date())), memo=memo, now=late_utc)
        assert list(memo._data) == [("fmtqik", "2026-12-02")]

    @pytest.mark.parametrize("bad", [b"[]", body(row("1151201", vol="0")), b"{x"])
    def test_failures_are_never_memoized(self, bad):
        memo = svc.MarketDayMemo()
        f = CountingFetch(result_of(bad), result_of())
        a = call(fetch=f, memo=memo)
        assert a.code in ("no_data", "invalid_data") and len(memo) == 0
        b = call(fetch=f, memo=memo, now=NOW + timedelta(seconds=svc.MISSING_COOLDOWN_SECONDS))   # 缺值冷卻期滿後才會再讀（見 TestMissingCooldown）
        assert b.code == "ok" and len(f.calls) == 2 and len(memo) == 1

    def test_exception_and_wrong_type_are_never_memoized(self):
        memo = svc.MarketDayMemo()
        call(fetch=CountingFetch(result_of(), exc=RuntimeError("x")), memo=memo)
        call(fetch=CountingFetch(None), memo=memo)
        assert len(memo) == 0

    def test_assembly_failure_after_a_good_parse_is_not_memoized(self):
        memo = svc.MarketDayMemo()
        out = call(fetch=CountingFetch(result_of(body(row("1151201", change="1.005")))), memo=memo)   # 解析 OK、顯示層拒絕（>2 位小數）
        assert out.code == "invalid_data" and len(memo) == 0

    def test_failure_goes_through_the_l1_cooldown_not_a_second_upstream_request(self, monkeypatch):
        t = Transport(status=403)
        monkeypatch.setattr(client, "_default_transport", t)
        memo = svc.MarketDayMemo()
        a, b, c = call(memo=memo), call(memo=memo), call(memo=memo)
        assert [a.code, b.code, c.code] == ["rejected"] * 3
        assert len(t.calls) == 1                                  # 403：單次嘗試、不重試、不降級；其後走 L1 冷卻
        assert len(memo) == 0

    def test_429_is_single_attempt_without_retry_and_without_fallback(self, monkeypatch):
        t = Transport(status=429)
        monkeypatch.setattr(client, "_default_transport", t)
        sleeps: list = []
        monkeypatch.setattr(time, "sleep", lambda s: sleeps.append(s))
        a = call()
        b = call()
        assert a.code == b.code == "transient" and len(t.calls) == 1 and sleeps == []
        assert {u for u, _h, _t in t.calls} == {URL_FMTQIK}      # 沒有任何其他 URL（無降級、無中繼）

    def test_success_after_failure_clears_nothing_and_memoizes(self, monkeypatch):
        t = Transport(status=500)
        monkeypatch.setattr(client, "_default_transport", t)
        memo = svc.MarketDayMemo()
        assert call(memo=memo).code == "transient"
        client._DEFAULT_COOLDOWN.clear()                          # 模擬冷卻已過
        t.status = 200
        assert call(memo=memo).code == "ok" and len(memo) == 1
        assert call(memo=memo).code == "memo_hit" and len(t.calls) == 2

    def test_default_memo_is_process_wide_and_resettable(self, monkeypatch):
        t = Transport()
        monkeypatch.setattr(client, "_default_transport", t)
        env = ENV_ON
        kw = dict(environ=env, now=NOW, repo_root=str(ROOT), cwd=str(ROOT), os_name="posix")
        assert svc.run_market_day_local_read(good_proof(), **kw).code == "ok"
        assert svc.run_market_day_local_read(good_proof(), **kw).code == "memo_hit" and len(t.calls) == 1
        svc._PROCESS_MEMO.clear()
        assert svc.run_market_day_local_read(good_proof(), **kw).code == "ok" and len(t.calls) == 2

    def test_eight_concurrent_presses_send_exactly_one_request_on_success(self):
        f = CountingFetch(result_of(), delay=0.15)
        memo = svc.MarketDayMemo()
        outs: list = []
        barrier = threading.Barrier(8)

        def worker():
            barrier.wait(timeout=10)
            outs.append(call(fetch=f, memo=memo))

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=20)
        assert all(not th.is_alive() for th in threads) and len(outs) == 8
        assert len(f.calls) == 1, "併發按壓只准發 1 次請求"
        assert sorted(o.code for o in outs) == ["memo_hit"] * 7 + ["ok"] and len(memo) == 1

    def test_eight_concurrent_presses_on_failure_send_exactly_one_upstream_request(self, monkeypatch):
        t = Transport(status=403, delay=0.15)
        monkeypatch.setattr(client, "_default_transport", t)
        memo = svc.MarketDayMemo()
        outs: list = []
        barrier = threading.Barrier(8)

        def worker():
            barrier.wait(timeout=10)
            outs.append(call(memo=memo))

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=20)
        assert len(outs) == 8 and all(o.code == "rejected" for o in outs)
        assert len(t.calls) == 1 and len(memo) == 0

    def test_concurrent_presses_with_the_flag_off_never_fetch(self):
        f = CountingFetch(result_of(), delay=0.05)
        threads = [threading.Thread(target=lambda: call(env={}, fetch=f)) for _ in range(8)]
        [th.start() for th in threads]
        [th.join(timeout=10) for th in threads]
        assert f.calls == []

    def test_lock_is_released_after_an_exception_in_fetch(self):
        call(fetch=CountingFetch(result_of(), exc=RuntimeError("x")))
        assert svc._LOCK.acquire(blocking=False)
        svc._LOCK.release()

    def test_clock_is_read_after_the_lock_is_acquired_not_before_waiting(self):
        """等鎖的呼叫者用「取得鎖之後」的時鐘（台北日期／抓取時間不因等鎖而過舊）。"""
        def slow_fail(n, t):
            time.sleep(0.3)
            raise RuntimeError("x")                                # fetch_error：不入 memo、不套缺值冷卻 → 第二個呼叫仍會進 fetch

        f = CountingFetch(slow_fail, slow_fail)
        memo = svc.MarketDayMemo()
        t1 = threading.Thread(target=lambda: call(fetch=f, memo=memo, now=None))
        t2 = threading.Thread(target=lambda: call(fetch=f, memo=memo, now=None))
        t1.start()
        time.sleep(0.05)
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)
        assert len(f.calls) == 2
        assert (f.calls[1][0] - f.calls[0][0]).total_seconds() >= 0.25, "第二個呼叫的時鐘必須在第一個讀完（放鎖）之後才取"

    def test_a_second_call_waits_for_the_first_and_does_not_start_in_parallel(self):
        order: list[str] = []
        gate = threading.Event()

        def slow(now_utc, today):
            order.append("start")
            gate.wait(timeout=5)
            order.append("end")
            return result_of()

        memo = svc.MarketDayMemo()
        f = CountingFetch(slow)
        t1 = threading.Thread(target=lambda: call(fetch=f, memo=memo))
        t2 = threading.Thread(target=lambda: call(fetch=f, memo=memo))
        t1.start()
        time.sleep(0.1)
        t2.start()
        time.sleep(0.1)
        assert order == ["start"]                                 # 第二個在等鎖，沒有並行進入 fetch
        gate.set()
        t1.join(timeout=10)
        t2.join(timeout=10)
        assert order == ["start", "end"] and len(f.calls) == 1


# ═════════════════════ 零連線與無 token ═════════════════════
class TestZeroNetworkAndNoToken:
    def test_import_does_not_touch_the_network_or_environment_flags(self):
        # autouse fixture 已封鎖；此處額外證明「僅 import／建 memo」不產生任何連線嘗試
        svc.MarketDayMemo()
        assert svc.ENV_LOCAL_MARKET_DAY not in os.environ or os.environ[svc.ENV_LOCAL_MARKET_DAY] != "x"

    def test_default_path_sends_only_generic_headers_and_no_credentials(self, monkeypatch):
        t = Transport()
        monkeypatch.setattr(client, "_default_transport", t)
        call()
        _url, headers, timeout = t.calls[0]
        assert set(headers) == {"User-Agent", "Accept"} and "Authorization" not in headers and not any("token" in k.lower() for k in headers)

    def test_outcome_repr_contains_no_remote_text_path_or_exception(self, monkeypatch):
        t = Transport(status=500)
        monkeypatch.setattr(client, "_default_transport", t)
        text = repr(call()) + repr(call(fetch=CountingFetch(result_of(), exc=RuntimeError("/etc/passwd-SECRET"))))
        assert "/etc" not in text and "SECRET" not in text and "openapi.twse.com.tw" not in text


# ═════════════════════ 不顯示成交量／成交金額；缺值不補 0 ═════════════════════
class TestNoVolumeNoZeroFill:
    FORBIDDEN_NAMES = ("trade_volume", "trade_value", "transactions", "volume", "amount", "turnover", "成交量", "成交金額", "成交筆數")

    def test_vm_has_no_volume_or_amount_field(self):
        names = {f.name for f in dataclasses.fields(md.MarketDayVM)}
        assert not [n for n in names if any(w in n for w in ("volume", "value", "amount", "transaction", "turnover"))], names

    def test_l3_and_l0_code_never_touch_the_volume_columns(self):
        for rel in (SVC_REL, L0_REL):
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            ids = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
            assert not [i for i in ids if any(w in i.lower() for w in ("trade_volume", "trade_value", "transactions", "turnover"))], (rel, ids)

    def test_ok_vm_text_never_contains_volume_figures(self):
        out = call(fetch=CountingFetch(result_of(body(row("1151201", vol="123456789", val="987654321", n="4242")))))
        blob = repr(out)
        for marker in ("123456789", "987654321", "4242", "123,456,789"):
            assert marker not in blob

    @pytest.mark.parametrize("data", [b"[]", b"{x", body(row("1151201", vol="0")), body(row("1151201", close=""))])
    def test_missing_never_becomes_zero(self, data):
        out = call(fetch=CountingFetch(result_of(data)))
        blob = " ".join(str(v) for v in dataclasses.asdict(out.vm).values() if isinstance(v, str))
        assert "0.00" not in blob and out.vm.close_text is None and out.vm.change_text is None

    def test_change_never_defaults_to_zero_when_it_is_missing(self):
        bad = json.dumps([{k: v for k, v in R_TUE.items() if k != "Change"}]).encode()
        assert call(fetch=CountingFetch(result_of(bad))).code == "invalid_data"


# ═════════════════════ AST 守衛：import／公開面／可變狀態／零引用 ═════════════════════
def _tree(rel: str) -> ast.Module:
    return ast.parse((ROOT / rel).read_text(encoding="utf-8"))


def _imports(tree: ast.AST) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
    return out


L1_DOCSTRING_ONLY = ("src/data/stock/twse_market_day.py", "src/data/stock/twse_openapi_client.py")


class TestSourceGuards:
    SVC_IMPORTS = {"__future__", "os", "threading", "collections.abc", "dataclasses", "datetime", "pathlib", "shared.fail_cooldown",
                   "shared.ui2_contract.local_lookup_request", "shared.ui2_contract.local_lookup_result", "shared.ui2_contract.market_day",
                   "src.data.stock.stock_latest_ohlcv", "src.data.stock.twse_market_day", "src.data.stock.twse_openapi_client"}
    L0_IMPORTS = {"__future__", "math", "re", "dataclasses", "enum", "shared.ui2_contract.local_lookup_result",
                  "shared.ui2_contract.quote_view", "shared.ui2_contract.text"}

    def test_l3_import_set_is_exactly_this(self):
        assert _imports(_tree(SVC_REL)) == self.SVC_IMPORTS

    def test_l0_import_set_is_exactly_this_and_is_pure(self):
        assert _imports(_tree(L0_REL)) == self.L0_IMPORTS
        tree = _tree(L0_REL)
        calls = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
        assert not calls & {"open", "print", "input", "exec", "eval", "__import__"}
        assert not [c for c in calls if c.endswith((".now", ".today", ".utcnow", ".time", ".sleep"))]

    @pytest.mark.parametrize("rel", [SVC_REL, L0_REL])
    def test_no_network_ui_logging_io_or_cache_in_the_new_files(self, rel):
        mods = {m.split(".")[0] for m in _imports(_tree(rel))}
        assert not mods & {"streamlit", "requests", "urllib", "http", "socket", "logging", "subprocess", "sqlite3", "shutil", "tempfile",
                           "pandas", "numpy", "proxy_helper", "yfinance", "time"}
        tree = _tree(rel)
        calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not calls & {"print", "open"}
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert not attrs & {"cache_data", "cache_resource", "lru_cache", "cache", "to_parquet", "write_text", "write_bytes", "session_state",
                            "sleep", "Thread", "Timer", "start", "submit"}
        deco = {ast.unparse(d) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) for d in n.decorator_list}
        assert not [d for d in deco if any(w in d for w in ("cache", "monitored", "lru"))]

    def test_l3_public_surface_is_exactly_this(self):
        tree = _tree(SVC_REL)
        public_defs = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not n.name.startswith("_")}
        assert public_defs == {"MarketDayOutcome", "MarketDayMemo", "run_market_day_local_read"}

    def test_module_level_mutable_state_is_exactly_the_memo_and_its_lock(self):
        tree = _tree(SVC_REL)
        assert not [n for n in ast.walk(tree) if isinstance(n, ast.Global)], "不得用 global"
        mutable: set[str] = set()
        for n in tree.body:
            targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []
            value = getattr(n, "value", None)
            for t in targets:
                if not isinstance(t, ast.Name) or value is None:
                    continue
                if isinstance(value, (ast.Dict, ast.List, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)) or (
                        isinstance(value, ast.Call) and ast.unparse(value.func) not in ("frozenset", "timezone", "timedelta", "tuple")):
                    mutable.add(t.id)
        assert mutable == {"_PROCESS_MEMO", "_LOCK"}, mutable

    def test_every_memo_access_is_inside_the_lock(self):
        tree = _tree(SVC_REL)
        parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
        run_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_market_day_local_read")
        accesses = [n for n in ast.walk(run_fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name) and n.func.value.id == "store"]
        assert sorted(a.func.attr for a in accesses) == ["cooldown_code", "get", "note_missing", "note_missing", "put"]
        assert not [n for n in ast.walk(run_fn) if isinstance(n, ast.Attribute) and n.attr in ("_data", "_cool")], "不得直接碰 memo 內部欄位"
        assert not [n for n in ast.walk(run_fn) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "store"
                    and n.attr not in ("cooldown_code", "get", "note_missing", "put")]
        for a in accesses:
            node, locked = a, False
            while node in parents:
                node = parents[node]
                if isinstance(node, ast.With) and any(ast.unparse(i.context_expr) == "_LOCK" for i in node.items):
                    locked = True
            assert locked, "memo 存取必須在 `with _LOCK` 內"
        # 其他函式不得碰 `_PROCESS_MEMO`（只有 run_market_day_local_read 把它取為 store）
        users = [f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)
                 and any(isinstance(n, ast.Name) and n.id == "_PROCESS_MEMO" for n in ast.walk(f))]
        assert users == ["run_market_day_local_read"]

    def test_only_one_lock_and_no_threads_are_created(self):
        text = (ROOT / SVC_REL).read_text(encoding="utf-8")
        assert text.count("threading.Lock()") == 1
        for w in ("Thread(", "Timer(", "ThreadPool", "Executor", "asyncio", "multiprocessing", "signal."):
            assert w not in text, w

    def test_l3_has_no_file_or_environment_writes(self):
        tree = _tree(SVC_REL)
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert not attrs & {"putenv", "setdefault", "update", "pop", "environ_write", "write", "mkdir", "touch", "unlink"}

    def test_only_the_flag_name_is_read_from_the_environment_by_name(self):
        tree = _tree(SVC_REL)
        gets = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
                and isinstance(n.func.value, ast.Name) and n.func.value.id in ("env", "environ")]
        keys = sorted(ast.unparse(g.args[0]) for g in gets)
        assert keys == ["ENV_LOCAL_MARKET_DAY", "key"], keys      # `key` ＝ `_hosted` 內迴圈（只讀 HOSTED_ENV_MARKERS）

    def test_no_other_ui_or_production_file_references_the_service_or_flag_except_b_owned_paths(self):
        needles = ("market_day_local_service", "run_market_day_local_read", "UI2_LOCAL_MARKET_DAY", "MarketDayOutcome")
        b_owned = ("app_ui2.py",)
        b_owned_dirs = ("src/ui2/shell/", "src/ui2/views/", "src/services/ui2/")
        hits = []
        for base in ("src", "shared", "scripts", "infra", "mcp_server", "tools"):
            for p in (ROOT / base).rglob("*.py"):
                rel = p.relative_to(ROOT).as_posix()
                if rel == SVC_REL or any(rel.startswith(d) for d in b_owned_dirs):
                    continue
                text = p.read_text(encoding="utf-8", errors="replace")
                if rel in L1_DOCSTRING_ONLY:                      # L1 兩檔的 docstring 依 O-1a 據實註明「恰一個核准 caller」；它們不得 import 它
                    assert not [t for t in _imports(ast.parse(text)) if "market_day_local_service" in t], rel
                    continue
                hits += [(rel, n) for n in needles if n in text]
        for p in ROOT.glob("*.py*"):
            if p.name in b_owned:
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            hits += [(p.name, n) for n in needles if n in text]
        assert hits == [], hits

    def test_b_owned_paths_still_have_zero_references__B_MUST_REPLACE_THIS_TEST_WHEN_WIRING(self):
        """⚠️ 給接線者（B）：本測試只在「尚未接線」時成立。接線後**必須**改成「恰這幾個核准引用點、精確 AST 形狀」，不得只刪本測試。
        需同步的位置見交付報告「給 B 的接線清單」。"""
        needles = ("market_day_local_service", "run_market_day_local_read", "UI2_LOCAL_MARKET_DAY")
        paths = [ROOT / "app_ui2.py"] + [p for d in ("src/ui2/shell", "src/ui2/views", "src/services/ui2") for p in (ROOT / d).rglob("*.py")]
        hits = [(p.relative_to(ROOT).as_posix(), n) for p in paths for n in needles if n in p.read_text(encoding="utf-8", errors="replace")]
        assert hits == [], hits

    def test_html_component_does_not_import_the_service(self):
        text = (ROOT / "src/ui2/components/html.py").read_text(encoding="utf-8")
        assert "market_day_local_service" not in text and "src.services" not in text and "src.data" not in text


# ═════════════════════ 第二輪 Y1：缺值（no_data／invalid_data）行程內短冷卻 ═════════════════════
MISSING_BODIES = [(b"[]", "no_data"), (b"{not json", "invalid_data"), (b'[{"a":1}]', "invalid_data"),
                  (body(row("1151201", vol="0")), "invalid_data"), (body(R_FRI, row("1151201", close="N/A")), "invalid_data")]
BASE = timedelta(seconds=svc.MISSING_COOLDOWN_SECONDS)


def fetch_failed_result(code):
    f = client.OpenApiFetch(endpoint_id="fmtqik", ok=False, body=None, fetched_at=NOW, error_code=code)
    return tmd.result_from_fetch(f, today=datetime(2026, 12, 1).date())


class TestMissingCooldown:
    @pytest.mark.parametrize("data,code", MISSING_BODIES)
    def test_repeated_presses_send_exactly_one_upstream_request(self, monkeypatch, data, code):
        t = Transport(status=200, data=data)
        monkeypatch.setattr(client, "_default_transport", t)
        memo = svc.MarketDayMemo()
        outs = [call(memo=memo, now=NOW + timedelta(seconds=i)) for i in range(6)]
        assert len(t.calls) == 1, "HTTP 200 的缺值連按只准發 1 次上游請求"
        assert [o.code for o in outs] == [code] * 6
        assert [o.from_cooldown for o in outs] == [False] + [True] * 5
        assert len(memo) == 0 and memo.cooldown_count() == 1

    @pytest.mark.parametrize("data,code", MISSING_BODIES)
    def test_cooldown_sentence_matches_the_original_code_and_adds_the_fixed_suffix(self, data, code):
        f = CountingFetch(result_of(data))
        memo = svc.MarketDayMemo()
        a = call(fetch=f, memo=memo)
        b = call(fetch=f, memo=memo, now=NOW + timedelta(seconds=5))
        assert a.vm.notice == md.REASON_TABLE[code][1] and b.vm.notice == md.COOLDOWN_TABLE[code][1]
        assert md.NOTICE_COOLDOWN_SUFFIX in b.vm.notice and md.NOTICE_COOLDOWN_SUFFIX not in a.vm.notice
        assert b.vm.state is md.MarketDayState.MISSING and "再試" not in b.vm.notice
        assert (b.vm.close_text, b.vm.change_text, b.vm.as_of, b.vm.fetched_at_text, b.vm.source_text) == (None,) * 5
        assert len(f.calls) == 1

    def test_cooldown_expires_exactly_at_the_boundary_and_backoff_doubles_up_to_the_cap(self):
        f = CountingFetch(result_of(b"[]"))
        memo = svc.MarketDayMemo()
        t = NOW
        waits = [180, 360, 720, 1440, 1800, 1800]
        total = 0
        call(fetch=f, memo=memo, now=t)
        for i, w in enumerate(waits):
            assert call(fetch=f, memo=memo, now=t + timedelta(seconds=w - 1)).from_cooldown is True, (i, w)
            assert len(f.calls) == i + 1
            t = t + timedelta(seconds=w)
            assert call(fetch=f, memo=memo, now=t).from_cooldown is False                     # 期滿＝可再讀一次
            assert len(f.calls) == i + 2
            total += w
        assert list(memo._cool.values())[0][1] == len(waits) + 1                                # 連續次數

    def test_cooldown_hits_do_not_touch_the_record_or_extend_the_window(self):
        f = CountingFetch(result_of(b"[]"))
        memo = svc.MarketDayMemo()
        call(fetch=f, memo=memo)
        before = dict(memo._cool)
        for i in range(1, 179, 7):
            assert call(fetch=f, memo=memo, now=NOW + timedelta(seconds=i)).from_cooldown
        assert dict(memo._cool) == before                                                       # 命中不刷新紀錄
        assert call(fetch=f, memo=memo, now=NOW + BASE).from_cooldown is False                  # 窗口仍錨在第一次失敗時點
        assert len(f.calls) == 2

    def test_taipei_date_change_allows_a_new_read(self):
        f = CountingFetch(result_of(b"[]"), lambda n, t: result_of(body(R_FRI, R_MON, R_TUE, row("1151202", close="20200.00", change="1.00")), at=n, today=t))
        memo = svc.MarketDayMemo()
        late = datetime(2026, 12, 1, 15, 59, 59, tzinfo=UTC)                                   # 台北 12/01 23:59:59
        assert call(fetch=f, memo=memo, now=late).code == "no_data"
        assert call(fetch=f, memo=memo, now=late + timedelta(seconds=1)).from_cooldown is False   # 台北 12/02 00:00:00：鍵不同，不受冷卻
        assert len(f.calls) == 2
        assert memo.cooldown_count() == 0 and len(memo) == 1                                    # 成功清除冷卻、入 memo

    def test_success_clears_the_cooldown_and_later_presses_are_memo_hits(self):
        f = CountingFetch(result_of(b"[]"), result_of())
        memo = svc.MarketDayMemo()
        assert call(fetch=f, memo=memo).code == "no_data" and memo.cooldown_count() == 1
        assert call(fetch=f, memo=memo, now=NOW + BASE).code == "ok"
        assert memo.cooldown_count() == 0
        again = call(fetch=f, memo=memo, now=NOW + BASE + timedelta(seconds=1))
        assert again.code == "memo_hit" and again.from_cooldown is False and len(f.calls) == 2

    def test_memo_hit_wins_over_any_leftover_cooldown_and_cooldown_hit_never_refreshes_fetched_at(self):
        f = CountingFetch(result_of())
        memo = svc.MarketDayMemo()
        first = call(fetch=f, memo=memo)
        memo._cool[(("fmtqik", "2026-12-01"))] = ("no_data", 1, NOW, NOW + timedelta(hours=1))   # 人造殘留
        second = call(fetch=f, memo=memo, now=NOW + timedelta(minutes=1))
        assert second.code == "memo_hit" and second.vm.fetched_at_text == first.vm.fetched_at_text

    def test_quiet_period_longer_than_the_cap_resets_the_streak(self):
        f = CountingFetch(result_of(b"[]"))
        memo = svc.MarketDayMemo()
        call(fetch=f, memo=memo)
        call(fetch=f, memo=memo, now=NOW + BASE)
        assert list(memo._cool.values())[0][1] == 2
        long_after = NOW + BASE + timedelta(seconds=360 + svc.MISSING_COOLDOWN_MAX_SECONDS + 1)
        call(fetch=f, memo=memo, now=long_after)
        assert list(memo._cool.values())[0][1] == 1

    def test_assembly_stage_invalid_data_is_also_cooled(self):
        f = CountingFetch(result_of(body(row("1151201", close="20123.455"))))
        memo = svc.MarketDayMemo()
        assert call(fetch=f, memo=memo).code == "invalid_data"
        again = call(fetch=f, memo=memo, now=NOW + timedelta(seconds=3))
        assert again.code == "invalid_data" and again.from_cooldown and len(f.calls) == 1

    def test_sixteen_concurrent_presses_send_one_request_for_every_missing_kind(self, monkeypatch):
        for data, code in MISSING_BODIES[:3]:
            client._DEFAULT_COOLDOWN.clear()
            t = Transport(status=200, data=data, delay=0.1)
            monkeypatch.setattr(client, "_default_transport", t)
            memo = svc.MarketDayMemo()
            outs: list = []
            barrier = threading.Barrier(16)

            def worker():
                barrier.wait(timeout=10)
                outs.append(call(memo=memo))

            threads = [threading.Thread(target=worker) for _ in range(16)]
            [th.start() for th in threads]
            [th.join(timeout=20) for th in threads]
            assert len(outs) == 16 and all(o.code == code for o in outs)
            assert len(t.calls) == 1, code
            assert sum(1 for o in outs if not o.from_cooldown) == 1

    def test_fetch_failed_family_is_unchanged_not_cooled_by_l3(self):
        for code, expect in (("transient", "transient"), ("rejected", "rejected"), ("refused", "refused")):
            f = CountingFetch(fetch_failed_result(code))
            memo = svc.MarketDayMemo()
            a = call(fetch=f, memo=memo)
            b = call(fetch=f, memo=memo, now=NOW + timedelta(seconds=1))
            assert (a.code, b.code) == (expect, expect) and a.from_cooldown is b.from_cooldown is False
            assert a.vm.notice == b.vm.notice == md.REASON_TABLE[expect][1]
            assert len(f.calls) == 2 and memo.cooldown_count() == 0                           # L3 不介入；退避由 L1 冷卻負責（見 L1 測試）

    def test_real_l1_path_for_403_still_uses_only_the_l1_cooldown(self, monkeypatch):
        t = Transport(status=403)
        monkeypatch.setattr(client, "_default_transport", t)
        memo = svc.MarketDayMemo()
        outs = [call(memo=memo, now=NOW + timedelta(seconds=i)) for i in range(4)]
        assert [o.code for o in outs] == ["rejected"] * 4 and len(t.calls) == 1
        assert memo.cooldown_count() == 0 and not any(o.from_cooldown for o in outs)

    def test_fetch_error_is_not_cooled(self):
        f = CountingFetch(None, None)
        memo = svc.MarketDayMemo()
        call(fetch=f, memo=memo)
        call(fetch=f, memo=memo, now=NOW + timedelta(seconds=1))
        assert len(f.calls) == 2 and memo.cooldown_count() == 0

    def test_cooldown_outcome_leaks_nothing_and_flag_only_exists_for_missing_codes(self):
        out = call(fetch=CountingFetch(result_of(b'[{"REMOTE-MARKER-9": "/etc/passwd"}]')))
        again = call(fetch=CountingFetch(result_of(b"[]")), memo=svc.MarketDayMemo())
        for o in (out, again):
            assert "MARKER" not in repr(o) and "/etc" not in repr(o)
        with pytest.raises(ValueError):
            svc.MarketDayOutcome(vm=md.build_non_ok_vm("rejected"), code="rejected", from_cooldown=True)
        with pytest.raises(ValueError):
            svc.MarketDayOutcome(vm=ok_vm_for_outcome(), code="ok", from_cooldown=True)
        with pytest.raises(ValueError):
            md.build_non_ok_vm("rejected", cooldown=True)

    def test_cooldown_state_lives_inside_the_memo_object_and_two_memos_are_independent(self):
        f = CountingFetch(result_of(b"[]"))
        m1, m2 = svc.MarketDayMemo(), svc.MarketDayMemo()
        call(fetch=f, memo=m1)
        assert m1.cooldown_count() == 1 and m2.cooldown_count() == 0
        assert call(fetch=f, memo=m2).from_cooldown is False and len(f.calls) == 2
        m1.clear()
        assert m1.cooldown_count() == 0 and call(fetch=f, memo=m1).from_cooldown is False

    def test_docstring_states_the_process_local_scope_and_the_y2_user_impact(self):
        doc = ast.get_docstring(_tree(SVC_REL)) or ""
        for needle in ("行程內短冷卻", "不宣稱全域", "重啟", "多行程", "資料日可能早於台北今日", "不是 bug"):
            assert needle in doc, needle


def ok_vm_for_outcome():
    return md.build_ok_vm(close_points=20123.45, change_points=1.0, as_of="2026-12-01", fetched_at_text="抓取時間 2026-12-01 14:30（台北時間）")


# ═════════════════════ 第二輪 Y4：注入的 now 型別／極端值不得讓公開函式 raise ═════════════════════
class TestNowRobustness:
    @staticmethod
    def _bad_now_cases():
        from datetime import tzinfo

        class RaisingTz(tzinfo):
            def utcoffset(self, dt):
                raise RuntimeError("tz-boom-MARKER")

            def dst(self, dt):
                return None

        class FlakyTz(tzinfo):
            """第一次 utcoffset 正常、之後丟例外（讓 `_is_aware` 通過、轉換時才炸）。"""

            def __init__(self):
                self.n = 0

            def utcoffset(self, dt):
                self.n += 1
                if self.n > 1:
                    raise RuntimeError("late-boom")
                return timedelta(0)

            def dst(self, dt):
                return None

        class WrongTypeTz(tzinfo):
            def utcoffset(self, dt):
                return 5

            def dst(self, dt):
                return None

        return {
            "raising_tz": datetime(2026, 12, 1, 6, 30, tzinfo=RaisingTz()),
            "flaky_tz": datetime(2026, 12, 1, 6, 30, tzinfo=FlakyTz()),
            "wrong_type_tz": datetime(2026, 12, 1, 6, 30, tzinfo=WrongTypeTz()),
            "max_with_negative_offset": datetime.max.replace(tzinfo=timezone(timedelta(hours=-5))),
            "min_with_positive_offset": datetime.min.replace(tzinfo=timezone(timedelta(hours=5))),
            "max_utc": datetime.max.replace(tzinfo=UTC),
        }

    @pytest.mark.parametrize("name", ["raising_tz", "flaky_tz", "wrong_type_tz", "max_with_negative_offset", "min_with_positive_offset", "max_utc"])
    def test_bad_or_extreme_now_is_bad_request_never_raises(self, name):
        bad = self._bad_now_cases()[name]
        f = CountingFetch(result_of())
        memo = svc.MarketDayMemo()
        out = call(fetch=f, memo=memo, now=bad)
        assert out.code == "bad_request" and out.vm.state is md.MarketDayState.FAILED
        assert f.calls == [] and len(memo) == 0 and memo.cooldown_count() == 0
        assert "MARKER" not in repr(out)
        assert svc._LOCK.acquire(blocking=False)                       # 鎖已釋放
        svc._LOCK.release()

    def test_base_exceptions_still_propagate(self):
        from datetime import tzinfo

        class Interrupting(tzinfo):
            def utcoffset(self, dt):
                raise KeyboardInterrupt()

            def dst(self, dt):
                return None

        with pytest.raises(KeyboardInterrupt):
            call(fetch=CountingFetch(result_of()), now=datetime(2026, 12, 1, tzinfo=Interrupting()))

    def test_fetched_at_overflow_in_a_result_is_invalid_data_not_a_crash(self):
        r = tmd.TwseMarketDayResult(state="ok", endpoint_id="fmtqik", source=tmd.SOURCE_FMTQIK, fetched_at=datetime.max.replace(tzinfo=UTC),
                                    as_of=datetime(2026, 12, 1).date(), rows=(tmd.MarketFactsRow(datetime(2026, 12, 1).date(), 1.0, 1.0, 1.0, 20000.0, 1.0),),
                                    n_rows_received=1, reasons=(), error_code=None)
        out = call(fetch=CountingFetch(r))
        assert out.code == "invalid_data"

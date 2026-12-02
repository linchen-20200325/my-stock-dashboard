"""tests/test_finmind_client_strict_b_extra.py — B 整合時對嚴格模式（A 第二輪 blob）補的負控（#1199 R23.136／R23.137）。

A 的 `tests/test_finmind_client_strict.py`（blob 61c20a0b…）逐位元保留；本檔收：
(1) B 在階段 1 加的、A 版沒有的案例（URL 變體、整串全等送出、與 config 現值的漂移鎖、HTTP／JSON bool status 含空 data）；
(2) R23.137 黃A：JSON `status` 為 Infinity／-Infinity／NaN／1e999／巨大整數／字串等畸形值時，嚴格分支不得 raise、固定 rejected（不可重試），
    且共用 `_is_transient_status` 與舊預設路徑行為不變。
全離線：沿用 A 檔的 autouse 封鎖 socket 與假 Session。
"""
from __future__ import annotations

import ast
import json

import pandas as pd
import pytest

from src.data.core import finmind_client as fc
from tests.test_finmind_client_strict import (  # noqa: F401  (autouse／fixture 需在本模組命名空間)
    GOOD_URL, SRC_PATH, FakeResp, _no_network, factory, ok_resp, strict_get,
)

T, R = fc.FINMIND_STRICT_TRANSIENT, fc.FINMIND_STRICT_REJECTED
REFUSED = fc.FINMIND_STRICT_REFUSED


class TestUrlExtra:
    @pytest.mark.parametrize("url", [
        " https://api.finmindtrade.com/api/v4/data", "https://api.finmindtrade.com/api/v4/data ",
        "\thttps://api.finmindtrade.com/api/v4/data", "https://api.finmindtrade.com/api/v4/data\n",
        "https://api.finmindtrade.com/api/v4/data\r\n", "ht\ntps://api.finmindtrade.com/api/v4/data",
        "https://api.finmind\ttrade.com/api/v4/data", "HTTPS://api.finmindtrade.com/api/v4/data",
        "Https://api.finmindtrade.com/api/v4/data", "https://api.finmindtrade.com/api/v4/data?x=1",
        "https://api.finmindtrade.com/api/v4/data#f", "https://api.finmindtrade.com/api/v4/data/",
        "https://api.finmindtrade.com/api/v4/dat", "https://api.finmindtrade.com/api/v3/data",
        "https://api.finmindtrade.com", "https://api.finmindtrade.com/",
    ])
    def test_variants_never_send(self, monkeypatch, factory, url):
        monkeypatch.setattr(fc, "FINMIND_API_URL", url)
        factory["resp"] = ok_resp()
        df, failed = strict_get()
        assert df.empty and failed == [REFUSED] and factory["made"] == []

    def test_exact_url_is_the_only_one_that_sends(self, monkeypatch, factory):
        monkeypatch.setattr(fc, "FINMIND_API_URL", GOOD_URL)
        factory["resp"] = ok_resp()
        df, failed = strict_get()
        assert failed == [] and len(df) == 2 and len(factory["made"]) == 1
        assert factory["made"][0].calls[0]["url"] == GOOD_URL == fc.STRICT_ALLOWED_URL

    def test_pinned_url_matches_the_config_value_today(self):
        """安全 allowlist 釘成字面值；config 日後若被改動，這裡紅燈（嚴格模式會改為「全部拒絕」，須人工決定是否同步）。"""
        from src.config import FINMIND_API_URL
        assert FINMIND_API_URL == fc.STRICT_ALLOWED_URL


class TestBoolStatusExtra:
    @pytest.mark.parametrize("resp", [
        FakeResp({"status": True, "data": [{"a": 1}]}), FakeResp({"status": False, "data": [{"a": 1}]}),
        FakeResp({"status": 200.0, "data": [{"a": 1}]}), FakeResp({"status": True, "data": []}),
        FakeResp({"status": 200, "data": [{"a": 1}]}, True), FakeResp({"status": 200, "data": [{"a": 1}]}, False),
        FakeResp({"status": 200, "data": []}, True), FakeResp({"status": 200, "data": []}, False),
    ])
    def test_bool_or_float_status_is_rejected_and_never_returns_data(self, factory, capsys, resp):
        factory["resp"] = resp
        df, failed = strict_get()
        assert df.empty and failed == [R]
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""


class TestMalformedJsonStatus:
    """R23.137 黃A：Infinity 等畸形 JSON status 不得讓嚴格分支 raise，也不得被歸為可重試。"""

    @staticmethod
    def _payload(text: str) -> dict:
        return json.loads(text)                                   # 真 `json.loads`：接受 Infinity／-Infinity／NaN／1e999

    @pytest.mark.parametrize("raw", [
        '{"status": Infinity, "data": [{"a": 1}]}', '{"status": -Infinity, "data": [{"a": 1}]}', '{"status": NaN, "data": [{"a": 1}]}',
        '{"status": 1e999, "data": [{"a": 1}]}', '{"status": -1e999}', '{"status": 1' + "0" * 400 + ', "data": [{"a": 1}]}',
        '{"status": -1' + "0" * 400 + '}', '{"status": "500"}', '{"status": "abc"}', '{"status": "Infinity"}', '{"status": null}',
        '{"status": []}', '{"status": {}}', '{"status": 502.0}', '{"status": 402.0}', '{"status": 599.9}', '{"status": 600}',
        '{"status": 99999}', '{"status": 0}', '{"status": -1}', '{"status": 1}', '{"status": 200.5}',
    ])
    def test_rejected_not_raised_not_retryable(self, factory, capsys, raw):
        factory["resp"] = FakeResp(self._payload(raw))
        df, failed = strict_get()                                   # 不得 raise
        assert isinstance(df, pd.DataFrame) and df.empty
        assert failed == [R]                                        # 固定 rejected（不可重試）
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""

    @pytest.mark.parametrize("code", [402, 429, 500, 502, 599])
    def test_integer_transient_codes_still_transient(self, factory, code):
        factory["resp"] = FakeResp({"status": code, "msg": "x"})
        df, failed = strict_get()
        assert df.empty and failed == [T]

    @pytest.mark.parametrize("code", [400, 401, 403, 404, 422, 600, 10 ** 400])
    def test_integer_non_transient_codes_rejected(self, factory, code):
        factory["resp"] = FakeResp({"status": code, "msg": "x"})
        df, failed = strict_get()
        assert df.empty and failed == [R]

    def test_helper_never_raises_on_any_json_value(self):
        for v in (float("inf"), float("-inf"), float("nan"), 1e999, 10 ** 400, -10 ** 400, "x", None, [], {}, True, False, 0, 200, 402, 599, 600):
            assert isinstance(fc._strict_json_transient(v), bool)
        assert [fc._strict_json_transient(v) for v in (402, 429, 500, 599)] == [True] * 4
        assert [fc._strict_json_transient(v) for v in (True, False, 402.0, float("inf"), float("nan"), "500", None, 600, 10 ** 400)] == [False] * 9

    def test_shared_default_helper_is_untouched(self):
        """共用 `_is_transient_status` 行為不變（含對 inf 拋 OverflowError 的舊行為）——嚴格分支不得再用它判 JSON status。"""
        assert fc._is_transient_status(402) is True and fc._is_transient_status("500") is True and fc._is_transient_status(10 ** 400) is True
        assert fc._is_transient_status(None) is False and fc._is_transient_status("x") is False and fc._is_transient_status(200) is False
        with pytest.raises(OverflowError):
            fc._is_transient_status(float("inf"))
        tree = ast.parse(SRC_PATH.read_text(encoding="utf-8"))
        strict = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_finmind_get_strict")
        uses = [ast.unparse(n) for n in ast.walk(strict) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id == "_is_transient_status"]
        assert len(uses) == 1 and "status" in uses[0] and "body" not in uses[0]          # 只剩 HTTP status_code（已先驗為 int）那一處
        helper = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_strict_json_transient")
        names = {n.func.id for n in ast.walk(helper) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert names <= {"type"}                                                           # 只用 type()；不呼叫 int()／print／任何其他函式

    def test_plain_default_path_with_infinity_is_byte_identical_to_pre_change(self, monkeypatch, capsys):
        """非嚴格模式遇 Infinity：維持舊行為（共用 helper 的 OverflowError 由既有 try 吞成一般失敗）；與 base 逐位元差分見回報（720／126 組）。"""
        class _R:
            status_code = 200

            def json(self):
                return {"status": float("inf"), "msg": "m"}
        monkeypatch.setattr(fc.requests, "get", lambda *a, **k: _R())
        monkeypatch.setattr(fc.time, "sleep", lambda *_: None)
        failed: list = []
        df = fc.finmind_get("DS", token="t", failed=failed)
        assert df.empty
        assert capsys.readouterr().out.startswith("[FinMind] DS")

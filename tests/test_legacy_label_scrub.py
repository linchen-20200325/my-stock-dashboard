"""legacy label scrub（A-6 補強／38.4 A-6）：main 既有 `fetch_5_years_cash_flow` 舊本體的例外 label 一律先洗金鑰／URL query。

模擬含 token 的例外 → 回傳 label 不含 token／URL query；旗標關（既有路徑）其餘輸出逐位不變，只動內部 label 文字。
"""
from __future__ import annotations

from unittest.mock import patch

import pytest

import src.data.stock.tw_stock_data_fetcher as TW

_SECRET = "SECRETTOKEN-abc123XYZ"


class _Boom:
    def __init__(self, exc):
        self.exc = exc

    def get(self, *a, **k):
        raise self.exc


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    TW.fetch_5_years_cash_flow.clear()
    yield
    TW.fetch_5_years_cash_flow.clear()


@pytest.mark.parametrize("exc", [
    RuntimeError(f"GET https://api.finmindtrade.com/api/v4/data?dataset=X&token={_SECRET} failed"),
    ValueError(f"Bearer {_SECRET} rejected"),
    ConnectionError(f"https://api.finmindtrade.com/api/v4/data?token={_SECRET}&data_id=2330"),
])
def test_legacy_exception_label_has_no_token(exc):
    with patch.object(TW, "build_proxy_session", lambda: _Boom(exc)):
        r = TW.fetch_5_years_cash_flow("2330", _SECRET)
    assert r["status"] == "error"
    assert _SECRET not in r["label"], r["label"]
    assert r["label"].startswith("例外:" + type(exc).__name__ + ":")


def test_mutation_unscrubbed_label_would_leak(monkeypatch, tmp_path):
    """負控：把 scrub 拿掉（還原成舊寫法）→ 同一測試的洩漏斷言必須命中。"""
    import importlib.util
    import pathlib
    import sys
    src = pathlib.Path(TW.__file__).read_text(encoding="utf-8")
    new = '"label": f"例外:{type(_e).__name__}:{scrub_secrets(str(_e))}"})'
    old = '"label": f"例外:{type(_e).__name__}:{_e}"})'
    assert src.count(new) == 1
    p = tmp_path / "tw_mut_legacy.py"
    p.write_text(src.replace(new, old), encoding="utf-8")
    name = "src.data.stock._tw_mut_legacy_label"
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
        mod.fetch_5_years_cash_flow.clear()
        exc = RuntimeError(f"https://api.finmindtrade.com/api/v4/data?token={_SECRET}")
        with patch.object(mod, "build_proxy_session", lambda: _Boom(exc)):
            r = mod.fetch_5_years_cash_flow("2330", _SECRET)
        assert _SECRET in r["label"]
    finally:
        sys.modules.pop(name, None)

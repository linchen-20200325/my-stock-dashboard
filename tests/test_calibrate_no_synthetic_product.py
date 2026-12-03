"""tests/test_calibrate_no_synthetic_product.py — 校準腳本不得用合成資料產出正式產物（D'）。

依據：客戶 R23.177 永久 No-Fake；總管 R23.180 核准 P 的「校準 A＋D'」（S4-2）。
背景：`scripts/calibrate_macro_traffic.py` 舊版在抓不到 ^TWII 時**自動退回** `synthetic_twii_ohlcv()`（GBM 隨機漫步）
跑完並 `--emit-json` 出 `macro_thresholds.json`；reader `shared/macro_calibration.py` 不判 `method`，
合成產物若經 workflow PR 合入，下次啟動就會真的改變位階／判燈。本檔四組守衛（皆零網路）：

  (a) `macro_thresholds.json`（repo 現有檔）的 `method` 不得自稱 DEMO／合成／synthetic／proxy fallback；
  (b) `main()` 缺真資料 → 非零退出且**不產生任何檔案**（報告／proposal／JSON）；
  (c) `--demo`／`--synthetic` 與 `--optimize`／`--emit-json`／`--emit-proposal` 併用被拒（argparse error，exit 2、無檔案）；
  (d) 產品側不得 import `tests`／`tests.fixtures`（含動態載入字串），合成產生器不在腳本內。

⛔ 不改 reader／workflow／任何門檻；本檔只新增測試。負控（teeth）：每組都附「拿掉防線就會紅」的正向對照。
"""
from __future__ import annotations

import ast
import json
import re
import socket
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")

_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT = _ROOT / "scripts" / "calibrate_macro_traffic.py"
_JSON = _ROOT / "macro_thresholds.json"

# 測試側自己的一份標記表（⛔ 刻意不從腳本匯入：避免腳本與守衛同改而雙雙失效）
_BAD_METHOD_MARKERS = ("demo", "合成", "synthetic", "proxy fallback")


def _method_is_synthetic(method) -> bool:
    m = str(method).lower()
    return any(k in m for k in _BAD_METHOD_MARKERS)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """零真實網路：任何 socket 連線直接炸（腳本的抓取函式另外替身）。"""
    def _boom(*a, **k):
        raise AssertionError("測試不得連網")
    monkeypatch.setattr(socket.socket, "connect", _boom)


def _import_script():
    import scripts.calibrate_macro_traffic as M
    return M


# ══════════════════════════════════════════════════════════════════════════
# (a) macro_thresholds.json 的 method 不得自稱合成
# ══════════════════════════════════════════════════════════════════════════
class TestShippedThresholdsMethodIsNotSynthetic:
    def test_method_has_no_synthetic_marker(self):
        payload = json.loads(_JSON.read_text(encoding="utf-8"))
        assert "method" in payload, "macro_thresholds.json 缺 method 欄（reader 不判，這裡必須守）"
        assert not _method_is_synthetic(payload["method"]), (
            f"macro_thresholds.json method={payload['method']!r} 自稱合成／DEMO／後備資料 —— "
            "合成產物不得合入 main（永久 No-Fake）")

    @pytest.mark.parametrize("bad", [
        "walk-forward 4 folds (TWII-only · DEMO 合成資料 (proxy fallback))",
        "walk-forward 4 folds (TWII-only · DEMO 合成資料 (sandbox 用))",
        "Synthetic GBM", "demo", "DEMO", "proxy FALLBACK", "合成",
    ])
    def test_detector_teeth_flags_known_bad_methods(self, bad):
        assert _method_is_synthetic(bad)

    @pytest.mark.parametrize("ok", [
        "default (uncalibrated)",
        "walk-forward 4 folds (Cache enriched (TWII + FinMind 籌碼/M1M2, 5y))",
        "walk-forward 4 folds (TWII-only (歷史 fixture 缺))",
    ])
    def test_detector_does_not_flag_real_methods(self, ok):
        assert not _method_is_synthetic(ok)

    def test_writer_refuses_synthetic_method(self, tmp_path):
        """寫入端縱深防禦：method 自稱合成 → 拒寫（不建檔）。"""
        M = _import_script()
        out = tmp_path / "t.json"
        with pytest.raises(ValueError):
            M.emit_thresholds_json(37, 5, method="walk-forward 4 folds (DEMO 合成資料)", path=str(out))
        assert not out.exists()


# ══════════════════════════════════════════════════════════════════════════
# (b) main() 缺真資料 → 非零退出、不產生任何檔案
# ══════════════════════════════════════════════════════════════════════════
def _patch_fetchers(monkeypatch, M, *, cache, fetched, calls=None):
    def _cache(*a, **k):
        if calls is not None:
            calls.append("cache")
        return cache

    def _fetch(*a, **k):
        if calls is not None:
            calls.append("fetch")
        return fetched
    monkeypatch.setattr(M, "load_from_cache", _cache)
    monkeypatch.setattr(M, "fetch_twii_ohlcv", _fetch)


def _paths(tmp_path):
    return {"report": tmp_path / "rep.md", "prop": tmp_path / "prop.md", "json": tmp_path / "thr.json"}


class TestMainMissingRealDataFailsClosed:
    @pytest.mark.parametrize("cache,fetched", [
        (None, None),
        (None, pd.DataFrame()),
        (pd.DataFrame(), None),     # cache 檔在但空 + 抓不到
    ])
    @pytest.mark.parametrize("extra", [
        [],                                              # 預設：只會寫 --output 報告
        ["--no-cache"],
        ["--optimize"],
        ["--optimize", "--emit-json", "J", "--emit-proposal", "P"],
    ])
    def test_nonzero_exit_and_no_artifacts(self, monkeypatch, tmp_path, cache, fetched, extra):
        M = _import_script()
        monkeypatch.chdir(tmp_path)               # 預設相對路徑也落在 tmp，不碰 repo
        _patch_fetchers(monkeypatch, M, cache=cache, fetched=fetched)
        p = _paths(tmp_path)
        argv = ["--output", str(p["report"])] + [
            {"J": str(p["json"]), "P": str(p["prop"])}.get(a, a) for a in extra]
        rc = M.main(argv)
        assert rc not in (0, None), "缺真資料必須非零退出"
        assert list(tmp_path.iterdir()) == [], f"缺真資料不得產生任何檔案：{[x.name for x in tmp_path.iterdir()]}"

    def test_failure_is_loud_on_stderr(self, monkeypatch, tmp_path, capsys):
        M = _import_script()
        monkeypatch.chdir(tmp_path)
        _patch_fetchers(monkeypatch, M, cache=None, fetched=None)
        assert M.main(["--output", str(tmp_path / "r.md")]) != 0
        err = capsys.readouterr().err
        assert "拒絕以合成資料代替" in err

    def test_teeth_positive_control_real_looking_frame_does_write(self, monkeypatch, tmp_path):
        """對照：有（測試夾具提供的）資料時 main() 會跑完並寫檔 —— 證明上面的「0 檔」來自缺資料守衛，不是環境壞掉。"""
        from tests.fixtures.synthetic_twii import synthetic_twii_ohlcv
        M = _import_script()
        monkeypatch.chdir(tmp_path)
        _patch_fetchers(monkeypatch, M, cache=synthetic_twii_ohlcv(n_days=300, seed=7), fetched=None)
        p = _paths(tmp_path)
        rc = M.main(["--output", str(p["report"])])
        assert rc == 0
        assert p["report"].exists()


# ══════════════════════════════════════════════════════════════════════════
# (c) --demo／--synthetic 與正式輸出旗標互斥（且單獨也被拒）
# ══════════════════════════════════════════════════════════════════════════
class TestSyntheticFlagsRejected:
    @pytest.mark.parametrize("demo_flag", ["--demo", "--synthetic"])
    @pytest.mark.parametrize("extra,why", [
        (["--emit-json", "J"], "互斥"),
        (["--emit-proposal", "P"], "互斥"),
        (["--optimize"], "互斥"),
        (["--optimize", "--emit-json", "J", "--emit-proposal", "P"], "互斥"),
        ([], "已移除"),
    ])
    def test_rejected_with_argparse_error_and_no_files(self, monkeypatch, tmp_path, capsys, demo_flag, extra, why):
        M = _import_script()
        monkeypatch.chdir(tmp_path)
        calls = []
        _patch_fetchers(monkeypatch, M, cache=None, fetched=None, calls=calls)
        p = _paths(tmp_path)
        argv = [demo_flag] + [{"J": str(p["json"]), "P": str(p["prop"])}.get(a, a) for a in extra]
        with pytest.raises(SystemExit) as ei:
            M.main(argv)
        assert ei.value.code == 2
        assert why in capsys.readouterr().err
        assert calls == [], "被拒之後不得再去載入／抓取資料"
        assert list(tmp_path.iterdir()) == []

    def test_teeth_non_demo_same_flags_are_accepted(self, monkeypatch, tmp_path):
        """對照：同一組輸出旗標不帶 --demo 時不是 argparse 錯誤（缺資料才非零，且是 return 1 而非 SystemExit）。"""
        M = _import_script()
        monkeypatch.chdir(tmp_path)
        _patch_fetchers(monkeypatch, M, cache=None, fetched=None)
        rc = M.main(["--optimize", "--emit-json", str(tmp_path / "t.json"),
                     "--emit-proposal", str(tmp_path / "p.md")])
        assert rc == 1


# ══════════════════════════════════════════════════════════════════════════
# (d) 產品側不得載入測試夾具；合成產生器不在腳本內
# ══════════════════════════════════════════════════════════════════════════
def _touches_tests_pkg(source: str) -> list[str]:
    """回傳原始碼中所有『載入 tests／tests.*』的跡象：import／from-import／動態載入的字串常數。"""
    hits = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Import):
            hits += [a.name for a in n.names if a.name == "tests" or a.name.startswith("tests.")]
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level == 0 and (mod == "tests" or mod.startswith("tests.")):
                hits.append(mod)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            v = n.value.strip()
            if "\n" in v or " " in v:      # 說明文字（docstring／訊息）不是模組名或路徑
                continue
            if re.fullmatch(r"tests([./][\w./]*)?", v) or "fixtures/synthetic_twii" in v:
                hits.append(v)
    return hits


class TestProductNeverLoadsTestFixtures:
    def test_script_does_not_import_tests_or_fixtures(self):
        assert _touches_tests_pkg(_SCRIPT.read_text(encoding="utf-8")) == []

    def test_script_does_not_define_or_expose_the_synthetic_generator(self):
        M = _import_script()
        assert not hasattr(M, "synthetic_twii_ohlcv")
        tree = ast.parse(_SCRIPT.read_text(encoding="utf-8"))
        defs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        assert not any(d.lower().startswith(("synthetic", "synth_", "fake_", "demo")) for d in defs), defs

    def test_no_product_module_imports_the_synthetic_fixture(self):
        """腳本之外，scripts／src／shared／app*.py 也不得載入 `tests.fixtures.synthetic_twii`（零 production importer）。"""
        files = [p for d in ("scripts", "src", "shared") for p in (_ROOT / d).rglob("*.py")
                 if "__pycache__" not in p.parts]
        files += sorted(_ROOT.glob("app*.py"))
        assert len(files) > 100, "掃描集合不應為空（守衛有牙）"
        bad = {}
        for p in files:
            hits = [h for h in _touches_tests_pkg(p.read_text(encoding="utf-8")) if "synthetic_twii" in h]
            if hits:
                bad[p.relative_to(_ROOT).as_posix()] = hits
        assert bad == {}, bad

    def test_fixture_lives_under_tests_fixtures(self):
        assert (_ROOT / "tests" / "fixtures" / "synthetic_twii.py").is_file()

    @pytest.mark.parametrize("src", [
        "from tests.fixtures.synthetic_twii import synthetic_twii_ohlcv",
        "import tests.fixtures.synthetic_twii",
        "def f():\n    from tests.fixtures import synthetic_twii\n",
        "import importlib\nimportlib.import_module('tests.fixtures.synthetic_twii')",
        "p = 'tests/fixtures/synthetic_twii.py'",
    ])
    def test_detector_teeth(self, src):
        assert _touches_tests_pkg(src), src

    @pytest.mark.parametrize("src", [
        "import json, os\nfrom src.compute.macro import X",
        "import numpy as np",
    ])
    def test_detector_has_no_false_positive(self, src):
        assert _touches_tests_pkg(src) == []

"""STK-LENS-GUARD-AGG（tests-only）— `src/services/ui2/market_lens.py` 的 import 隔離守衛。

═══ 守什麼 ═══════════════════════════════════════════════════════════
📊 大盤 Topic Lens 是「只轉述既有位階事實」的純函式（見該檔 docstring）。它不得**經由 import** 取得下列家族，
否則 Lens 會長出第二個判定來源／第二個動作來源／第二個 AI 通道：
- digest 家族：`shared.decision_digest*`、`src.services.decision_digest_*`（含 `tests` 的 `decision_digest_factory`
  這類測試工廠若被誤 import；規則＝模組路徑**任一段以 `decision_digest` 開頭**）；
- `src.services.system_action_aggregator`（Single Action Authority 只有一個；Lens 只解釋、`actions` 恆空）；
- `shared.onebrain_provider`、`src.services.onebrain_shadow`（OneBrain 離線影子層；不進 UI2 VM）。

AST 偵測（比對只看**路徑段**，不做子字串比對）：
- `import x.y.z`、`from x.y import z`：同時比對模組路徑與 `模組.名稱`（故 `from shared import onebrain_provider`、
  `from src.services import onebrain_shadow` 皆中），含相對 import（`from . import onebrain_shadow`、`from .decision_digest_x import y`）；
- 動態載入字串字面值：`importlib.import_module("…")`／`__import__("…")`／`spec_from_file_location`／`run_path`／`run_module`
  的字串引數（以 `.`／`/`／`\\` 切段，故檔案路徑形式亦中）。

═══ 不守什麼（與既有守衛的分工）═══════════════════════════════════════
- 本檔**不**重複 `test_ui2_guards.py` G2（純 VM 檔 import 白名單、禁 I/O／時鐘）與
  `test_ui2_no_second_ai_guard.py`（第二個 AI／網路通道）；G2 允許 `shared.*`，所以 `shared.onebrain_provider`
  與 `shared.decision_digest*` 在 G2 眼中是合法 import ⇒ 本檔補的正是這個縫；
- 不守「全 repo 誰 import aggregator」（那是 `test_lens_guard_agg_zero_consumer.py`）。

═══ 已知繞過上限（**不是窮舉**）═══════════════════════════════════════
1. 組出來的動態字串（拼接、f-string、變數、`getattr`、`sys.modules`）→ 掃不到；
2. 經由**允許的**中介模組間接取得（例如 market_lens 合法 import 的 `real_canonical` 自己 import 了被禁模組）→ 不在本檔範圍，
   由 G2／G2F 的白名單與 c3 分層守衛負責；
3. `from X import *`、`exec`／`eval` 內的 import 原始碼字串 → 不偵測；
4. 只守列舉的家族；其他 onebrain 模組（如 `onebrain_holdings_adapter`）不在本檔名單內（清單即規格，新增須明示改本檔）。

fail loud：檔案不存在 → 測試失敗；語法錯誤 → `SyntaxError` 往外拋、測試失敗，不會靜默通過。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
LENS_FILE = REPO / "src" / "services" / "ui2" / "market_lens.py"

#: 路徑段「等於」即違規。
BANNED_SEGMENTS_EXACT = frozenset({"system_action_aggregator", "onebrain_provider", "onebrain_shadow"})
#: 路徑段「以此開頭」即違規（digest 家族：decision_digest、decision_digest_rules、decision_digest_factory…）。
BANNED_SEGMENT_PREFIXES = ("decision_digest",)

_DYNAMIC_TAILS = frozenset({"import_module", "__import__", "spec_from_file_location", "run_path", "run_module"})
_SEGMENT_SPLIT = re.compile(r"[./\\]+")


def _segment_banned(seg: str) -> bool:
    return seg in BANNED_SEGMENTS_EXACT or any(seg.startswith(p) for p in BANNED_SEGMENT_PREFIXES)


def _path_banned(dotted: str) -> str | None:
    """回傳命中的路徑段（未命中回 None）。`.py` 結尾的檔案路徑形式去掉副檔名段。"""
    segs = [s for s in _SEGMENT_SPLIT.split(dotted) if s]
    if segs and segs[-1] == "py":
        segs = segs[:-1]
    return next((s for s in segs if _segment_banned(s)), None)


def _callee_tail(call: ast.Call) -> str | None:
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def scan_lens_imports(source: str) -> list[str]:
    """純函式：回傳違規描述清單（空＝合規）。語法錯誤 → `SyntaxError` 往外拋（fail loud）。"""
    bad: list[str] = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Import):
            for a in n.names:
                seg = _path_banned(a.name)
                if seg:
                    bad.append(f"L{n.lineno}: 禁止 import {a.name}（段 {seg}）")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            dots = "." * n.level
            seg = _path_banned(mod) if mod else None
            if seg:
                bad.append(f"L{n.lineno}: 禁止 from {dots}{mod} import …（段 {seg}）")
            for a in n.names:
                seg = _path_banned(a.name)                       # `from shared import onebrain_provider`
                if seg:
                    bad.append(f"L{n.lineno}: 禁止 from {dots}{mod} import {a.name}（段 {seg}）")
        elif isinstance(n, ast.Call) and _callee_tail(n) in _DYNAMIC_TAILS:
            for a in list(n.args) + [k.value for k in n.keywords]:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    seg = _path_banned(a.value)
                    if seg:
                        bad.append(f"L{n.lineno}: 禁止動態載入 {a.value!r}（段 {seg}）")
    return bad


# ════════════════════════════════════════════════════════════════════
# 真檔
# ════════════════════════════════════════════════════════════════════
def test_market_lens_file_exists_and_parses():
    assert LENS_FILE.is_file(), f"被守檔不存在（改名／搬家須同步本守衛）：{LENS_FILE}"
    ast.parse(LENS_FILE.read_text(encoding="utf-8"))               # 語法錯誤 ⇒ 測試失敗


def test_market_lens_imports_none_of_the_banned_families():
    assert LENS_FILE.is_file(), f"被守檔不存在：{LENS_FILE}"
    assert scan_lens_imports(LENS_FILE.read_text(encoding="utf-8")) == []


# ════════════════════════════════════════════════════════════════════
# 負控：合成來源字串（拔掉偵測邏輯 ⇒ 這裡轉紅）
# ════════════════════════════════════════════════════════════════════
_CLEAN = (
    "from __future__ import annotations\n"
    "import re\n"
    "from shared import regime_arbiter as RA\n"
    "from shared.allocation_decision import REGIME_LABEL\n"
    "from src.services.ui2.real_canonical import RealFeedSnapshot\n"
    "NOTE = 'onebrain_provider 只出現在字串'\n"
)

_VIOLATIONS = {
    # digest 家族
    "digest_root": "from shared.decision_digest import HoldingKey\n",
    "digest_root_import": "import shared.decision_digest\n",
    "digest_rules": "from shared.decision_digest_rules import X\n",
    "digest_terms_name": "from shared import decision_digest_terms\n",
    "digest_builder": "import src.services.decision_digest_builder\n",
    "digest_assembly": "from src.services.decision_digest_assembly import assemble_digest\n",
    "digest_summary_name": "from src.services import decision_digest_summary\n",
    "digest_factory": "from tests.decision_digest_factory import make\n",
    "digest_factory_name": "from tests import decision_digest_factory\n",
    "digest_relative_module": "from .decision_digest_rules import X\n",
    "digest_relative_name": "from . import decision_digest_builder\n",
    "digest_alias": "import shared.decision_digest_coverage as cov\n",
    # aggregator
    "agg_import": "import src.services.system_action_aggregator\n",
    "agg_from": "from src.services.system_action_aggregator import aggregate_judged\n",
    "agg_name": "from src.services import system_action_aggregator\n",
    "agg_relative": "from .. import system_action_aggregator\n",
    # onebrain
    "ob_provider_import": "import shared.onebrain_provider\n",
    "ob_provider_from": "from shared.onebrain_provider import X\n",
    "ob_provider_name": "from shared import onebrain_provider\n",
    "ob_shadow_import": "import src.services.onebrain_shadow\n",
    "ob_shadow_from": "from src.services.onebrain_shadow import X\n",
    "ob_shadow_name": "from src.services import onebrain_shadow\n",
    # 動態字串字面值
    "dyn_import_module": "import importlib\nm = importlib.import_module('shared.onebrain_provider')\n",
    "dyn_dunder": "m = __import__('src.services.decision_digest_builder')\n",
    "dyn_agg": "import importlib\nm = importlib.import_module('src.services.system_action_aggregator')\n",
    "dyn_path_form": "import runpy\nrunpy.run_path('src/services/onebrain_shadow.py')\n",
    # 巢狀（函式內 lazy import）
    "lazy_in_function": "def f():\n    from shared import onebrain_provider\n    return onebrain_provider\n",
}


@pytest.mark.parametrize("name", sorted(_VIOLATIONS))
def test_negative_control_each_banned_target_is_flagged(name):
    assert scan_lens_imports(_CLEAN) == []                                     # 乾淨基底先確認綠
    assert scan_lens_imports(_CLEAN + _VIOLATIONS[name]), f"沒抓到：{name}"


def test_negative_control_covers_every_banned_target_family():
    """防止清單與負控脫鉤：每個禁用對象都至少有一個負控案例。"""
    joined = "\n".join(_VIOLATIONS.values())
    for seg in sorted(BANNED_SEGMENTS_EXACT):
        assert seg in joined, f"負控缺 {seg}"
    for pre in BANNED_SEGMENT_PREFIXES:
        assert pre in joined, f"負控缺 {pre}*"


def test_clean_source_is_green():
    assert scan_lens_imports(_CLEAN) == []
    assert scan_lens_imports("") == []


@pytest.mark.parametrize("benign", [
    "import onebrain_provider_like_other\n",                    # 非整段相等 → 不誤傷
    "from shared import onebrain_holdings_adapter\n",           # 不在名單（已知上限 4）
    "from shared import digest_like\n",                           # 含 digest 字樣但非 decision_digest 開頭
    "x = foo('shared.onebrain_provider')\n",                    # 非動態 import 函式的字串
    "u = 'decision_digest'\n",
])
def test_scanner_does_not_flag_unrelated_names(benign):
    assert scan_lens_imports(benign) == []


def test_unparseable_source_raises_instead_of_passing_silently():
    with pytest.raises(SyntaxError):
        scan_lens_imports("def (:\n")

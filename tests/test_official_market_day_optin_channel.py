"""tests/test_official_market_day_optin_channel.py — 「大盤當日資料」opt-in 管道的**特徵測試**（R23.172 N-A；#1307）。

要證明的事實（真 Streamlit，隔離子行程；在哪個 venv 跑 pytest 就驗哪個版本——本批於 1.59.2 與 1.56.0 各跑一次）：
  1. `secrets.toml` **頂層純量鍵** `UI2_OFFICIAL_MARKET_DAY = "1"` 會被 Streamlit 提升成同名環境變數，**等同**直接設環境變數＝**這條啟用管道存在**
     （舊 docstring「不使用 secrets」不實，已更正）。巢狀區段不提升；值非精確 `"1"`（如 `"true"`）不開。
  2. 即使管道打開，**沒有本機證明（AppTest 沒有 loopback 請求標頭）時閘門關**：畫灰字、**沒有按鈕、上游 0 次呼叫、0 次真連網嘗試**。
  3. 負向對照：沒有授權（旗標未設）／託管標記／非 loopback／沒有明示按鈕動作 → 上游 0 次呼叫；正向對照：開旗標＋本機證據＋按下按鈕 → 恰 1 次（證明量測方法看得到取數）。
⚠️ 子行程只用**臨時目錄**裡的假 `secrets.toml`（內容是本檔寫的合成值）；`HOME`／`cwd` 都指向該臨時目錄，環境變數是**白名單重建**（不繼承父行程的任何 `UI2_*`／金鑰）。
⚠️ **未涵蓋（NV）**：Streamlit Cloud 實際的 secrets 提升行為、提升發生的確切匯入點、其他 Streamlit 版本。本檔**不**證明「secrets 路徑安全」或「已隔離」，只釘住「它存在、且 L3 閘門仍擋」。
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import streamlit as st

from shared.ui2_contract import official_market_day as MD
from src.data.stock import twse_openapi_client as client
# 以下 fixture／helper 沿用 view 測試檔（同一套離線封鎖與假 transport）；`_offline` 為 autouse，必須一併匯入才會生效。
from tests.test_ui2_official_market_day_view import (  # noqa: F401
    BUTTON_KEY, FLAG, _offline, app, block_html, click, world)

ROOT = Path(__file__).resolve().parent.parent
APP_UI2 = ROOT / "app_ui2.py"
DECISIONS = ROOT / "docs" / "DECISIONS.md"

#: 子行程腳本：只用 AppTest 跑真 `app_ui2.py`（Real 軸、📊 市場頁）；上游 transport 與所有 socket／requests 都封鎖並計數。
_CHILD = r'''
import json, os, socket, sys
repo = sys.argv[1]
sys.path.insert(0, repo)
import streamlit as st
from streamlit.testing.v1 import AppTest
before = os.environ.get("UI2_OFFICIAL_MARKET_DAY")
import requests
attempts = []
def boom(*a, **k):
    attempts.append(1)
    raise AssertionError("net blocked")
for o, a in ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket, "create_connection"), (socket, "getaddrinfo"),
             (requests.sessions.Session, "request")):
    setattr(o, a, boom)
from src.data.stock import twse_openapi_client as client
calls = []
def fake_transport(url, *, headers, timeout):
    calls.append(url)
    raise AssertionError("upstream must not be called")
client._default_transport = fake_transport
after_import = os.environ.get("UI2_OFFICIAL_MARKET_DAY")
from shared.ui2_contract.pages import P4_MARKET
at = AppTest.from_file(os.path.join(repo, "app_ui2.py"), default_timeout=60)
at.session_state["ui2_feed"] = "real"
at.session_state["ui2_page"] = P4_MARKET
at.session_state["ui2_scenario"] = "loaded"
at.run(timeout=60)
html = "\n".join(m.value for m in at.markdown)
print("RESULT=" + json.dumps({
    "version": st.__version__, "env_before_repo_import": before, "env_after_repo_import": after_import,
    "env_after_run": os.environ.get("UI2_OFFICIAL_MARKET_DAY"), "exceptions": [str(e.value) for e in at.exception],
    "block": 'data-ui2-l1="official_market_day"' in html, "gate_closed": 'data-ui2-md-state="gate_closed"' in html,
    "buttons": [b.key for b in at.button if b.key == "ui2_market_day_read"], "upstream_calls": len(calls), "net_attempts": len(attempts)}))
'''

_SECRET_VALUE_FIXTURE = '# 合成測試檔；不是真 secrets\n'


def _run_child(tmp_path: Path, *, secrets_toml: str | None, env_flag: str | None = None) -> dict:
    home = tmp_path / "home"
    (home / ".streamlit").mkdir(parents=True)
    if secrets_toml is not None:
        (home / ".streamlit" / "secrets.toml").write_text(_SECRET_VALUE_FIXTURE + secrets_toml, encoding="utf-8")
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home), "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    if env_flag is not None:
        env[FLAG] = env_flag
    p = subprocess.run([sys.executable, "-c", _CHILD, str(ROOT)], cwd=home, env=env, capture_output=True, text=True, timeout=240)
    lines = [ln for ln in p.stdout.splitlines() if ln.startswith("RESULT=")]
    assert lines, f"子行程沒有輸出結果（rc={p.returncode}）：{p.stderr[-800:]}"
    return json.loads(lines[-1][len("RESULT="):])


@pytest.mark.skipif(os.name != "posix", reason="O-1a 只在 POSIX 啟用")
class TestSecretsTomlChannelWithRealStreamlit:
    """真 Streamlit（本行程所用版本）＋臨時 `secrets.toml`。"""

    def test_top_level_secret_is_promoted_to_the_env_flag_and_opens_the_channel_but_the_local_gate_still_holds(self, tmp_path):
        r = _run_child(tmp_path, secrets_toml='UI2_OFFICIAL_MARKET_DAY = "1"\n')
        assert r["exceptions"] == [], r
        assert r["env_before_repo_import"] is None, r                      # 起點乾淨：不是父行程帶進來的
        assert r["env_after_repo_import"] == "1" and r["env_after_run"] == "1", r     # ★ 提升事實：secrets 頂層鍵＝環境變數
        assert r["block"] is True and r["gate_closed"] is True, r          # 管道開了（區塊出現），但閘門因沒有 loopback 證據而關
        assert r["buttons"] == [] and r["upstream_calls"] == 0 and r["net_attempts"] == 0, r

    def test_without_secrets_and_without_env_the_block_is_absent(self, tmp_path):
        r = _run_child(tmp_path, secrets_toml=None)
        assert r["exceptions"] == [] and r["env_after_run"] is None, r
        assert r["block"] is False and r["buttons"] == [] and r["upstream_calls"] == 0 and r["net_attempts"] == 0, r

    def test_nested_secret_section_is_not_promoted(self, tmp_path):
        r = _run_child(tmp_path, secrets_toml='[section]\nUI2_OFFICIAL_MARKET_DAY = "1"\n')
        assert r["env_after_run"] is None and r["block"] is False and r["upstream_calls"] == 0, r

    @pytest.mark.parametrize("value", ["true", "0", " 1", ""])
    def test_secret_values_other_than_exactly_1_do_not_open(self, tmp_path, value):
        r = _run_child(tmp_path, secrets_toml=f'UI2_OFFICIAL_MARKET_DAY = "{value}"\n')
        assert r["block"] is False and r["upstream_calls"] == 0 and r["net_attempts"] == 0, r

    def test_control_the_plain_env_var_opens_the_same_channel(self, tmp_path):
        r = _run_child(tmp_path, secrets_toml=None, env_flag="1")
        assert r["block"] is True and r["gate_closed"] is True and r["buttons"] == [] and r["upstream_calls"] == 0, r

    def test_the_child_really_runs_the_streamlit_of_this_interpreter(self, tmp_path):
        r = _run_child(tmp_path, secrets_toml=None)
        assert r["version"] == st.__version__, r                           # 「在 1.59.2／1.56.0 各跑一次」靠這條證明版本確實是該 venv 的


class TestNegativeControlsUpstreamStaysAtZero:
    """沒有授權／託管／非 loopback／沒有明示按鈕動作 → 上游 0 次呼叫（`world` 的假 transport 計數）；對照組：完整成立 → 恰 1 次。"""

    def test_positive_control_one_click_is_exactly_one_fetch(self, world):
        at = app()
        assert world.fetches == []                                         # 畫出按鈕不取數
        click(at)
        assert len(world.fetches) == 2, world.fetches                      # O-1b：一次點按＝FMTQIK 1＋開高低收 1，恰此兩個端點
        assert sorted(set(world.fetches)) == sorted({client.URL_FMTQIK, client.URL_MI_5MINS_HIST})

    def test_no_authorization_flag_means_no_block_no_probe_no_fetch(self, world):
        world.monkeypatch.delenv(FLAG)
        at = app()
        assert block_html(at) == "" and not [b for b in at.button if b.key == BUTTON_KEY]
        assert world.requests == [] and world.fetches == []

    @pytest.mark.parametrize("value", ["true", "0", " 1", "1 ", ""])
    def test_flag_values_other_than_exactly_1_are_not_authorization(self, world, value):
        world.monkeypatch.setenv(FLAG, value)
        at = app()
        assert block_html(at) == "" and world.requests == [] and world.fetches == []

    @pytest.mark.parametrize("marker", ["STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"])
    def test_hosted_runtime_marker_never_fetches_even_with_the_flag(self, world, marker):
        world.monkeypatch.setenv(marker, "cloud")
        at = app()
        assert MD.TEXT_UNAVAILABLE in block_html(at) and not [b for b in at.button if b.key == BUTTON_KEY]
        assert world.reads() == [] and world.fetches == []

    def test_non_loopback_host_never_fetches_even_with_the_flag(self, world):
        world.set_headers([("Host", "my-app.streamlit.app"), ("Accept", "*/*")])
        at = app()
        assert MD.TEXT_UNAVAILABLE in block_html(at) and not [b for b in at.button if b.key == BUTTON_KEY]
        assert world.reads() == [] and world.fetches == []

    def test_non_loopback_bind_never_fetches_even_with_the_flag(self, world):
        world.bind["v"] = "0.0.0.0"
        at = app()
        assert MD.TEXT_UNAVAILABLE in block_html(at) and world.reads() == [] and world.fetches == []

    def test_no_explicit_button_action_never_fetches_across_many_reruns(self, world):
        at = app()
        assert [b for b in at.button if b.key == BUTTON_KEY]                # 按鈕在、閘門開
        for _ in range(4):
            at.run(timeout=60)
        assert world.reads() == [] and world.fetches == []                  # 只有 probe；沒有 read、沒有取數


class TestOptInDocstringAndDecisionTextAreCorrected:
    """舊敘述「不使用 secrets」不實；更正後的文字釘在這裡（被改回去＝紅）。"""

    @staticmethod
    def _docstring() -> str:
        tree = ast.parse(APP_UI2.read_text(encoding="utf-8"))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_read_market_day_opt_in")
        doc = ast.get_docstring(fn)
        assert doc
        return doc

    def test_docstring_no_longer_claims_secrets_are_unused(self):
        doc = self._docstring()
        assert "不使用 secrets" not in doc and "不使用secrets" not in doc
        assert "secrets.toml" in doc and "頂層" in doc and "提升" in doc and "等同" in doc
        assert "Streamlit Cloud" in doc and "NV" in doc                        # 對 Cloud 行為誠實標未驗證
        assert "不是" in doc and "隔離證明" in doc                              # 不宣稱隔離

    def test_the_function_itself_still_reads_only_the_env_and_no_query_params(self):
        tree = ast.parse(APP_UI2.read_text(encoding="utf-8"))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_read_market_day_opt_in")
        body = ast.Module(body=fn.body[1:], type_ignores=[])                  # 去掉 docstring，只看可執行碼
        src = ast.unparse(body)
        assert "os.environ.get('UI2_OFFICIAL_MARKET_DAY') == '1'" in src
        assert "st." not in src and "query_params" not in src and "secrets" not in src

    def _dec181_followup(self) -> str:
        text = DECISIONS.read_text(encoding="utf-8")
        i = text.index("#### DEC-181 後續紀錄（append-only；R23.162 O-1a「大盤當日資料」")
        j = text.find("\n#### ", i + 10)
        j = j if j != -1 else text.find("\n### ", i + 10)
        return text[i: j if j != -1 else len(text)]

    def test_decision_record_states_the_secrets_channel_and_does_not_claim_isolation(self):
        seg = self._dec181_followup()
        assert "不使用 secrets" not in seg and "不使用secrets" not in seg
        for needle in ("啟用管道據實更正", "secrets.toml", "頂層純量鍵", "同名環境變數", "等同", "不是隔離證明", "未新增任何啟用管道", "未放寬任何隔離",
                       "Streamlit Cloud 實際的 secrets 提升行為未驗證"):
            assert needle in seg, needle


class TestDec181FollowupExclusionLineIsPinned:
    """R23.172 O 缺口 (d)：DEC-181 後續紀錄「不含」那一行（客戶核准範圍的**排除項**）釘死——任何刪減、改寫、加入「已授權」類字樣＝紅。
    要改請在 DEC 另起追加條目，並由客戶授權，而不是默默改這一行。"""

    EXPECTED = ("- **不含**：自動、排程、常駐；公開顯示或雲端部署；持久保存（不落盤、不入 repo、不入 session）；OHLC／走勢／MI_5MINS_HIST（O-1b 另批）；"
                "成交量與成交金額（單位 NV）；自算漲跌幅或前日比；與既有 Yahoo／parquet 台股卡算差值；OneBrain／Stage F caller；擴權。")

    @staticmethod
    def _line() -> str:
        text = DECISIONS.read_text(encoding="utf-8")
        i = text.index("#### DEC-181 後續紀錄（append-only；R23.162 O-1a「大盤當日資料」")
        seg = text[i:i + 12000]
        lines = [ln for ln in seg.splitlines() if ln.startswith("- **不含**")]
        assert len(lines) == 1, lines                                          # 恰一行、不重複、不消失
        return lines[0]

    def test_the_exclusion_line_is_exactly_the_approved_text(self):
        assert self._line() == self.EXPECTED

    @pytest.mark.parametrize("item", ["自動", "排程", "常駐", "公開顯示", "雲端部署", "持久保存", "不落盤", "OHLC", "MI_5MINS_HIST", "O-1b 另批",
                                      "成交量與成交金額", "自算漲跌幅", "前日比", "Yahoo", "parquet", "OneBrain", "Stage F", "擴權"])
    def test_each_exclusion_item_is_present(self, item):
        assert item in self._line(), item

    def test_the_line_is_inside_the_dec181_followup_and_before_the_next_heading(self):
        text = DECISIONS.read_text(encoding="utf-8")
        i = text.index("#### DEC-181 後續紀錄（append-only；R23.162 O-1a「大盤當日資料」")
        j = text.index(self.EXPECTED, i)
        nxt = text.find("\n#### ", i + 10)
        assert nxt == -1 or j < nxt

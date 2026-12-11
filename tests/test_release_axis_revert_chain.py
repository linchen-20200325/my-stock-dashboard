"""tests/test_release_axis_revert_chain.py — 資料發布時效顯示層（#1697；`RELEASE_AXIS_DRAFT` 預設關）的還原鏈新頭節。

`src/services/ui2/real_canonical.py` 已被 `tests/test_twii_corrupt_revert_chain.py`（W-TWII-CORRUPT-A）等舊鏈鎖定為「還原後等於基底 sha」；
本批在該檔新增發布時效接線（`now` 可選參數、`_unreadable`／`_twii_release_lines`／`_regime_release_lines`／`_with_release_lines`）⇒ 在
A-6 還原入口（`tests/test_a6_revert_chain.py::a6_revert_for`）**最前面往前再接一節** `release_axis_revert_for`
（比照 C17／A-6 接鏈作法；⛔ 不動任何舊表／舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工時的 origin/main `80b5c143`（可重跑：`git show 80b5c143:src/services/ui2/real_canonical.py | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組由 difflib 逐區塊自動產生（含必要上下文；每個 new 片段在現行檔恰 1 次、在基底 0 次），並於產生時驗證「依序套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from tests.test_pmi_reason_revert_chain import pmi_reason_revert_for   # 更新的頭節（#1689）：本節的輸入是「已先換回 PMI reason」的檔

REPO = Path(__file__).resolve().parents[1]
FILE = 'src/services/ui2/real_canonical.py'
RELEASE_AXIS_BASE_SHA = '8d0d6a89c352f420d09e7f56a4e7d31dd6d2ce58865cc2e789f92c656dc6c48b'
RELEASE_AXIS_REVERT_PAIRS = (('import re\nfrom datetime import date, datetime\nfrom dataclasses import dataclass\n', 'import re\nfrom dataclasses import dataclass\n'),
 ('from dataclasses import dataclass\nfrom collections.abc import Callable\nfrom typing import Any\n', 'from dataclasses import dataclass\nfrom typing import Any\n'),
 ('from shared.ui2_contract.models import PageVM\nfrom shared import release_contract as RC\nfrom shared.upstream_state import UPSTREAM_TEXT_FETCH_FAILED, upstream_state_text as _upstream_state_text\n', 'from shared.ui2_contract.models import PageVM\nfrom shared.upstream_state import UPSTREAM_TEXT_FETCH_FAILED, upstream_state_text as _upstream_state_text\n'),
 (')\nfrom src.services.ui2 import release_display as RD\nfrom src.services.ui2.market_vm import build_market_page_vm\n', ')\nfrom src.services.ui2.market_vm import build_market_page_vm\n'),
 ('\ndef _with_release_lines(spec: dict, lines: "tuple[str, ...]") -> dict:\n    """明細列附加發布時效句（接在既有 reason 之後；⛔ 改 state／value／計數）。"""\n    reason = "；".join(x for x in (spec.get("reason"), *lines) if x)\n    return {**spec, "reason": reason or None}\n\n\ndef _unreadable(j: "RC.ReleaseJudgement") -> "RC.ReleaseJudgement":\n    """讀取失敗（unavailable：例外／契約錯／未來日／檔壞）＝**是否有值未知**，不是已證缺值 ⇒ 發布時效軸一律「無法判定」\n    （O1 c7614174537 S2／AI2 裁示；⛔ 與 unloaded 的「資料未備」同字）。來源軸（取數失敗等）照舊保留。"""\n    u = RC.ReleaseState.UNDETERMINED\n    return RC.ReleaseJudgement(u, j.source_states, j.source_states[0] if j.source_states else u, "讀取失敗，是否有值未知")\n\n\ndef _twii_release_lines(snap: RealFeedSnapshot, state: str, spec: dict, now: "datetime") -> "tuple[str, ...]":\n    """台股列：資料日／有無值／取數狀態是**已證事實**；twii 資料源（Yahoo ^TWII parquet）不在 `RELEASE_RULES` ⇒ 不對應 source_key，\n    發布時效軸＝無法判定（M2：⛔ 推估下一個發布時點）。距今曆日只做日期算術（已證）；其餘三量＝尚未提供。"""\n    as_of = _iso_date_or_none(spec.get("as_of"))\n    t = snap.twii\n    up = (t.upstream_state if t is not None else "") or ("FETCH_FAILED" if (t is not None and t.has_upstream_error) else "")\n    # has_value 依**事實**（有收盤值）判，⛔ 由卡片狀態反推（O1 c7617375780 S2：有值無日＝無法判定、無值＝資料未備）。\n    # 歧義（有多列、值被刻意隱藏）與讀取失敗＝是否有值未知 ⇒ 無法判定。\n    ambiguous = t is not None and t.as_of_ambiguous and not t.failed\n    has_value = t is not None and bool(t.ok) and not ambiguous\n    j = RC.classify_release_state(now=now, as_of=as_of, has_value=has_value, upstream_state=up,\n                                  evaluated=state != S_NOT_EVALUATED)\n    if state == S_UNAVAILABLE or ambiguous:\n        j = _unreadable(j)\n    return RD.release_axis_lines(j, RC.freshness_dimensions(as_of, now=now))\n\n\ndef _regime_release_lines(snap: RealFeedSnapshot, state: str, now: "datetime") -> "tuple[str, ...]":\n    """位階列：位階契約沒有資料日、無發布規則；發布時效軸交契約單一入口判定（⛔ 顯示層另行改判、⛔ 補日期）。\n    有值＝位階事實已載入（`is_loaded`）且讀取未失敗；「有值但無資料日」由契約判「無法判定」（GPT：資料日期未核則無法判定，#1698）。\n    `not_evaluated`＝真的尚未評估（來源軸）；`unavailable`＝讀取失敗＝無法判定；四量全部尚未提供（⛔ 補 0）。"""\n    r = snap.regime\n    has_value = r is not None and r.is_loaded is True and state not in (S_UNAVAILABLE, S_NOT_EVALUATED)\n    j = RC.classify_release_state(now=now, as_of=None, has_value=has_value, evaluated=state != S_NOT_EVALUATED)\n    if not has_value:       # 未載入（not_evaluated／undeterminable／讀取失敗）＝**未證明無值** ⇒ 無法判定（O1 S1；⛔ 當「資料未備」）\n        j = _unreadable(j)\n    return RD.release_axis_lines(j, None)\n\n\ndef _safe_release_lines(compute: "Callable[[], tuple[str, ...]]") -> "tuple[str, ...]":\n    """發布時效計算的降級邊界（G1 c7614909551）：契約拋任何例外（型別錯／曆缺等）⇒ 該列降級為「發布狀態：無法判定」＋四量「尚未提供」，\n    **不得整頁中斷**，也不影響其他列／頁。⛔ 不 log 例外原文與物件（只吞掉；不轉述 `release_contract` 的訊息／conflicts）。"""\n    try:\n        return compute()\n    except Exception:   # noqa: BLE001 — 降級邊界；固定降級句，⛔ 例外原文\n        return RD.release_axis_lines(None, None)\n\n\ndef _iso_date_or_none(v: object) -> "date | None":\n    """spec 的資料日（ISO 字串）→ `date`；非有效 ISO 日期一律 None（⛔ 猜測）。"""\n    return date.fromisoformat(v) if _is_valid_iso_date(v) else None\n\n\ndef freshness_item_specs(snap: RealFeedSnapshot, now: "datetime | None" = None) -> list[dict]:\n    """🗂「各項明細」八列（固定順序）：已接入兩項由**同一份 snapshot** 的 `freshness_states`／`twii_card_spec`／`regime_spec` 轉述，\n', '\ndef freshness_item_specs(snap: RealFeedSnapshot) -> list[dict]:\n    """🗂「各項明細」八列（固定順序）：已接入兩項由**同一份 snapshot** 的 `freshness_states`／`twii_card_spec`／`regime_spec` 轉述，\n'),
 ('    states = freshness_states(snap)\n    twii = _twii_item_spec(states["twii"], twii_card_spec(snap),\n                           stale_unknown=snap.twii is not None and snap.twii.is_stale is None)\n    regime = _regime_item_spec(states["regime"], regime_spec(snap, "regime", "市場位階"))\n    if RD.RELEASE_AXIS_DRAFT and now is not None:      # 發布時效顯示（草稿；旗標預設關＝本分支不進＝逐位元不變）。⛔ 讀時鐘：now 由殼注入\n        twii = _with_release_lines(twii, _safe_release_lines(lambda: _twii_release_lines(snap, states["twii"], twii, now)))\n        regime = _with_release_lines(regime, _safe_release_lines(lambda: _regime_release_lines(snap, states["regime"], now)))\n    return item_detail_specs({"twii": twii, "regime": regime})\n\n', '    states = freshness_states(snap)\n    return item_detail_specs({\n        "twii": _twii_item_spec(states["twii"], twii_card_spec(snap),\n                                stale_unknown=snap.twii is not None and snap.twii.is_stale is None),\n        "regime": _regime_item_spec(states["regime"], regime_spec(snap, "regime", "市場位階")),\n    })\n\n'),
 ('\ndef _data(snap: RealFeedSnapshot, now: "datetime | None" = None) -> dict:\n    """🗂 資料頁：既有空殼＋DEC-177「資料新鮮度總覽」計數＋W3-P1 預設收合「各項明細」（皆由同一份 snapshot 導出）。"""\n', '\ndef _data(snap: RealFeedSnapshot) -> dict:\n    """🗂 資料頁：既有空殼＋DEC-177「資料新鮮度總覽」計數＋W3-P1 預設收合「各項明細」（皆由同一份 snapshot 導出）。"""\n'),
 ('    """🗂 資料頁：既有空殼＋DEC-177「資料新鮮度總覽」計數＋W3-P1 預設收合「各項明細」（皆由同一份 snapshot 導出）。"""\n    return data_page_canonical(counts_from_states(freshness_states(snap)), items=freshness_item_specs(snap, now))\n\n', '    """🗂 資料頁：既有空殼＋DEC-177「資料新鮮度總覽」計數＋W3-P1 預設收合「各項明細」（皆由同一份 snapshot 導出）。"""\n    return data_page_canonical(counts_from_states(freshness_states(snap)), items=freshness_item_specs(snap))\n\n'),
 ('\ndef real_canonical(page_id: str, snap: RealFeedSnapshot, *, now: "datetime | None" = None) -> dict:\n    """`page_id`×snapshot → canonical dict（`scenario=\'real\'`）。每次回新 dict。"""\n', '\ndef real_canonical(page_id: str, snap: RealFeedSnapshot) -> dict:\n    """`page_id`×snapshot → canonical dict（`scenario=\'real\'`）。每次回新 dict。"""\n'),
 ('    c = {P4_MARKET: lambda: _market(snap), P4_TARGET: lambda: _target(snap),\n         P4_HOLD: _hold, P4_ME: _me, P4_DATA: lambda: _data(snap, now)}[page_id]()\n    if page_id == P4_MARKET:\n', '    c = {P4_MARKET: lambda: _market(snap), P4_TARGET: lambda: _target(snap),\n         P4_HOLD: _hold, P4_ME: _me, P4_DATA: lambda: _data(snap)}[page_id]()\n    if page_id == P4_MARKET:\n'),
 ('def get_real_page_vm(page_id: str, snap: RealFeedSnapshot, *, top_n: int | None = None,\n                     mode: str | None = None, now: "datetime | None" = None) -> PageVM:\n    """Real-data Preview 的 PageVM：沿用既有 VM builder（VM／UI 不因 fake→real 重寫）。"""\n', 'def get_real_page_vm(page_id: str, snap: RealFeedSnapshot, *, top_n: int | None = None,\n                     mode: str | None = None) -> PageVM:\n    """Real-data Preview 的 PageVM：沿用既有 VM builder（VM／UI 不因 fake→real 重寫）。"""\n'),
 ('    """Real-data Preview 的 PageVM：沿用既有 VM builder（VM／UI 不因 fake→real 重寫）。"""\n    canonical = real_canonical(page_id, snap, now=now)\n    if page_id == P4_MARKET:\n', '    """Real-data Preview 的 PageVM：沿用既有 VM builder（VM／UI 不因 fake→real 重寫）。"""\n    canonical = real_canonical(page_id, snap)\n    if page_id == P4_MARKET:\n'))


def release_axis_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本表檔案或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != FILE:
        return code
    counts = [code.count(new) for new, _old in RELEASE_AXIS_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} 發布時效顯示還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組"
    for new, old in RELEASE_AXIS_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_release_axis_revert_is_exact_base_source():
    code = release_axis_revert_for(FILE, pmi_reason_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8")))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == RELEASE_AXIS_BASE_SHA


def test_release_axis_revert_is_idempotent_and_ignores_other_files():
    once = release_axis_revert_for(FILE, pmi_reason_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8")))
    assert release_axis_revert_for(FILE, once) == once
    assert release_axis_revert_for("src/services/ui2/real_feed.py", "x = 1\n") == "x = 1\n"


def test_release_axis_anchors_present_once_in_current_file_and_never_in_base():
    cur = pmi_reason_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8"))
    base = release_axis_revert_for(FILE, cur)
    for new, _old in RELEASE_AXIS_REVERT_PAIRS:
        assert cur.count(new) == 1 and base.count(new) == 0, new[:60]


def test_release_axis_revert_removes_every_release_marker():
    base = release_axis_revert_for(FILE, pmi_reason_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8")))
    for marker in ("release_display", "release_contract", "_with_release_lines", "_twii_release_lines",
                   "_regime_release_lines", "_unreadable", "RELEASE_AXIS"):
        assert marker not in base, marker


def test_a6_entry_calls_this_node_first():
    """A-6 入口必須先呼叫本節（否則舊鏈基底 sha 守衛看到的是本批的新寫法）。"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for
    src = inspect.getsource(a6_revert_for)
    assert "release_axis_revert_for(file_path, pmi_reason_revert_for(file_path, code))" in src     # 最內層先執行：PMI 節（更新頭）→ 本節→…

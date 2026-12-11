"""tests/test_c17_wiring_revert_chain.py — AUD-C17 C3 接入批（`scripts/update_forward_test_freeze.py` 加旗標 `--c17-quarantine`，預設關）的還原鏈新頭節。

`scripts/update_forward_test_freeze.py` 已被 `tests/test_a6_revert_chain.py`（A-6）鎖定為「還原後等於基底 sha」；本批在該檔新增三段（候選組裝／套用 helper、
旗標宣告、旗標內的隔離分支），改動落在比對範圍內 ⇒ 在 A-6 還原函式**最前面往前再接一節** `c17_wiring_revert_for`（比照 A-6／STATION-VIX 接鏈作法；
⛔ 不動 A-6 既有表與基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批從 origin/main `5add3d78` 分支（可重跑：`git show 5add3d78:scripts/update_forward_test_freeze.py | sha256sum`）。測試不依賴 git。
還原組為三段「純新增」：現檔錨點各恰出現一次，換回（刪除）後逐位元組等於基底。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FILE = "scripts/update_forward_test_freeze.py"
C17_BASE_SHA = 'e55af3cf3b38309f72658f9d2a38d701f56ada65c12be2a8e053c8cb38caa695'
C17_REVERT_PAIRS = (('C17_PUBLIC_REASON_CODE = "C17_UNVERIFIED_SNAPSHOT"   # 公開 log 用通用原因碼（不含內部函式名／PR 編號／取數版本）\n\n\ndef _c17_candidates(codes: list[str], meta: dict) -> list[dict]:\n    """AUD-C17 C3 接入：把凍結候選碼配上「本腳本能證明的排序所依賴季別」＝本期＋去年同季（自快照 meta；#1644 契約）。\n\n    季別格式 "{民國年}Q{季}"（與 data_cache/fundamentals 檔名同格式）。⚠ 範圍限制（誠實揭露）：排序另會讀其他季別\n    （跨季趨勢／單季化需前一季），**本函式不推測、不擴取**；manifest 若含此集合以外的季別，由 `_apply_c17_quarantine`\n    fail-closed（不凍結），而不是默默放行。meta 缺 roc_year／season／prev_roc_year、型別不合、季別超範圍，或\n    `prev_roc_year != roc_year-1`（去年同季必須恰為上一民國年）→ ValueError（fail-closed：不推測、不補年份）。**不遞補、不改排序**。\n    """\n    try:\n        roc, season, prev_roc = meta["roc_year"], meta["season"], meta["prev_roc_year"]\n    except (KeyError, TypeError) as _e:\n        raise ValueError(f"快照 meta 缺必要欄位，無法判定排序所依賴季別：{type(_e).__name__}") from _e\n    # 嚴格型別（O1 NIT）：只接受真正的 int（排除 bool／float／str／None；不以 int() 強轉，\'114\'、114.0 一律拒）\n    if any(type(v) is not int for v in (roc, season, prev_roc)):\n        raise ValueError("快照 meta 的 roc_year／season／prev_roc_year 必須為 int（不強轉）")\n    if not 1 <= season <= 4 or roc < 1 or prev_roc < 1:\n        raise ValueError("快照 meta 季別超出範圍")\n    if prev_roc != roc - 1:\n        raise ValueError("快照 meta 的 prev_roc_year 不等於 roc_year-1，無法確認去年同季")\n    _seasons = [f"{roc}Q{season}", f"{prev_roc}Q{season}"]\n    return [{"stock_id": str(c), "seasons": list(_seasons)} for c in codes]\n\n\ndef _apply_c17_quarantine(codes: list[str], meta: dict, *, requested_n: int, manifest=None):\n    """AUD-C17 C3：對「已截成前 N 名」的候選套用離線隔離名單 → (保留碼清單, note, ok)。\n\n    只擋 (股號, 季別) 命中者；**不遞補**（實際樣本可少於 requested_n）；ok=False＝無樣本（不得造成功）。\n    manifest 缺欄／格式錯或候選形狀不合 → 例外（ManifestError／ValueError）上拋，呼叫端 fail-closed。\n    """\n    from shared.c17_quarantine import POPULATION_CAVEAT, apply_quarantine, load_manifest\n    _m = load_manifest() if manifest is None else manifest\n    _cands = _c17_candidates(codes, meta)\n    _covered = {x for c in _cands for x in c["seasons"]}\n    _outside = sorted({str(e["season"]) for e in _m} - _covered)\n    if _outside:\n        # manifest 含候選所帶季別以外的季別 → 該列在本次凍結不會被比對（會默默放行）→ fail-closed，須先更新 manifest／契約\n        raise ValueError(f"manifest 含候選季別集合以外的季別 {_outside}（候選 seasons={sorted(_covered)}），不凍結")\n    _res = apply_quarantine(_cands, _m, requested_n=requested_n)\n    # 公開 Actions log：只印通用原因碼（細節留 manifest；G1 SHOULD-1：不外露內部函式名／PR 編號／取數版本）\n    _note = (f"requested_n={_res.requested_n} actual_n={_res.actual_n} excluded={len(_res.excluded)}"\n             + "".join(f"；{x.stock_id}@{x.season}：{C17_PUBLIC_REASON_CODE}" for x in _res.excluded)\n             + f"｜{POPULATION_CAVEAT}" + ("｜無樣本（不構成成功）" if _res.actual_n == 0 else ""))\n    return [c["stock_id"] for c in _res.kept], _note, _res.ok\n\n\n', ''), ('    # 退出碼語意（C17 旗標開啟時）：1＝無法證明隔離已正確套用（fail-closed，不凍結）；0＋`::warning::`＝隔離後無樣本、刻意不凍結（非成功）。\n', ''), ('    ap.add_argument("--c17-quarantine", action="store_true", default=False,\n                    help="AUD-C17 C3：凍結前套用離線隔離名單（shared/c17_quarantine_manifest.json）。"\n                         "預設關＝正式產出不變；啟用須具名 Gate（會改公開不可逆凍結結果），只自下一合格 cohort 生效")\n', ''), ('    if args.c17_quarantine:\n        # 旗標預設關（正式產出不變）。啟用＝fail-closed：任何無法證明隔離已正確套用之情形 → 不凍結（exit 1，log 原因）。\n        try:\n            from src.data.stock.fundamentals_snapshot_loader import load_fundamentals_snapshot\n            _meta = load_fundamentals_snapshot()[2]   # st.cache_data（TTL 1 日）：與 get_ranked_picks 內部同一份快取，第二次為 cache hit、無額外 IO\n            _codes, _qnote, _qok = _apply_c17_quarantine(_codes, _meta, requested_n=len(_codes))   # 截取後、隔離前的候選數（≠ --top-n；池短於 top_n 時不失真）\n        except Exception as _e:  # noqa: BLE001 — manifest／meta／候選形狀任一失敗：寧可不凍結，不得放行未隔離候選\n            print(f"[ft_freeze] ❌ C17 隔離無法套用，本次不凍結：{type(_e).__name__}: {scrub_secrets(str(_e))}")\n            return 1\n        print(f"[ft_freeze] C17 quarantine: {_qnote}")\n        if not _qok:\n            print("::warning::[ft_freeze] C17 隔離後無樣本 → 本月刻意不凍結（exit 0＝刻意不凍結，非成功；不遞補）")\n            print("[ft_freeze] ⚠️ C17 隔離後無樣本 → 本月不凍結（不遞補、不造成功），exit 0。")\n            return 0\n\n', ''))


def c17_wiring_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本表檔案或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != FILE:
        return code
    counts = [code.count(new) for new, _old in C17_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} C17 接入還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組"
    for new, old in C17_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def _cur_without_q34() -> str:
    """Q34 節（更新）先換回，C17 錨點才對得上（鏈序：最新節在最前）。"""
    from tests.test_c17_manifest_revert_chain import q34_manifest_revert_for
    return q34_manifest_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8"))


def test_c17_wiring_revert_is_exact_base_source():
    code = c17_wiring_revert_for(FILE, _cur_without_q34())
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == C17_BASE_SHA


def test_c17_wiring_revert_is_idempotent_and_ignores_other_files():
    once = c17_wiring_revert_for(FILE, _cur_without_q34())
    assert c17_wiring_revert_for(FILE, once) == once
    assert c17_wiring_revert_for("src/services/other.py", "x") == "x"


def test_c17_wiring_anchors_present_once_in_current_file_and_never_in_base():
    cur = _cur_without_q34()
    base = c17_wiring_revert_for(FILE, cur)
    for new, _old in C17_REVERT_PAIRS:
        assert cur.count(new) == 1 and new not in base


def test_c17_wiring_pairs_are_pure_additions_gated_by_flag():
    """本批只准『純新增』且與 C17 旗標相關（不改任何既有行）。"""
    for new, old in C17_REVERT_PAIRS:
        assert old == ""
        assert "c17" in new.lower() or "C17" in new

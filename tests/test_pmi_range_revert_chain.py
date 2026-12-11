"""test_pmi_range_revert_chain.py — Q40 D4 PMI 範圍判缺

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 在各鏈頭**往前再接一節**：`asof_only_revert`、`station_vix_revert_for` 開頭先呼叫本節 `pmi_range_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PMI_RANGE_BASE_SHA = {'src/compute/macro/dated_inputs.py': '1a4da9013090f084c0cd39577fc155c5c4f27a1142453d65da74728655711758',
 'src/services/official_pmi_cache_fact_service.py': '86a4125cef6538c5fb80adf1b1a1d52d4ce11493566a584b3761a6a7c4ef90b2'}
PMI_RANGE_REVERT_PAIRS = {'src/compute/macro/dated_inputs.py': (('from shared.pcr_scale import normalize_pcr_to_ratio\n'
                                        'from shared.pmi_range import IN_SANITY, classify_pmi\n'
                                        'from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN\n'
                                        '\n',
                                        'from shared.pcr_scale import normalize_pcr_to_ratio\n\n'),
                                       ('               else f"台灣 PMI 數值非有限值（{pmi_raw!r}），不計分")\n'
                                        '    if pmi_val is not None and classify_pmi(pmi_val) != IN_SANITY:\n'
                                        '        # Q40 D4（AI2 裁：與前月對稱）：[30,70] 外一律判缺；原始觀測保留、SSOT 不變、不補值\n'
                                        '        pmi_why = (f"台灣 PMI 數值 {pmi_val!r} 超出合理範圍 "\n'
                                        '                   f"[{PMI_VALID_MIN:g}, {PMI_VALID_MAX:g}]，不計分")\n'
                                        '        pmi_val = None\n'
                                        '    out = {KEY_PMI: _monthly(KEY_PMI, pmi_val, '
                                        'coerce_month_start(pmi_d.get("date")),\n',
                                        '               else f"台灣 PMI 數值非有限值（{pmi_raw!r}），不計分")\n'
                                        '    out = {KEY_PMI: _monthly(KEY_PMI, pmi_val, '
                                        'coerce_month_start(pmi_d.get("date")),\n'),
                                       ('                            f"（{\'、\'.join(repr(float(v)) for v in '
                                        'parsed)}），不猜哪一列對"))}\n'
                                        '    if classify_pmi(first) != IN_SANITY:\n'
                                        '        # Q40 D4：原始觀測已入庫保留，但超出正式消費合理範圍（SSOT PMI_VALID_MIN/MAX）→ '
                                        '判缺，不計分\n'
                                        '        return {KEY_PMI_PREV: DatedValue(\n'
                                        '            None, KEY_PMI_PREV, SRC_PMI_PREV,\n'
                                        '            missing_reason=(f"前一資料月 {target_s} 的 PMI 值 {first!r} '
                                        '超出合理範圍 "\n'
                                        '                            f"[{PMI_VALID_MIN:g}, '
                                        '{PMI_VALID_MAX:g}]，不計分（原始觀測保留於歷史）"))}\n'
                                        '    source = SRC_PMI_PREV + (f"；原始來源：{\'、\'.join(srcs)}" if srcs '
                                        'else "")\n',
                                        '                            f"（{\'、\'.join(repr(float(v)) for v in '
                                        'parsed)}），不猜哪一列對"))}\n'
                                        '    source = SRC_PMI_PREV + (f"；原始來源：{\'、\'.join(srcs)}" if srcs '
                                        'else "")\n')),
 'src/services/official_pmi_cache_fact_service.py': (('from shared.freshness_policy import FreshnessStatus, '
                                                      'assess_monthly\n'
                                                      'from shared.release_contract import ReleaseState\n'
                                                      'from src.data.macro.official_pmi_csv import '
                                                      'PmiCsvResult, parse_pmi_csv\n',
                                                      'from shared.freshness_policy import FreshnessStatus, '
                                                      'assess_monthly\n'
                                                      'from src.data.macro.official_pmi_csv import '
                                                      'PmiCsvResult, parse_pmi_csv\n'),
                                                     ('    raise ValueError("unexpected policy '
                                                      'status")             # 有資料月時 L0 不會回 '
                                                      'MISSING；真的來了就大聲失敗\n'
                                                      '\n'
                                                      '\n'
                                                      '# ── Q40 D6：資料月／發布可得／取得／產出 run 分列（純函式；不改快取 '
                                                      'schema、不取數）──\n'
                                                      'TIMELINE_UNDETERMINED = ReleaseState.UNDETERMINED   # '
                                                      '沿用 #1695 契約記號，不自造字串\n'
                                                      '\n'
                                                      '\n'
                                                      '@dataclass(frozen=True)\n'
                                                      'class OfficialPmiTimeline:\n'
                                                      '    """四條時間軸分列；證據缺＝`UNDETERMINED`（⛔ 不以另一軸頂替、不補值）。\n'
                                                      '\n'
                                                      '    - `data_month`：統計月（fact.result.as_of；fact 非 ok → '
                                                      'None）。\n'
                                                      '    - `publish_rule`：repo '
                                                      '內登載的發布規則（`MACRO_PUBLICATION_LAG_DAYS["ism_pmi"]`登記 '
                                                      '1，語意＝次月 1 日起算＋1 日曆天；\n'
                                                      '      repo 註解稱「月後第 1 '
                                                      '營業日」與計算不同，營業日曆未證）；`publish_rule_verified` 恆為 '
                                                      'False（官方公告日未經本 repo 實證 → 欠證＝未評）。\n'
                                                      '    - `publish_available`：發布可得日——規則未驗證，恆 '
                                                      '`UNDETERMINED`。\n'
                                                      '    - `fetched_at`：快取內的取得時間（原字串）；缺 → `UNDETERMINED`。\n'
                                                      '    - `producer_run`：快取 meta 未記錄產出 run → 恆 '
                                                      '`UNDETERMINED`。\n'
                                                      '    - '
                                                      '記號：`UNDETERMINED`＝`ReleaseState.UNDETERMINED`（#1695 '
                                                      '契約）；`PMI_LAG_KEY="ism_pmi"` 為歷史誤稱，實為台灣製造業 PMI。\n'
                                                      '    """\n'
                                                      '    data_month: date | None\n'
                                                      '    publish_rule: str\n'
                                                      '    publish_rule_verified: bool\n'
                                                      '    publish_available: str | ReleaseState\n'
                                                      '    fetched_at: str | ReleaseState\n'
                                                      '    producer_run: str | ReleaseState\n'
                                                      '\n'
                                                      '\n'
                                                      'def _verified_fetched_at(raw: object) -> str | '
                                                      'ReleaseState:\n'
                                                      '    """取得時間須為可解析且帶時區的 ISO 字串，否則 '
                                                      'UNDETERMINED（不猜時區）。"""\n'
                                                      '    if not isinstance(raw, str) or not raw:\n'
                                                      '        return TIMELINE_UNDETERMINED\n'
                                                      '    try:\n'
                                                      '        dt = datetime.fromisoformat(raw.replace("Z", '
                                                      '"+00:00"))\n'
                                                      '    except ValueError:\n'
                                                      '        return TIMELINE_UNDETERMINED\n'
                                                      '    return raw if dt.tzinfo is not None else '
                                                      'TIMELINE_UNDETERMINED\n'
                                                      '\n'
                                                      '\n'
                                                      'def build_official_pmi_timeline(fact: '
                                                      'OfficialPmiFact) -> OfficialPmiTimeline:\n'
                                                      '    """四軸時間線（純函式）：fact 非 ok 或欠證之軸一律 UNDETERMINED；非 '
                                                      'OfficialPmiFact → TypeError。\n'
                                                      '\n'
                                                      '    ⚠️ `PMI_LAG_KEY="ism_pmi"` 是歷史誤稱：該 key 實為**台灣製造業 '
                                                      'PMI**（非美國 ISM）。\n'
                                                      '    """\n'
                                                      '    if not isinstance(fact, OfficialPmiFact):\n'
                                                      '        raise TypeError("fact must be an '
                                                      'OfficialPmiFact")\n'
                                                      '    ok = fact.ok\n'
                                                      '    fa = _verified_fetched_at(fact.fetched_at) if ok '
                                                      'else TIMELINE_UNDETERMINED\n'
                                                      '    return OfficialPmiTimeline(\n'
                                                      '        data_month=fact.result.as_of if ok else '
                                                      'None,\n'
                                                      '        publish_rule=(f"{PMI_LAG_KEY}:登記延遲 '
                                                      'lag_days=1（次月1日起算＋1日曆天，非營業日）；"\n'
                                                      '                      "repo '
                                                      '註解稱「月後第1營業日」與計算不同，營業日曆與官方公告日未證"),\n'
                                                      '        publish_rule_verified=False,\n'
                                                      '        publish_available=TIMELINE_UNDETERMINED,\n'
                                                      '        fetched_at=fa,\n'
                                                      '        producer_run=TIMELINE_UNDETERMINED,\n'
                                                      '    )\n',
                                                      '    raise ValueError("unexpected policy '
                                                      'status")             # 有資料月時 L0 不會回 '
                                                      'MISSING；真的來了就大聲失敗\n'))}


def pmi_range_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = PMI_RANGE_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} PMI_RANGE 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_pmi_range_revert_is_exact_base_source():
    assert set(PMI_RANGE_REVERT_PAIRS) == set(PMI_RANGE_BASE_SHA)
    for rel in sorted(PMI_RANGE_REVERT_PAIRS):
        code = pmi_range_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == PMI_RANGE_BASE_SHA[rel], rel
        assert pmi_range_revert_for(rel, code) == code, rel


def test_pmi_range_anchors_present_once_and_never_in_base():
    for rel, pairs in PMI_RANGE_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = pmi_range_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_pmi_range_revert_ignores_other_files():
    assert pmi_range_revert_for("src/services/other.py", "x") == "x"


def test_chain_heads_call_pmi_range_first():
    """鏈頭必須先呼叫本節，再處理自己的表。"""
    import inspect

    from tests.test_asof_revert_chain import asof_only_revert
    from tests.test_station_vix_revert_chain import station_vix_revert_for
    a = inspect.getsource(asof_only_revert)
    assert a.index("pmi_range_revert_for") < a.index("station_vix_revert_for")
    assert "pmi_range_revert_for" in inspect.getsource(station_vix_revert_for)

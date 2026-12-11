"""test_c17_manifest_revert_chain.py — Q34 C17 manifest schema_version=2（shared/c17_quarantine.py 新增 v2 驗證；scripts/update_forward_test_freeze.py 新增反向覆蓋檢查）的還原鏈新頭節

本批改動之檔被舊鏈（A-6／C17 接入批 #1679 …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 接在 `test_a6_revert_chain.a6_revert_for` 與 `test_c17_wiring_revert_chain` 之前（本節最新：q34 → fh_b5y（若已合入）→ c17 → sink → A-6 本體）：`q34_manifest_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ main 771b4513（含 #1679）（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
Q34_MANIFEST_BASE_SHA = {'scripts/update_forward_test_freeze.py': 'a4f1af632e62725459a53171b440680437d4dc4b6df8e0453ff0693aea99caae',
 'shared/c17_quarantine.py': '2b7b3dcb4692d527394d1c371a04ebd5666f264e1b72214807dc5f8bab75c905'}
Q34_MANIFEST_REVERT_PAIRS = {'scripts/update_forward_test_freeze.py': (('    from shared.c17_quarantine import POPULATION_CAVEAT, '
                                            'apply_quarantine, load_manifest_v2\n'
                                            '    _eff = None\n'
                                            '    if manifest is None:\n'
                                            '        _m, _mmeta = load_manifest_v2()                   # '
                                            'Q34：schema_version=2 嚴格驗證（v1／未知版本／回退／畸形→例外→呼叫端 fail-closed）\n'
                                            '        _eff = _mmeta.effective_quarters\n'
                                            '    else:\n'
                                            '        _m = manifest                                     # '
                                            '注入路徑（單測）：沿用既有 entries 契約；覆蓋檢查見 effective_quarters 參數\n'
                                            '    _cands = _c17_candidates(codes, meta)\n'
                                            '    _covered = {x for c in _cands for x in c["seasons"]}\n'
                                            '    _outside = sorted({str(e["season"]) for e in _m} - '
                                            '_covered)\n'
                                            '    if _outside:\n'
                                            '        # manifest 含候選所帶季別以外的季別 → 該列在本次凍結不會被比對（會默默放行）→ '
                                            'fail-closed，須先更新 manifest／契約\n'
                                            '        raise ValueError(f"manifest 含候選季別集合以外的季別 {_outside}（候選 '
                                            'seasons={sorted(_covered)}），不凍結")\n'
                                            '    if _eff is not None and _cands and _cands[0]["seasons"][0] '
                                            'not in _eff:\n'
                                            '        # Q34：反向覆蓋——當期未被人工宣告的 effective_quarters 涵蓋 → '
                                            'fail-closed（不得以空名單／殘留舊列靜默放行）\n'
                                            '        raise ValueError("manifest 未涵蓋當期季別（需人工更新 manifest '
                                            '後才可凍結）")\n',
                                            '    from shared.c17_quarantine import POPULATION_CAVEAT, '
                                            'apply_quarantine, load_manifest\n'
                                            '    _m = load_manifest() if manifest is None else manifest\n'
                                            '    _cands = _c17_candidates(codes, meta)\n'
                                            '    _covered = {x for c in _cands for x in c["seasons"]}\n'
                                            '    _outside = sorted({str(e["season"]) for e in _m} - '
                                            '_covered)\n'
                                            '    if _outside:\n'
                                            '        # manifest 含候選所帶季別以外的季別 → 該列在本次凍結不會被比對（會默默放行）→ '
                                            'fail-closed，須先更新 manifest／契約\n'
                                            '        raise ValueError(f"manifest 含候選季別集合以外的季別 {_outside}（候選 '
                                            'seasons={sorted(_covered)}），不凍結")\n'),),
 'shared/c17_quarantine.py': (('\nimport datetime as _dt\nimport json\n', '\nimport json\n'),
                              ('_SEASON_RE = re.compile(r"^\\d{3}Q[1-4]$")\n'
                               '#: Q34（GPT c7581270667 01:20Z／AI2 定案 02:01Z）manifest schema_version=2：只接受 '
                               '2；缺或未知＝拒收（fail-closed）。\n'
                               'MANIFEST_SCHEMA_VERSION = 2\n'
                               '#: manifest_version 下限（程式常數；⛔ 不放 manifest 檔）。每次更新 manifest 的同一 PR 必須同步 bump '
                               '本常數（只防事後回退／衝突合併回舊檔）。\n'
                               'C17_MIN_MANIFEST_VERSION = 1\n'
                               '_MANIFEST_V2_KEYS = {"_comment", "version", "entries", "schema_version", '
                               '"manifest_version",\n'
                               '                     "effective_quarters", "generated_at", "basis", '
                               '"reviewed_by"}\n'
                               '_GENERATED_AT_RE = '
                               're.compile(r"^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}(:\\d{2})?(Z|\\+00:00)$")   '
                               '# 拒：緊湊式／微秒／空白分隔／-00:00\n'
                               '_BASIS_RE = re.compile(r"^(PR#\\d+|[0-9a-f]{7,40})$")\n'
                               '_ROLE_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")\n'
                               'POPULATION_CAVEAT = "排序母體有效性無法證明（同號錯值離線不可偵）→ 下一 cohort 凍結不可判；本名單僅已知可見子集"\n',
                               '_SEASON_RE = re.compile(r"^\\d{3}Q[1-4]$")\n'
                               'POPULATION_CAVEAT = "排序母體有效性無法證明（同號錯值離線不可偵）→ 下一 cohort 凍結不可判；本名單僅已知可見子集"\n'),
                              ('    return QuarantineResult(tuple(kept), tuple(excluded), int(requested_n), '
                               'n, n > 0, note)\n'
                               '\n'
                               '\n'
                               '# ── Q34：manifest '
                               'schema_version=2（版本／生效當期／證據欄；人工逐季宣告，不由程式導出）──────────────────────────\n'
                               '@dataclass(frozen=True)\n'
                               'class ManifestMeta:\n'
                               '    """v2 manifest 的已驗證後設資料。`reviewed_by` '
                               '只是角色碼＝人工宣告（attestation），**不是身分驗證**；不得出現在任何公開 log。"""\n'
                               '    schema_version: int\n'
                               '    manifest_version: int\n'
                               '    effective_quarters: Tuple[str, ...]\n'
                               '    generated_at: str\n'
                               '    basis: str\n'
                               '    reviewed_by: str\n'
                               '\n'
                               '\n'
                               'def _prev_year_same_quarter(q: str) -> str:\n'
                               '    return f"{int(q[:3]) - 1:03d}{q[3:]}" if int(q[:3]) > 1 else q\n'
                               '\n'
                               '\n'
                               'def _parse_utc_aware(v: object) -> "_dt.datetime":\n'
                               '    """ISO 8601；必須 UTC aware（utcoffset()==0；`Z`／`+00:00`）。+08:00 等非 '
                               'UTC、naive、非 ISO 一律拒收（不正規化）。"""\n'
                               '    if not (isinstance(v, str) and v.strip()):\n'
                               '        raise ManifestError("manifest.generated_at missing or empty")\n'
                               '    raw = v.strip()\n'
                               '    if not _GENERATED_AT_RE.match(raw):\n'
                               '        raise ManifestError("manifest.generated_at must be ISO 8601 extended '
                               'form (YYYY-MM-DDTHH:MM[:SS]Z)")\n'
                               '    try:\n'
                               '        d = _dt.datetime.fromisoformat(raw[:-1] + "+00:00" if '
                               'raw.endswith("Z") else raw)\n'
                               '    except ValueError as e:\n'
                               '        raise ManifestError("manifest.generated_at is not ISO 8601") from e\n'
                               '    if d.tzinfo is None or d.utcoffset() != _dt.timedelta(0):\n'
                               '        raise ManifestError("manifest.generated_at must be timezone-aware '
                               'UTC (offset 0)")\n'
                               '    return d\n'
                               '\n'
                               '\n'
                               'def validate_manifest_v2(data: object, *, now: "_dt.datetime | None" = None) '
                               '-> Tuple[Tuple[Mapping, ...], ManifestMeta]:\n'
                               '    """Q34：嚴格驗證 v2 manifest → (entries, meta)。⛔ v1（無 '
                               'schema_version）或未知版本一律拒收；舊鍵 `version` 可並存、不作判定。\n'
                               '    effective_quarters 只能恰含一季＝人工宣告的當期（S-1）；entries.season ⊆ {當期, '
                               '去年同季}（載入期不變量）。\n'
                               '    generated_at 須 UTC aware 且 ≤ 執行當下（S-2）；manifest_version 須 type is int 且 '
                               '≥ C17_MIN_MANIFEST_VERSION（S-3）。"""\n'
                               '    if not isinstance(data, Mapping):\n'
                               '        raise ManifestError("manifest root must be an object")\n'
                               '    extra = set(data) - _MANIFEST_V2_KEYS\n'
                               '    if extra:\n'
                               '        raise ManifestError(f"unexpected manifest keys: {sorted(extra)}")\n'
                               '    sv = data.get("schema_version")\n'
                               '    if type(sv) is not int or sv != MANIFEST_SCHEMA_VERSION:\n'
                               '        raise ManifestError("manifest.schema_version must be int 2 '
                               '(legacy/unknown manifest rejected; human update required)")\n'
                               '    mv = data.get("manifest_version")\n'
                               '    if type(mv) is not int:\n'
                               '        raise ManifestError("manifest.manifest_version must be int")\n'
                               '    if mv < C17_MIN_MANIFEST_VERSION:\n'
                               '        raise ManifestError("manifest.manifest_version below required '
                               'floor")\n'
                               '    eq = data.get("effective_quarters")\n'
                               '    if not isinstance(eq, list) or len(eq) != 1 or not isinstance(eq[0], '
                               'str) or not _SEASON_RE.match(eq[0]):\n'
                               '        raise ManifestError("manifest.effective_quarters must be a list of '
                               'exactly one \'NNNQn\' string (the declared current quarter)")\n'
                               '    gen = _parse_utc_aware(data.get("generated_at"))\n'
                               '    _now = now if now is not None else _dt.datetime.now(_dt.timezone.utc)\n'
                               '    if gen > _now:\n'
                               '        raise ManifestError("manifest.generated_at is in the future")\n'
                               '    basis = data.get("basis")\n'
                               '    if not isinstance(basis, str) or not _BASIS_RE.match(basis):\n'
                               '        raise ManifestError("manifest.basis must be \'PR#NNNN\' or a 7-40 '
                               'hex commit id")\n'
                               '    rb = data.get("reviewed_by")\n'
                               '    if not isinstance(rb, str) or not _ROLE_RE.match(rb):\n'
                               '        raise ManifestError("manifest.reviewed_by must be a role code '
                               '(attestation, not identity)")\n'
                               '    entries = validate_manifest({"entries": data.get("entries")})        # '
                               '逐列檢查沿用 v1 驗證（不放寬）\n'
                               '    allowed = {eq[0], _prev_year_same_quarter(eq[0])}\n'
                               '    bad = sorted({str(e["season"]) for e in entries} - allowed)\n'
                               '    if bad:\n'
                               '        raise ManifestError(f"manifest.entries season outside {{current, '
                               'prior-year same quarter}}: {bad}")\n'
                               '    return entries, ManifestMeta(sv, mv, (eq[0],), gen.isoformat(), basis, '
                               'rb)\n'
                               '\n'
                               '\n'
                               'def load_manifest_v2(path: Path | str = MANIFEST_PATH, *, now: "_dt.datetime '
                               '| None" = None) -> Tuple[Tuple[Mapping, ...], ManifestMeta]:\n'
                               '    """讀並嚴格驗證 v2 manifest（旗標開啟路徑專用）。v1 檔→ManifestError（呼叫端 fail-closed，exit '
                               '1）。"""\n'
                               '    return '
                               'validate_manifest_v2(json.loads(Path(path).read_text(encoding="utf-8")), '
                               'now=now)\n',
                               '    return QuarantineResult(tuple(kept), tuple(excluded), int(requested_n), '
                               'n, n > 0, note)\n'))}


def q34_manifest_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = Q34_MANIFEST_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} Q34_MANIFEST 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_q34_manifest_revert_is_exact_base_source():
    assert set(Q34_MANIFEST_REVERT_PAIRS) == set(Q34_MANIFEST_BASE_SHA)
    for rel in sorted(Q34_MANIFEST_REVERT_PAIRS):
        code = q34_manifest_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == Q34_MANIFEST_BASE_SHA[rel], rel
        assert q34_manifest_revert_for(rel, code) == code, rel


def test_q34_manifest_anchors_present_once_and_never_in_base():
    for rel, pairs in Q34_MANIFEST_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = q34_manifest_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_q34_manifest_revert_ignores_other_files():
    assert q34_manifest_revert_for("src/services/other.py", "x") == "x"


def test_a6_entry_applies_q34_node_first():
    """鏈序鎖：q34（最新）→ c17 → sink → A-6 本體；c17 鏈測試入口同樣先套本節。"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for
    a = inspect.getsource(a6_revert_for)
    body = a[a.index("return "):]
    assert body.index("q34_manifest_revert_for(") > body.index("c17_wiring_revert_for(")   # 結構斷言：q34 在 c17 更內層（先套）；日後新節插入不致誤紅

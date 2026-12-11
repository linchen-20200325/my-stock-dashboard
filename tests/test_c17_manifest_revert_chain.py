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
Q34_MANIFEST_REVERT_PAIRS = {'scripts/update_forward_test_freeze.py': (('import argparse\nimport re\nimport datetime as _dt\n',
                                            'import argparse\nimport datetime as _dt\n'),
                                           ('def _c17_candidates(codes: list[str], meta: dict, '
                                            'loaded_seasons: "tuple[str, ...] | None" = None) -> '
                                            'list[dict]:\n',
                                            'def _c17_candidates(codes: list[str], meta: dict) -> '
                                            'list[dict]:\n'),
                                           ('    if loaded_seasons is not None:\n'
                                            '        # Q34（P1 c7617783502）：R3 '
                                            '跨季趨勢讀快照目錄內**全部**已載入季別；依賴集合＝{當期, 去年同季} ∪ 已載入季別（當期在前，順序穩定）\n'
                                            '        if (isinstance(loaded_seasons, (str, bytes)) or not '
                                            'all(isinstance(x, str) and re.fullmatch(r"[0-9]{3}Q[1-4]", x) '
                                            'for x in loaded_seasons)):\n'
                                            '            raise ValueError("loaded_seasons 必須是 \'NNNQn\' '
                                            '字串序列")\n'
                                            '        _seasons += sorted(set(loaded_seasons) - '
                                            'set(_seasons))\n'
                                            '    return [{"stock_id": str(c), "seasons": list(_seasons)} for '
                                            'c in codes]\n'
                                            '\n'
                                            '\n'
                                            '_REQUIRED_MARKETS = ("sii", "otc")   # 與 '
                                            'fundamentals_snapshot_loader._MARKETS 同值（載入器私有常數；由測試釘住相等）\n'
                                            '\n'
                                            '\n'
                                            'def _loaded_snapshot_seasons() -> tuple[str, ...]:\n'
                                            '    """快照目錄內實際已載入的全部季別（R3 跨季趨勢的實際讀入範圍；本機唯讀、無網路）。讀不到／空／缺欄 → '
                                            'ValueError（fail-closed，不猜）。"""\n'
                                            '    from src.data.stock.fundamentals_snapshot_loader import '
                                            'load_all_fundamentals_quarters\n'
                                            '    _df = load_all_fundamentals_quarters()\n'
                                            '    if _df is None or getattr(_df, "empty", True) or not '
                                            '{"roc_year", "season", "market"} <= set(_df.columns):\n'
                                            '        raise ValueError("無法判定快照已載入季別（空或缺 '
                                            'roc_year／season／market 欄），不凍結")\n'
                                            '    _pairs = _df[["roc_year", "season", '
                                            '"market"]].drop_duplicates()\n'
                                            '    _markets: dict = {}\n'
                                            '    for _r, _s, _m in zip(_pairs["roc_year"].tolist(), '
                                            '_pairs["season"].tolist(), _pairs["market"].tolist()):\n'
                                            '        if not (float(_r).is_integer() and '
                                            'float(_s).is_integer() and 1 <= int(_s) <= 4 and int(_r) >= '
                                            '1):\n'
                                            '            raise ValueError("快照季別欄位值不合法，不凍結")\n'
                                            '        _markets.setdefault(f"{int(_r):03d}Q{int(_s)}", '
                                            'set()).add(str(_m))\n'
                                            '    _incomplete = sorted(q for q, ms in _markets.items() if not '
                                            'set(_REQUIRED_MARKETS) <= ms)\n'
                                            '    if _incomplete:\n'
                                            '        # 市場別（上市／上櫃）缺任一＝該季依賴不完整 → fail-closed（不以單一市場宣稱該季已涵蓋）\n'
                                            '        raise ValueError(f"快照季別市場別不齊備 {_incomplete}，不凍結")\n'
                                            '    return tuple(sorted(_markets))\n'
                                            '\n'
                                            '\n'
                                            'def _apply_c17_quarantine(codes: list[str], meta: dict, *, '
                                            'requested_n: int, manifest=None,\n'
                                            '                          loaded_seasons: "tuple[str, ...] | '
                                            'None" = None, covered_quarters: "tuple[str, ...] | None" = '
                                            'None):\n'
                                            '    """AUD-C17 C3：對「已截成前 N 名」的候選套用離線隔離名單 → (保留碼清單, note, ok)。\n'
                                            '\n'
                                            '    只擋 (股號, 季別) 命中者；**不遞補**（實際樣本可少於 '
                                            'requested_n）；ok=False＝無樣本（不得造成功）。\n'
                                            '    manifest 缺欄／格式錯或候選形狀不合 → 例外（ManifestError／ValueError）上拋，呼叫端 '
                                            'fail-closed。\n'
                                            '    """\n'
                                            '    from shared.c17_quarantine import POPULATION_CAVEAT, '
                                            'apply_quarantine, load_manifest_v2\n'
                                            '    _eff = None\n'
                                            '    if manifest is None:\n'
                                            '        _m, _mmeta = load_manifest_v2()                   # '
                                            'Q34：schema_version=2 嚴格驗證（v1／未知版本／回退／畸形→例外→呼叫端 fail-closed）\n'
                                            '        _eff = _mmeta.effective_quarters\n'
                                            '        covered_quarters = _mmeta.covered_quarters\n'
                                            '    else:\n'
                                            '        _m = manifest                                     # '
                                            '注入路徑（單測）：沿用既有 entries 契約；覆蓋檢查見 effective_quarters 參數\n'
                                            '    if loaded_seasons is None and manifest is None:\n'
                                            '        # production 路徑（manifest=None）必須帶實際已載入季別；注入 manifest '
                                            '的單測路徑才可省略（沿用僅當期＋去年同季，非 production）\n'
                                            '        raise '
                                            'ValueError("缺少快照已載入季別（loaded_seasons），無法證明依賴季別全覆蓋，不凍結")\n'
                                            '    _cands = _c17_candidates(codes, meta, loaded_seasons)\n'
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
                                            '後才可凍結）")\n'
                                            '    if covered_quarters is not None and _cands:\n'
                                            '        _uncovered = sorted(set(_cands[0]["seasons"]) - '
                                            'set(covered_quarters))\n'
                                            '        if _uncovered:\n'
                                            '            # Q34：manifest 列／候選（依賴）季別集合／快照已載入季別三者須同步；任一季未被 '
                                            'manifest 宣告涵蓋 → fail-closed\n'
                                            '            raise ValueError(f"manifest 未涵蓋依賴季別 '
                                            '{_uncovered}（需人工更新 manifest 後才可凍結）")\n',
                                            '    return [{"stock_id": str(c), "seasons": list(_seasons)} for '
                                            'c in codes]\n'
                                            '\n'
                                            '\n'
                                            'def _apply_c17_quarantine(codes: list[str], meta: dict, *, '
                                            'requested_n: int, manifest=None):\n'
                                            '    """AUD-C17 C3：對「已截成前 N 名」的候選套用離線隔離名單 → (保留碼清單, note, ok)。\n'
                                            '\n'
                                            '    只擋 (股號, 季別) 命中者；**不遞補**（實際樣本可少於 '
                                            'requested_n）；ok=False＝無樣本（不得造成功）。\n'
                                            '    manifest 缺欄／格式錯或候選形狀不合 → 例外（ManifestError／ValueError）上拋，呼叫端 '
                                            'fail-closed。\n'
                                            '    """\n'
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
                                            'seasons={sorted(_covered)}），不凍結")\n'),
                                           ('            _codes, _qnote, _qok = '
                                            '_apply_c17_quarantine(_codes, _meta, requested_n=len(_codes), '
                                            'loaded_seasons=_loaded_snapshot_seasons())   # 截取後、隔離前的候選數（≠ '
                                            '--top-n；池短於 top_n 時不失真）\n',
                                            '            _codes, _qnote, _qok = '
                                            '_apply_c17_quarantine(_codes, _meta, requested_n=len(_codes))   '
                                            '# 截取後、隔離前的候選數（≠ --top-n；池短於 top_n 時不失真）\n')),
 'shared/c17_quarantine.py': (('\nimport datetime as _dt\nimport json\n', '\nimport json\n'),
                              ('_SEASON_RE = re.compile(r"^[0-9]{3}Q[1-4]$")\n'
                               '#: Q34（GPT c7581270667 01:20Z／AI2 定案 02:01Z）manifest schema_version=2：只接受 '
                               '2；缺或未知＝拒收（fail-closed）。\n'
                               'MANIFEST_SCHEMA_VERSION = 2\n'
                               '#: manifest_version 下限（程式常數；⛔ 不放 manifest 檔）。每次更新 manifest 的同一 PR 必須同步 bump '
                               '本常數（只防事後回退／衝突合併回舊檔）。\n'
                               'C17_MIN_MANIFEST_VERSION = 1\n'
                               '_MANIFEST_V2_KEYS = {"_comment", "version", "entries", "schema_version", '
                               '"manifest_version",\n'
                               '                     "effective_quarters", "covered_quarters", '
                               '"generated_at", "basis", "reviewed_by",\n'
                               '                     "snapshot_source", "snapshot_updated_at"}\n'
                               '_GENERATED_AT_RE = '
                               're.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2})?(Z|\\+00:00)$")   '
                               '# 拒：緊湊式／微秒／空白分隔／-00:00\n'
                               '_BASIS_RE = re.compile(r"^(PR#[1-9][0-9]*|[0-9a-f]{7,40})$")   # PR# 必須 ≥1（拒 '
                               'PR#0／前導 0）；[0-9] 避免 \\d 吃全形數字\n'
                               '_ROLE_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")\n',
                               '_SEASON_RE = re.compile(r"^\\d{3}Q[1-4]$")\n'),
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
                               '    covered_quarters: Tuple[str, ...] = ()\n'
                               '    snapshot_source: str = ""\n'
                               '    snapshot_updated_at: str = ""\n'
                               '\n'
                               '\n'
                               '_SNAPSHOT_UPDATED_RE = '
                               're.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}(T[0-9]{2}:[0-9]{2}(:[0-9]{2})?(Z|\\+00:00))?$")\n'
                               '\n'
                               '\n'
                               'def _quarter_start_utc(q: str) -> "_dt.datetime":\n'
                               '    """\'115Q2\' → 2026-04-01T00:00Z（民國年＋1911；Q1=1 月、Q2=4 月、Q3=7 月、Q4=10 '
                               '月）。格式已由呼叫端驗過。"""\n'
                               '    return _dt.datetime(int(q[:3]) + 1911, (int(q[4]) - 1) * 3 + 1, 1, '
                               'tzinfo=_dt.timezone.utc)\n'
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
                               '    effective_quarters '
                               '只能恰含一季＝人工宣告的當期（S-1）；covered_quarters＝人工宣告「本名單已逐季核對過」的全部依賴季別（唯一、非空、含當期與去年同季）；\n'
                               '    entries.season ⊆ '
                               'covered_quarters（載入期不變量）。snapshot_source／snapshot_updated_at＝**檔級**來源證據（只記錄，不參與比對；非真 '
                               'vintage，修訂不可溯）。\n'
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
                               '    cq = data.get("covered_quarters")\n'
                               '    if (not isinstance(cq, list) or not cq or len(set(cq)) != len(cq)\n'
                               '            or any(not (isinstance(x, str) and _SEASON_RE.match(x)) for x in '
                               'cq)):\n'
                               '        raise ManifestError("manifest.covered_quarters must be a non-empty '
                               'list of unique \'NNNQn\' strings "\n'
                               '                            "(every quarter the ranking depends on that this '
                               'manifest was reviewed against)")\n'
                               '    src_ = data.get("snapshot_source")\n'
                               '    if not isinstance(src_, str) or not src_.strip() or src_ != src_.strip() '
                               'or len(src_) > 200:\n'
                               '        raise ManifestError("manifest.snapshot_source must be a non-empty '
                               'trimmed string (file-level source evidence)")\n'
                               '    upd = data.get("snapshot_updated_at")\n'
                               '    if not isinstance(upd, str) or not _SNAPSHOT_UPDATED_RE.match(upd):\n'
                               '        raise ManifestError("manifest.snapshot_updated_at must be '
                               '\'YYYY-MM-DD\' or ISO 8601 extended datetime (file-level evidence)")\n'
                               '    _q_start = _quarter_start_utc(eq[0])\n'
                               '    if gen < _q_start:\n'
                               '        raise ManifestError("manifest.generated_at is earlier than the '
                               'declared current quarter start (stale manifest)")\n'
                               '    need = {eq[0], _prev_year_same_quarter(eq[0])}\n'
                               '    if need - set(cq):\n'
                               '        raise ManifestError(f"manifest.covered_quarters must include the '
                               'current and prior-year same quarter: {sorted(need - set(cq))}")\n'
                               '    bad = sorted({str(e["season"]) for e in entries} - set(cq))\n'
                               '    if bad:\n'
                               '        raise ManifestError(f"manifest.entries season outside '
                               'covered_quarters: {bad}")\n'
                               '    return entries, ManifestMeta(sv, mv, (eq[0],), gen.isoformat(), basis, '
                               'rb, tuple(sorted(cq)), src_, upd)\n'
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

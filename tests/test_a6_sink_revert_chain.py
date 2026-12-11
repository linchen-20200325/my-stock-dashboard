"""test_a6_sink_revert_chain.py — A-6 續（例外文字流出點單一寫入點洗金鑰：H1 nas_server 502 detail／H2 fetch_monitor last_error／M2 _step／_notify；nas_server /proxy 日誌 url 先洗再截斷）的還原鏈新頭節

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 接在 `test_a6_revert_chain.a6_revert_for` 最前（先本節、再 A-6 本體、再各舊鏈；一處接入，所有鏈頭自動涵蓋）：該函式先呼叫本節 `a6_sink_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ main 5add3d78（含 #1661 A-6；可重跑：`git show 5add3d78:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
A6_SINK_BASE_SHA = {'shared/fetch_monitor.py': 'f4662b6fff709bb82374ad7265340191526aaa377a47314c640da4919cdca6ec',
 'src/data/proxy/nas_server.py': '68e9c9b47e9dd61ab8697afe1aef796a9f39400a2a3ba3e7319b48e3f2aa4e34',
 'src/services/macro_fetch_orchestrator.py': '757e1d5c55e1a5723b46046ddc0493a7a1c03443f8b151b708c6e02af740285d',
 'src/services/macro_refresh_service.py': '15abfc28270250f3707e20d497dde1ff706267f81828417d70847c8357d553be'}
A6_SINK_REVERT_PAIRS = {'shared/fetch_monitor.py': (('        ent.update(last_status=status, last_rows=rows,\n'
                              '                   last_error=scrub_secrets(error) if isinstance(error, str) '
                              'else error,   # A-6：單一寫入點洗金鑰／URL query（類別／型別不變）\n',
                              '        ent.update(last_status=status, last_rows=rows, last_error=error,\n'),),
 'src/data/proxy/nas_server.py': (('    # A-6：`url` 由呼叫端傳入，可含 ?api_key=／token=。下方日誌（url[:80]）一律用已洗版；實際抓取用 '
                                   '_url_fetch（原值）。\n'
                                   '    _url_fetch, url = url, scrub_secrets(url)\n'
                                   '    try:\n'
                                   '        # v19.86 SSRF 防護:每一跳(初始 + 每次轉址)都先過 _assert_public_url\n'
                                   '        # 再抓,防「公開 URL 302 → 內網」繞過。手動有界迴圈保留多層轉址支援。\n'
                                   '        _cur = _url_fetch\n',
                                   '    try:\n'
                                   '        # v19.86 SSRF 防護:每一跳(初始 + 每次轉址)都先過 _assert_public_url\n'
                                   '        # 再抓,防「公開 URL 302 → 內網」繞過。手動有界迴圈保留多層轉址支援。\n'
                                   '        _cur = url\n'),
                                  ("        raise HTTPException(status_code=502, detail=f'中繼失敗: "
                                   "{scrub_secrets(str(_e_px))}')\n",
                                   "        raise HTTPException(status_code=502, detail=f'中繼失敗: "
                                   "{_e_px}')\n")),
 'src/services/macro_fetch_orchestrator.py': (('            on_job_done(_name, bool(_ok), '
                                               'scrub_secrets(str(_detail)))   # A-6：單一出口洗金鑰\n',
                                               '            on_job_done(_name, bool(_ok), str(_detail))\n'),),
 'src/services/macro_refresh_service.py': (('        _r = StepResult(name=name, ok=ok,\n'
                                            '                        detail=scrub_secrets(detail) if '
                                            'isinstance(detail, str) else detail,   # '
                                            'A-6：單一寫入點；scrub_secrets 對 str 為純字串運算、不會拋（detail 非 str '
                                            '時原樣放行），故不需包 try\n'
                                            '                        skipped=skipped,\n',
                                            '        _r = StepResult(name=name, ok=ok, detail=detail, '
                                            'skipped=skipped,\n'),)}


def a6_sink_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = A6_SINK_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} A6_SINK 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def _cur(rel: str) -> str:
    """T12-g 第一批（NAS verify=True）節較新，先換回，A-6 續錨點才對得上（鏈序：最新節在最前）。"""
    from tests.test_nas_tls_revert_chain import nas_tls_revert_for
    return nas_tls_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))


def test_a6_sink_revert_is_exact_base_source():
    assert set(A6_SINK_REVERT_PAIRS) == set(A6_SINK_BASE_SHA)
    for rel in sorted(A6_SINK_REVERT_PAIRS):
        code = a6_sink_revert_for(rel, _cur(rel))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == A6_SINK_BASE_SHA[rel], rel
        assert a6_sink_revert_for(rel, code) == code, rel


def test_a6_sink_anchors_present_once_and_never_in_base():
    for rel, pairs in A6_SINK_REVERT_PAIRS.items():
        cur = _cur(rel)
        base = a6_sink_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_a6_sink_revert_ignores_other_files():
    assert a6_sink_revert_for("src/services/other.py", "x") == "x"


def test_a6_revert_for_applies_sink_node_before_a6_core():
    """順序＝本節（最新）→ A-6 本體 → 舊鏈；`a6_revert_for` 為所有舊鏈鏈頭共用入口。"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for
    src = inspect.getsource(a6_revert_for)
    assert "a6_sink_revert_for" in src and src.index("a6_sink_revert_for") < src.index("_a6_core_revert_for")

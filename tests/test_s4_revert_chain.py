"""tests/test_s4_revert_chain.py — R23.179 S4-3（教學表刪無來源「標準化指數」欄）的還原鏈新頭節。

═══ 為什麼需要 ═══════════════════════════════════════════════════════════
S4-3（客戶 R23.177 永久 No-Fake；總管 R23.179 核准）刪掉 `src/ui/tabs/tab_edu.py` 教學卡「融資餘額 × 韭菜指數」
歷史案例表中無來源的「標準化指數（未實作，示意）」欄（48/42/38/45/35）與其註 1／回推示意句；R23.180 追加核准再刪同章「底部反例…（標準化位階 ≈ 8）」整段（還原組第 2 組尾端併入）。
`tab_edu.py` 被舊鏈（DEC-074／C1／Z28／Z33…／#1208 PR2）以「新寫法 → 舊寫法」錨點還原成各自基底 sha256，
並被「舊 UI 教學頁整頁 golden」逐字比對；本批改動落在它們的範圍之內 ⇒ 在鏈頭**往前再接一節**：
`i1208pr2_revert_for` 開頭先呼叫本節 `s4_revert_for`（比照 PR2 對 PR1 的作法）；`dec074_restore_edu_text`
尾端呼叫本節 `s4_restore_edu_text`（整頁 golden 用）。⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip。
有意識的接鏈，不是漏改。

基底 ＝ S4 開工前的 origin/main `65320606`；`git show 65320606:src/ui/tabs/tab_edu.py | sha256sum` 實算後寫死，
測試不依賴 git。還原組逐區塊產生（每個 new 片段在現行檔恰 1 次、在基底 0 次）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

S4_BASE_SHA = {'src/ui/tabs/tab_edu.py': '4ba0147b95385277323370826247b15d30605cc91c3d32b0ef251eaa26f787f2'}

S4_REVERT_PAIRS = {'src/ui/tabs/tab_edu.py': (
(('  想法:融資結構隨市場規模變化,絕對金額跨年代不可比,標準化才有意義。\n```',
  '  想法:融資結構隨市場規模變化,絕對金額跨年代不可比,標準化才有意義。\n'
  '  ⚠️ 下表的歷史「韭菜值」是這個**未實作**指標的回推示意,\n'
  '     **不可**拿去對照畫面上那個 ±% 的法人空多比。\n'
  '```'),
 ('| 融資高峰日 | 融資餘額 | TWII | 後 12 月 TWII |\n'
  '|---|---|---|---|\n'
  '| 2000/4(融資天花板)| **5,956 億**(史上最高)| 9855 | -50% |\n'
  '| 2007/10(海嘯前) | 約 3,200 億 | 9809 | -60% |\n'
  '| 2018/1 | 1,840 億 | 11103 | -16% |\n'
  '| **2021/11** | 約 2,540 億 | 17840 | **-29%** |\n'
  '| 2024/7 | 約 2,500 億 | 24416 | 警戒中 |\n'
  '\n'
  '> 註 1:融資**絕對**金額史上最高在 2000/4(5,956 億);2021 這輪絕對峰在 4 月\n'
  '> (約 2,600 億),11 月是相對位階的高點。\n'
  '> 註 2:對照現行門檻 —— 2021/11 與 2024/7 的約 2,5xx 億都已越過\n'
  '> §§MARGIN_WARN_YI§§ 億黃線,但未達 §§MARGIN_OVERHEAT_YI§§ 億紅線。',
  '| 融資高峰日 | 融資餘額 | 標準化指數(未實作,示意)| TWII | 後 12 月 TWII |\n'
  '|---|---|---|---|---|\n'
  '| 2000/4(融資天花板)| **5,956 億**(史上最高)| 48 | 9855 | -50% |\n'
  '| 2007/10(海嘯前) | 約 3,200 億 | 42 | 9809 | -60% |\n'
  '| 2018/1 | 1,840 億 | 38 | 11103 | -16% |\n'
  '| **2021/11** | 約 2,540 億 | 45 | 17840 | **-29%** |\n'
  '| 2024/7 | 約 2,500 億 | 35 | 24416 | 警戒中 |\n'
  '\n'
  '> 註 1:「標準化指數」欄是上面那個**系統未實作**的 (A) 指標之回推示意,\n'
  '> 放在這裡只為說明「絕對金額」與「相對位階」會給出不同結論 ——\n'
  '> **不要**拿它去對照畫面上的法人空多比(±%),兩者尺度不同。\n'
  '> 註 2:融資**絕對**金額史上最高在 2000/4(5,956 億);2021 這輪絕對峰在 4 月\n'
  '> (約 2,600 億),11 月是相對位階的高點。\n'
  '> 註 3:對照現行門檻 —— 2021/11 與 2024/7 的約 2,5xx 億都已越過\n'
  # 📌 R23.180 追加核准（2026-12-03）：同表尾再刪「底部反例…（標準化位階 ≈ 8）」整段（連同結論句）；錨點併入本組以免
  #   「基底已含錨點」使 `s4_revert_for` 的全 1／全 0 判斷失準。
  '> §§MARGIN_WARN_YI§§ 億黃線,但未達 §§MARGIN_OVERHEAT_YI§§ 億紅線。\n'
  '\n'
  '**底部反例**:2009/3 融資極度萎縮(標準化位階 ≈ 8)→ TWII 後 12 月 +97%。\n'
  '極端低位 = 散戶絕望 = 反向買點。'))
)}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def s4_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回 S4 之前的寫法（無 pair 則原樣；只套一次）。"""
    rel = _rel(file_path)
    # 📌 W-DATA-MACROMICRO-FAILCLOSED（2026-12；有意識的接鏈，⛔ 不是漏改）：最新的那一批（MacroMicro 移出取數路徑）先換回
    #   （`mm_revert_for` 只套一次；⛔ 不動本表與 S4_BASE_SHA）。
    from tests.test_w_mm_revert_chain import mm_revert_for
    code = mm_revert_for(rel, code)
    pairs = S4_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code          # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} S4 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def s4_restore_edu_text(mp) -> None:
    """舊批次「舊 UI 教學頁整頁 golden」比對用：把 S4-3 刪掉的教學表欄暫時換回修前原文（monkeypatch）。

    由 `tests/test_dec074_revert_chain.py::dec074_restore_edu_text` 尾端呼叫（有意識的接鏈）；現行內容由
    `tests/test_s4_no_fake_legacy_ui.py::TestEduNoUnsourcedIndexColumn` 釘住 —— 這裡只為了讓守「別的事」的
    舊 golden 照舊逐字比對，⛔ 不是洗掉本批的改動，更不是讓畫面重新出現。
    """
    # 📌 W-DATA-MACROMICRO-FAILCLOSED（2026-12；有意識的接鏈，⛔ 不是漏改）：教學地圖備援鏈欄的修前原文先換回。
    from tests.test_w_mm_revert_chain import mm_restore_edu_text
    mm_restore_edu_text(mp)
    import src.ui.tabs.tab_edu as TE
    chapters = []
    for title, body in TE._PRINCIPLE_CHAPTERS:
        for new, old in S4_REVERT_PAIRS['src/ui/tabs/tab_edu.py']:
            if new in body:
                assert body.count(new) == 1, "S4 還原錨點漂移"
                body = body.replace(new, old)
        chapters.append((title, body))
    mp.setattr(TE, "_PRINCIPLE_CHAPTERS", chapters)


def test_s4_revert_is_exact_base_source():
    assert set(S4_REVERT_PAIRS) == set(S4_BASE_SHA)
    for rel in sorted(S4_REVERT_PAIRS):
        code = s4_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == S4_BASE_SHA[rel], rel


def test_s4_revert_is_idempotent():
    for rel in sorted(S4_REVERT_PAIRS):
        once = s4_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert s4_revert_for(rel, once) == once, rel


def test_s4_link_is_reached_from_i1208pr2_head():
    """接鏈本身：`i1208pr2_revert_for`（舊頭節）必須先套本節，否則舊鏈對 tab_edu 的基底 sha 會紅。"""
    from tests.test_issue1208_pr2_revert_chain import i1208pr2_revert_for
    for rel in sorted(S4_REVERT_PAIRS):
        code = (REPO / rel).read_text(encoding="utf-8")
        assert i1208pr2_revert_for(rel, code) == i1208pr2_revert_for(rel, s4_revert_for(rel, code)), rel
        assert "標準化指數(未實作,示意)" not in code      # 現行檔沒有；還原後才有
        assert "標準化指數(未實作,示意)" in s4_revert_for(rel, code)


def test_s4_restore_helper_is_wired_into_dec074_restore():
    """接鏈本身：`dec074_restore_edu_text` 必須也換回本節的教學表（否則舊整頁 golden 會紅）。"""
    import pytest

    import src.ui.tabs.tab_edu as TE
    from tests.test_dec074_revert_chain import dec074_restore_edu_text
    assert not any("標準化指數(未實作,示意)" in b for _t, b in TE._PRINCIPLE_CHAPTERS)
    with pytest.MonkeyPatch.context() as mp:
        dec074_restore_edu_text(mp)
        assert any("標準化指數(未實作,示意)" in b for _t, b in TE._PRINCIPLE_CHAPTERS)
    assert not any("標準化指數(未實作,示意)" in b for _t, b in TE._PRINCIPLE_CHAPTERS)

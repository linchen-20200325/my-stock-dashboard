"""A1-Q1 GEMINI-PRIVATE-EGRESS（2026-12-10，有意識的接鏈，⛔ 不是漏改）—— `weekly_review_service.py` 的還原鏈節。

本 repo 慣例（見 `tests/test_dec074_revert_chain.py`）：每批改到被舊批次 sha 守衛管的檔，就在鏈頭接一節，
把本批改動換回基底（`origin/main`，本批開工前）的寫法，舊批次守衛（`test_c1_observability`／`test_xvext_revert_chain`）才仍比對各自的基底 sha256。
本批改動：GPT Q1（#1199 c7574516879）週報不再呼叫 post_gemini（私資料不外送）：移除 post_gemini／AI_JUDGMENT_MODELS import 與 `if api_key:` 外送段，
`ai_text`／`ai_err` 恆 None。

還原組由 `difflib` 對 `git show <基底>:<檔>` 與工作樹逐 hunk 產生；只套一次（idempotent）。基底 sha 寫死以免測試依賴 git。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

Q1_EGRESS_BASE_SHA = {'src/services/weekly_review_service.py': '783b8215bfe996dc118b40feacf973cccc5317d953803e1512ceb607bfee66d2'}

#: (修後逐字, 修前逐字)；每組在現行檔恰一處。
Q1_EGRESS_REVERT_PAIRS = {'src/services/weekly_review_service.py': [('- 週報**不外送 LLM**(GPT Q1 私資料不外送)→ 恆只送上面的真實數據摘要(對齊每日推播:AI 缺席只送清單)。\n',
  '- AI(post_gemini)失敗 / 無金鑰 → **仍送**上面的真實數據摘要(對齊每日推播:AI 缺席只送清單)。\n'),
 ('from src.compute.notify.weekly_review_prompt import build_weekly_review_prompt\n',
  'from src.services.ai_fetcher import post_gemini\n'
  'from src.compute.notify.weekly_review_prompt import (\n'
  '    AI_JUDGMENT_MODELS,\n'
  '    build_weekly_review_prompt,\n'
  ')\n'),
 ('    """組本週週報資料。**不呼叫任何第三方 LLM**（GPT Q1，#1199 c7574516879；fail-closed）。\n'
  '\n'
  '    逐檔體檢（追蹤代號＋燈號＋相對基準%）可能是私人資料，不得送往 Gemini → `api_key` 參數保留（相容既有呼叫端）但**不使用**；\n'
  '    `ai_text`／`ai_err` 恆為 None（既有「AI 缺席」規則式週報路徑，正文不變）；`prompt` 仍組出供檢視，⛔ 不送出。\n'
  '    """\n',
  '    """組本週週報資料 + AI 建議。api_key None/缺 → 不呼叫 AI(仍回真實數據)。"""\n'),
 ('    _prompt = build_weekly_review_prompt(_macro_lines, _rows, as_of=as_of)\n    return {\n',
  '    _prompt = build_weekly_review_prompt(_macro_lines, _rows, as_of=as_of)\n'
  '\n'
  '    _ai_text = _ai_err = None\n'
  '    if api_key:\n'
  '        _txt, _info = post_gemini(api_key, _prompt, models=AI_JUDGMENT_MODELS)\n'
  '        if _txt and not str(_txt).startswith("⚠️"):\n'
  '            _ai_text = _txt\n'
  '        else:\n'
  '            _ai_err = _info\n'
  '    return {\n'),
 ('        "ai_text": None,\n        "ai_err": None,\n', '        "ai_text": _ai_text,\n        "ai_err": _ai_err,\n')]}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def q1_egress_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回本批（A1-Q1）之前的寫法（無 pair 則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    rel = _rel(file_path)
    pairs = Q1_EGRESS_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code            # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_q1_egress_revert_is_exact_base_source():
    for rel in sorted(Q1_EGRESS_REVERT_PAIRS):
        code = q1_egress_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == Q1_EGRESS_BASE_SHA[rel], rel


def test_q1_egress_revert_is_idempotent():
    for rel in sorted(Q1_EGRESS_REVERT_PAIRS):
        once = q1_egress_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert q1_egress_revert_for(rel, once) == once, rel

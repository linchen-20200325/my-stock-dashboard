"""STK-GOV-VNEXT-CLASS-1：docs/vnext 搬入歷史分冊的逐字／指標一致性守衛。"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_VOL = _ROOT / "docs" / "archive" / "historical" / "VNEXT_R6_SUPERSEDED_DRAFTS_2026-12-06.md"
_BEGIN = re.compile(r"<!-- BEGIN-VERBATIM (\S+) sha256=([0-9a-f]{64}) -->\n")


def _segments():
    t = _VOL.read_text(encoding="utf-8")
    out = []
    for m in _BEGIN.finditer(t):
        name, sha = m.group(1), m.group(2)
        end = t.index(f"<!-- END-VERBATIM {name} -->", m.end())
        out.append((name, sha, t[m.end():end]))
    return t, out


def test_volume_has_segments_and_each_sha_matches():
    t, segs = _segments()
    assert len(segs) >= 2
    for name, sha, body in segs:
        assert hashlib.sha256(body.encode("utf-8")).hexdigest() == sha, name
        assert f"sha256 `{sha}`" in t, name


def test_stub_points_to_volume_with_same_sha():
    _, segs = _segments()
    for name, sha, _ in segs:
        fname, _, anchor = name.partition("#")
        stub = (_ROOT / "docs" / "vnext" / fname).read_text(encoding="utf-8")
        assert sha in stub and "VNEXT_R6_SUPERSEDED_DRAFTS_2026-12-06.md" in stub, name
        assert "不放行任何 Gate" in stub and "c7454799931" in stub, name
        if not anchor:
            assert len(stub) < 2500, name  # 整檔搬：指標，不是第二份本文


def test_segment_move_keeps_financial_health_reuse_in_place_and_cites_r6():
    """段級搬冊：§1～§2（財報體檢重用）與 §5～§6 原位保留；指標引 R6 具體取代句。"""
    t = (_ROOT / "docs" / "vnext" / "ONEBRAIN_PAGE_ENTRY_AND_FINANCIAL_HEALTH_REUSE_2026-11-06.md").read_text(encoding="utf-8")
    for keep in ("## 1. repo 已有的財報方法", "## 2. 🎯 個股查詢 UI 的 L1 簡化（提案）",
                 "## 5. 有界 Token 與 Coverage Gate", "## 6. 下一個 Decision Gate 與施工分離",
                 "月營收 65%＋季財報 35%"):
        assert keep in t, keep
    for gone in ("## 3. 三方案", "## 4. 每頁入口職責", "「🤖 解釋資料缺口」候選"):
        assert gone not in t, gone
    for cite in ("不建每頁獨立 AI", "各投資頁主功能下方單一頁級分析", "設定/資料健康無獨立投資 AI",
                 "明亮主題預設", "DEC-236", "不放行任何 Gate"):
        assert cite in t, cite
    _, segs = _segments()
    assert any(n.startswith("ONEBRAIN_PAGE_ENTRY_AND_FINANCIAL_HEALTH_REUSE") for n, _, _ in segs)

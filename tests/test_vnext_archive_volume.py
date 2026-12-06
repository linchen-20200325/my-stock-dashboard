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
        stub = (_ROOT / "docs" / "vnext" / name).read_text(encoding="utf-8")
        assert sha in stub and "VNEXT_R6_SUPERSEDED_DRAFTS_2026-12-06.md" in stub, name
        assert "不放行任何 Gate" in stub and "c7454799931" in stub, name
        assert len(stub) < 2500, name  # 指標，不是第二份本文

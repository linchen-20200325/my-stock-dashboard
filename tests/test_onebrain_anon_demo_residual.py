"""OB-DEMO-QA-RESIDUAL-S1-S6：補 #1233 QA 列出的 demo 測試缺口（tests-only；不改 src、不改產品字串）。

每一項的 oracle 都**獨立於 demo 的輸出邏輯**（直接從 `assemble_digest／build_rule_summary／run_shadow` 現算），
不是把 demo 自己的字串再抄一遍。每項附「突變」說明：被改寫時，原 `test_onebrain_anon_demo.py` 仍綠、本檔轉紅。

S1 effective 標籤被改寫      S2 provider_used 被改成 True       S3 missing_mark_lines 被寫成 0
S4 insufficient_lines 被寫空  S5 情境 F grounding_clean 被寫死    S6 來源區「採用／未採用」被寫死（最值得補）
"""
from __future__ import annotations

import dataclasses

import pytest

from src.services.decision_digest_summary import build_rule_summary
from src.services.onebrain_shadow import run_shadow
from tests import onebrain_anon_demo as demo
from tests.onebrain_fake_provider import MODE_PAYLOAD, FakeProvider

KEYS = ("A", "B", "C", "D", "E", "F")
EFFECTIVE = "規則式摘要（rule_only）"


def _sentences(key: str) -> list[str]:
    """獨立 oracle：直接從 digest 現算的規則式摘要句子（不經 demo 的 _summary_block）。"""
    return [s for _k, ss in build_rule_summary(demo._assemble(key).digest).lines for s in ss]


# ── S1 effective 標籤 ───────────────────────────────────────────────────
@pytest.mark.parametrize("key", KEYS)
def test_S1_effective_label_is_the_rule_summary_in_dict_text_and_json(key):
    r = demo.run_scenario(key)
    assert r["fallback"]["effective"] == EFFECTIVE
    assert f"effective ＝ {EFFECTIVE}；Provider 輸出是否被採用：否" in demo.run(key, "text")
    import json
    assert json.loads(demo.run(key, "json"))[0]["fallback"]["effective"] == EFFECTIVE


def test_S1_F_runs_say_effective_equals_rule_summary_positively_in_text():
    t = demo.run("F", "text")
    assert t.count("effective==規則式摘要：是") == 3 and "effective==規則式摘要：否" not in t


# ── S2 provider_used ────────────────────────────────────────────────────
@pytest.mark.parametrize("key", KEYS)
def test_S2_provider_used_is_false_everywhere_and_text_says_not_adopted(key):
    r = demo.run_scenario(key)
    assert r["fallback"]["provider_used"] is False
    t = demo.run(key, "text")
    assert "Provider 輸出是否被採用：否" in t and "Provider 輸出是否被採用：是" not in t


@pytest.mark.parametrize("key", ("A", "B", "C", "D", "E"))
def test_S2_scenarios_without_provider_say_provider_not_enabled(key):
    assert demo.run_scenario(key)["fallback"]["provider"] == "本情境未啟用 Provider（離線示意只展示規則層）"
    assert "shadow_runs" not in demo.run_scenario(key)["fallback"]


def test_S2_F_says_provider_output_is_checked_but_never_adopted():
    fb = demo.run_scenario("F")["fallback"]
    assert fb["provider_used"] is False and "永遠不被採用" in fb["provider"]


# ── S3 missing_mark_lines ──────────────────────────────────────────────
@pytest.mark.parametrize("key", KEYS)
def test_S3_missing_mark_lines_equals_independent_count_of_blank_marked_sentences(key):
    expect = sum(1 for s in _sentences(key) if s.startswith("⬜"))
    r = demo.run_scenario(key)
    assert r["missing"]["missing_mark_lines"] == expect == r["rule_judgment"]["missing_mark_lines"]
    assert f"摘要內帶「⬜」的句子共 {expect} 句" in demo.run(key, "text")


def test_S3_the_oracle_is_not_vacuous_zero_evidence_has_many_marks():
    assert demo.run_scenario("B")["missing"]["missing_mark_lines"] >= 8


# ── S4 insufficient_lines ──────────────────────────────────────────────
def _insufficient(key: str) -> list[str]:
    return [s for s in _sentences(key)
            if s.startswith("⬜") and ("資料不足" in s or "未產出可引用依據" in s)]


@pytest.mark.parametrize("key", KEYS)
def test_S4_insufficient_lines_equals_independent_filter_in_dict_and_text(key):
    expect = _insufficient(key)
    assert demo.run_scenario(key)["missing"]["insufficient_lines"] == expect
    t = demo.run(key, "text")
    assert t.count("  - 摘要缺值句：") == len(expect)
    for s in expect:
        assert f"  - 摘要缺值句：{s}" in t


@pytest.mark.parametrize("key,nonempty", [("A", False), ("B", True), ("C", True), ("D", True), ("E", False), ("F", False)])
def test_S4_insufficient_lines_presence_matches_scenario(key, nonempty):
    assert bool(demo.run_scenario(key)["missing"]["insufficient_lines"]) is nonempty


# ── S5 情境 F grounding_clean ─────────────────────────────────────────
def test_S5_F_grounding_clean_equals_independent_shadow_run():
    digest = demo._assemble("F").digest
    expect = []
    for provider in (FakeProvider("timeout"), FakeProvider(MODE_PAYLOAD, payload="（自由文字：非結構化草稿）"),
                     FakeProvider("echo")):
        g = run_shadow(digest, provider).grounding
        expect.append(None if g is None else g.clean)
    assert expect == [None, False, True]                       # oracle 本身有鑑別力（三種值各一）
    runs = demo.run_scenario("F")["fallback"]["shadow_runs"]
    assert [x["grounding_clean"] for x in runs] == expect
    t = demo.run("F", "text")
    for e in expect:
        assert f"grounding_clean={e}" in t


def test_S5_F_grounding_clean_follows_the_real_report_not_a_hardcoded_value(monkeypatch):
    real = demo.run_shadow

    def dirty(digest, provider):
        o = real(digest, provider)
        if o.grounding is None:
            return o
        g = dataclasses.replace(o.grounding, dropped=("x",))   # clean = usable and not dropped ⇒ False
        return dataclasses.replace(o, grounding=g)

    monkeypatch.setattr(demo, "run_shadow", dirty)
    runs = demo.run_scenario("F")["fallback"]["shadow_runs"]
    assert [x["grounding_clean"] for x in runs] == [None, False, False]


# ── S6 來源區採用／未採用（最值得補）──────────────────────────────────
def _source_lines(text: str) -> dict[str, str]:
    """從 ① 區解析每段的採用狀態（只看 text，不看 dict，才抓得到「text 被寫死」）。"""
    out: dict[str, str] = {}
    zone = text.split("① 來源", 1)[1].split("② 缺值", 1)[0]
    for line in zone.splitlines():
        for seg in ("market", "risk_cap", "holdings", "actions"):
            if line.startswith(f"  - {seg}"):
                rest = line[len(f"  - {seg}"):].lstrip()
                out[seg] = "未採用" if rest.startswith("未採用") else "採用" if rest.startswith("採用") else "?"
    return out


@pytest.mark.parametrize("key", KEYS)
def test_S6_source_zone_adopted_flag_matches_independent_coverage(key):
    cov = demo._assemble(key).coverage                          # 獨立 oracle：coverage 本身
    expect = {s.segment: ("採用" if s.used else "未採用") for s in cov.segments}
    assert _source_lines(demo.run(key, "text")) == expect
    assert {s["segment"]: s["used"] for s in demo.run_scenario(key)["sources"]["segments"]} == {
        s.segment: s.used for s in cov.segments}


@pytest.mark.parametrize("key", KEYS)
def test_S6_zone1_and_zone2_never_contradict(key):
    """① 標「未採用」的段＝② 列出「證據未採用」的段（自洽）；① 全採用 ⇒ ② 寫「四段證據皆採用」。"""
    t = demo.run(key, "text")
    unused_in_1 = {s for s, v in _source_lines(t).items() if v == "未採用"}
    zone2 = t.split("② 缺值", 1)[1].split("③ 規則判斷", 1)[0]
    unused_in_2 = {seg for seg in ("market", "risk_cap", "holdings", "actions") if f"  - {seg:<9}證據未採用" in zone2}
    assert unused_in_1 == unused_in_2
    assert ("四段證據皆採用" in zone2) is (not unused_in_1)


@pytest.mark.parametrize("key,unused", [("A", set()), ("B", {"market", "risk_cap", "holdings", "actions"}),
                                        ("C", {"market", "risk_cap"}), ("D", {"holdings", "actions"}), ("E", set())])
def test_S6_known_unused_sets_per_scenario(key, unused):
    assert {s for s, v in _source_lines(demo.run(key, "text")).items() if v == "未採用"} == unused

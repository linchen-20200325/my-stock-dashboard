"""R7：四軸 VM 逐列 as_of／source 只取該項自己的值；缺＝未取得，不以頁級 provenance 頂替。

只動資料；字樣僅用既有 TEXT_ASOF_MISSING／TEXT_MISSING_NOT_FETCHED。"""
from __future__ import annotations

from shared.ui2_contract.text import TEXT_ASOF_MISSING, TEXT_MISSING_NOT_FETCHED
from src.services.ui2.four_axis_vm import build_four_axis_vm

R2 = "docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md"
UNDET = "undeterminable"


def _payload(page_as_of, item2=None, item3=None, item1=None, seg=None):
    cnt = {"complete_count": None, "incomplete_count": None}
    return {"payload": {
        "provenance": {"as_of": page_as_of, "source": R2, "measured_commit": "abc"},
        "axes": [
            {"axis_id": "acquisition", "judgement": UNDET, "reasons": ["denominator_missing"],
             "counts": {}, "items": [item1 or {"source_id": "registry:0", "source_ref": R2}]},
            {"axis_id": "correctness", "scope": "structural_only", "judgement": UNDET, "reasons": [],
             "counts": cnt, "items": [item2 or {"record_id": "r1", "scope": "structural_only",
                                                "missing_fields": [], "reasons": []}]},
            {"axis_id": "freshness", "scope": "daily_trading_day_only", "judgement": UNDET, "reasons": [],
             "counts": {}, "items": [item3 or {"item_id": "^VIX", "scope": "daily_trading_day_only",
                                               "field_state": "ok", "lag": 1, "lag_unit": "weekday",
                                               "reasons": []}]},
            {"axis_id": "onebrain_completeness", "scope": "segment_valued_ratio_only", "judgement": UNDET, "reasons": [],
             "counts": {}, "segments": [seg or {"segment": "market", "valued": True}]},
        ]}, "provenance_gaps": []}


def _rows(vm):
    return {a.axis_id: a.rows for a in vm.axes}


def test_negative_missing_upstream_is_not_obtained_not_page_level():
    rows = _rows(build_four_axis_vm(_payload("2026-12-07")))
    for aid in ("acquisition", "correctness", "freshness", "onebrain_completeness"):
        r = rows[aid][0]
        assert r.as_of is None and r.as_of_text == TEXT_ASOF_MISSING, aid
        assert r.source is None and r.source_text == TEXT_MISSING_NOT_FETCHED, aid
        assert R2 not in (r.source_text or "") and "2026-12-07" not in r.as_of_text


def test_negative_page_level_change_does_not_change_row_values():
    a = _rows(build_four_axis_vm(_payload("2026-12-07")))
    b = _rows(build_four_axis_vm(_payload("2099-01-01")))
    c = _rows(build_four_axis_vm(_payload(None)))
    for aid in a:
        for x, y, z in zip(a[aid], b[aid], c[aid]):
            assert (x.as_of, x.as_of_text, x.source, x.source_text) == \
                   (y.as_of, y.as_of_text, y.source, y.source_text) == \
                   (z.as_of, z.as_of_text, z.source, z.source_text)


def test_positive_per_item_present_is_preserved_exactly():
    vm = build_four_axis_vm(_payload(
        "2026-12-07",
        item1={"source_id": "registry:0", "as_of": "2026-12-03", "source": "FRED"},
        item2={"record_id": "r1", "scope": "structural_only", "missing_fields": [], "reasons": [],
               "as_of": "2026-12-04", "source": "FinMind"},
        item3={"item_id": "^VIX", "scope": "daily_trading_day_only", "field_state": "ok", "lag": 1,
               "lag_unit": "weekday", "reasons": [], "as_of": "2026-12-04", "source": "Yahoo"},
        seg={"segment": "market", "valued": True, "as_of": "2026-12-05", "source": "seg-src"}))
    rows = _rows(vm)
    got = {k: (v[0].as_of, v[0].as_of_text, v[0].source, v[0].source_text) for k, v in rows.items()}
    assert got == {
        "acquisition": ("2026-12-03", "2026-12-03", "FRED", "FRED"),
        "correctness": ("2026-12-04", "2026-12-04", "FinMind", "FinMind"),
        "freshness": ("2026-12-04", "2026-12-04", "Yahoo", "Yahoo"),
        "onebrain_completeness": ("2026-12-05", "2026-12-05", "seg-src", "seg-src"),
    }


def test_mixed_one_item_has_value_other_not_obtained():
    p = _payload("2026-12-07", item3={"item_id": "a", "scope": "daily_trading_day_only",
                                      "field_state": "ok", "lag": 0, "lag_unit": "weekday",
                                      "reasons": [], "as_of": "2026-12-04"})
    p["payload"]["axes"][2]["items"].append({"item_id": "b", "scope": "daily_trading_day_only",
                                             "field_state": "ok", "lag": 0, "lag_unit": "weekday",
                                             "reasons": []})
    r = _rows(build_four_axis_vm(p))["freshness"]
    assert r[0].as_of == "2026-12-04" and r[1].as_of is None and r[1].as_of_text == TEXT_ASOF_MISSING


# ── 負控：無 item 的列（_bad_row 各路徑＋④ uncovered_items）不得吃頁級 provenance ──────────
def _itemless_payload(page_as_of, page_source=R2):
    """每個 `_bad_row` 呼叫點＋④ uncovered_items 有效列（_row 未傳 item）各一列。"""
    p = _payload(page_as_of)
    p["payload"]["provenance"]["source"] = page_source
    ax = {a["axis_id"]: a for a in p["payload"]["axes"]}
    ax["acquisition"]["items"] = ["not-a-dict"]                      # ① _bad_row
    ax["correctness"]["items"] = [42]                                # ② _bad_row
    ax["freshness"]["items"] = [None]                                # ③ _bad_row
    ax["onebrain_completeness"]["segments"] = [
        {"segment": "x"},                                            # 缺 valued ⇒ _bad_row("segment_invalid")
        "bad-seg",                                                   # 非 dict ⇒ _bad_row("segment_invalid")
    ]
    ax["onebrain_completeness"]["uncovered_items"] = [
        {"item": "uncov-a"},                                         # 有效 ⇒ _row(...) 無 item
        {"no_item_key": 1},                                          # 無效 ⇒ _bad_row
        7,                                                           # 非 dict ⇒ _bad_row
    ]
    ax["onebrain_completeness"]["segment_problems"] = [{"x": 1}, "bad"]   # 缺 problem ⇒ _bad_row
    return p


def _itemless_rows(vm):
    r = _rows(vm)
    return [("acquisition", r["acquisition"]), ("correctness", r["correctness"]),
            ("freshness", r["freshness"]), ("onebrain_completeness", r["onebrain_completeness"])]


def test_itemless_rows_are_not_obtained_even_with_populated_page_provenance():
    vm = build_four_axis_vm(_itemless_payload("2026-12-07"))
    n = 0
    for aid, rows in _itemless_rows(vm):
        assert rows, aid
        for r in rows:
            n += 1
            assert r.as_of is None and r.as_of_text == TEXT_ASOF_MISSING, (aid, r.row_id)
            assert r.source is None and r.source_text == TEXT_MISSING_NOT_FETCHED, (aid, r.row_id)
            assert R2 not in r.source_text and "2026-12-07" not in r.as_of_text
    # ①②③ 各 1、④ segments 2＋uncovered 3＋problems 2
    assert n == 1 + 1 + 1 + 2 + 3 + 2


def test_itemless_rows_ignore_distinct_sentinel_page_values():
    a = _itemless_rows(build_four_axis_vm(_itemless_payload("2026-12-07", R2)))
    b = _itemless_rows(build_four_axis_vm(_itemless_payload("SENTINEL-AS-OF-2099", "SENTINEL-SOURCE")))
    c = _itemless_rows(build_four_axis_vm(_itemless_payload(None, None)))
    for (aid, ra), (_, rb), (_, rc) in zip(a, b, c):
        assert len(ra) == len(rb) == len(rc), aid
        for x, y, z in zip(ra, rb, rc):
            key = lambda r: (r.as_of, r.as_of_text, r.source, r.source_text)
            assert key(x) == key(y) == key(z) == (None, TEXT_ASOF_MISSING, None, TEXT_MISSING_NOT_FETCHED), aid
            for r in (x, y, z):
                assert "SENTINEL" not in f"{r.as_of_text}{r.source_text}"

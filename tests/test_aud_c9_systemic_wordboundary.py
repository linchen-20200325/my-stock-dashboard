"""AUD-C9：news_systemic 關鍵字比對由純子字串改為「ASCII 前置詞界＋白名單屈折；中文維持子字串」。

驗收（AI2）：(1) 逐 ASCII 關鍵字盤點「舊子字串命中、新規則不命中」的詞——真風險語義者補回（TP），誤報者消失（FP），
其餘（含曖昧）明列 ACCEPTED_LOSS 與理由；(2) 關鍵字清單本身不增刪（sha 鎖定）；(3) 誤報負控＋屈折正控＋中文子字串＋突變；
(4) 離線詞表，不外連。
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

import pytest

import src.data.news.news_fetcher as nf

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "data" / "news" / "news_fetcher.py"
KW = nf.SYSTEMIC_RISK_KEYWORDS
KW_ASCII = [k for k in KW if k.isascii()]

# ── 離線盤點表（含「舊規則（子字串）命中」的詞；逐一分類）──
# TP：真風險語義，新規則必須仍命中
TP = [
    # war
    "war", "wars", "warfare", "wartime", "warzone", "warzones", "warlord", "warlords", "prewar", "postwar", "antiwar",
    "warring", "warhead", "warheads", "warship", "warships", "warmonger", "warmongers", "warplane", "warplanes", "warlike",
    "cold war", "war-torn", "trade war!",
    # 國名／地緣
    "russia", "russian", "russians", "iran", "iranian", "iranians", "israel", "israeli", "israelis", "ukraine", "gaza",
    "gazan", "gazans", "trading halted", "qt halted", "qe restarted", "qe restarting",
    "north korea", "north korean", "north koreans", "taiwan strait", "taiwan straits", "south china sea",
    "invasion", "invasions", "missile", "missiles", "drone strike", "drone strikes", "sanctions", "embargo", "embargoes",
    "embargoed", "embargoing", "geopolitical", "geopolitically", "nuclear", "thermonuclear",
    # 金融危機
    "bankrupt", "bankrupts", "bankrupted", "bankrupting", "bankruptcy", "bankruptcies", "collapse", "collapses", "collapsed",
    "default", "defaults", "defaulted", "defaulter", "defaulters", "defaulting", "bailout", "bailouts", "lehman", "credit suisse",
    "svb", "silicon valley bank", "signature bank", "first republic", "bank failure", "bank failures", "bank run", "bank runs",
    "deposit run", "liquidity crisis", "systemic risk", "systemic risks", "contagion", "meltdown", "meltdowns",
    "emergency rate", "emergency rates", "qt halt", "qe restart", "discount window", "discount windows", "fdic", "bail-in",
    "bail in", "circuit breaker", "circuit breakers", "trading halt", "trading halts", "vix spike", "vix spikes", "vix spiked",
    "credit spread widening", "yield curve invert", "yield curve inverted", "yield curve inverting", "yield curve inverts",
    "flight to safety", "panic selling", "rout", "routs", "selloff", "selloffs",
]
# FP：舊子字串誤報，新規則必須不命中
FP = [
    "software", "warning", "warnings", "warn", "warned", "warrant", "warrants", "warranty", "warm", "warmer", "ward",
    "wards", "wary", "warehouse", "award", "awards", "awarded", "reward", "rewards", "rewarding", "toward", "towards",
    "hardware", "forward", "backward", "steward", "dwarf", "swarm", "warrior", "warriors", "wardrobe",
    "router", "routers", "route", "routes", "routine", "routing", "trout", "grout", "sprout", "sprouts", "sprouting",
    "first republican", "first republicans", "prussia", "prussian", "tirana", "miranda", "lehmann",
]
# ACCEPTED_LOSS：舊規則命中、新規則不命中，且判定非「確定的真風險語義」→ 不補回（附理由，交 P1 金融語意核）
ACCEPTED_LOSS = {
    "routed": "曖昧：已知市場用法 “stocks routed” 存在，但網路／物流『routed』遠多於股市用法，補回會重引誤報；rout／routs 仍命中",
    "routing": "網路／物流用語（路由）遠多於股市用法；rout／routs 仍命中",
    "israelite": "宗教／歷史用語，非地緣風險語義",
    "israelites": "同上",
    "warpath": "慣用語（on the warpath）多為比喻",
    "warfighter": "軍事人員稱謂，非風險事件語義",
    "nonnuclear": "語義相反（非核）",
    "antinuclear": "政治立場語義（反核），非風險事件",
    "warhawk": "政治立場語義（鷹派），非風險事件",
    "warhawks": "同上",
    "bank runner": "曖昧（人名／跑者）",
    "bail inside": "非『bail in』風險語義（偶然鄰接）",
}
# 中文維持子字串
CJK_HITS = ["美伊戰爭升溫", "市場崩盤風險", "出現擠兌", "銀行倒閉潮", "金融危機再現", "流動性危機", "違約潮", "雷曼時刻", "黑天鵝事件"]


def _old(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in KW)


def _new(text: str) -> bool:
    return nf.is_systemic_text(text)


@pytest.mark.parametrize("w", TP)
def test_true_positive_forms_still_hit(w):
    assert _new(w), w
    assert _new(f"Markets react as {w} headlines spread"), w


@pytest.mark.parametrize("w", FP)
def test_false_positive_forms_no_longer_hit_but_old_did(w):
    assert _old(w), f"{w!r} 已不屬『舊規則誤報』——請移出 FP 表"
    assert not _new(w), w
    assert not _new(f"Quarterly update: {w} noted in the report"), w


@pytest.mark.parametrize("w,why", sorted(ACCEPTED_LOSS.items()))
def test_accepted_loss_inventory_is_exact(w, why):
    assert why and _old(w) and not _new(w), w


def test_inventory_is_complete_every_lost_word_is_classified():
    """所有『舊命中且新不命中』的詞必須落在 FP 或 ACCEPTED_LOSS（TP 不得流失）。"""
    pool = set(TP) | set(FP) | set(ACCEPTED_LOSS)
    lost = {w for w in pool if _old(w) and not _new(w)}
    assert lost == set(FP) | set(ACCEPTED_LOSS)
    assert not [w for w in TP if _old(w) and not _new(w)], "TP 流失"


# ── 程式化完整性：以「每個關鍵字的詞性規格」（獨立於實作白名單）枚舉常見屈折，舊命中而新不命中者必須在 ACCEPTED_LOSS ──
def _add_s(w):
    return w + ("es" if w.endswith(("s", "x", "z", "ch", "sh", "o")) else "s")


def _add_ed(w):
    return w + ("d" if w.endswith("e") else "ed")


def _add_ing(w):
    return None if w.endswith("e") else w + "ing"        # 去 e 形不含原關鍵字字串，舊規則本就不命中，不在比較範圍


def _add_ly(w):
    return w + "ly"


def _suf(*xs):
    return lambda w: [w + x for x in xs]


#: 詞性規格：keyword → 產生屈折形的函式列表（spec 只依英文構詞，不讀實作的白名單）
_N = [_add_s]
_V = [_add_s, _add_ed, _add_ing]
POS_SPEC = {
    "war": _N, "invasion": _N, "missile": _N, "drone strike": _N, "bailout": _N, "contagion": _N, "meltdown": _N,
    "selloff": _N, "bank failure": _N, "bank run": _N, "deposit run": _N, "systemic risk": _N, "discount window": _N,
    "circuit breaker": _N, "emergency rate": _N, "taiwan strait": _N, "bail-in": _N, "bail in": _N,
    "embargo": _V, "bankrupt": _V, "collapse": _V, "default": _V + [_suf("er", "ers")], "rout": _V,
    "trading halt": [_add_s, _add_ed], "qt halt": [_add_s, _add_ed], "qe restart": _V, "vix spike": _V, "yield curve invert": _V,
    "russia": [_suf("n", "ns")], "iran": [_suf("ian", "ians")], "israel": [_suf("i", "is")], "gaza": [_suf("n", "ns")],
    "north korea": [_suf("n", "ns")], "geopolitical": [_add_ly], "bankruptcy": [lambda w: [w[:-1] + "ies"]],
}
# 以下關鍵字無屈折（專名／固定片語／已是複數），明列以證「每個 ASCII 關鍵字都被規格涵蓋」
NO_INFLECTION = {"ukraine", "sanctions", "nuclear", "lehman", "credit suisse", "svb", "silicon valley bank",
                 "signature bank", "first republic", "fdic", "liquidity crisis", "flight to safety", "panic selling",
                 "credit spread widening", "south china sea"}


def _spec_forms():
    out = {}
    for kw, fns in POS_SPEC.items():
        for fn in fns:
            r = fn(kw)
            for f in ([r] if isinstance(r, str) else (r or [])):
                if f and f != kw:
                    out[f] = kw
    return out


def test_pos_spec_covers_every_ascii_keyword():
    assert set(POS_SPEC) | NO_INFLECTION == set(KW_ASCII)
    assert not set(POS_SPEC) & NO_INFLECTION


def test_programmatic_no_loss_every_regular_inflection_hits_or_is_accepted_loss():
    forms = _spec_forms()
    assert len(forms) >= 55
    lost = {f for f in forms if _old(f) and not _new(f)}
    assert lost <= set(ACCEPTED_LOSS), sorted(lost - set(ACCEPTED_LOSS))
    # 反向：ACCEPTED_LOSS 中由規格產生者，確實只因曖昧而不補（不得借此藏流失）
    assert {"routed", "routing"} <= lost


def test_every_ascii_keyword_itself_still_hits_alone_and_plural():
    for k in KW_ASCII:
        assert _new(k), k
        assert _new(f"HEADLINE: {k.upper()} TODAY"), k           # 大小寫不敏感


@pytest.mark.parametrize("t", CJK_HITS)
def test_cjk_keywords_keep_substring_semantics(t):
    assert _new(t), t


def test_keyword_list_not_added_or_removed():
    assert len(KW) == 65
    assert hashlib.sha256(json.dumps(KW, ensure_ascii=False).encode()).hexdigest() == \
        "161681e240b0a33f4d96ae59f6c411f210fb0a09a901cce23e7195d632aaade2"


def test_empty_and_none_inputs():
    assert _new("") is False and _new(None) is False  # type: ignore[arg-type]


def test_fetch_macro_news_uses_new_matcher_not_raw_substring():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "fetch_macro_news")
    src = ast.unparse(fn)
    assert "is_systemic_text(" in src and "for _kw in SYSTEMIC_RISK_KEYWORDS" not in src


# ── 突變：移除詞界／白名單，測試必紅 ──
def _mut_matcher(old: str, new: str):
    code = SRC.read_text(encoding="utf-8")
    assert code.count(old) == 1, old
    start = code.index("_SYS_DEFAULT_SUFFIXES")
    end = code.index("@st.cache_data(ttl=TTL_30MIN, show_spinner=False, max_entries=10)\ndef fetch_macro_news")
    block = code[start:end].replace(old, new)
    ns = {"SYSTEMIC_RISK_KEYWORDS": KW}
    exec(compile(block, "mut", "exec"), ns)
    return ns["is_systemic_text"]


def test_mutation_remove_leading_boundary_is_detected():
    f = _mut_matcher("(?<![a-z0-9])", "")
    assert f("sprout") is True and f("grout") is True   # 誤報復活 → FP 測試會紅


def test_mutation_remove_trailing_boundary_is_detected():
    f = _mut_matcher("(?![a-z0-9])", "")
    assert f("first republican president") is True


def test_mutation_drop_whitelist_suffixes_is_detected():
    f = _mut_matcher('"war": ("fare", "time", "zone", "zones", "lord", "lords", "ring", "head", "heads", "ship", "ships",\n            "monger", "mongers", "plane", "planes", "like"),', '')
    assert f("wartime shortages") is False             # 真陽性流失 → TP 測試會紅


def test_mutation_cjk_not_substring_is_detected():
    f = _mut_matcher("return any(_k in _t for _k in _SYS_CJK)", "return False")
    assert f("市場崩盤風險") is False


def test_mutation_drop_new_extras_is_caught_by_programmatic_proof():
    """移除 gaza／trading halt 的屈折補回 → 程式化完整性（lost ⊆ ACCEPTED_LOSS）必紅。"""
    f = _mut_matcher('    "gaza": ("n", "ns"),\n    "trading halt": ("ed",),\n', '')
    forms = _spec_forms()
    lost = {w for w in forms if _old(w) and not f(w)}
    assert not lost <= set(ACCEPTED_LOSS) and {"gazan", "trading halted"} <= lost

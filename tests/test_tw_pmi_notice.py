"""data_cache/NOTICE.md（台灣製造業 PMI，data.gov.tw dataset 6100 顯名）的機械守衛。

為什麼要有：這份 NOTICE 是顯名＋「不宣稱」的文件，最容易壞的方式不是缺字，而是
(1) 有人把平台 metadata 日期（上架日、詮釋資料更新時間）當成「釋出年份」或「版本號」填進去；
(2) 有人把「取得合法性：NV」改寫成肯定式授權宣稱；(3) 必備顯名要素被刪掉。
本檔只做純文字檢查（零網路、不讀任何資料檔、不寫任何檔）。

設計（逐項對應 (a)～(d)）：

(a) 必備要素：名稱、提供機關、授權＋條款頁、資料集頁、更新頻率、取得合法性 NV、來源註明、範圍聲明。
(b) 年份／版本號：
    - 表中「釋出年份」「版本號」兩列，第二格必須**恰為**「官方頁未載」（兩列各自存在且各一次）。
    - 顯名句（以「資料來源：國家發展委員會《」開頭那行）內禁止任何年份／版本樣式
      （西元四位數 19xx／20xx、全形數字→NFKC 正規化後同樣判、中文數字年份、`\\d+年`、v/ver/rev/r＋數字、`版本＋數字`）；
      「第 1 版」「dataset 6100」不屬於上述樣式，所以放行。
    - 整份文件：版本樣式（v/ver/rev/r＋數字、`版本＋數字`）與 `\\d+年`、中文數字年份一律禁止，
      只放行已知的合法字串「r29 D3」（取得合法性標記）「第 1 版／第1版」。西元四位數**不**做整份掃描
      （fetched_at 時間戳、2026-12-04 檢視日、資料日期範圍都合法含年份）。
    - 平台 metadata 年份 2013／2025 只允許出現在含「不採用／不得」的行（現文那一行明載不採用）。
    - 含「年份／版本號／版本」且含數字的行，必須同時含否定語境（不採用／不得／不是／未載）。
(c) 肯定式授權宣稱：含「已獲／已取得／合法取得／已授權／同意／允許／官方限制／官方規定」的**句子**
    （以「。；」切句，比「整行」更嚴），必須同時含否定語（不／未／非／NV／HOLD／沒有／無）才放行。
(d) 負控：全部是記憶體內突變（不改真檔），每一個都必須轉紅；另有正控（真檔通過）。

限制（據實）：(c) 的否定語是「句內出現即放行」，不解析語意；
刻意把肯定宣稱塞進本來就含「不／未」的同一句，這個守衛抓不到。
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pytest

NOTICE_PATH = Path(__file__).resolve().parents[1] / "data_cache" / "NOTICE.md"

REQUIRED = {
    "正式名稱": "臺灣採購經理人指數",
    "提供機關": "國家發展委員會",
    "授權條款名稱": "政府資料開放授權條款",
    "條款頁": "https://data.gov.tw/license",
    "資料集頁": "https://data.gov.tw/dataset/6100",
    "更新頻率": "每1月",
    "取得合法性NV": "取得合法性：NV（r29 D3）",
    "來源註明（留言編號）": "c7417571485",
    "來源註明（未獨立查證）": "作者組未獨立查證",
    "範圍聲明": "可證出自 dataset 6100 官方資源的列",
}
NOT_PUBLISHED = "官方頁未載"
CREDIT_PREFIX = "資料來源：國家發展委員會《"
NEGATION_CONTEXT = ("不採用", "不得")           # 平台 metadata 日期專用
YV_NEGATION = ("不採用", "不得", "不是", "未載")  # 年份／版本行專用

_AFFIRM = ("已獲", "已取得", "合法取得", "已授權", "同意", "允許", "官方限制", "官方規定")
_NEGATE = ("不", "未", "非", "NV", "HOLD", "沒有", "無")

_CJK_DIGITS = "〇零一二三四五六七八九"
_YEAR_ARABIC = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_YEAR_SUFFIX = re.compile(r"\d+\s*年")
_YEAR_CJK = re.compile(rf"[{_CJK_DIGITS}]{{2,}}年|[{_CJK_DIGITS}]{{4}}")
_VERSION = re.compile(
    r"(?<![A-Za-z])v\s*\d|(?<![A-Za-z])ver(?:sion)?\s*\.?\s*\d|(?<![A-Za-z])rev\s*\d|(?<![A-Za-z])r\s*\d|版本\s*\d",
    re.IGNORECASE,
)
_LEGIT_STRIP = re.compile(r"r29 D3|第\s*1\s*版")
_PLATFORM_YEARS = re.compile(r"(?<!\d)(?:2013|2025)(?!\d)")


def _read() -> str:
    return NOTICE_PATH.read_text(encoding="utf-8")


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKC", s)


def _table(text: str) -> dict[str, list[str]]:
    rows: dict[str, list[str]] = {}
    for ln in text.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells:
            rows.setdefault(cells[0], []).append(cells[1] if len(cells) > 1 else "")
    return rows


def check_required(text: str) -> list[str]:
    bad = [f"缺必備要素：{k}（{v}）" for k, v in REQUIRED.items() if v not in text]
    if not ("第1版" in text or "第 1 版" in text):
        bad.append("缺必備要素：授權版本（第1版／第 1 版）")
    credit = [ln for ln in text.splitlines() if ln.lstrip().startswith(CREDIT_PREFIX)]
    if len(credit) != 1:
        bad.append(f"顯名句應恰有 1 行（以「{CREDIT_PREFIX}」開頭），實得 {len(credit)}")
    elif "《臺灣採購經理人指數》" not in credit[0] or "依政府資料開放授權條款第 1 版（OGDL）提供" not in credit[0]:
        bad.append(f"顯名句內容不完整：{credit[0]}")
    return bad


def check_year_version(text: str) -> list[str]:
    bad: list[str] = []
    rows = _table(text)
    for key in ("釋出年份", "版本號"):
        vals = rows.get(key, [])
        if len(vals) != 1:
            bad.append(f"表中「{key}」列應恰有 1 列，實得 {len(vals)}")
        elif vals[0] != NOT_PUBLISHED:
            bad.append(f"表中「{key}」列必須為「{NOT_PUBLISHED}」，實得「{vals[0]}」")
    for ln in text.splitlines():
        if ln.lstrip().startswith(CREDIT_PREFIX):
            n = _LEGIT_STRIP.sub("", _norm(ln))
            if _YEAR_ARABIC.search(n) or _YEAR_SUFFIX.search(n) or _YEAR_CJK.search(n) or _VERSION.search(n):
                bad.append(f"顯名句含年份／版本樣式：{ln}")
    for i, ln in enumerate(text.splitlines(), 1):
        n = _LEGIT_STRIP.sub("", _norm(ln))
        if _VERSION.search(n) or _YEAR_SUFFIX.search(n) or _YEAR_CJK.search(n):
            bad.append(f"L{i} 含版本／年份樣式：{ln}")
        if _PLATFORM_YEARS.search(n) and not any(w in ln for w in NEGATION_CONTEXT):
            bad.append(f"L{i} 平台 metadata 年份出現在無「不採用／不得」的行：{ln}")
        if any(w in ln for w in ("年份", "版本號", "版本")) and re.search(r"\d", n) \
                and not any(w in ln for w in YV_NEGATION):
            bad.append(f"L{i} 年份／版本行含數字且無否定語境：{ln}")
    return bad


def check_no_affirmative_claim(text: str) -> list[str]:
    bad: list[str] = []
    for i, ln in enumerate(text.splitlines(), 1):
        for sent in re.split(r"[。；]", ln):
            if any(w in sent for w in _AFFIRM) and not any(w in sent for w in _NEGATE):
                bad.append(f"L{i} 肯定式授權宣稱（句內無否定語）：{sent.strip()}")
    return bad


CHECKS = (check_required, check_year_version, check_no_affirmative_claim)


def violations(text: str) -> list[str]:
    out: list[str] = []
    for fn in CHECKS:
        out += fn(text)
    return out


# ───────────────────────── 正控：真檔 ─────────────────────────
def test_real_notice_passes_all_checks():
    assert NOTICE_PATH.is_file()
    assert violations(_read()) == []


def test_real_notice_individual_checks_pass():
    t = _read()
    assert check_required(t) == []
    assert check_year_version(t) == []
    assert check_no_affirmative_claim(t) == []


def test_real_notice_year_and_version_rows_are_not_published():
    rows = _table(_read())
    assert rows["釋出年份"] == [NOT_PUBLISHED]
    assert rows["版本號"] == [NOT_PUBLISHED]


def test_real_notice_platform_dates_only_on_negated_line():
    lines = [ln for ln in _read().splitlines() if _PLATFORM_YEARS.search(ln)]
    assert lines, "現文應含平台 metadata 日期並明載不採用"
    assert all(any(w in ln for w in NEGATION_CONTEXT) for ln in lines)


# ───────────────────────── 負控：記憶體內突變 ─────────────────────────
def _append(extra: str):
    return lambda t: t + "\n" + extra + "\n"


def _replace(old: str, new: str):
    def f(t: str) -> str:
        assert old in t, f"突變前提：現文應含 {old!r}"
        return t.replace(old, new)
    return f


def _row_value(key: str, new: str):
    def f(t: str) -> str:
        pat = re.compile(rf"^(\|\s*{key}\s*\|\s*)[^|\n]*(\s*\|)$", re.MULTILINE)
        assert pat.search(t), f"突變前提：現文應有「{key}」列"
        return pat.sub(lambda m: m.group(1) + new + m.group(2), t, count=1)
    return f


_AFFIRM_MUTATIONS = [
    ("追加 已獲授權", _append("已獲授權")),
    ("追加 合法取得", _append("合法取得")),
    ("追加 已取得授權", _append("已取得授權")),
    ("追加 官方同意", _append("官方同意")),
    ("追加 官方允許", _append("官方允許")),
    ("追加 官方限制", _append("官方限制：僅限學術使用")),
    ("追加 官方規定", _append("官方規定須顯名")),
    ("合法性 NV 改 已授權", _replace("取得合法性：NV（r29 D3）", "取得合法性：已授權")),
]
_YEAR_MUTATIONS = [
    ("年份欄 2013", _row_value("釋出年份", "2013")),
    ("年份欄 2013年", _row_value("釋出年份", "2013年")),
    ("年份欄 （空）", _row_value("釋出年份", "（空）")),
    ("年份欄 全形 ２０１３", _row_value("釋出年份", "２０１３")),
    ("年份欄 中文 二〇一三年", _row_value("釋出年份", "二〇一三年")),
    ("年份欄 中文 二零二五", _row_value("釋出年份", "二零二五")),
    ("追加 釋出年份 2013", _append("釋出年份：2013")),
    ("追加 民國 102年", _append("釋出於 102年")),
    ("追加 平台日期於無否定行", _append("上架日期 2013-04-03")),
    ("追加 詮釋資料日期於無否定行", _append("詮釋資料更新時間 2025-01-07")),
    ("顯名句加 2013", _replace("（政府資料開放平臺 dataset 6100）", "（政府資料開放平臺 dataset 6100，2013）")),
    ("顯名句加 全形年份", _replace("（政府資料開放平臺 dataset 6100）", "（政府資料開放平臺 dataset 6100，２０１３）")),
    ("顯名句加 ver 2", _replace("（政府資料開放平臺 dataset 6100）", "（政府資料開放平臺 dataset 6100，ver 2）")),
    ("刪除 版本號 列", lambda t: re.sub(r"^\|\s*版本號\s*\|.*\n", "", t, flags=re.MULTILINE)),
    ("刪除 釋出年份 列", lambda t: re.sub(r"^\|\s*釋出年份\s*\|.*\n", "", t, flags=re.MULTILINE)),
]
_VERSION_MUTATIONS = [
    ("版本欄 V2", _row_value("版本號", "V2")),
    ("版本欄 ver 2", _row_value("版本號", "ver 2")),
    ("版本欄 r3", _row_value("版本號", "r3")),
    ("版本欄 Rev 2", _row_value("版本號", "Rev 2")),
    ("版本欄 （空）", _row_value("版本號", "（空）")),
    ("版本欄 版本 2", _row_value("版本號", "版本 2")),
    ("追加 版本號 v2", _append("版本號：v2")),
    ("追加 版本 3", _append("版本 3")),
]
_MISSING_MUTATIONS = [
    ("刪 國家發展委員會", _replace("國家發展委員會", "")),
    ("刪 臺灣採購經理人指數", _replace("臺灣採購經理人指數", "")),
    ("刪 c7417571485", _replace("c7417571485", "")),
    ("刪 NV（r29 D3）", _replace("NV（r29 D3）", "")),
    ("刪 取得合法性 NV 整行", lambda t: "\n".join(
        ln for ln in t.splitlines() if "取得合法性：NV（r29 D3）" not in ln) + "\n"),
    ("刪 作者組未獨立查證", _replace("作者組未獨立查證", "")),
    ("刪 條款頁", _replace("https://data.gov.tw/license", "")),
    ("刪 資料集頁", _replace("https://data.gov.tw/dataset/6100", "")),
    ("刪 更新頻率 每1月", _replace("每1月", "")),
    ("刪 範圍聲明", _replace("可證出自 dataset 6100 官方資源的列", "")),
    ("刪 第 1 版", lambda t: t.replace("第 1 版", "").replace("第1版", "")),
    ("名稱改名", _replace("《臺灣採購經理人指數》", "《台灣製造業 PMI》")),
]
ALL_MUTATIONS = _AFFIRM_MUTATIONS + _YEAR_MUTATIONS + _VERSION_MUTATIONS + _MISSING_MUTATIONS


@pytest.mark.parametrize("name,mutate", ALL_MUTATIONS, ids=[n for n, _ in ALL_MUTATIONS])
def test_mutation_turns_red(name, mutate):
    real = _read()
    mutated = mutate(real)
    assert mutated != real, f"突變 {name} 沒有改變文字（測試本身失效）"
    assert violations(mutated) != [], f"突變 {name} 應轉紅卻通過"


# 每一類突變必須由「對應的那個檢查」抓到（不是被別的檢查順帶抓到），
# 這樣拔掉任一檢查時，對應類別會立刻轉紅，而不是被其他檢查掩蓋。
@pytest.mark.parametrize("name,mutate", _AFFIRM_MUTATIONS[:7], ids=[n for n, _ in _AFFIRM_MUTATIONS[:7]])
def test_affirmative_mutations_caught_by_affirmative_check(name, mutate):
    assert check_no_affirmative_claim(mutate(_read())) != []


@pytest.mark.parametrize("name,mutate", _YEAR_MUTATIONS + _VERSION_MUTATIONS,
                         ids=[n for n, _ in _YEAR_MUTATIONS + _VERSION_MUTATIONS])
def test_year_version_mutations_caught_by_year_version_check(name, mutate):
    assert check_year_version(mutate(_read())) != []


@pytest.mark.parametrize("name,mutate", _MISSING_MUTATIONS, ids=[n for n, _ in _MISSING_MUTATIONS])
def test_missing_mutations_caught_by_required_check(name, mutate):
    assert check_required(mutate(_read())) != []


def test_legit_tokens_are_not_false_positives():
    """放行清單：這些現文合法出現的字串，單獨出現在中性行時不得轉紅。"""
    t = _read()
    for extra in (
        "第 1 版",
        "檢視日 2026-12-04",
        "fetched_at 為 2026-11-09T19:40:36.880570+00:00",
        "平台 metadata 上架日期 2013-04-03，這是平台 metadata，不採用。",
        "取得合法性：NV（r29 D3）",
        "dataset 6100",
    ):
        assert violations(t + "\n" + extra + "\n") == [], extra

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
    - 平台 metadata 年份 2013／2025 只允許出現在含「不採用」的行（「不得」不夠：「…為 2013，不得質疑」要紅）。
    - 含「年份／版本號／版本」的行：把兩個平台 metadata 日期（2013-04-03、2025-01-07）與「r29 D3」拿掉後，
      不得再有任何數字（含「第 N 版」）；所以「釋出年份為 2013，不得質疑」「版本為第 2 版，未載其他」都紅，
      否定語不能放行數字，只有明載「不採用」的平台日期例外。
(c) 肯定式授權宣稱：詞表（已獲／已取得／合法取得／已授權／同意／允許／官方限制／官方規定／政府規定／政府限制／
    官方授權／本專案已經授權／授權已確認／本專案取得授權／資料來源合法）的**每一次出現**，
    若在「同一子句（以 ，, 。 ； ： 與換行切）內、該詞之前」沒有否定語（不／非／無／沒／未（未來除外）／NV／HOLD）就違規。
    否定語在詞之後（「已獲授權（不含 NV）」）、在別的子句（「官方允許，不是 NV」）都不放行。
(S2) 資料來源表格逐列驗證第二格（平臺／資料集頁／資料集編號／正式名稱／提供機關／授權條款／更新頻率），
    不只做全文 substring：只改表格某一格、顯名句仍保留同字串也會紅。
(S3) 範圍：「本檔不涵蓋 `data_cache/` 內其他檔案」句必須存在；「涵蓋範圍」清單恰為兩個檔名。
(d) 負控：全部是記憶體內突變（不改真檔），每一個都必須轉紅；另有正控（真檔通過）。

(e) 全文禁用片語：「OGDL-Taiwan」、「第 3 條」（含第3條／第三條）、「顯名…義務」、「履行…顯名」。
    本檔只引條款名稱與版本，不轉述條文內容；任何條款義務轉述句都紅。
(f) 自擬格式聲明：必須有一句同時含「本檔自擬」與「非官方指定」；且「官方指定」「官方規定的顯名」「官方提供的顯名」
    只能出現在同一子句、該詞之前有否定語的語境（「非官方指定句」放行，「為官方指定句」「官方指定的說法」紅）。
(g) 授權版本：全文任何「第 N 版」（N 為阿拉伯／全形／中文數字，全形先 NFKC）只准 N＝1（第1版／第 1 版／第１版／第一版）；
    「第 2 版」「第二版」「第２版」「第 3 版」一律紅。

限制（據實）：(c) 的否定語只看「同一子句、該詞之前」是否出現否定字元，不解析語意；
子句內詞之前有「不」但語意仍是肯定（例如「不只已獲授權」）抓不到。
(c) 詞表是有限列舉，沒列到的肯定寫法（例如「官方准許」）不會紅。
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
NEGATION_CONTEXT = ("不採用",)  # 平台 metadata 日期專用（「不得」不夠）
SCOPE_SENTENCE = "本檔不涵蓋 `data_cache/` 內其他檔案"
SCOPE_FILES = ["data_cache/tw_pmi.parquet", "data_cache/macro_last_good/tw_pmi.json"]
TABLE_EXACT = {
    "平臺": "政府資料開放平臺（data.gov.tw）",
    "資料集頁": "https://data.gov.tw/dataset/6100",
    "資料集編號": "dataset 6100",
    "資料集正式名稱": "臺灣採購經理人指數",
    "提供機關": "國家發展委員會",
    "更新頻率": "每1月",
}
LICENSE_ROW_NEEDS = ("政府資料開放授權條款", "https://data.gov.tw/license")

_AFFIRM = ("已獲", "已取得", "合法取得", "已授權", "同意", "允許", "官方限制", "官方規定",
           "政府規定", "政府限制", "官方授權", "本專案已經授權", "授權已確認", "本專案取得授權", "資料來源合法")
_NEGATE = re.compile(r"不|非|無|沒|未(?!來)|NV|HOLD")
_CLAUSE_SPLIT = re.compile(r"[，,。；;：:\n]")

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
_PLATFORM_DATES = re.compile(r"2013-04-03|2025-01-07")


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


def _cells(text: str, prefix: str) -> list[str]:
    """第一格以 prefix 開頭的表格列，回傳各列第二格。"""
    out: list[str] = []
    for ln in text.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells and cells[0].startswith(prefix):
            out.append(cells[1] if len(cells) > 1 else "")
    return out


def _check_table_cells(text: str) -> list[str]:
    bad: list[str] = []
    for key, want in TABLE_EXACT.items():
        vals = _cells(text, key)
        if len(vals) != 1:
            bad.append(f"表中「{key}」列應恰有 1 列，實得 {len(vals)}")
        elif vals[0] != want:
            bad.append(f"表中「{key}」格必須為「{want}」，實得「{vals[0]}」")
    lic = _cells(text, "授權條款")
    if len(lic) != 1:
        bad.append(f"表中「授權條款」列應恰有 1 列，實得 {len(lic)}")
    else:
        cell = lic[0]
        miss = [w for w in LICENSE_ROW_NEEDS if w not in cell]
        if miss or not ("第1版" in cell or "第 1 版" in cell):
            bad.append(f"表中「授權條款」格缺要素（{miss or '第1版'}）：{cell}")
    return bad


def _check_scope(text: str) -> list[str]:
    bad: list[str] = []
    if SCOPE_SENTENCE not in text:
        bad.append(f"缺範圍聲明句：{SCOPE_SENTENCE}")
    lines = text.splitlines()
    try:
        start = lines.index("## 涵蓋範圍") + 1
    except ValueError:
        return bad + ["缺「## 涵蓋範圍」小節"]
    files: list[str] = []
    for ln in lines[start:]:
        if ln.startswith("## "):
            break
        m = re.match(r"^- `([^`]+)`\s*$", ln)
        if m:
            files.append(m.group(1))
    if files != SCOPE_FILES:
        bad.append(f"涵蓋範圍清單應恰為 {SCOPE_FILES}，實得 {files}")
    return bad


def check_required(text: str) -> list[str]:
    bad = [f"缺必備要素：{k}（{v}）" for k, v in REQUIRED.items() if v not in text]
    if not ("第1版" in text or "第 1 版" in text):
        bad.append("缺必備要素：授權版本（第1版／第 1 版）")
    credit = [ln for ln in text.splitlines() if ln.lstrip().startswith(CREDIT_PREFIX)]
    if len(credit) != 1:
        bad.append(f"顯名句應恰有 1 行（以「{CREDIT_PREFIX}」開頭），實得 {len(credit)}")
    elif "《臺灣採購經理人指數》" not in credit[0] or "依政府資料開放授權條款第 1 版（OGDL）提供" not in credit[0]:
        bad.append(f"顯名句內容不完整：{credit[0]}")
    bad += _check_table_cells(text)
    bad += _check_scope(text)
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
            bad.append(f"L{i} 平台 metadata 年份出現在無「不採用」的行：{ln}")
        if any(w in ln for w in ("年份", "版本號", "版本")):
            rest = _PLATFORM_DATES.sub("", _norm(ln).replace("r29 D3", ""))
            if re.search(r"\d", rest):
                bad.append(f"L{i} 年份／版本行含數字（只放行明載不採用的平台 metadata 日期）：{ln}")
    return bad


def check_no_affirmative_claim(text: str) -> list[str]:
    bad: list[str] = []
    for i, ln in enumerate(text.splitlines(), 1):
        for clause in _CLAUSE_SPLIT.split(ln):
            for word in _AFFIRM:
                for m in re.finditer(re.escape(word), clause):
                    if not _NEGATE.search(clause[:m.start()]):
                        bad.append(f"L{i} 肯定式授權宣稱「{word}」（同子句、該詞之前無否定語）：{clause.strip()}")
    return bad


_FORBIDDEN_PHRASES = (
    re.compile(r"OGDL[\s\-‐‑–—]*Taiwan", re.IGNORECASE),
    re.compile(r"第\s*(?:3|三)\s*條"),
    re.compile(r"顯名.{0,4}義務"),
    re.compile(r"履行.{0,4}顯名"),
)
SELF_DRAFT_MARKERS = ("本檔自擬", "非官方指定")
_OFFICIAL_SPEC_WORDS = ("官方指定", "官方規定的顯名", "官方提供的顯名")
_EDITION = re.compile(r"第\s*([0-9〇零一二三四五六七八九十兩]+)\s*版")
_EDITION_OK = {"1", "一"}


def check_forbidden_phrases(text: str) -> list[str]:
    bad: list[str] = []
    n = _norm(text)
    for i, ln in enumerate(n.splitlines(), 1):
        for pat in _FORBIDDEN_PHRASES:
            m = pat.search(ln)
            if m:
                bad.append(f"L{i} 含禁用片語（條款義務轉述／條款代號）「{m.group(0)}」：{ln.strip()}")
    return bad


def check_self_drafted_statement(text: str) -> list[str]:
    bad: list[str] = []
    sentences = re.split(r"[。\n]", text)
    if not any(all(m in sent for m in SELF_DRAFT_MARKERS) for sent in sentences):
        bad.append(f"缺自擬格式聲明（同一句須含 {SELF_DRAFT_MARKERS}）")
    for i, ln in enumerate(text.splitlines(), 1):
        for clause in _CLAUSE_SPLIT.split(ln):
            for word in _OFFICIAL_SPEC_WORDS:
                for m in re.finditer(re.escape(word), clause):
                    if not _NEGATE.search(clause[:m.start()]):
                        bad.append(f"L{i} 把顯名格式寫成官方指定（同子句、該詞之前無否定語）「{word}」：{clause.strip()}")
    return bad


def check_edition_numbers(text: str) -> list[str]:
    bad: list[str] = []
    for i, ln in enumerate(_norm(text).splitlines(), 1):
        for m in _EDITION.finditer(ln):
            if m.group(1) not in _EDITION_OK:
                bad.append(f"L{i} 非第 1 版的版次「{m.group(0)}」：{ln.strip()}")
    return bad


CHECKS = (check_required, check_year_version, check_no_affirmative_claim,
          check_forbidden_phrases, check_self_drafted_statement, check_edition_numbers)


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


def _row_cell(prefix: str, new: str):
    """只改資料來源表格某一列的第二格（顯名句、其他行原樣保留）。"""
    def f(t: str) -> str:
        pat = re.compile(rf"^(\|\s*{re.escape(prefix)}[^|\n]*\|\s*)[^|\n]*?(\s*\|)$", re.MULTILINE)
        assert len(pat.findall(t)) == 1, f"突變前提：現文應恰有一列「{prefix}」"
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
# (e) 禁用片語
_FORBIDDEN_MUTATIONS = [
    ("授權行加回 OGDL-Taiwan-1.0", _replace("授權條款：政府資料開放授權條款第 1 版。",
                                       "授權條款：政府資料開放授權條款第 1 版（OGDL-Taiwan-1.0）。")),
    ("加回 第 3 條 顯名義務 履行顯名 整句", _append("- 該條款第 3 條有依資料提供機關指定方式顯名的義務。本檔即為履行顯名之用。")),
    ("第3條", _append("依該條款第3條處理")),
    ("第三條", _append("依該條款第三條處理")),
    ("第 ３ 條 全形", _append("依該條款第 ３ 條處理")),
    ("顯名義務", _append("使用者負有顯名義務")),
    ("履行顯名", _append("本檔用於履行顯名")),
    ("OGDL-Taiwan 無版號", _append("授權為 OGDL-Taiwan")),
]
# (f) 自擬格式聲明
_SELF_DRAFT_SENTENCE = "此顯名格式為本檔自擬，非官方指定句；官方逐字仍 NV。"
_SELF_DRAFT_MUTATIONS = [
    ("刪除自擬聲明", _replace(_SELF_DRAFT_SENTENCE, "")),
    ("改成 為官方指定句", _replace(_SELF_DRAFT_SENTENCE, "此顯名格式為官方指定句。")),
    ("改成 官方指定的說法", _replace(_SELF_DRAFT_SENTENCE, "此為官方指定的說法。")),
    ("保留自擬但改肯定", _replace(_SELF_DRAFT_SENTENCE, "此顯名格式為本檔自擬，官方指定句；官方逐字仍 NV。")),
    ("只留 本檔自擬 缺 非官方指定", _replace(_SELF_DRAFT_SENTENCE, "此顯名格式為本檔自擬。")),
    ("追加 依官方指定", _append("本顯名依官方指定格式撰寫")),
    ("追加 官方指定的顯名", _append("此為官方指定的顯名")),
    ("追加 官方規定的顯名", _append("此為官方規定的顯名格式")),
]
# (g) 非第 1 版的版次
_EDITION_MUTATIONS = [
    ("本資料為第 2 版", _append("本資料為第 2 版")),
    ("授權條款第 2 版", _append("授權條款第 2 版")),
    ("第二版", _append("授權條款第二版")),
    ("第 3 版", _append("授權條款第 3 版")),
    ("第２版 全形", _append("授權條款第２版")),
    ("第十版", _append("授權條款第十版")),
    ("顯名句改第 2 版", _replace("依政府資料開放授權條款第 1 版（OGDL）提供", "依政府資料開放授權條款第 2 版（OGDL）提供")),
    ("表格授權改第2版", _row_cell("授權條款", "政府資料開放授權條款－第2版（條款頁：https://data.gov.tw/license）")),
]
# S1：封住「否定語在詞之後／在別的子句」的繞過，並涵蓋新增詞表
_AFFIRM_BYPASS_MUTATIONS = [
    ("否定在詞後 已獲授權（不含 NV）", _append("本專案已獲授權（不含 NV）")),
    ("否定在別子句 官方允許，不是 NV", _append("官方允許，不是 NV")),
    ("但書後肯定 …，但本專案已獲授權取得", _append("本檔不涵蓋其他檔案，但本專案已獲授權取得")),
    ("政府規定每月最多更新一次", _append("政府規定每月最多更新一次")),
    ("政府限制 每日一次", _append("政府限制每日一次")),
    ("官方授權本專案使用", _append("官方授權本專案使用")),
    ("授權已確認", _append("授權已確認")),
    ("本專案已經授權", _append("本專案已經授權")),
    ("本專案取得授權", _append("本專案取得授權")),
    ("資料來源合法", _append("資料來源合法")),
]
# S2：只改表格某一格（顯名句與第 16 行說明仍保留同字串）
_TABLE_MUTATIONS = [
    ("表格 提供機關 改名", _row_cell("提供機關", "經濟部")),
    ("表格 正式名稱 改名", _row_cell("資料集正式名稱", "台灣製造業 PMI")),
    ("表格 授權版本 改第2版", _row_cell("授權條款", "政府資料開放授權條款－第2版（條款頁：https://data.gov.tw/license）")),
    ("表格 授權 缺條款頁", _row_cell("授權條款", "政府資料開放授權條款－第1版")),
    ("表格 資料集頁 網址改錯", _row_cell("資料集頁", "https://data.gov.tw/dataset/6101")),
    ("表格 更新頻率 改每日", _row_cell("更新頻率", "每日")),
    ("表格 資料集編號 改錯", _row_cell("資料集編號", "dataset 6101")),
]
# S3：範圍聲明
_SCOPE_MUTATIONS = [
    ("刪 不涵蓋其他檔案句", _replace(SCOPE_SENTENCE, "")),
    ("涵蓋範圍加第三個檔名", _replace("- `data_cache/macro_last_good/tw_pmi.json`\n",
                                "- `data_cache/macro_last_good/tw_pmi.json`\n- `data_cache/metadata.json`\n")),
    ("涵蓋範圍少一個檔名", _replace("- `data_cache/tw_pmi.parquet`\n", "")),
]
# S3：年份／版本行「否定放行」漏洞
_YV_LOOPHOLE_MUTATIONS = [
    ("釋出年份為 2013，不得質疑", _append("釋出年份為 2013，不得質疑")),
    ("釋出年份 2013，不是 NV", _append("釋出年份 2013，不是 NV")),
    ("版本為第 2 版，未載其他", _append("版本為第 2 版，未載其他")),
    ("版本號為第 1 版，未載其他", _append("版本號為第 1 版，未載其他")),
    ("平台日期 搭 不得 而非 不採用", _append("上架日期 2013-04-03，不得質疑")),
]
ALL_MUTATIONS = (_AFFIRM_MUTATIONS + _YEAR_MUTATIONS + _VERSION_MUTATIONS + _MISSING_MUTATIONS
                 + _AFFIRM_BYPASS_MUTATIONS + _TABLE_MUTATIONS + _SCOPE_MUTATIONS + _YV_LOOPHOLE_MUTATIONS
                 + _FORBIDDEN_MUTATIONS + _SELF_DRAFT_MUTATIONS + _EDITION_MUTATIONS)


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


@pytest.mark.parametrize("name,mutate", _AFFIRM_BYPASS_MUTATIONS, ids=[n for n, _ in _AFFIRM_BYPASS_MUTATIONS])
def test_affirmative_bypass_mutations_caught_by_affirmative_check(name, mutate):
    assert check_no_affirmative_claim(mutate(_read())) != []


@pytest.mark.parametrize("name,mutate", _TABLE_MUTATIONS + _SCOPE_MUTATIONS,
                         ids=[n for n, _ in _TABLE_MUTATIONS + _SCOPE_MUTATIONS])
def test_table_and_scope_mutations_caught_by_required_check(name, mutate):
    assert check_required(mutate(_read())) != []


@pytest.mark.parametrize("name,mutate", _FORBIDDEN_MUTATIONS, ids=[n for n, _ in _FORBIDDEN_MUTATIONS])
def test_forbidden_phrase_mutations_caught_by_forbidden_check(name, mutate):
    assert check_forbidden_phrases(mutate(_read())) != []


@pytest.mark.parametrize("name,mutate", _SELF_DRAFT_MUTATIONS, ids=[n for n, _ in _SELF_DRAFT_MUTATIONS])
def test_self_draft_mutations_caught_by_self_draft_check(name, mutate):
    assert check_self_drafted_statement(mutate(_read())) != []


@pytest.mark.parametrize("name,mutate", _EDITION_MUTATIONS, ids=[n for n, _ in _EDITION_MUTATIONS])
def test_edition_mutations_caught_by_edition_check(name, mutate):
    assert check_edition_numbers(mutate(_read())) != []


def test_real_notice_has_self_draft_statement_and_only_edition_one():
    t = _read()
    assert _SELF_DRAFT_SENTENCE in t
    editions = [m.group(0) for m in _EDITION.finditer(_norm(t))]
    assert editions and all(m.group(1) in _EDITION_OK for m in _EDITION.finditer(_norm(t)))


def test_table_mutation_leaves_credit_line_and_substrings_intact():
    m = _row_cell("提供機關", "經濟部")(_read())
    assert "國家發展委員會" in m and "臺灣採購經理人指數" in m
    assert [ln for ln in m.splitlines() if ln.lstrip().startswith(CREDIT_PREFIX)]
    assert "國家發展委員會" not in "\n".join(ln for ln in m.splitlines() if ln.startswith("| 提供機關"))
    assert check_required(m) != []


@pytest.mark.parametrize("name,mutate", _YEAR_MUTATIONS + _VERSION_MUTATIONS + _YV_LOOPHOLE_MUTATIONS,
                         ids=[n for n, _ in _YEAR_MUTATIONS + _VERSION_MUTATIONS + _YV_LOOPHOLE_MUTATIONS])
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
        "本檔不宣稱本專案已獲授權",
        "未獲官方授權",
        "官方不允許轉載，此句為否定語境",
        "本顯名格式為本檔自擬，非官方指定句",
        "官方逐字仍 NV",
        "授權條款第1版、第 1 版、第１版、第一版",
    ):
        assert violations(t + "\n" + extra + "\n") == [], extra

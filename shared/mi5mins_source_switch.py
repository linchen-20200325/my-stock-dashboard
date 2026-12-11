"""11755（指數歷史資料集）取數來源開關（L0，只放值；零 I/O）。

GPT 裁定（#1199 c7581270667 L 段）：精確 CSV 網址**取代**11755 專屬 OpenAPI JSON caller，兩條路徑互斥、同日只能有一個入口。
⚠️ 預設 False＝維持現行 OpenAPI／公開快取路徑完全不變；True 需本人另行放行（前置：授權、實機、帳本——未全證前不得翻）。
- False：CSV 記憶體路徑一律拒絕（不碰帳本、不 GET）。
- True ：舊 OpenAPI 11755 producer 一律拒絕（不碰帳本、不 GET、不寫檔）。
"""
from __future__ import annotations

MI5MINS_CSV_ENABLED: bool = False

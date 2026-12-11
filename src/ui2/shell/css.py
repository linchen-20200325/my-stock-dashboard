"""New UI2 CSS（`ui2-` 前綴；手機優先、保守）。

- 用 `currentColor`／半透明底色，亮暗主題皆可讀（⛔ 假設白底）。
- 卡片網格 `auto-fit minmax(150px,1fr)`：390px 寬為 2 欄、桌機自動多欄（⛔ 先做桌機再縮）。
- 顏色不是唯一載體：每個 chip 都有文字／符號（Freeze §4.1）。
"""
CSS = """
<style>
.block-container{padding-bottom:2rem !important}
@media (max-width:640px){.block-container{padding-left:.9rem !important;padding-right:.9rem !important}}
/* P1：單行標示（Real-data Preview）；note 與標示同一行（窄螢幕才折行） */
.ui2-banner{border:1px dashed currentColor;border-radius:8px;padding:4px 10px;margin:0 0 8px 0;
  background:rgba(128,128,128,.10);font-size:.8rem;line-height:1.4}
.ui2-banner__note{display:inline;opacity:.8;font-size:.72rem;margin-left:.5em}
@media (max-width:640px){.ui2-banner__note--wide{display:none}}   /* 手機：長標示（Real-data）不再附說明，維持單行 */
/* Real 手機揭露小字：橫幅旁註在手機被隱藏（上一行），這裡補同一句；預設隱藏、≤640px 才顯示（自然換行、不截斷）。
   桌機（≥641px）連同 Streamlit 元素容器一併 display:none（空容器仍會佔 1rem 元素間距，會擠動頁面）。 */
.ui2-real-mobile-note{display:none}
@media (max-width:640px){.ui2-real-mobile-note{display:block;font-size:.8rem;line-height:1.4;opacity:.75;white-space:normal;overflow-wrap:anywhere;margin:0 0 .25rem 0}}
@media (min-width:641px){[data-testid="stElementContainer"]:has(.ui2-real-mobile-note){display:none}}
/* P1：UI2 專用——隱藏 Streamlit 開發者工具列（Deploy／⋮）；只作用於本入口（app_ui2.py）載入的 CSS，不動 .streamlit/config.toml。
   ⚠ Streamlit Cloud 上是否本來就不顯示／是否能被此規則隱藏：未驗（BACKLOG NUI2-PREVIEW-DEV-SURFACE）。 */
[data-testid="stToolbar"],[data-testid="stAppDeployButton"],.stAppDeployButton,[data-testid="stMainMenu"]{display:none !important}
.ui2-pagetitle{font-size:1.35rem;font-weight:700;margin:4px 0 8px 0;line-height:1.3}
.ui2-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:8px 0}
.ui2-card{border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:10px 12px;min-width:0;
  overflow-wrap:anywhere}
.ui2-card__title{font-size:.85rem;opacity:.8}
.ui2-card__value{font-size:1.25rem;font-weight:700;margin:2px 0;line-height:1.3}
.ui2-card__value--blank{opacity:.7}   /* R6-UI-S1：.5 對明亮底 2.98:1 < 4.5（量測）→ .7 */
.ui2-card__chips{display:flex;flex-wrap:wrap;gap:4px;margin:2px 0}
.ui2-card__detail,.ui2-row__detail{font-size:.8rem;opacity:.75}
.ui2-chip{display:inline-block;border:1px solid currentColor;border-radius:999px;padding:1px 8px;
  font-size:.78rem;line-height:1.5;background:rgba(128,128,128,.08)}
/* 文字色對背景與疊 tint 後皆 ≥4.5:1（Visual Fidelity Gate V8；
   tests/test_ui2_chip_contrast.py 解析本檔強制）。tint 的 rgba 沿用原色相，不隨文字色改。 */
.ui2-chip--positive{color:#166534;background:rgba(26,127,55,.12)}
.ui2-chip--warning{color:#92400e;background:rgba(183,121,31,.14)}
.ui2-chip--danger{color:#991b1b;background:rgba(198,40,40,.12);font-weight:600}
/* R6-UI-S1：以上為明亮預設（對 #F5F7FA／#FFFFFF 疊 tint 後 ≥4.5:1）；暗色（`ui2_dark` 開）沿用原深色驗證值（對 #0D1420／#162233）。 */
.stApp:has(.st-key-ui2_dark input:checked) .ui2-chip--positive{color:#3fb950}
.stApp:has(.st-key-ui2_dark input:checked) .ui2-chip--warning{color:#d29922}
.stApp:has(.st-key-ui2_dark input:checked) .ui2-chip--danger{color:#ff7b72}
.ui2-chip--neutral{opacity:.85}
/* 三語意軸的第二載體（樣式；字樣本身已互斥）：資料語意＝實線、判定結果＝雙線、capability＝虛線 */
.ui2-chip--axis-data{border-style:solid}
.ui2-chip--axis-judgement{border-style:double;border-width:3px;padding:0 7px}
.ui2-chip--axis-capability{border-style:dashed}
.ui2-empty{border:1px dotted rgba(128,128,128,.5);border-radius:8px;padding:6px 10px;margin:4px 0}
.ui2-empty__reason{font-size:.8rem;opacity:.75}
.ui2-freshrow .ui2-chip{max-width:100%;box-sizing:border-box;overflow-wrap:anywhere;border-radius:12px;padding:1px 10px}   /* 長來源文字換行時不成貼邊的長膠囊 */
.ui2-freshrow{display:flex;flex-wrap:wrap;gap:4px;align-items:center;font-size:.75rem;opacity:.85;margin-top:4px}
.ui2-fresh--missing{opacity:.8}
.ui2-qa{border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:4px 12px 8px 12px;margin:8px 0}
.ui2-qrow{padding:5px 0;border-bottom:1px solid rgba(128,128,128,.2);line-height:1.5}
.ui2-q{display:block;font-size:.7rem;opacity:.65}
.ui2-row{padding:6px 0;border-bottom:1px solid rgba(128,128,128,.2)}
.ui2-row__label{font-size:.8rem;opacity:.75}
.ui2-row__body{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.ui2-row__value{font-weight:600}
.ui2-ctawrap{margin:2px 0 0 0}
.ui2-cta{display:inline-block;border:2px solid currentColor;border-radius:8px;padding:6px 14px;font-weight:700}
.ui2-cta--disabled{opacity:.7;border-style:dashed}   /* R6-UI-S1：.5 對明亮底 2.98:1 < 4.5（量測）→ .7；仍以虛線＋aria-disabled＋原因文字表達不可用 */
/* A11Y-D1（GPT §B 三項最小修）：disabled CTA 不得顯示可點擊的手形游標。Streamlit 對 `button:not(:disabled)` 設 cursor:pointer，
   CTA 被包在 st.markdown 內仍繼承到；用 `.ui2-ctawrap .ui2-cta.ui2-cta--disabled`（3 class）壓過它。行為不變（仍無點擊效果、aria-disabled）。 */
.ui2-ctawrap .ui2-cta.ui2-cta--disabled{cursor:not-allowed}
.ui2-cta__reason{font-size:.78rem;opacity:.75;margin-top:2px}
.ui2-section-title{font-weight:700;margin:12px 0 2px 0}
@media (max-width:640px){.ui2-pagetitle{font-size:1.2rem}.ui2-card__value{font-size:1.1rem}}

/* ── R6-UI-S1 導覽與主題（客戶核准 #1199 c7471280909；取代 DEC-142/146 頂部兩列、⛔ JS 仍成立）──
   桌機（≥769px）：左側固定五頁導覽（200px；可收合為 64px，收合＝原生 st.toggle `ui2_nav_collapsed`＋`:has(input:checked)`）；
   頂端細狀態列（Active Sheet／資料模式標示／帳號占位＋暗色切換）在導覽右側。
   手機（≤768px）：頂端狀態列（40px 兩行）＋其下五格導覽（候選 F：flex:1 1 0 等寬、圖示保留、文字自然折行；**無橫向捲動**，320px 可用）。
   主題：明亮預設；暗色＝原生 st.toggle `ui2_dark`（session 記憶；⛔ 新外部儲存／JS／cookie；重新整理後回明亮預設）。
   選擇器只用 container key（`st-key-ui2_*`）＋ `[role=radiogroup] > label` ＋ `input:checked`（不依賴 Streamlit 內部 class）。
   選中態＝`● ` 符號＋粗體＋底線／左邊線＋原生 radio checked（顏色不是唯一載體）。 */
:root{--ui2-status-h:28px;--ui2-nav-h:28px;--ui2-rail-w:200px}
.stApp{--ui2-bg:#F5F7FA;--ui2-panel:#FFFFFF;--ui2-fg:#172B45;--ui2-fg2:#586A82;--ui2-accent:#1E3A5F;--ui2-link:#2563EB;--ui2-line:#E2E8F0;
  --ui2-nav-bg:#FFFFFF;--ui2-nav-fg:#172B45;--ui2-nav-line:#CBD5E1;
  --ui2-up:#C62828;--ui2-down:#15803D;--ui2-k-up:#C62828;--ui2-k-down:#15803D;--ui2-k-flat:#586A82;--ui2-warn:#B45309;--ui2-err:#B91C1C;--ui2-unk:#586A82}
.stApp:has(.st-key-ui2_dark input:checked){--ui2-bg:#0D1420;--ui2-panel:#162233;--ui2-fg:#E8EEF6;--ui2-fg2:#9CAFC4;--ui2-accent:#60A5FA;--ui2-link:#60A5FA;--ui2-line:#2A3B52;
  --ui2-nav-bg:#162233;--ui2-nav-fg:#E8EEF6;--ui2-nav-line:#2A3B52;
  --ui2-up:#FF7B7B;--ui2-down:#4ADE80;--ui2-k-up:#ef5564;--ui2-k-down:#25be87;--ui2-k-flat:#9aaec0;--ui2-warn:#FBBF24;--ui2-err:#FF7B7B;--ui2-unk:#9CAFC4}
.stApp,[data-testid="stAppViewContainer"]{background:var(--ui2-bg) !important;color:var(--ui2-fg)}
[data-testid="stHeader"]{background:transparent !important}
.stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stMarkdownContainer"] :is(p,li,h1,h2,h3,h4,h5,h6,td,th,strong,em),
.stApp [data-testid="stWidgetLabel"],.stApp [data-testid="stWidgetLabel"] p{color:var(--ui2-fg)}
.st-key-ui2_status{position:fixed;top:0;left:var(--ui2-rail-w);right:0;width:auto !important;height:var(--ui2-status-h);z-index:999995;box-sizing:border-box;margin:0 !important;
  padding:0 !important;gap:0 !important;display:flex !important;flex-direction:row !important;align-items:center;flex-wrap:nowrap;
  background:var(--ui2-nav-bg);color:var(--ui2-nav-fg);border-bottom:1px solid var(--ui2-nav-line);
  padding-left:env(safe-area-inset-left,0px) !important;padding-right:env(safe-area-inset-right,0px) !important}
.st-key-ui2_status>*{width:auto !important;max-width:none !important;margin:0 !important;padding:0 !important}
.st-key-ui2_status>*:first-child{flex:1 1 auto;min-width:0}
.st-key-ui2_status>*:not(:first-child){flex:0 0 auto;padding-right:10px !important}
.st-key-ui2_status [data-testid="stMarkdownContainer"],.st-key-ui2_nav [data-testid="stMarkdownContainer"]{margin:0 !important}   /* Streamlit 預設 margin-bottom:-1rem 會把列壓扁 */
.st-key-ui2_status [data-testid="stMarkdownContainer"] p{margin:0}
.ui2-top1{display:flex;justify-content:space-between;align-items:center;gap:0 8px;height:var(--ui2-status-h);box-sizing:border-box;padding:0 12px;
  font-size:.75rem;line-height:1.2;overflow:hidden}
.ui2-top1__item{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;min-width:0}
.ui2-top1 .ui2-chip{font-size:.7rem;line-height:1.3;padding:0 6px}
/* 資料模式標示（併入狀態列；沿用 .ui2-banner 的 role=note 與文字契約）：單行、不折行、不截斷 */
.ui2-top1__mode{display:inline-flex;align-items:center;min-width:0;flex:0 1 auto}
.ui2-top1 .ui2-banner{border:0;border-radius:0;padding:0;margin:0;background:none;font-size:.75rem;line-height:1.2;white-space:nowrap}
.ui2-top1 .ui2-banner__note{font-size:.7rem}
.st-key-ui2_status [data-testid="stToggle"] label,.st-key-ui2_status label{min-height:0;margin:0;font-size:.75rem;white-space:nowrap}
.st-key-ui2_status [data-testid="stWidgetLabel"] p{font-size:.75rem;color:var(--ui2-nav-fg)}
.st-key-ui2_nav{position:fixed;top:0;left:0;bottom:0;width:var(--ui2-rail-w);z-index:999996;margin:0 !important;padding:0 !important;gap:0 !important;
  box-sizing:border-box;background:var(--ui2-nav-bg);color:var(--ui2-nav-fg);border-right:1px solid var(--ui2-nav-line);
  display:flex !important;flex-direction:column;overflow:hidden auto;padding-left:env(safe-area-inset-left,0px) !important}
.st-key-ui2_nav>*,.st-key-ui2_nav [data-testid="stRadio"]{width:100% !important;max-width:none !important;margin:0 !important;padding:0 !important}
.st-key-ui2_nav [data-testid="stWidgetLabel"]{display:none}
.st-key-ui2_nav [role="radiogroup"]{display:flex !important;flex-direction:column;flex-wrap:nowrap !important;gap:0 !important;width:100%;margin:0;align-items:stretch !important;padding-top:8px}
/* position:relative：Streamlit 的視覺隱藏 radio（絕對定位 1px）才會錨在各自的 label，方向鍵／Tab 聚焦時瀏覽器才不會把整個導覽捲位 */
.st-key-ui2_nav [role="radiogroup"]>label{position:relative;margin:0 !important;cursor:pointer;height:44px;box-sizing:border-box;
  display:flex !important;align-items:center;justify-content:flex-start;border:0 solid transparent;border-left-width:3px;padding:0 14px}
.st-key-ui2_nav [role="radiogroup"]>label div:not(:empty){display:flex;align-items:center;justify-content:inherit;width:100%;min-width:0;margin:0}
.st-key-ui2_nav [role="radiogroup"]>label *:has(>div:empty):not(:has(p)){display:none !important}   /* 隱藏圓點：當前頁改用符號＋粗體＋邊線 */
.st-key-ui2_nav [role="radiogroup"]>label p{margin:0;font-size:.9rem;line-height:1.2;white-space:nowrap;color:var(--ui2-nav-fg)}
.st-key-ui2_nav [role="radiogroup"]>label:has(input:checked){font-weight:700;border-left-color:var(--ui2-accent);background:var(--ui2-bg)}
.st-key-ui2_nav [role="radiogroup"]>label:has(input:checked) p::before{content:"● ";font-size:.7em}
.st-key-ui2_nav [role="radiogroup"]>label:has(input:focus-visible):not([data-focused]:not([data-focus-visible])){outline:2px solid currentColor;outline-offset:-2px}
.st-key-ui2_nav>*:last-child{margin-top:auto !important}
.st-key-ui2_navtools{padding:8px 12px !important}
.st-key-ui2_navtools label p{font-size:.78rem;color:var(--ui2-nav-fg)}
.stApp:has(.st-key-ui2_nav_collapsed input:checked){--ui2-rail-w:64px}
.stApp:has(.st-key-ui2_nav_collapsed input:checked) .st-key-ui2_nav [role="radiogroup"]>label{padding:0;justify-content:center}
.stApp:has(.st-key-ui2_nav_collapsed input:checked) .st-key-ui2_nav [role="radiogroup"]>label p{font-size:0;line-height:0}
.stApp:has(.st-key-ui2_nav_collapsed input:checked) .st-key-ui2_nav [role="radiogroup"]>label p::first-letter{font-size:1.3rem;line-height:1.2}
.stApp:has(.st-key-ui2_nav_collapsed input:checked) .st-key-ui2_nav [role="radiogroup"]>label p::before{content:none !important}
.stApp:has(.st-key-ui2_nav_collapsed input:checked) .st-key-ui2_navtools label p{font-size:0}
/* 狀態列 container 是第二個 fixed 容器：其 0 高的外層包裝在 Streamlit 的 1rem 元素間距上再多佔 1rem（導覽那個已由下方 -2rem 扣掉）→ 以負 margin 扣回 */
*:has(>.st-key-ui2_status){margin-top:-1rem !important}
.block-container{padding-top:calc(var(--ui2-nav-h) + .25rem - 2rem) !important;padding-left:calc(var(--ui2-rail-w) + 1.5rem) !important}
@media (max-width:768px){
  :root{--ui2-status-h:40px;--ui2-nav-h:85px;--ui2-rail-w:0px}
  .stApp:has(.st-key-ui2_nav_collapsed input:checked){--ui2-rail-w:0px}
  .ui2-top1{flex-wrap:wrap;align-content:center;gap:2px 8px;padding-right:48px}
  /* 暗色切換：手機貼狀態列右緣、整列高（觸控 ≥44 寬×40 高）；文字標籤視覺隱藏（仍在無障礙樹），只留開關 */
  .st-key-ui2_status>*:not(:first-child){position:absolute;top:0;right:0;bottom:0;width:48px;padding:0 !important;display:flex;align-items:center;justify-content:center}
  .st-key-ui2_status>*:not(:first-child) [data-testid="stWidgetLabel"] p,.st-key-ui2_status>*:not(:first-child) label>div:last-child{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
  .ui2-top1__mode{order:-1;flex:1 0 100%}
  .st-key-ui2_nav{top:var(--ui2-status-h);left:0;right:0;bottom:auto;width:auto;height:45px;border-right:0;border-bottom:1px solid var(--ui2-nav-line);
    padding-right:env(safe-area-inset-right,0px) !important;overflow:hidden;display:block !important}
  .st-key-ui2_nav [role="radiogroup"]{flex-direction:row;padding-top:0;overflow:hidden}
  /* 候選 F（R6 NAV 量測；Chromium＋Streamlit 1.59.2：390/375/360/320 溢出 0、格高 44）：等寬、保留圖示、文字自然折行 */
  .st-key-ui2_nav [role="radiogroup"]>label{flex:1 1 0;min-width:0;justify-content:center;border-left-width:0;border-bottom-width:3px;padding:0 2px}
  .st-key-ui2_nav [role="radiogroup"]>label p{white-space:normal;text-align:center;line-height:1.15;overflow-wrap:anywhere;font-size:.8rem}
  .st-key-ui2_nav [role="radiogroup"]>label:has(input:checked){border-bottom-color:var(--ui2-accent)}
  .st-key-ui2_navtools{display:none !important}
  .block-container{padding-left:.9rem !important}
}
/* 中寬桌機（769–1279px，左欄 200px 後內容區 <1080px）：狀態列一行放不下（標示＋說明＋Sheet／帳號＋暗色切換）→ 沿用手機的兩行排法（標示一行、Sheet／帳號一行），高 40px */
@media (min-width:769px) and (max-width:1279px){
  :root{--ui2-status-h:40px;--ui2-nav-h:40px}
  .ui2-top1{flex-wrap:wrap;align-content:center;gap:2px 8px}
  .ui2-top1__mode{order:-1;flex:1 0 100%}
}
@media (max-width:359px){.ui2-top1{padding-left:8px}.ui2-top1 .ui2-banner{font-size:.68rem}.ui2-top1 .ui2-banner__note{font-size:.64rem}}
/* UI2-NARROW320-NAV-MARGIN（GPT c7582809812 Q23＝候選 A）：<360px 才縮垂直間距，換回 P2「導覽 160px 餘裕」；只動 padding／margin，
   ⛔ 字級／行高／顏色／結構；≥360px（含 390）逐位元不變。草稿與量測＝docs/vnext/newui2_narrow320_draft/（6e5baa04）。 */
@media (max-width:359px){
  .ui2-qa{padding:2px 8px 4px 8px !important;margin:4px 0 !important}
  .ui2-qrow{padding:3px 0 !important}
  .ui2-risk{padding:4px 8px 5px 8px !important;margin:4px 0 !important}
  .ui2-primary-slot{margin:4px 0 !important}
  .ui2-m-l1{margin:4px 0 !important}
  .ui2-pagetitle{margin:0 0 4px 0 !important}
}
@media (prefers-reduced-motion:reduce){.st-key-ui2_nav,.st-key-ui2_nav *,.st-key-ui2_status,.st-key-ui2_status *{transition:none !important;animation:none !important;scroll-behavior:auto !important}}
@media (max-width:768px){.block-container{padding-bottom:5rem !important}}
/* 內容底部保留量加上 safe-area（iOS 家的指示條）：僅在瀏覽器支援 env() 時覆寫；Chromium 實測為 0（不變）、iOS 未驗 */
@supports (padding-bottom:env(safe-area-inset-bottom)){
  @media (max-width:768px){.block-container{padding-bottom:calc(5rem + env(safe-area-inset-bottom,0px)) !important}}
}

/* ── Batch 3：📊 今日結論／今日主要風險、🎯 雙模式＋搜尋、👤 帳戶 skeleton ── */
.ui2-qrow--concl .ui2-concl__text{display:block;font-weight:600;line-height:1.45}
.ui2-risk{border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:6px 12px 8px 12px;margin:8px 0;line-height:1.5}
.ui2-ctxline{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:.78rem}
.ui2-ctxline__item{white-space:nowrap}
.ui2-ctxline__item .ui2-row__detail{white-space:normal}
.ui2-search{display:flex;gap:8px;align-items:center;margin:4px 0 2px 0}
.ui2-searchbox{flex:1 1 auto;min-width:0;border:1px dashed currentColor;border-radius:8px;padding:6px 10px;opacity:.65;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ui2-search .ui2-ctawrap{flex:0 0 auto;margin:0}
.ui2-search__hint{font-size:.78rem;margin:0 0 4px 0}
.ui2-snapshot{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:6px;margin:6px 0}
.ui2-dim{border:1px solid rgba(128,128,128,.4);border-radius:8px;padding:5px 8px;min-width:0;overflow-wrap:anywhere;font-size:.85rem}
.ui2-lookup__head{margin:6px 0 2px 0}
.ui2-lookup__add{margin:6px 0 2px 0}
@media (min-width:769px){
  .ui2-m-l1{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:8px 0}
  .ui2-m-l1>.ui2-qa{display:contents}
  .ui2-m-l1 [data-ui2-q]{border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:6px 12px;grid-column:1/-1}
  .ui2-m-l1 [data-ui2-q="q4"]{grid-row:1}      /* 更新 CTA 在今日結論之前（DEC-117 Q5／Wireframes §2.2） */
  .ui2-m-l1 [data-ui2-q="concl"]{grid-row:2}
  .ui2-m-l1 [data-ui2-q="q1"]{grid-column:1;grid-row:3}
  .ui2-m-l1 [data-ui2-q="ctx"]{grid-column:2;grid-row:3}
  .ui2-m-l1>.ui2-risk{grid-column:3;grid-row:3;margin:0}
  .ui2-m-l1 [data-ui2-q="q2"]{grid-row:4}
  .ui2-m-l1 [data-ui2-q="q3"]{grid-row:5}
}
/* 💼 持股（Wireframes §4.2／W-11，客戶 Q3 核准）：標題＋第一屏同一容器 `.ui2-h-l1`。
   手機：標題與第一屏間距補回原本兩個 Streamlit 元素容器之間的 16px（逐像素與舊版相同）。
   桌機（≥769px）：header 列＝標題＋主 CTA（CTA 絕對定位於右上；標題預留高度）；其下三 tile＝Risk Cap／目前曝險／組合狀態；
   今日需處理、下一步各一列。只重排既有元素，DOM 順序與 data-ui2-q 錨點不變；.ui2-qa 保持真實盒（量測以其頂緣為準，⛔ display:contents）。 */
.ui2-h-l1>.ui2-qa{margin-top:16px}
@media (min-width:769px){
  .ui2-h-l1{position:relative}
  .ui2-h-l1>.ui2-pagetitle{display:flex;align-items:center;min-height:4rem;box-sizing:border-box;margin:0}
  .ui2-h-l1>.ui2-qa{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:0;border:0;padding:0;border-radius:0}
  .ui2-h-l1 [data-ui2-q]{border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:6px 12px;grid-column:1/-1;min-width:0}
  .ui2-h-l1 [data-ui2-q="q4"]{position:absolute;top:0;right:0;border:0;padding:0;text-align:right}
  .ui2-h-l1 [data-ui2-q="ctx"]:nth-child(2){grid-column:1;grid-row:1}
  .ui2-h-l1 [data-ui2-q="ctx"]:nth-child(3){grid-column:2;grid-row:1}
  .ui2-h-l1 [data-ui2-q="q1"]{grid-column:3;grid-row:1}
  .ui2-h-l1 [data-ui2-q="q2"]{grid-row:2}
  .ui2-h-l1 [data-ui2-q="q3"]{grid-row:3}
}
/* 💼 持股 W-11 批 1（DEC-141）：狀態行／建議持股水位空槽／Primary 空槽／持股表欄名。⛔ 圖、⛔ 紅、⛔ 假列。
   DOM＝手機順序（建議持股水位→OneBrain→Primary→持股表）；桌機 grid：OneBrain／〔Primary｜建議持股水位〕／持股表。 */
.ui2-h-status{display:flex;flex-wrap:wrap;gap:2px 14px;margin:6px 0 0 0;font-size:.85rem;line-height:1.5}
.ui2-h-status__seg{white-space:nowrap}
.ui2-h-status__seg[data-seg="portfolio"]{white-space:normal;overflow-wrap:anywhere;min-width:0}
.ui2-h-body{display:flex;flex-direction:column;gap:8px;margin-top:8px}
.ui2-h-body>*{min-width:0;margin:0}
.ui2-h-primary{display:flex;align-items:center;gap:4px 10px;padding:6px 12px}
.ui2-h-primary .ui2-section-title{margin:0}
.ui2-h-primary .ui2-primary-slot__reason,.ui2-h-primary .ui2-primary-slot__spec{display:none}
.ui2-h-table{border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:2px 12px 8px 12px}
.ui2-ht{width:100%;border-collapse:collapse;table-layout:fixed;font-size:.85rem}
.ui2-ht th{text-align:left;font-weight:600;padding:4px 6px;border-bottom:1px solid rgba(128,128,128,.4);overflow-wrap:anywhere}
.ui2-ht__x{display:none}
.ui2-ht__more{font-size:.75rem;opacity:.75;margin:4px 0 0 0}
.ui2-ht__empty{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;padding:8px 0 0 0}
@media (min-width:769px){
  .ui2-h-status{margin:0 0 8px 0}
  .ui2-h-body{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);grid-template-areas:"ob ob" "pr cap" "tb tb";gap:8px 12px}
  .ui2-h-ob{grid-area:ob}
  .ui2-h-primary{grid-area:pr;display:block;min-height:240px;padding:2px 12px 8px 12px}
  .ui2-h-primary .ui2-section-title{margin:8px 0 4px 0}
  .ui2-h-primary .ui2-primary-slot__reason,.ui2-h-primary .ui2-primary-slot__spec{display:revert}
  .ui2-h-cap{grid-area:cap}
  .ui2-h-table{grid-area:tb}
  .ui2-ht__x{display:table-cell}
  .ui2-ht__more{display:none}
}
/* B-UI2-DELTA-BELOW：「今日變化」唯讀列（📊 Primary 之後；💼 `.ui2-qa` 之後同容器）。單行 flex（窄時才折行、不截斷）；
   ⛔ 圖形／箭頭／色彩暗示變動方向——只有 label＋灰底虛線 capability chip＋原因。 */
.ui2-delta{display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px;border:1px solid rgba(128,128,128,.4);border-radius:10px;
  padding:6px 12px;margin:8px 0;line-height:1.5;min-width:0}
.ui2-delta .ui2-chip{white-space:nowrap}
.ui2-delta__detail{font-size:.8rem;opacity:.75;min-width:0;overflow-wrap:anywhere}
/* P2：OneBrain Outlook（上移後）與台股 Primary 誠實空槽——依內容高度；灰底說明、⛔ 紅、⛔ 圖 */
.ui2-m-onebrain .ui2-row{border-bottom:0;padding:2px 0 4px 0}
@media (min-width:769px){
  .ui2-m-onebrain{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 14px}      /* 桌機單行：標題＋⬜ 尚未提供＋原因 */
  .ui2-m-onebrain .ui2-section-title{margin:12px 0 4px 0}
  .ui2-m-onebrain .ui2-row{padding:0;display:flex;flex-wrap:wrap;align-items:center;gap:0 10px}
}
.ui2-primary-slot{border:1px dashed rgba(128,128,128,.55);border-radius:10px;padding:2px 12px 8px 12px;margin:8px 0;
  background:rgba(128,128,128,.10)}
.ui2-primary-slot .ui2-section-title{margin:8px 0 4px 0}
.ui2-primary-slot__body{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px}
.ui2-primary-slot__reason{font-size:.8rem;opacity:.75}
.ui2-primary-slot__spec{font-size:.75rem;opacity:.8;margin-top:4px;line-height:1.5;overflow-wrap:anywhere}
/* Issue #1099 PR-2（DEC-156）：📊 台股日 K 主圖——只在有日 K 事實時取代空槽；圖高由 svg height 屬性給（約 220），
   容器本身依內容高度；寬度 100%、x 以 % 定位 ⇒ 390 寬無水平溢出。⛔ 量、均線、按鈕。 */
.ui2-kbar{border:1px solid rgba(128,128,128,.45);border-radius:10px;padding:2px 12px 8px 12px;margin:8px 0;min-width:0;
  overflow:hidden}
.ui2-kbar .ui2-section-title{margin:8px 0 2px 0}
.ui2-kbar__sub,.ui2-kbar__meta,.ui2-kbar__note{font-size:.75rem;opacity:.8;line-height:1.5;overflow-wrap:anywhere}
.ui2-kbar__status{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;margin:4px 0}
.ui2-kbar__reason{font-size:.8rem;opacity:.75}
.ui2-kbar__plot{display:flex;align-items:flex-start;width:100%;min-width:0;margin:4px 0 2px 0}
.ui2-kbar__yaxis{flex:0 0 auto;display:block}
.ui2-kbar__svg{flex:1 1 0;min-width:0;display:block;overflow:visible}
.ui2-kbar__legend{font-size:.75rem;line-height:1.6;overflow-wrap:anywhere}
.ui2-kbar__sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 0;vertical-align:-1px}
.ui2-kbar__sw--up{background:var(--ui2-k-up)}
.ui2-kbar__sw--down{background:var(--ui2-k-down)}
.ui2-kbar__sw--flat{background:var(--ui2-k-flat)}
/* R6-UI-S1：K 棒色在明亮底（原 #25be87／#9aaec0 對 #F5F7FA 僅 2.2:1 < 圖形 3:1）改用 R6 紅漲 #C62828／綠跌 #15803D／平盤灰 #586A82（皆 ≥4.5:1）；
   暗色沿用原色（對 #0D1420 ≥5.4:1）。以 CSS 覆寫 SVG 呈現屬性（css 優先於 fill／stroke 屬性）；方向語意（DEC-156：收盤＞開盤紅、＜綠、＝灰十字）與 html.py 的 KBAR_COLOR 不動。 */
.ui2-kbar__c--up line{stroke:var(--ui2-k-up)}.ui2-kbar__c--up rect{fill:var(--ui2-k-up)}
.ui2-kbar__c--down line{stroke:var(--ui2-k-down)}.ui2-kbar__c--down rect{fill:var(--ui2-k-down)}
.ui2-kbar__c--flat line{stroke:var(--ui2-k-flat)}.ui2-kbar__c--flat rect{fill:var(--ui2-k-flat)}
/* 市場頁更新 CTA 列（頂部）：按鈕與原因同列（手機窄時才折行），省去原本獨立一行的原因高度 */
.ui2-qrow--cta-top .ui2-ctawrap{display:flex;flex-wrap:wrap;align-items:center;gap:2px 10px;margin:0}
.ui2-qrow--cta-top .ui2-cta__reason{margin:0}
/* 🗂 資料頁狀態篩選（st.pills）：選項開頭 emoji 圖示預設吃主題主色（淺色 4.06／暗色 3.13 < 4.5）→ 圖示與文字同用主文字色；不動對比探針／門檻 */
.st-key-ui2_data_items_filter button span{color:var(--ui2-fg) !important}
/* 🎯 模式切換（膠囊式 radio；DOM 無關寫法同導覽：只用 container key＋role＋input:checked） */
.st-key-ui2_target_mode_box [data-testid="stWidgetLabel"]{display:none}
.st-key-ui2_target_mode_box [role="radiogroup"]{display:flex !important;gap:8px !important;width:100%;margin:0;flex-wrap:nowrap}
.st-key-ui2_target_mode_box [role="radiogroup"]>label{flex:1 1 0;min-width:0;margin:0 !important;cursor:pointer;
  display:flex !important;align-items:center;justify-content:center;box-sizing:border-box;
  border:1px solid rgba(128,128,128,.55);border-radius:999px;padding:6px 8px}
.st-key-ui2_target_mode_box [role="radiogroup"]>label div:not(:empty){display:flex;align-items:center;
  justify-content:inherit;width:100%;min-width:0;margin:0}
.st-key-ui2_target_mode_box [role="radiogroup"]>label *:has(>div:empty):not(:has(p)){display:none !important}
.st-key-ui2_target_mode_box [role="radiogroup"]>label p{margin:0;font-size:.9rem;line-height:1.2;white-space:nowrap}
.st-key-ui2_target_mode_box [role="radiogroup"]>label:has(input:checked){font-weight:700;border-width:2px;
  background:rgba(128,128,128,.14)}
.st-key-ui2_target_mode_box [role="radiogroup"]>label:has(input:checked) p::before{content:"● ";font-size:.7em}
.st-key-ui2_target_mode_box [role="radiogroup"]>label:has(input:focus-visible):not([data-focused]:not([data-focus-visible])){outline:2px solid currentColor;outline-offset:2px}
/* 🗂 資料頁「🔌 連線診斷」（#1110 D-T2）：單欄，標籤左／狀態右；不依賴顏色（chip 帶文字＋符號） */
.ui2-diag__note,.ui2-diag__reason{font-size:.8rem;opacity:.8;margin:2px 0}
.ui2-diag__row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid rgba(128,128,128,.2)}
.ui2-diag__row--sub{padding-left:14px}
.ui2-diag__group{font-size:.8rem;opacity:.75;padding:6px 0 0 0}
/* ── R6-UI-S1 原生元件主題（明亮／暗色；只用 `data-testid`＋語意屬性，不依賴 emotion class；`.streamlit/config.toml` 不改） ──
   `.streamlit/config.toml` 是舊 UI 與 UI2 共用的暗色底；明亮預設時，Streamlit 原生元件（expander／button／輸入／toggle／radio 圓點）要隨 `--ui2-*` 變數。 */
.stApp [data-testid="stExpander"] details{background:var(--ui2-panel);border:1px solid var(--ui2-line);color:var(--ui2-fg)}
.stApp [data-testid="stExpander"] summary,.stApp [data-testid="stExpander"] summary:hover,.stApp [data-testid="stExpander"] summary:focus,
.stApp [data-testid="stExpander"] details[open]>summary{background:var(--ui2-panel) !important;color:var(--ui2-fg) !important}
.stApp [data-testid="stExpander"] summary *{color:inherit !important}
.stApp [data-testid="stExpander"] summary:focus-visible{outline:2px solid var(--ui2-link);outline-offset:-2px}
.stApp [data-testid="stButton"] button,.stApp [data-testid="stDownloadButton"] button{background:var(--ui2-panel);color:var(--ui2-fg);border:1px solid var(--ui2-fg2)}
.stApp [data-testid="stButton"] button:hover:not(:disabled){border-color:var(--ui2-link);color:var(--ui2-link)}
.stApp [data-testid="stButton"] button:disabled{opacity:.75}
.stApp [data-testid="stButton"] button *{color:inherit}
.stApp input:not([type="radio"]):not([type="checkbox"]),.stApp textarea{background:var(--ui2-panel) !important;color:var(--ui2-fg) !important;caret-color:var(--ui2-fg)}
.stApp [data-baseweb="input"],.stApp [data-baseweb="select"]>div,.stApp [data-baseweb="textarea"]{background:var(--ui2-panel) !important;border-color:var(--ui2-fg2) !important;color:var(--ui2-fg) !important}
.stApp input::placeholder,.stApp textarea::placeholder{color:var(--ui2-fg2) !important;opacity:1}
/* toggle：1.59＝label＋input[role=switch]；1.56＝label[data-baseweb=checkbox]＋input[type=checkbox]。兩版軌道都是「含空 thumb div 的 div」（文字容器不含空 div）。 */
.stApp label:has(input[role="switch"])>div:has(>div:empty),.stApp label[data-baseweb="checkbox"]>div:has(>div:empty){background:var(--ui2-fg2) !important}
.stApp label:has(input[role="switch"]:checked)>div:has(>div:empty),.stApp label[data-baseweb="checkbox"]:has(input:checked)>div:has(>div:empty){background:var(--ui2-link) !important}
.stApp label:has(input[role="switch"])>div:has(>div:empty)>div:empty,.stApp label[data-baseweb="checkbox"]>div:has(>div:empty)>div:empty{background:var(--ui2-bg) !important}
.stApp [role="radiogroup"] label:has(input[type="radio"]:not(:checked)) div:has(>div:empty){background:var(--ui2-panel) !important;border:2px solid var(--ui2-fg2) !important;box-sizing:border-box}
.stApp [role="radiogroup"] label:has(input[type="radio"]:not(:checked)) div:has(>div:empty)>div:empty{background:transparent !important}   /* 未選圓點：原為暗色主題的深色實心點，明亮底看起來像「已選」 */
/* A11Y-D3（GPT §B 三項最小修）：Streamlit 把 `<section data-testid="stMain" tabindex="0">` 做成第一個 Tab 停駐點，但無可見焦點框。
   ⚠ 例外聲明：本檔原則上不依賴 Streamlit 內部 class；此處僅用其穩定的 `data-testid`（實測（見 docs/DECISIONS.md A11Y 三項最小修）1.56.0 與 1.59.2 皆有 tabindex="0"）；
   無對應元素時此規則無害（不匹配）。本規則刻意放在檔尾、不在 DEC-146 導覽區段內（`test_w1_nav_css_does_not_depend_on_streamlit_internal_classes` 禁導覽 CSS 出現 stMain）。顏色重用既有 token（--ui2-nav-fg，定義於 :root）；offset -2px 使框畫在元素內側，不改版面。
   由 tests/test_ui2_a11y_three.py 守衛（移除即紅）。 */
[data-testid="stMain"]:focus-visible{outline:2px solid var(--ui2-nav-fg);outline-offset:-2px}
</style>
"""


# 本機日K查詢結果區（`views/target.py::render_with_local_lookup`）專用 CSS。**只在 `local_lookup is not None` 時**由
# `shell/app.py::run()` 另注入一次（旗標關＝零額外元素，與既有 golden 逐元素相同）；本檔只把 html.py 的 CSS 常數包上 <style>。
from src.ui2.components.html import LOCAL_LOOKUP_RESULT_CSS  # noqa: E402

LOCAL_LOOKUP_RESULT_STYLE = "\n<style>" + LOCAL_LOOKUP_RESULT_CSS + "</style>\n"

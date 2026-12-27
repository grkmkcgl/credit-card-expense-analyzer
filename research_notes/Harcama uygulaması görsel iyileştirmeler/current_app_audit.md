# Current app audit (index.html, commit 96fc44d)

**Method.** The real `index.html` was driven in headless Chromium (Playwright 1.63.0) with a touch context. Data: 14 invented statement PDFs (Aug 2025 – Sep 2026, 557 imported rows, all 14 "✓ Tutuyor"), 6 fixed budget items, 5 assets, one goal and a 20 % monthly target. Clock fixed at 28.09.2026. The large-history test used 1,500 other synthetic rows over 36 periods.
Line links point to the repo file; screenshots and scripts are in `/tmp/claude-0/s/741655507697/scratchpad/audit/` (temporary folder, will not survive). "No reaction" = a real touch tap changed neither DOM, scroll, period nor screen; the hit element was checked with `elementFromPoint`.
Severity: **H** = wrong/misleading or hurts daily use, **M** = noticeable friction, **L** = polish.

## What happens visually on each action: abrupt changes, lost scroll, missing feedback?

### Takeaway
Entrances are animated; exits and navigation are not. The biggest problems are lost position: every tab switch returns to the top, and tapping a merchant throws the user to the bottom of another screen with no way back.

### Cited Findings
Running animations were read with `document.getAnimations()` one frame after each action.

| Action | Observed | Sev. | Source / functions |
|---|---|---|---|
| Switch screen | Content is swapped at once. No screen-level or directional transition; İşlemler rows fade 250 ms, Özet KPIs pop, Birikim fades 300 ms, Aylar has nothing. | M | [setTab L3339](file:///home/user/credit-card-expense-analyzer/index.html#L3339), [render L4342](file:///home/user/credit-card-expense-analyzer/index.html#L4342) |
| Switch away and back | Scroll 900 → 0 and 1500 → 0; position is never remembered (`window.scrollTo({top:0})`). | **H** | [L3339](file:///home/user/credit-card-expense-analyzer/index.html#L3339) |
| Tap a merchant name in İşlemler | Jumps to Özet and scrolls to y=2460 (search box at the bottom). No back button; the old list position is lost. | **H** | [openAnalysis L2626](file:///home/user/credit-card-expense-analyzer/index.html#L2626) |
| Phone back button | Only the story handles it. With the category sheet open, "back" left the page (URL became `about:blank`). | **H** | [popstate L3113](file:///home/user/credit-card-expense-analyzer/index.html#L3113); no `pushState` in `openCatSheet`/`openManual` ([L2748](file:///home/user/credit-card-expense-analyzer/index.html#L2748)) |
| Period ‹ › on Özet | Good: total counts, dot glides, rows FLIP, bars glide; scroll kept. | – | [countTo/Spark/flipList L2860–2895](file:///home/user/credit-card-expense-analyzer/index.html#L2872) |
| Period change on Aylar (tap column) | No animation at all: highlight and headline amount swap. | M | [`#months` in render](file:///home/user/credit-card-expense-analyzer/index.html#L4342), CSS [L874–876](file:///home/user/credit-card-expense-analyzer/index.html#L874) |
| Bar/Pasta/Blok switch | Donut slices and tiles animate in; old view vanishes. Tile drill-down only cross-fades (new keys), so the tapped tile does not "open". | M | [TreeMap L2549](file:///home/user/credit-card-expense-analyzer/index.html#L2549) |
| Open category row | List slides in 250 ms, rows below glide. **Close: list disappears instantly**. | M | render `#cats` [L4427](file:///home/user/credit-card-expense-analyzer/index.html#L4427), [slidedown L142](file:///home/user/credit-card-expense-analyzer/index.html#L142) |
| Open/close a `details.fold` | Only the 150 ms arrow turns; height jumps (e.g. +2,575 px for Kategori trendleri). | M | [L209](file:///home/user/credit-card-expense-analyzer/index.html#L209) |
| Category sheet | Opens with slide + fade; closes with **no** exit. The drawn drag handle does nothing: a 270 px downward drag left it open. | M | [CatSheet L2778](file:///home/user/credit-card-expense-analyzer/index.html#L2778), [sheetin L583](file:///home/user/credit-card-expense-analyzer/index.html#L583) |
| Story | Card content rises 450 ms; background changes abruptly, no left/right direction, closes with no exit. | L | [Story CSS L1094](file:///home/user/credit-card-expense-analyzer/index.html#L1094), [closeStory L3109](file:///home/user/credit-card-expense-analyzer/index.html#L3109) |
| Delete / undo | Row vanishes and returns with no collapse; the list has no FLIP. Browser `confirm()` dialog appears before a deletion that is already undoable. Scroll is kept, toast slides in. | M | [AllRow L2818](file:///home/user/credit-card-expense-analyzer/index.html#L2818), [undoable L3205](file:///home/user/credit-card-expense-analyzer/index.html#L3205) |
| Toast leaving | No exit animation. | L | [renderToast L3214](file:///home/user/credit-card-expense-analyzer/index.html#L3214) |
| Adding a statement | **Selected period does not move to the new statement**: with Ağustos selected, adding Eylül showed Ağustos ₺33.501 below "44 yeni harcama eklendi". On a first import it shows "Tüm zamanlar". | **H** | [`#run` handler L4499](file:///home/user/credit-card-expense-analyzer/index.html#L4499), [showResult L2174](file:///home/user/credit-card-expense-analyzer/index.html#L2174); shot `after_add_sept.png` |
| Sort / search | Rows fade in; no FLIP. | L | [txList L2895](file:///home/user/credit-card-expense-analyzer/index.html#L2895) |

- Touch feedback: every `button` shrinks to .97 on `:active` ([L235](file:///home/user/credit-card-expense-analyzer/index.html#L235)), and the browser's default blue tap highlight (`rgba(51,181,229,.4)`) is still on. `summary` headers have no press state of their own.
- Dates and periods: no horizontal swipe exists for the period; only ‹ ›, the select and chart columns ([stepPeriod L2405](file:///home/user/credit-card-expense-analyzer/index.html#L2405)).

### Inferences
- Cheapest large gain: remember `scrollY` per tab in memory in `setTab`; tapping the active tab again can still go to the top.
- Merchant analysis would fit the existing bottom-sheet pattern (`#sheet`), so the user keeps their place; the same change removes the long "Harcama ara" trip. Critical by the repo's branch rule (affects several screens).
- One shared history helper (generalising the story's `pushState`/`popstate`) could close sheet, story, treemap level and return to the previous tab.
- After import, set `$("period").value` to the imported statement's `stmtMonth`; for multi-import, the newest one.
- A small "leaving" state (or WAAPI on a kept node) for sheet, story, toast and `.catlist` would give the missing exits. Preact removes nodes at once, so CSS alone is not enough.

### Gaps
- Smoothness was judged from animation lists and timings, not by watching a device. No real frame-rate recording.

## Which charts cannot be touched or scrubbed, give no detail, or are not linked?

### Takeaway
Period columns, calendar, donut, treemap and the right side of the money flow respond well. The most prominent chart, the line on Özet, is dead on touch, and so are the trend cards, year table, installment months and asset ring; their values sit in `title` tooltips that touch users never see.

### Cited Findings

| Chart | Touch result | Sev. | Functions |
|---|---|---|---|
| Özet line (`Spark`) | No reaction. 12 amounts exist only in `title`. | **H** | [Spark L2872](file:///home/user/credit-card-expense-analyzer/index.html#L2872) |
| KPIs "En çok artan", "En büyük kategori"; pill "Ağustos dönemine göre…" | No reaction, though neighbours in the same list have › and work. | M | [renderKpis L2700](file:///home/user/credit-card-expense-analyzer/index.html#L2700) |
| Kategori trendleri bars and card header | No reaction; amounts only in `title`. Not linked to period or category. | M | [Trends L2970](file:///home/user/credit-card-expense-analyzer/index.html#L2970) |
| Yıllık özet category rows, "En yüksek dönem" etc. | No reaction. | M | [YearSummary L2986](file:///home/user/credit-card-expense-analyzer/index.html#L2986) |
| Taksitler month rows, dots | No reaction; which series end is only in `title`. | M | [InstCal L3168](file:///home/user/credit-card-expense-analyzer/index.html#L3168) |
| Düzenli ödemeler strip | No reaction; amounts only in `title`. | L | [RecurRow L2936](file:///home/user/credit-card-expense-analyzer/index.html#L2936) |
| Takvim: day | Works, lists the day. The rows shown are plain `div`s: no recategorize/analysis. | L | [CalHeat L3053](file:///home/user/credit-card-expense-analyzer/index.html#L3053) |
| Birikim ring (`AssetRing`) | No reaction; legend also static. | M | [L3533](file:///home/user/credit-card-expense-analyzer/index.html#L3533) |
| Birikim bar (`.flow`) | No reaction (the three stats beneath do work). | L | [BudgetTab L4031](file:///home/user/credit-card-expense-analyzer/index.html#L4031) |
| Money flow, left side and ribbons | No reaction; right-hand names work. | L | [MoneyFlow L4097](file:///home/user/credit-card-expense-analyzer/index.html#L4097) |
| Gün gün line | Scrubs under a dragging finger (day 9 → ₺5.968, day 19 → ₺9.000), but the reading disappears when the finger lifts; a quick tap shows nothing lasting. | M | [Pace L3084](file:///home/user/credit-card-expense-analyzer/index.html#L3084) (`onPointerLeave`) |
| Donut | Works: slice stays in the centre, category opens, donut stayed visible (scroll 442 → 620). | – | [donutClass](file:///home/user/credit-card-expense-analyzer/index.html#L2575) |
| Dönemler / LeftChart columns | Work by tap; no drag-to-scrub. | L | [LeftChart L4116](file:///home/user/credit-card-expense-analyzer/index.html#L4116) |

- **Data bug, H: "Gün gün" puts all PDF installments on the last day.** Import writes `date:stmt, pdate:purchase date` for installments ([L2350](file:///home/user/credit-card-expense-analyzer/index.html#L2350)); `paceLine` uses `t.date` ([L3075](file:///home/user/credit-card-expense-analyzer/index.html#L3075)). For September the line goes ₺17.638 → ₺29.913 on the last day and says "Yarısı ilk 27 günde" (`pace.png`). CLAUDE.md and the code comment say installments count on day 1. The test passes because it uses a hand-made row with an earlier `date` ([gun_gun_cizgisi, run_tests.py L3164](file:///home/user/credit-card-expense-analyzer/tests/run_tests.py#L3164)).
- Same cause, M: İşlemler lists all installments under the cut-off day ("26 EYLÜL CUMARTESİ ₺12.071", `c2.png`), so that day total is not that day's spending.
- **Linking gap, M:** no chart or category leads to the filtered İşlemler list. `txView.cat` already exists ([txList L2895](file:///home/user/credit-card-expense-analyzer/index.html#L2895)), but only the native select sets it.
- **Period is not shared, M:** Birikim keeps its own month (`bView.month`, [L4030](file:///home/user/credit-card-expense-analyzer/index.html#L4030)). KPI links carry the period across; the tab bar does not.
- **Color jump, L:** moving one merchant (A101 → Giyim) changed Taksitler from green to mustard, although Taksitler stayed in the top 6. `catSlots()` replays all history after the edit. This differs in spirit from "the others keep their color" ([catSlots L2479 and the comment above it](file:///home/user/credit-card-expense-analyzer/index.html#L2479)); stated there for a new statement, not for recategorizing.

### Inferences
- `Spark`: reuse `Pace`'s pointer pattern (drag = show period + amount, release or tap = select that period via `$("period").value=k;render()`). The line and the list are then linked for free.
- `Pace`: keep the last touched day until a tap elsewhere; clear on `pointerleave` only for mouse pointers.
- `paceLine` fix: use day 1 when `t.inst` (or when `pdate` is before the period). It changes a displayed figure, so it belongs on a branch, with a test importing an actual installment PDF.

### Gaps
- Real finger precision and native scroll/drag conflicts were not tested on a device.

## Where are layouts dense, monotonous, misaligned, clipped or inconsistent? Tap targets below 44 px?

### Takeaway
No page-wide overflow anywhere, but several inner clippings exist. The clearest: the category picker inside "Diğer" is cut off on phones. İşlemler is the most monotonous screen.

### Cited Findings
**Clipped or overlapping**
- **H** Özet → "Diğer" opened: the "Seç…" select runs past the card. At 390 px it ends at 379 px, card at 374; at 360 px large text, 385 vs 344, so its arrow is gone (`diger_360_l.png`). `UnkRow` has a phone layout only under `#unk` ([L681–685](file:///home/user/credit-card-expense-analyzer/index.html#L681)), not inside `#cats`. Fix: give the same grid rules to `#cats` ([UnkRow L3195](file:///home/user/credit-card-expense-analyzer/index.html#L3195)).
- **M** Naruto: the shuriken covers the "e" of "Hikâye" on Özet (`naruto_shuriken.png`; `#band::after` top 76 px, [L882](file:///home/user/credit-card-expense-analyzer/index.html#L882)).
- **M** Large text, 360 px: the period select shows "Eylül 2026 ekstres" on three screens, and month labels touch ("OcaŞubMar") (`large_*.png`).
- **M** Aylar columns: planned months are cut at the right edge (content 370 px in 328 px, scroll starts at 0, no hint) ([.mchart L618](file:///home/user/credit-card-expense-analyzer/index.html#L618)). In large text no planned column is visible.
- **M** Treemap: "Akaryakı", "Faturala" cut without ellipsis (58 px text in 53 px; 54 in 47) ([.tn L1036](file:///home/user/credit-card-expense-analyzer/index.html#L1036)).
- **M** Money flow: income labels lie on top of the ribbons; right-hand names shorten to "Online alışv…", in large text even "Taksit…", "Akary…" ([.sin L1059](file:///home/user/credit-card-expense-analyzer/index.html#L1059)).
- **L** Birikim top area: the three stats are vertically offset, because one has a two-line note (`c3.png`; [.b3 L920](file:///home/user/credit-card-expense-analyzer/index.html#L920); align to top).

**Dense or monotonous**
- **M** İşlemler: every row is 83 px and repeats ✎, "Market ▾" and "Sil"; about 7 rows fit on a 844 px screen (`c2.png`). Page is 3,368 px for the first 30 rows. The rows have no card, unlike other screens.
- **M** An opened category repeats the same "Market ▾" pill on each row and gives the full date a wide column; 11 rows add 1,175 px (`cat_open.png`; [TxRow L2789](file:///home/user/credit-card-expense-analyzer/index.html#L2789)).
- **M** An opened category has no paging: "Tüm zamanlar" with two big categories open drew 262 rows and a 31,294 px page (1,500-row data).
- **M** On Özet the first category row starts at y=738 of 844, i.e. behind the bottom menu; due-date, add and KPI rows come first.
- **M** Aylar is a stack of six look-alike folds (the menu opens Dönemlere göre and Taksitler; Takvim, trends, year and recurring stay closed); with all open it is 6,938 px. Four sections show no chart until opened.
- **L** 8 of 14 category rows are gray. That is the owner's binding palette (6 colors + gray), so differentiation has to come from icon or shape, not new colors.
- **L** Statement preview for a PDF shows seven form fields although all were filled (`preview_390.png`); the primary button is at the top, which helps.
- **L** Import result is a six-line paragraph on 390 px and merchant analysis shows a five-line tip box. Both conflict in spirit with the owner's short-wording rule ([#run handler L4499](file:///home/user/credit-card-expense-analyzer/index.html#L4499), [renderQuery L2638](file:///home/user/credit-card-expense-analyzer/index.html#L2638)).

**Inconsistent**
- **M** Dark theme: the selected segment is *darker* than its track (`rgb(18,19,28)` on `rgb(29,31,46)`), so selection reads weakly (`dark_trend.png`; [L865](file:///home/user/credit-card-expense-analyzer/index.html#L865)).
- **M** Two different searches: "Harcama ara" (bottom of Özet, analysis) and "İşlem ara" (İşlemler, list).
- **L** Naruto category rows are bordered cards, other themes are plain rows; may be intentional.
- **L** Desktop 1280 px: content is a single ~865 px column, Aylar and İşlemler do not use the width; ‹ › sits at different widths on Özet and Birikim (`e4.png`, `e5.png`).
- **L** Harmless leftover: `class="kpi undefined"` on 8 year cards ([KpiCard L2729](file:///home/user/credit-card-expense-analyzer/index.html#L2729)).

**Tap targets under 44 px (390 px, normal text, CSS px)**

| Element | Size | Note |
|---|---|---|
| "Kural olarak ekle" checkbox | 13×13 | inside a larger label |
| Chart columns, Aylar | 20×162 | narrow; planned columns too |
| ? help | 22×23 – 22×32 | |
| ✎ note / "Sil" | 30×30 / 33×30 | on every transaction row |
| Category button in list | 63×29 (min.) | main recategorize control |
| Sort chips | 50×32 | |
| Çubuk / Pasta / Blok | 52–68×35 | |
| "+ Ekstre", "+ Ekle", "Hikâye" | 34–36 high | |
| Birikim columns | 31×116 | |
| Asset ✕ | 33×42 | deletes; undoable |

Most other buttons are 42–43 px, only just short. "Kullanmıyorum" is small by the owner's decision; leave it.

### Inferences
- İşlemler: tapping the row could open one sheet (category, note, analysis, delete). That removes three small targets per row and frees height. It changes a tested pattern, so owner approval is needed.
- Aylar: a mini preview in each closed fold header (tiny bars, next installment, calendar strip) would show content without raising height much. Height limits per screen are tested and must not be raised.

### Gaps
- Contrast was judged by eye, not measured, except the dark segment colors above.

## Which common actions need too many taps?

### Takeaway
Single-step tasks are short. The expensive ones are bulk recategorizing, reaching a far period, and returning after looking at a merchant.

### Cited Findings
Counts were derived from the running UI and handlers; from Özet at the top unless stated.

| Task | Now | Possible | Note |
|---|---|---|---|
| One category's transactions | scroll + 1 tap | 1 | first row hidden behind the menu |
| Same, in the searchable list | 3 (İşlemler → select → category) | 1–2 | no link from category row |
| Recategorize one place | 2, plus scrolling the sheet | 2 | sheet is 920 px in 743; 20 categories in fixed order, no recent/suggested on top |
| Recategorize 5 different places | 10 | ~7 with multi-select | no multi-select; undo covers only the last one ([undoable L3205](file:///home/user/credit-card-expense-analyzer/index.html#L3205)) |
| Previous period | 1 | 1 / swipe | from mid-list also scroll up: nothing is `position:sticky` |
| Period 6 months back | 2 (native select), or 1 on Aylar chart | 1 on the Özet line | |
| Search a transaction | 2 (tab, field) + typing | 2 | covers only the selected period; no "search all periods" shortcut |
| Look at a merchant, then return to the row | 1 + 1 + scroll back | 1 + 1 | position lost |
| Spending of one day | 3 (Aylar → Takvim → day) | 2 | |
| Delete a transaction | 2 (incl. `confirm`) | 1 + undo | the confirm is covered by a test (`islem_silmeden_once_onay_sorulur`); owner decision |
| See a just-added statement | +1–2 to select its period | 0 | see import finding |

- One pick already applies to every transaction of the same place ([pickCat L2749](file:///home/user/credit-card-expense-analyzer/index.html#L2748)); keep this.

### Inferences
- Sort the sheet by most used or likely categories first, or add a search field.
- Make the period bar (and on İşlemler the search) sticky.

### Gaps
- No usage data; "common" is an assumption.

## What works well, how long are the screens, how fast is a re-render?

### Takeaway
The foundation is solid and correct. With 1,500 transactions on a 4× throttled CPU each tap blocks about 0.4–0.6 s, because every `render()` redraws all screens. An in-page experiment cut this from 475 to 133 ms with identical category output.

### Cited Findings
**Do not break**
- Period change on Özet (counting total, gliding dot, FLIP rows), donut centre, treemap drill-down, story (tap, swipe, back), monthly target bar, statement check "✓ Tutuyor" on 14/14, undo toast in place, sheet with large buttons (measured/seen above).
- No page errors in any run; page width equals the viewport at 390, 360, 360 large and 1280 px.
- Reduced motion switches all animation off ([L1024](file:///home/user/credit-card-expense-analyzer/index.html#L1024)); new motion must respect it.

**Page height (px)**

| Screen | 390 | 360 | 360 large | 1280 |
|---|---|---|---|---|
| Özet | 1,890 | 1,955 | 2,414 | 1,339 |
| İşlemler (30 rows) | 3,368 | 3,368 | 3,483 | 1,989 |
| Aylar (2 folds open) | 1,755 | 1,852 | 2,167 | 1,608 |
| Birikim | 2,546 | 2,813 | 3,239 | 1,503 |
| Daha fazla | 844 | 913 | 989 | 900 |

**Script time, 1,500 transactions, median of 5 (ms)**

| Action | 1× | 4× |
|---|---|---|
| Period ‹ on Özet | 108 | 491 |
| All time on Özet | 129 | 608 |
| Open a category | 108 | 439 |
| → İşlemler | 104 | 416 |
| → Aylar | 100 | 422 |
| → Birikim | 146 | 617 |
| Month ‹ on Birikim | 41 | 177 |
| Recategorize | 99 | 422 |

İşlemler/Aylar folds were closed in this run, so their layout cost is understated. Search typing is debounced 150 ms, then runs a full render.

- Profile of one render (~106 ms at 1×): `categorize` 47 ms including `norm`/`kwMatch`; `periodLabel` 15; `YearSummary` 14; `RulesEditor` 12; `Trends` 12; `catSlots` 9 (inclusive, overlapping). Year, trends and rules are drawn even when their screen is hidden ([render L4342](file:///home/user/credit-card-expense-analyzer/index.html#L4342), [categorize L2075](file:///home/user/credit-card-expense-analyzer/index.html#L2075)).
- Experiment at 4× (patched in the page only, median of 7, period ‹): baseline 475 → caching `categorize`+`norm` 260 → plus `periodLabel` 214 → plus skipping four hidden-screen sections 133 ms.

### Inferences
- Do this before adding motion: a 300 ms transition that starts after a 450 ms block will feel broken. Cache must be cleared in `parseRules` and whenever `overrides` changes. Skipped sections must still render for print (`beforeprint` calls `render()`).
- Owner limits for any proposal: no network/CDN, no new stored state, ≤75 characters visible text, 5 font sizes, 3 radii, red only for problems, no box in a box, story only facts and no auto-advance, per-screen height limits.

### Gaps
- Not verified: real iPhone/Android, Safari/WebKit, haptics, home-screen app, print output, desktop dark/Naruto, two-card view, range mode, real bank data. 4× throttling only approximates a slow phone.
- The repo's own test suite was not run; no app file was changed.

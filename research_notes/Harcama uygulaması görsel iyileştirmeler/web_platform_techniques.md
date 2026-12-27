# Web platform techniques for an animated, tactile, native-like single-file PWA (support as of 27 December 2026)

**How to read this.** Support versions come from the machine-readable data sets, read directly from the npm packages:
- **[BCD]** = `@mdn/browser-compat-data` 8.1.14, data timestamp 2026-12-17 — https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14
- **[WF]** = `web-features` 3.51.0 (the Baseline data), published 2026-12-18 — https://www.npmjs.com/package/web-features/v/3.51.0
- **[LOCAL]** = my own experiment on a scratch copy of the app, headless Chromium 159, synthetic PDFs. The repository was not changed. Not a real phone, not Safari.

"CA" = Chrome Android, "SI" = Samsung Internet (Android), "iOS" = Safari on iOS (home-screen app uses the same engine), "FF" = Firefox. "Baseline low/high" = newly / widely available. Baseline does **not** include Samsung Internet in its browser set, so SI versions come from BCD.

**Source limits.** developer.chrome.com, developer.mozilla.org, web.dev, webkit.org, developer.samsung.com and unpkg.com could not be opened from this environment. Claims cited to those sites rest on search-result extracts of the page, not a full read, and are marked **(extract)**. Safari 27.3 release notes, BCD, web-features and library packages were read directly.

## 0. Starting point: current browser versions and what the app already has

### Takeaway
All three main target engines are modern in December 2026, so most "new CSS" is usable. The app already uses FLIP, count-up, keyframe entrances, pointer handling on one chart and a swipeable story. The gaps are screen transitions, animated folds, animated closing, sheet/row gestures, haptics, scroll-snap and every OS-integration feature.

### Cited Findings
- Current stable on 27 Dec 2026: Chrome/Chrome Android 159 (8 Dec 2026), Safari/iOS 27.3 (14 Dec 2026), Firefox 162 (8 Dec 2026), Samsung Internet 31.0 (23 Sep 2026, Chromium 148) — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14); Safari 27.3 date confirmed by [Apple release notes](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes.md)
- Samsung Internet's previous engines: 30.0 = Chromium 143 (May 2026), 29.0 = 136 (Oct 2025), 28.0 = 130 (Apr 2025) — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14). Samsung's own Android release notes reportedly stop at May 2024 and do not state the Chromium base — [Notebookcheck, Aug 2026 (extract)](https://www.notebookcheck.net/Samsung-Internet-your-monthly-security-patch-never-reaches-it.1372179.0.html). So treat the BCD mapping as good but not vendor-published.
- **Already present in index.html** (repo inspection): `flipList` FLIP with `element.animate()` on `#cats`; `countTo` count-up drawn over the real value; 12 `@keyframes` (row fade, slide-down, sheet-in, toast-in, story reveal, grow bars, donut pop); donut angle tween; CSS transitions on bars/spark dot; `onPointerMove/Down` on the "Gün gün" chart with `touch-action:pan-y`; story swipe via `ontouchstart/end` + `pushState` back button; `color-mix`, `:has()`, safe-area insets, `theme-color`, a blanket `prefers-reduced-motion` rule.
- **Absent** (0 matches): `startViewTransition`, `animation-timeline`, `@starting-style`, `scroll-snap`, `navigator.vibrate`, `popover`, `<dialog>`, `setPointerCapture`, `interpolate-size`, `::details-content`, `linear()`, `@property`, anchor positioning, `corner-shape`, `overscroll-behavior`, `navigator.share`/`canShare`, `setAppBadge`, `launchQueue`, canvas export (`toBlob`), `content-visibility`, `backdrop-filter`. The manifest has no `shortcuts`, `share_target`, `file_handlers` or `id`.
- The bottom sheets draw a grab handle (`.sheetbox .handle`) but it is decorative (`aria-hidden`), with no drag behaviour; sheets and toast animate **in** but are removed instantly on close (repo inspection).

### Inferences
- The visible grab handle that does nothing is a broken promise; making it work is the cheapest "native feel" win.

### Gaps
- No usage-share data was gathered for older iOS versions or old Samsung Internet versions among real users.

## 1. Which visual web platform features are usable, and where would they pay off?

### Takeaway
Use now, with natural fallbacks: same-document view transitions, `::details-content` + `interpolate-size`, `linear()` springs, WAAPI, `@property`, scroll-snap, `@starting-style`, scroll-driven animations. Avoid for this app: CSS carousel pseudo-elements, scoped view transitions, `d` property morphing (dead on iOS), `display` exit transitions as the only close animation.

### Cited Findings

**Support table** (all versions [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14); Baseline column [WF](https://www.npmjs.com/package/web-features/v/3.51.0); as of 2026-12-17/18)

| Technique | What the user sees | CA | SI | iOS | FF | Baseline |
|---|---|---|---|---|---|---|
| View transitions, same document | Cross-fade/slide between screens; an element morphs from A to B | 111 | 22 | 18 | 144 | low 2025-10-14 |
| `view-transition-class` | One animation rule for many named items | 125 | 27 | 18.2 | 144 | low 2025-10-14 |
| `view-transition-name: match-element` | Auto-names, so lists morph without hand-made ids | 137 | 30 | 18.4 | 144 | not listed separately |
| View transition types | Different animation forward / back | 125 | 27 | 18.2 | 147 | low 2026-01-13 |
| Element-scoped transitions (`el.startViewTransition`) | Animates one card, rest of page stays live | 147 | 31 | **no** | **no** | no |
| Scroll-driven animations (`animation-timeline`) | Shrinking header, cards revealing, progress line | 115 | 23 | 26 | 159 | low 2026-10-27 |
| `animation-trigger` / `timeline-trigger` | Time-based animation started by scroll position | 146 | 31 | no | no | no |
| `@starting-style` | Entrance transition without keyframes | 117 | 24 | 17.5 | 129 | low 2024-08-06 |
| `transition-behavior: allow-discrete` | Lets `display` etc. take part (exit animation) | 117 | 24 | 17.4 | 129 partial | low 2024-08-06, see caveat |
| `interpolate-size`, `calc-size()` | Height animates to `auto` | 129 | 28 | **no** (`interpolate-size` in Safari preview) | no | no |
| `::details-content` | Styles/animates the folding part of `<details>` | 131 | 29 | 18.4 | 143 | low 2025-09-16 |
| `<details name>` | Accordion: opening one closes the others | 120 | 25 | 17.2 | 130 | low 2024-09-03 |
| `linear()` easing | Spring / bounce curves in pure CSS | 113 | 23 | 17.2 | 112 | **high** 2026-06-11 |
| `@property` | Animates gradients, angles, numbers in custom properties | 85 | 14 | 16.4 | 128 | low 2024-07-09 |
| Scroll snap | Swipeable cards that stop cleanly | 69 | 10 | 11 | 68/99 | high |
| `scrollend` event | "Which card is showing" without polling | 114 | 23 | 26.2 | 109 | low 2025-12-12 |
| CSS carousel (`::scroll-button`, `::scroll-marker`) | Browser-made arrows and dots | 135 | 29 | no | no | no |
| `scroll-state()` container queries (stuck, snapped) | Header changes when stuck, snapped card grows | 133 | 29 | no | no | no |
| Popover API | Menus, tips in the top layer with light dismiss | 114 | 23 | 17, tap-outside close only from 18.3 | 125 | low 2025-01-27 |
| Anchor positioning | Tip attached to a chart bar in pure CSS | 125 | 27 | 26 | 147 | low 2026-12-08 |
| `<dialog>` | Real modal: focus handling, Esc, backdrop | 37 | 3 | 15.4 | 98 | high |
| `<dialog closedby>` | Tap outside closes, no JS | 134 | 29 | 27.3 | 141 | low 2026-12-14 |
| `CloseWatcher` | Android back gesture / Esc closes a sheet | 126 | 28 | 27.3 | 149 | low 2026-12-14 |
| CSS `d` property | SVG path morphs with a transition | 52 | 6 | **parses, no effect** | 97 | no |
| `shape()` in `clip-path` | Responsive morphing shapes | 135 | 29 | 18.4 | 148 | low 2026-02-24 |
| `corner-shape` (squircle) | iOS-like superellipse corners | 139 | 30 | 27.3 | preview only | no |
| Web Animations API | Scripted, cancellable, awaitable animations | yes | 3 | 13.4 | 48 | high |
| `sibling-index()` | Staggered delays without inline `--i` | 138 | 30 | 26.2 | 154 | low 2026-08-18 |
| `content-visibility` | Skips drawing off-screen rows | 85 | 14 | 18 | 125 | low 2025-09-15 |
| `backdrop-filter` | Frosted-glass nav bar | 76 | 12 | 18 (9 with `-webkit-`) | 103 | low 2024-09-16 |

**View transitions**
- The page is frozen while the update callback runs, so delays there must be short — [Chrome for Developers (extract)](https://developer.chrome.com/docs/web-platform/view-transitions/same-document)
- A document-level transition overlays the root and blocks pointer events on the page while it plays; Chrome's guides suggest `pointer-events:none` on the transition pseudo-elements, or scoping to an element — [Chrome (extract)](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/same-document-transitions), [scoped guide (extract)](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/scoped-component-transitions)
- Only one runs at a time: a new one makes the old one skip to its end; the API does not manage focus — [Chrome misconceptions post (extract)](https://developer.chrome.com/blog/view-transitions-misconceptions), [Chrome guide (extract)](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/same-document-transitions)
- Frameworks must update the DOM synchronously inside the callback (React needs `flushSync`) — [Chrome (extract)](https://developer.chrome.com/docs/web-platform/view-transitions/same-document)
- **[LOCAL] Wrapping the app's `setTab()` itself in `startViewTransition` broke 2 of 131 tests, reproducibly** (`katlanir_bolumler`, `ekstre_ekle_karti_hesap_ozeti`; the unmodified copy passed 131/131). The callback runs asynchronously, but callers such as `addBank` do `setTab("budget"); $("bankFile").click()` on the next line — so "Hesap özeti ekle" would really stop opening the file picker, not just fail a test.
- **[LOCAL] Wrapping only the menu's click handler passed 131/131.** `render()` calls `preact.render` synchronously, so no `flushSync` equivalent was needed. Change size: one line.

**`<details>` folds**
- `::details-content` plus `interpolate-size: allow-keywords` is Chrome's recommended pattern, with `overflow: clip`, inside `@supports` — [Chrome, styling details (extract)](https://developer.chrome.com/blog/styling-details), [animate to auto (extract)](https://developer.chrome.com/docs/css-ui/animate-to-height-auto)
- `interpolate-size` is only in Safari's preview data, not in iOS 27.3 — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14), tracked at [WebKit bug 295132](https://webkit.org/b/295132)
- **[LOCAL] A 3-rule CSS block animating every `<details>` broke 6 of 131 tests** in Chromium; the three examined read `innerText`/visibility immediately after opening, while the content was still clipped to zero height. Fixable by waiting in the tests, by running non-motion tests with `reduced_motion="reduce"`, or by limiting the effect to `.fold`.

**Entrance / exit**
- Since iOS 27, `display` transitions are **disabled** for popovers and `<dialog>` in Safari — [BCD note](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14), [WebKit bug 311648](https://webkit.org/b/311648) (bug page not opened)
- Firefox does not support transitioning `display` with `allow-discrete` — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14), [Mozilla bug 1882408](https://bugzil.la/1882408). This is hidden by the feature's Baseline "low" label.
- The `overlay` property, needed for smooth top-layer exits, is Chromium-only (CA 117, SI 24) — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14)

**Scroll-driven animation**
- Safari 26.4 runs them on a separate thread; Safari 27.3 moved ordinary accelerated animations (`transform`, individual transform properties, `opacity`, `filter`, `backdrop-filter`) to the same system — [Safari 26.4 notes (extract)](https://developer.apple.com/documentation/safari-release-notes/safari-26_4-release-notes.md), [Safari 27.3 notes](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes.md)

**Carousels**
- Google's newer "Modern Web Guidance" tells developers **not** to use `::scroll-button()`/`::scroll-marker` for now and to build plain HTML buttons, naming controls and announcing the slide in a polite live region — [Chrome carousel guide (extract)](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-components/carousel); this contradicts Chrome's own 2025 promotion — [Carousels with CSS (extract)](https://developer.chrome.com/blog/carousels-with-css)

### Inferences

| Technique | Where it pays off in this app | Fallback | Size / complexity | Main risk |
|---|---|---|---|---|
| View transition on the 5-screen menu | Screens slide/fade; the donut or total morphs Özet → opened category | Instant switch, as today | S: 1 line + ~10 CSS lines | Only wrap the click handler; duplicate names abort the transition; the blanket `*,*::before,*::after` reduced-motion rule does not match `::view-transition-*`, so it needs its own check; keep ≤200–250 ms |
| View transition for the ‹ › period buttons with types | New period comes from the correct side; period feels like pages | Instant | S–M | Conflicts with the existing `countTo`/FLIP/bar glides: snapshots freeze the old state, so choose one effect per element |
| Animated folds | All `.fold`, anomaly box, help "?" | iOS: opens at once; add an opacity fade on `::details-content` (works from 18.4) so iPhones also get something | S: 3 CSS rules | Animates height (layout); very long İşlemler list should be excluded; tests above |
| `linear()` spring | Sheet, toast, chips, donut slice, category icons | Older engines ignore the declaration if a plain easing precedes it | S: one token `--spring` | Overshoot must not suggest a wrong value on bars/totals |
| Sheet exit animation by WAAPI, then unmount | `CatSheet`, `ManualSheet`, toast, story | `if(!el.animate) close()` | S | Preact removes the node on render, so animate first and render in `.finished` |
| `@property` gradient | Slow colour drift on `.paint` band or a sheen on "Tuttu" | Static gradient | S | Repaints every frame: do it once, not forever |
| Scroll-driven header | `#band` collapses to a slim total while scrolling | Static header | M | iOS 26+ only; sits next to the fixed nav; keep to transform/opacity |
| Scroll-snap row | KPI cards, year story cards, trend cards, period strip | Native in every target | S–M | Hidden content: needs a visible peek and buttons; 360 px overflow test must see an inner scroller, not page overflow |
| Popover + anchor | Chart tooltips, "?" help | `position:static` tip as today | M | Old iOS 17–18.2 tap-outside bug; low gain over the current tip |
| `<dialog>` + `CloseWatcher` for sheets | Android back closes a sheet instead of leaving the app | Existing `pushState` trick used by the story | M | Preact owns the subtree: call `showModal()` after render, don't toggle `open` as a prop |
| Path morph for spark/pace line | Line bends to the new period | — | M | `d` in CSS does nothing on iOS; tween the numbers in JS and set the `d` attribute (as the donut already does) |
| `corner-shape: squircle` | Softer cards | Normal rounded corners | XS: 1 line | None; purely additive. Check the test that limits radii |

- CSS-only features need no CSP change: the app's `style-src 'unsafe-inline'` already covers them.
- `calc-size()`, scoped transitions, `scroll-state()`, and `animation-trigger` would give Android-only polish; acceptable only as decoration.

### Gaps
- Nothing was tested on a real iPhone, on Safari, or on Samsung Internet; WebKit is not installable in this environment.
- Whether the three unexamined `<details>` failures have the same cause was not checked.

## 2. Which touch, haptic and OS-integration features work on Android and iOS, without a server, and under the CSP?

### Takeaway
Gestures (pointer events + `touch-action`) work everywhere and need no permissions. Vibration is Android-only; the iOS haptic trick was broken by iOS 26.5 for scripted clicks and survives only for real taps through a hidden switch. Sharing an image out works on both platforms; receiving a PDF from the share menu works on Android only, and has a privacy risk that must be handled.

### Cited Findings

| Feature | Android Chrome | Samsung Internet | iOS | Needs a server? | CSP change |
|---|---|---|---|---|---|
| Pointer events, `setPointerCapture`, `touch-action` | 55 / 36 | 6 / 3 | 13 / 9.3 | No | None |
| `navigator.vibrate` | 32 (needs a user gesture since 60) | 2 | **never** | No | None |
| `navigator.share` with files | 76 | 11 | 14 | No | None |
| `share_target` (receive files) | 76 | 12 | **no** | No, service worker answers; see risk | None found necessary |
| Manifest `shortcuts` | 84 | 14 | **no** (macOS Safari 17.4 yes) | No | None |
| `setAppBadge` | **no** | **no** | 16.4, home-screen app + notification permission | No | None |
| `file_handlers` / `launchQueue` | **no** | **no** | **no** | No (desktop Chrome 102 only) | None |
| `theme-color` meta | 92 (not in native dark mode unless installed) | 6.2 | 15; from iOS 26 only in installed web apps | No | None |
| `overscroll-behavior` | 144 full (63 partial) | 31 full | 16 partial | No | None |

(versions: [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14), 2026-12-17)

**Gestures**
- `touch-action: pan-y` leaves vertical scrolling to the browser and gives horizontal movement to the page; the browser sends `pointercancel` when it takes over a gesture — [MDN touch-action (extract)](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/touch-action), [MDN Pointer events (extract)](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events), [W3C Pointer Events (extract)](https://www.w3.org/TR/pointerevents/)
- **[LOCAL] A drag-to-dismiss prototype for both bottom sheets took 1,060 bytes of JS plus one CSS declaration.** With simulated touch in Chromium: a 30 px drag sprang back, a 200 px drag closed the sheet; no page errors; the full suite still passed 131/131 (together with the menu-only view transition). It can be tested in Playwright through CDP `Input.dispatchTouchEvent`.

**Haptics**
- Firefox removed vibration (desktop 129); on Android Firefox the call returns true but does nothing — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14)
- iOS trick: `<input type="checkbox" switch>` (iOS 17.4+) gives a native tick when toggled — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14), [WebKit commit, Dec 2023 (extract)](https://lists.webkit.org/pipermail/webkit-changes/2023-December/294748.html). Sources disagree on the first version with haptics: a WebKit bug says iOS 18.0 — [bug 285120 (extract)](https://bugs.webkit.org/show_bug.cgi?id=285120)
- Scripted clicks on it: the `ios-haptics` README of June 2026 (v3.0.0–3.1.1) says it "only works on ios 17.4 to 26.4, as apple patched it in ios 26.5" — [ios-haptics 3.1.1](https://www.npmjs.com/package/ios-haptics/v/3.1.1); a forum post reports the same — [Flarum (extract)](https://discuss.flarum.org/d/39406/17)
- Newer versions dropped that sentence. v3.4.0 (19 Dec 2026, MIT, 2.9 KB) lays a transparent `<label>` wired to a hidden switch over the element, so the user's **real** tap toggles it; it also has an experimental drag mode that puts the switch under the finger, blocks scrolling there and depends on "safari and device settings" — [ios-haptics 3.4.0](https://www.npmjs.com/package/ios-haptics/v/3.4.0). No Apple statement was found, and this is the author's claim only.

**Share target**
- The manifest declares `action`, `method: POST`, `enctype: multipart/form-data`; the service worker intercepts the POST, reads `request.formData()` and redirects. The app must be installed — [Chrome (extract)](https://developer.chrome.com/docs/capabilities/web-apis/web-share-target), [MDN (extract)](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/How_to/Share_data_between_apps). The action URL need not exist on the server — [Fugu codelab (extract)](https://developer.chrome.com/codelabs/project-fugu?hl=en)
- iOS: open request since 2019 — [WebKit bug 194593 (extract)](https://bugs.webkit.org/show_bug.cgi?id=194593)
- **[LOCAL] Simulated end to end with the app's `sw.js` (about 6 extra lines):** the POST was answered by the service worker, the server received nothing, the PDF was held only in the worker's memory, handed over by `postMessage`, and `handleFiles` opened the preview. Cache Storage still held only the app's own files, so the project's storage rule is respected. The app's CSP (including `form-action 'none'`) did not interfere; the simulation submitted a form from another same-origin page, not from Android's real share sheet.
- **[LOCAL] Privacy risk: with the service worker unregistered, the same share sent the whole PDF to the web server** (23,459 bytes received, containing the PDF). On the live site that would mean GitHub Pages receiving a bank statement.

**Web Share**
- `share()` needs transient activation, consumes it, and rejects with `NotAllowedError` otherwise — [W3C Web Share (extract)](https://www.w3.org/TR/2023/REC-web-share-20230530/)

**Shortcuts and badges**
- Long-press on the installed icon shows the list; Chrome Android renders only the first **three** — [web.dev (extract)](https://web.dev/articles/app-shortcuts)
- On iOS a badge appears only after notification permission is granted — [WebKit (extract)](https://webkit.org/blog/14112/badging-for-home-screen-web-apps/)

### Inferences
- **Sheet drag-to-dismiss**: best tactile value for its cost; the handle already exists. Extend to a drag on the header, not on the scrolling content.
- **Swipe on transaction rows** (reveal category / note): feasible, but horizontal swipes starting at the screen edge collide with the iOS and Android back gestures, the action is invisible, and the category button is already on the row. Always keep a visible button. Medium value, M size.
- **Swipe left/right to change the period** on Özet: more natural than row swipes because it maps to existing `stepPeriod`; needs `touch-action: pan-y` and an edge dead zone.
- **Scrubbing**: extend the "Gün gün" pointer handling to `#spark` and the month columns, adding `setPointerCapture`, and a `vibrate(5–10)` tick per point on Android.
- **Long press** has no native event for ordinary elements and clashes with text selection and the context menu; use only as an extra path.
- **Haptics on iOS**: not dependable enough to design around. If wanted, use a genuine `<input type="checkbox" switch>` for real toggles ("Toplama dahil", Görünüm), which is legitimate and shows an iOS-style switch; it falls back to a normal checkbox.
- **Share target**: high value for Android (bank app or mail → Paylaş → Harcamalar). It is critical work under the project rules (privacy, `sw.js`). The network fallback cannot be fully removed from the page's side, since the browser posts whenever no worker answers; the owner must accept or reject this explicitly.
- **Story image sharing**: draw the card on a canvas *before* the tap (when the card appears), then call `navigator.share({files:[png]})` in the click. No CSP change expected: `img-src` already allows `data:`/`blob:`. The image contains amounts, so an "amounts hidden" option matters. Falls back to a download.
- **Shortcuts**: 5 lines of manifest, Android only: "Ekstre ekle", "Harcama ekle", "Birikim". Needs the page to read a `?…` parameter; the service worker already strips the query when matching the page.
- **Badging and file handlers**: skip. Badging asks for a notification permission, and file handlers reach desktop only.

### Gaps
- Android's real share sheet, real vibration strength, and iOS switch haptics on 26.5–27.3 could not be tested; a real-device check is needed.
- How often browsers drop a service worker for an installed app (the trigger for the share-target risk) was not found.
- `file_handlers` beyond the BCD versions was not researched.

## 3. Is a small motion library worth it?

### Takeaway
No. The app already has its own FLIP, count-up and tween code, and native CSS/WAAPI covers the rest. If one library were ever added, Motion mini is the only one that does not fight Preact, and it adds little beyond `element.animate()`.

### Cited Findings
Sizes are **[LOCAL]** measurements: esbuild bundle, minified, then gzip −9, December 2026.

| Library | Version (npm) | Licence | Min | Gzip | Notes |
|---|---|---|---|---|---|
| [Motion mini](https://www.npmjs.com/package/motion/v/15.0.3) `animate` | 15.0.3 | MIT | 9.1 KB | **3.5 KB** | WAAPI only; [docs say springs are not included (extract)](https://motion.dev/troubleshooting/mini-spring) |
| Motion mini + `spring` | 15.0.3 | MIT | 12.8 KB | 5.2 KB | |
| Motion hybrid `animate` | 15.0.3 | MIT | 81.9 KB | **31.2 KB** | [Docs claim 22 KB (extract)](https://motion.dev/docs/animate?via=cptv8); my plain-esbuild figure is larger |
| [AutoAnimate](https://www.npmjs.com/package/@formkit/auto-animate/v/0.11.0) | 0.11.0 | MIT | 11.1 KB | **4.4 KB** | Automatic add/move/remove animation |
| [number-flow](https://www.npmjs.com/package/number-flow/v/0.6.2) | 0.6.2 | MIT | 16.2 KB | **5.4 KB** | Rolling digits, custom element |
| [flubber](https://www.npmjs.com/package/flubber/v/0.4.2) | 0.4.2 (last touched 2022) | MIT | 54.2 KB | 18.6 KB | Path morphing |
| [web-haptics](https://www.npmjs.com/package/web-haptics/v/0.0.6) | 0.0.6 (Mar 2026) | MIT | 6.8 KB | 2.6 KB | Reportedly affected by the iOS 26.5 change |

- **[LOCAL] All three candidates ran inside the app page under its real CSP with no violations**, and both AutoAnimate and number-flow started no animations under `prefers-reduced-motion: reduce`.
- **[LOCAL] AutoAnimate keeps a removed row in the DOM while it fades** (3 children seen when Preact's tree had 2).
- **[LOCAL] number-flow leaves `textContent` and `innerText` empty**; the value is only in the shadow DOM and an ARIA label. It formats `tr-TR`/TRY correctly (`₺9.876,50`).

### Inferences
- number-flow conflicts with the project's rule that `countTo` writes the real number at once so tests and screen readers read it: `a.total()` would return an empty string. A rolling-digit look can be built on the existing `::after` overlay.
- AutoAnimate's leftover nodes can confuse Preact and row-count tests; `flipList` already does the "move" part. Extending `flipList` to `#top`, `#alltx` and to entering rows is smaller.
- The size cost is not the obstacle (the file is about 1 MB); the overlap, the test friction and the embedded-library handling are.
- A spring needs no library: a `linear()` curve in one CSS token, also accepted as a WAAPI `easing` string.

### Gaps
- Libraries were tested only in Chromium and only for a few seconds of behaviour.

## 4. What is cheap to animate, and how should jank and reduced motion be handled?

### Takeaway
Animate `transform` and `opacity`, briefly. In this app the bigger risk is not the animation but `render()`: it redraws everything on each tap and on a simulated slow CPU already uses the whole 200 ms "good" budget.

### Cited Findings
- Animate only `transform` and `opacity` where possible, because they skip layout and paint; avoid overusing `will-change` — [web.dev (extract)](https://web.dev/articles/animations-guide), [web.dev (extract)](https://web.dev/articles/animations-and-performance). MDN calls `will-change` a last resort for existing problems — [MDN (extract)](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/will-change)
- In Safari 27.3 the accelerated set is `transform`, the individual transform properties, `opacity`, `filter` and `backdrop-filter` — [Apple](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes.md)
- INP: good ≤200 ms, needs improvement 200–500 ms, poor >500 ms — [web.dev (extract)](https://web.dev/articles/inp). Event Timing, which measures it, is now in iOS 26.2 and Firefox 144 too (`interactionId`) — [BCD](https://www.npmjs.com/package/@mdn/browser-compat-data/v/8.1.14)
- **[LOCAL] Screen switch cost** (`setTab`'s work: `render()` + scroll + layout), 296 transactions, 360 px viewport, median of 5:

| CPU | İşlemler | Aylar | Birikim | Daha fazla | Özet | View transition ready → finished |
|---|---|---|---|---|---|---|
| 1× (cloud machine) | 44 ms | 44 | 52 | 39 | 37 | 54–67 → 330–350 ms |
| 4× throttled | 178 | 179 | 213 | 176 | 175 | 196–250 → 466–578 ms |
| 6× throttled | 284 | 275 | 342 | 267 | 268 | 313–468 → 598–920 ms |

- WCAG 2.3.3 (level **AAA**): motion started by an interaction can be turned off unless essential; honouring `prefers-reduced-motion` in CSS (C39) or JS (SCR40) are listed techniques — [W3C (extract)](https://w3.org/WAI/WCAG21/Understanding/animation-from-interactions), [C39 (extract)](https://w3.org/WAI/WCAG22/Techniques/css/C39), [SCR40 (extract)](https://www.w3.org/WAI/WCAG22/Techniques/client-side-script/SCR40.html)
- Reduced motion does not have to mean no motion; a subtler animation is an option — [Chrome (extract)](https://developer.chrome.com/docs/web-platform/view-transitions/same-document)

### Inferences
- The near-equal cost of all five screens (even "Daha fazla") suggests `render()` draws hidden screens as well. **Rendering only the visible screen would probably improve the feel more than any animation**, and is a precondition for smooth screen transitions on mid-range phones. This is a performance change across all screens, so it belongs on a branch.
- Throttling is a rough stand-in: these numbers are not measurements of a real mid-range phone, and records with several years of data will be slower.
- Bars and columns that animate `width`/`height` should use `transform: scaleX/scaleY`; folds are an acceptable exception because they are short and user-triggered.
- Suggested durations (design judgement, unsourced): 120–200 ms for feedback, 200–300 ms for screens/sheets, nothing looping, nothing that delays input.
- Reduced motion: keep the blanket CSS rule, but note what it misses — `::view-transition-*` pseudo-elements, `::details-content`, and every `element.animate()` call. Use one JS helper (e.g. `calm()`) for all WAAPI/view-transition/vibration calls, and prefer a short fade over a slide.
- Playwright: end states should be reached synchronously in the DOM (as `countTo` does); animation tests can use `document.getAnimations()`, `emulateMedia({reducedMotion})` and CDP touch events.

### Gaps
- No real-device INP or frame-rate data; no profile of which part of `render()` is expensive.

## 5. Suggested order by value for effort

### Takeaway
Start with cheap items that work on both platforms, fix the rendering cost before larger transitions, and treat share target as a separate decision.

### Cited Findings
- All facts behind this ranking are cited in sections 1–4.

### Inferences
1. **Bottom sheet: drag to dismiss + closing animation + spring** — both platforms, ~1 KB, prototype passed all tests.
2. **View transition on the menu click only** — both platforms, one line, passed all tests. Best after 3.
3. **Render only the visible screen** — invisible work that makes every other item feel better.
4. **Animated folds** (height on Android, fade on iOS) — tiny CSS; adjust 6 tests.
5. **Scrubbing on the spark line and month columns, with Android vibration ticks.**
6. **Share the story card as an image** — both platforms, no network from the app.
7. **Manifest shortcuts** — Android only, a few lines.
8. **Share target for PDFs** — Android only, high value, needs the owner's explicit decision because of the no-service-worker risk.
9. Decorative extras: `corner-shape`, one-time `@property` sheen, collapsing header.

Skip: motion libraries, CSS carousel pseudo-elements, CSS `d` morphing, badging, file handlers, scripted iOS haptics.

### Gaps
- The ranking is a judgement; no user testing supports it.

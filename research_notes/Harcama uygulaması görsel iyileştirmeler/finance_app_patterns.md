# Visual, interactive and animated patterns in personal finance apps (as of 27 December 2026)

## What do finance apps do visually and interactively for spending insight (2025-2026)?

### Takeaway
The strongest 2026 direction is *direct manipulation*: swiping transactions one by one, swiping the main card to change month, and touching a graph to read a day. The app under study already has most chart types found elsewhere (treemap, flow, pace line, recap); what it lacks is gestures, a one-by-one review flow, a hide-amounts mode, an agenda of coming payments, and direct what-if controls.

**How to read the evidence.** Network rules blocked opening almost every page (Copilot, Monarch, Monzo, Apple Support, Daring Fireball). Except for the Apple Developer article, which was opened, everything below comes from search-engine extracts of the linked pages. Treat wording as reported, not as verified verbatim quotes. "Fit" lines are this researcher's judgement, not sourced.

### Cited Findings

**1. One-by-one swipe review (YNAB "Card Mode", Copilot "Review")**
- YNAB, Sept 2026: transactions appear as single cards. Swipe right approves, swipe left skips. There are also "Approve" and "Skip For Now" buttons, one-tap undo, and a toggle back to the classic List Mode that is remembered. When the queue is empty the app returns to the skipped ones and helps cover overspending. — [YNAB, Meet Card Mode](https://www.ynab.com/whats-new/meet-card-mode-transactions-meant-to-be-swiped)
- iOS release listed as 16 September, Android 21 October; List Mode stays for those who prefer it. A transaction needs a category before it can be approved. — [YNAB, Updates](https://support.ynab.com/en_us/updates-to-ynab-S1f4aRLeC)
- Copilot's dashboard has a "To Review" section listing new, unreviewed transactions; if they are right, "Mark as reviewed" dismisses all. — [Copilot Help, Dashboard](https://help.copilot.money/en/articles/6045480-dashboard-tab-overview)
- A comparison blog calls Copilot's Review tab a "Tinder-like" swipe interface to confirm or recategorize. Single secondary source, not confirmed in Copilot's own help text. — [search extract listing Copilot/Monarch/YNAB comparisons, e.g. Finance Pulse](https://getfinancepulse.com/copilot-money-app-review-2026/)
- Copilot's 18 Dec 2026 update made the "To Review" cards dismissable. — [Copilot, End of Year Improvements](https://www.copilot.money/dispatch/end-of-year-improvements)
- *Fit: high.* Natural target: "Kategorisi bulunamayanlar" right after an import (one place per card, 4-6 likely categories as big buttons, swipe to skip, existing undo toast). Must keep the list and buttons as alternatives. No network needed. A "reviewed" flag would touch the file schema; limiting it to uncategorized places avoids that.

**2. Swipe the main card to change period (Copilot, Monzo)**
- Copilot, Dec 2026: on Categories, swipe the ring card left/right to move one month; tap the month title to pick any month. — [Copilot, End of Year Improvements](https://www.copilot.money/dispatch/end-of-year-improvements)
- Copilot's Cash Flow timeframe selector can be dragged to switch options, not only tapped. — [App Store, Copilot](https://apps.apple.com/us/app/copilot-track-budget-money/id1447330651)
- Monzo: swipe back and forth on a Trends graph to move between months and years; tap the graph at any point to see that day's spending. — [Monzo Community, Trends graphs for all](https://community.monzo.com/t/trends-graphs-for-all/141468)
- *Fit: high.* The app has ‹ › buttons and clickable columns but no swipe on the colored band. The content can follow the finger and snap. Low cost, adds no height, needs no text.

**3. Period graph with pace target (Copilot, Monzo)**
- Copilot: dotted line = ideal spending rate for the monthly budget, solid line = actual; the line's color depends on being over/under for the day; "Free to Spend" sits at the top. With budgeting off, it compares with last month. — [Copilot Help, Dashboard](https://help.copilot.money/en/articles/6045480-dashboard-tab-overview), [Copilot Help, Optional Budgeting](https://help.copilot.money/en/articles/6282850-optional-budgeting)
- Copilot keeps recurring payments out of this graph because large bills early in the month make the line jump. — [Copilot Help, Dashboard FAQ](https://help.copilot.money/en/articles/10238054-dashboard-faq)
- Monzo's Targets graph shows progress against a monthly target and whether one is on pace. — [Monzo Help](https://monzo.com/help/budgeting-overdrafts-savings/trends-spending-and-balance-web)
- *Fit: medium.* "Gün gün" already has the line, last-period comparison and finger scrubbing. Missing parts worth borrowing: (a) a toggle to leave installments/regular payments out, which currently pile up on day 1; (b) a 6-period average as a third reference. A live "left today" makes little sense, because statements arrive after the period ends.

**4. Bars that recalculate the whole screen (Revolut, Apple Card)**
- Revolut: selecting a day, week or month bar updates all values for that period; users switch between bar, pie and line, and sort by category, merchant, country, currency. — [Revolut Help, analytics](https://help.revolut.com/en-US/help/accounts/budget-and-analytics/how-can-i-see-my-spending-and-income-analytics/), [Revolut Help, breakdown](https://www.revolut.com/en-DE/help/my-accounts/budgeting-and-analytics/how-can-i-see-a-spending-breakdown-by-category)
- Apple Card: Weekly Activity is a bar chart whose day bars are blends of category colors; swipe shows previous weeks. The card picture itself takes on the category colors of the outstanding balance. — [CreditCards.com](https://www.creditcards.com/card-advice/apple-card-colors/) (undated; behaviour dates from 2019), [Apple Support](https://support.apple.com/en-afri/102329)
- *Fit: high for color stacking.* Period columns in "Aylar" could be stacked in the fixed category colors, and the colored band could carry a thin strip or soft gradient in that period's real category mix. Category colors are already stable across periods, so this would be meaningful and not decorative.

**5. Dial or slider for "what if" (Apple Card)**
- A circular slider sets the payment amount; the interest cost updates live under the finger; suggested amounts are marked on the ring. — [TidBITS, 2019](https://tidbits.com/2019/03/28/apple-card-more-than-just-a-credit-card/), [Digital Trends](https://www.digitaltrends.com/wearables/apple-card-review/), [Podfeet, 2022](https://www.podfeet.com/blog/2022/04/apple-card-cool/)
- Its colour goes red (minimum) → yellow → green (no interest). — [Podfeet, 2022](https://www.podfeet.com/blog/2022/04/apple-card-cool/)
- Monarch (July 2026) compares forecasts side by side; its June update rebuilt Goals with growth rates. — [Monarch July](https://www.monarch.com/blog/july-product-update), [Monarch June](https://www.monarch.com/blog/june-product-update)
- *Fit: high on Birikim.* The savings percentage is typed or picked from chips; a slider on the existing money bar could be dragged, with card limit, amount left and estimated goal month changing live. The interest version of the dial needs rates the app doesn't have, and its red would clash with the "red only for problems" rule.

**6. Coming payments and regular payments (Rocket Money, Copilot, Monarch)**
- Rocket Money: "Upcoming" shows subscriptions and bills in a calendar for the next two weeks (paid tiers). — [Rocket Money Help](https://help.rocketmoney.com/en/articles/2185531-managing-your-bills-and-subscriptions)
- Copilot: an Upcoming strip on the dashboard scrolls sideways through future recurring payments. The tab separates paid / not yet paid this month / later, in list or block view. — [Copilot Help, Recurrings](https://help.copilot.money/en/articles/9778259-recurrings-tab-overview), [Copilot Help, Web](https://help.copilot.money/en/articles/11780342-copilot-money-for-web)
- Monarch: monthly calendar with a green check on items already paid (launched July 2022). — [Monarch](https://www.monarch.com/blog/track-recurring-bills-and-subscriptions)
- *Fit: medium-high.* The app detects regular payments and knows due dates and installments, but shows them in separate places. One sideways strip ("next 30 days": due date, installments, expected regular payments) would combine existing data. Dates of regular payments would be estimates and need the app's usual "tahmini" mark.

**7. Hide amounts (Papara)**
- Papara's "Gizli Mod" masks balances and transaction amounts for crowded places; toggled by double-tapping the logo, from settings, or from a home shortcut. — [Papara Blog](https://blog.papara.com/paparadaki-son-yenilikleri-kacirma-karsinda-aylik-hesap-ozeti-gizlilik-ayarlari-ve-gizli-mod/), [Papara Security](https://www.papara.com/en/security) (posts are one to several years old)
- A personal Nubank-statement tool on GitHub adds the same feature for opening the page near others. — [GitHub meus-gastos](https://github.com/DanielWillianT/meus-gastos)
- *Fit: high.* Fits the privacy promise; charts can keep their shapes while figures blur. One eye icon in the band; tap to reveal.

**8. Year or month recap (Copilot, Monzo)**
- Copilot rebuilt Year in Review as "Rewind", due the week of 28 Dec 2026: plays the year back from the user's own data, with highlights to share. — [Copilot, End of Year Improvements](https://www.copilot.money/dispatch/end-of-year-improvements), [App Store](https://apps.apple.com/us/app/copilot-track-budget-money/id1447330651)
- Year in Monzo 2025 included a guess-first card: pick from several answers, and the next screen reveals the right one. — [Monzo Community](https://community.monzo.com/t/year-in-monzo-2025-is-here/187028)
- *Fit: medium.* Recap exists. Missing: a guess-then-reveal card, and saving one card as an image drawn on the device (share only on tap; amounts hidden by default).

**9. Merchant marks**
- Logo services return a generated monogram when no logo exists. — [Logo.dev](https://www.logo.dev/docs/use-cases/transaction-logos)
- First Bank falls back to a standard category icon. — [FirstBank](https://www.firstbank.com/resources/learning-center/introducing-transaction-enrichment/)
- *Fit: high as monograms, none as logos.* Logos need the network and are trademarks. A category-colored circle with the place's initials gives repeated merchants a stable face. No user test comparing monograms with icons was found.

**10. Merchant history**
- Monzo Labs added spending by merchant, with a monthly or yearly graph for each merchant. — [Monzo Community](https://community.monzo.com/t/now-in-labs-see-your-spending-by-merchant/140549)
- *Fit: high.* Merchant analysis exists; a small per-period chart (like the one in an opened category) could be checked for and added there.

**11. Large-app parity check: charts already covered**
- Monarch brought Sankey to mobile in June 2026 (calling it a fan favourite) and added a treemap on 28 Aug 2026; in September refunds were made visually distinct in it. — [Monarch June](https://www.monarch.com/blog/june-product-update), [Monarch August](https://www.monarch.com/blog/august-product-update), [Monarch September](https://www.monarch.com/blog/september-product-update)
- The app already has both.

**12. Turkish apps**
- Papara Monthly Summary: money in/out, change versus last month, category charts, most-used brands, subscriptions, export to Excel/PDF. — [Papara Blog](https://blog.papara.com/paparadaki-son-yenilikleri-kacirma-karsinda-aylik-hesap-ozeti-gizlilik-ayarlari-ve-gizli-mod/)
- Akbank "Senin İçin" (April 2025): categorized expenses, budget tracking, personal suggestions. — [Fintechtime](https://fintechtime.com/2025/04/akbank-mobil-bankacilik-hizmetlerini-senin-icin-ile-ileri-tasiyor/)
- Garanti BBVA: since March 2026 other banks' card limits and spending can be seen in its app; a savings plan reports possible savings per category. — search extract citing [Garanti BBVA](https://www.garantibbva.com.tr/kurumsal-iletisim/garanti-bbva-mobil-yenilendi) and [BBVA](https://www.bbva.com/en/tr/innovation/garanti-bbva-mobile-redefines-digital-banking-in-2025/); the exact page for each claim could not be confirmed.
- Maximum Mobil (İş Bankası): card spending list with splitting, postponing or closing installments early, and per-category spending limits. No analysis view mentioned. — [App Store](https://apps.apple.com/tr/app/maximum-mobil/id957789062?l=tr), [Google Play](https://play.google.com/store/apps/details?id=com.softtech.parakod&hl=en_US) (listing text may be old)
- Enpara: a user review complains that there is no categorization of money in and out. — [Appsrankings](https://appsrankings.com/tr/app/660620273/enpara-com-cep-subesi) (undated, concerns the older app)

### Inferences
- Turkish bank apps look like a weak source of ideas for interaction. In what could be found, the only pattern worth copying is Papara's hide-amounts mode.
- Leading vendors spent 2026 on gestures and direct control, not on new chart types. More charts would bring this app little.

### Gaps
- Nubank: no source confirmed its hide-values eye, installment slider or bill chart.
- Yapı Kredi (Mobil/World), İşCep and Enpara's current app: no description of a spending-analysis screen found. This means "not found", not "does not exist".
- Emma: no evidence for a calendar or quizzes. Robinhood: nothing on spending insight specifically.
- Pages could not be opened, so exact layouts, timings and easing curves are unknown.

## Which interactions do users praise, and which are criticized?

### Takeaway
Users ask for comparison with the past, quick month changes and exact figures ("by how much?"). They dislike shaming tone, childish styling, celebration effects around money, recaps they cannot steer, and redesigns that move or remove familiar numbers.

### Cited Findings

**Praised or requested**
- Comparing periods is a repeated Monzo request: swipe between months, overlay a previous month, hold two months side by side, "what had I spent by this point last month". — [Monthly Spending Comparison](https://community.monzo.com/t/monthly-spending-comparison/7110) (older thread), [Suggestion for the trend data](https://community.monzo.com/t/suggestion-for-the-trend-data/138011)
- Users want figures with the graph: one could easily see overspending but not by how much; another wanted a daily number for how far ahead or behind the target line. — [Monzo Community, targets thread](https://community.monzo.com/t/a-better-way-to-budget-is-here/141673?page=9)
- One user asked for merchant and category comparison against a several-month average, not only last month. — [Monzo Community, graphs on Trends](https://community.monzo.com/t/introducing-graphs-on-trends/125166?page=6)
- Copilot's App Store reviews call it very pretty, elegant, and among the best interfaces seen; listing shows 4.8 stars from 31,000+ ratings. — [App Store reviews](https://apps.apple.com/us/app/id1447330651?see-all=reviews)
- Emma: a UX write-up singles out the pie chart that pairs colored slices with matching emojis and opens a slice on tap. — [BehindLogin](https://behindlogin.com/news/emmas-budgeting-tool-ux-unpacked/)
- Apple Card's payment ring is praised by a podcaster for showing interest fall as the finger moves. — [Podfeet, 2022](https://www.podfeet.com/blog/2022/04/apple-card-cool/)

**Criticized**
- *Judgement.* Cleo's roast mode: some find it funny, others call it rude, repetitive or insensitive; one user was roasted over their mortgage because it could not tell essentials from extras. — [Justuseapp, Cleo reviews](https://justuseapp.com/en/app/1447274646/cleo/reviews), [Let's Talk Anything, 2026](https://letstalkanything.in/2026/08/12/cleo-ai-review-does-sarcasm-really-make-you-save-more/) (anecdotal)
- *Childish look.* An Emma App Store reviewer would give five stars if the design were less childish. — [App Store reviews, Emma](https://apps.apple.com/gb/app/emma-budget-planner-tracker/id1270062373?see-all=reviews&platform=ipad)
- *Celebration effects.* Robinhood removed confetti on 31 March 2021 after regulators cited it as gamification; calmer graphics replaced it. — [CNBC](https://www.cnbc.com/2021/03/31/robinhood-gets-rid-of-confetti-feature-amid-scrutiny-over-gamification.html)
- *Recap without control.* A Copilot reviewer disliked that the year-end summary can only be paged forward and back in the app's order. — [App Store reviews, Copilot](https://apps.apple.com/us/app/id1447330651?see-all=reviews)
- *Recap content.* Year in Monzo 2025 posts: an ex-partner surfaced as top bill-splitting contact for a second year; a user whose spending is mostly on another card felt it did not reflect them; one called it over the line on privacy. — [Monzo Community](https://community.monzo.com/t/year-in-monzo-2025-is-here/187028)
- *Lost numbers.* Users complained that "left to spend" was hidden or renamed, and that Targets does not show what is really left. — [thread 153058](https://community.monzo.com/t/monzo-left-to-spend-missing-feature-old-monzo-design/153058), [thread 195052](https://community.monzo.com/t/targets-view-doesn-t-show-true-remaining-safe-to-spend/195052)
- *Moved paths.* An analysis of banking app reviews finds strong reactions when familiar routes change ("used to take two taps"). — [Appbot, 2026](https://appbot.co/blog/banking-2026/) (vendor blog)
- *Haptics on scrubbing.* A Figma user found vibration while scrubbing values out of place and distracting. — [Figma Forum](https://forum.figma.com/ask-the-community-7/haptic-feedback-on-rolling-values-not-useful-even-distracting-turn-on-off-26587) (a design tool, not a finance app)

### Inferences
- YNAB's handling of swipe is the safe template: buttons beside the gesture, one-tap undo, and the old list kept.
- The recap would benefit from a jump list (tap a progress segment or a summary row to go to that card), answering the Copilot complaint.
- A chart should always print the difference in lira, not only the shape.
- A guess-then-reveal card is playful but factual, so it stays within the "no judgement" rule. Evidence for it is thin: one user's description.
- Savings success should get a quiet transition (mark fills, number settles), not confetti.

### Gaps
- Reddit is not accessible to the search tool; no relevant Hacker News threads were found. Reception evidence is forum posts and store reviews, not measurements.
- YNAB Card Mode is three months old; no user reactions were found, so "praised" is not established.
- No source showed users complaining about slow animation in finance apps specifically.
- No evidence was found on drag-to-recategorize in any of the listed apps.

## What makes these apps feel polished?

### Takeaway
Sources point to consistency (same colors in every chart), locally held data that responds at once, one large animated number tied to the graph, and careful dark mode. They give almost no hard detail on motion or haptics.

### Cited Findings
- Copilot attributes its feel to instant response: all data is kept locally, so the app is "really responsive"; the team is "very picky" about design and reshapes standard components to its own look. 2024 Apple Design Award finalist, App Store Editors' Choice. — [Apple Developer, June 2025](https://developer.apple.com/articles/copilot-money) (opened and read)
- It was a finalist in the Innovation category. — [Apple Design Awards 2024](https://developer.apple.com/design/awards/2024/)
- Copilot's 2026 polish work: same colors in progress bars and charts on Categories, subtle depth on light-mode cards, higher-contrast dark mode with softer borders, an icon on every settings row. — [Releasebot, Copilot notes](https://releasebot.io/updates/copilot-money), [Copilot, End of Year Improvements](https://www.copilot.money/dispatch/end-of-year-improvements)
- Copilot's Liquid Glass update (15 Dec 2025) is described as its first design refresh since launch. — [Copilot changelog](https://www.copilot.money/changelog/liquid-glass)
- Robinhood shows the value as one large number with a graph, and both animate when it changes. — [Google Design](https://design.google/library/robinhood-investing-material) (older case study)
- Robinhood used vibration in sync with a rocket animation, but on a promotional screen. — [Appcues](https://goodux.appcues.com/blog/robinhood-haptic-feature-announcement) (older)
- Copilot's home-screen widgets became interactive in 2023; Monarch's 2026 spending widget skips months without data when averaging. — [Copilot](https://www.copilot.money/dispatch/interactive-widgets-for-ios-17), [Monarch August](https://www.monarch.com/blog/august-product-update)

### Inferences
- The app's local data is an advantage: it can answer every gesture at once, without loading states. The visible number should follow the finger directly; tweening belongs to discrete changes.
- One effect that the sources support and the app only partly has: number and graph as one object. Touching the band's line could change the big total itself to the touched period.
- Native widgets are not available to an offline web app. The nearest equivalents are manifest shortcuts on long-pressing the icon (support varies by platform; to be checked by the web-technique researcher).
- Haptics should be, at most, one short tick on a completed swipe. iPhone Safari support should be checked by the web-technique researcher.

### Suggested shortlist, ranked by value against cost (researcher's judgement)

| # | Pattern | Seen in | Where in the app | Evidence | Cost |
|---|---|---|---|---|---|
| 1 | Swipe the colored band to change period; total and line follow | Copilot, Monzo | Özet, Birikim month | Vendor notes; user requests | Low |
| 2 | Hide amounts (eye icon) | Papara | Band, all screens | Vendor only | Low |
| 3 | One-by-one card review of uncategorized places | YNAB, Copilot | After import | Shipped by two leaders; no reception data | Medium |
| 4 | Drag the savings percentage on the money bar, results live | Apple Card dial | Birikim | Reviewer praise | Low-medium |
| 5 | Period columns stacked in category colors; tap a color to isolate it | Apple Card | Aylar | Indirect | Low-medium |
| 6 | Touch the band's line: the big number becomes that period's | Robinhood, Monzo | Özet | Case study | Low |
| 7 | Sideways strip of coming payments | Rocket Money, Copilot | Özet, in place of the due-date box | Vendor only | Medium |
| 8 | Merchant monograms in category color | Logo-service fallback | İşlemler, lists | Vendor only | Low |
| 9 | "Gün gün": leave out installments and regular payments; print the difference | Copilot, Monzo requests | Aylar | Help text; user requests | Low |
| 10 | Two chosen periods compared side by side by category | Monzo requests | Aylar | Several user requests | Medium |
| 11 | Recap: jump to a card, guess-then-reveal, save card as image | Copilot, Monzo | Hikâye | One complaint; one user account | Medium |

Leave out: confetti and streak rewards, roast or comment texts, emoji-heavy styling, real merchant logos, red/amber spending dials, more chart types.

### Gaps
- No finance app was found among the 2025 and 2026 Apple Design Award winners, but the 2026 list seen was incomplete. — [Apple 2025](https://www.apple.com/newsroom/2025/06/apple-unveils-winners-and-finalists-of-the-2025-apple-design-awards/), [Apple 2026](https://www.apple.com/in/newsroom/2026/06/apple-reveals-winners-of-the-2026-apple-design-awards/)
- No sourced timings, easing curves, empty-state designs or haptic patterns for any listed app.
- The code confirms the band's line (`Spark`) reacts to neither touch nor finger movement and the "Aylar" columns are single-colored, so #5 and #6 are new. Whether merchant analysis already draws a per-period chart was not fully checked. A quick code search also found no swipe outside the recap, no slider, no vibration, no hide-amounts mode, no image export and no View Transitions; "Gün gün" already supports finger scrubbing.

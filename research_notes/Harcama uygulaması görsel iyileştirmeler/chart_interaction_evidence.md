# Interactive charts, animation and engagement on small screens: evidence applied to a personal spending app

**How far each source was read.** The session's network blocked most research hosts (washington.edu, arxiv.org, gatech.edu, nber.org, cesifo.org, design.google). Tags on each finding:
- **[R]** = I read the page itself (Apple HIG only).
- **[A]** = abstract, author text or official page text, as quoted by the search tool. Full paper not read, so details of method are unchecked.
- **[S]** = a secondary source reporting someone else's number. Weak.
- **[T]** = I tested the current app (copy of HEAD, synthetic data, headless Chromium with touch emulation, 360 px).
- **[C]** = read from the app's code.

## 1. Animation in data graphics: what helps, what hurts, how long?

### Takeaway
Animation helps when it shows how the *same* items move from one state to another, and small multiples beat it for actually comparing periods. It should never be the only carrier of information, and frequent interactions should have little or none.

### Cited Findings
- Heer & Robertson (InfoVis 2007), two controlled experiments on object tracking and estimating changing values: animated transitions "can significantly improve graphical perception". Preference order: staged animation > animation > static. [A] — [paper page](http://vis.stanford.edu/papers/animated-transitions)
- Same work: animation is only appropriate when start and end share a data dimension; otherwise use a static change or a cross-fade. [A] — [paper](https://vis.stanford.edu/files/2007-AnimatedTransitions-InfoVis.pdf)
- Robertson et al. (TVCG 2008), trend data: static depictions were significantly faster than animation for analysis and small multiples were more accurate; animation was rated more fun. [A; "fun" is S, course slides] — [paper page](https://www.microsoft.com/en-us/research/?p=145396), [slides](https://faculty.cc.gatech.edu/~stasko/7450/11s/Talks/animation.pdf)
- Phone replication: Brehmer, Lee, Isenberg & Choe (TVCG 2019/20), 96 crowdworkers on their own phones (45 small multiples, 51 animation), nine comparison tasks. Small multiples were consistently faster, with slightly lower confidence; accuracy was comparable in more than half the tasks and otherwise depended on the task. [A] — [arXiv](https://arxiv.org/abs/1907.03919), [author slides](https://mattbrehmer.ca/talks/mobiletrendvis/)
- Tversky, Morrison & Betrancourt (2002, review): where animation seemed better than static graphics, the animated version usually carried more information or added interactivity. Animations are often too fast or complex to take in; interactivity may fix this; animation may help for real-time reorientation in time and space. [A] — [paper](https://hci.stanford.edu/courses/cs448b/papers/Tversky_AnimationFacilitate_IJHCS02.pdf)
- NN/g: most UI animation should last 100–500 ms, depending on complexity and distance; simple feedback about 100 ms, larger changes 200–300 ms; the more often it is seen, the shorter and subtler. Expert guidance, not an experiment. [A] — [NN/g](https://www.nngroup.com/articles/animation-duration/)
- Apple HIG, Motion: "generally avoid adding motion to UI interactions that occur frequently"; "Let people cancel motion"; never the only way to communicate something important. [R] — [Apple](https://developer.apple.com/design/human-interface-guidelines/motion.md)
- Apple HIG, Charts: animating a change in marks or axes helps people notice it (unnoticed axis changes cause misreading), but also signal the change another way. [R] — [Apple](https://developer.apple.com/design/human-interface-guidelines/charts.md)
- Google Material 3 Expressive: vendor-reported 46 studies, 18,000+ participants; a key button was spotted up to 4x faster and older users matched younger ones in spotting key elements across 10 apps. The gains are attributed largely to size, color and placement, **not shown to come from motion**. A playlist redesign that dropped the familiar list looked "modern and exciting" but usability scores fell. [A, vendor] — [Google Design](https://design.google/library/expressive-material-design-google-research), [Fast Company](https://www.fastcompany.com/91333562/google-maximalist-new-material-design-kit)
- A related ACM paper reports an in-lab study with 48 participants and ten apps (time to first fixation and to tap). [A] — [ACM](https://dl.acm.org/doi/10.1145/3772318.3790373)

### Inferences
- Current motion is mostly the evidence-backed kind: donut angle tween, list rows sliding (FLIP, 300 ms), columns and treemap tiles gliding. Keep it. [C]
- Most chart transitions run 450 ms, near the top of the NN/g range, on something users do often (period ‹ ›). Shortening them to about 250–300 ms is a reasonable tweak; so is trimming the 700 ms line reveal and the 600 ms + 200 ms delay in the story bars. This is guidance-based, not a measured problem. [C]
- Do not add an auto-playing "watch your months change" animation. Small multiples already do that job better.
- Where the chart's scale changes between periods, the maximum should be visible in text, because the motion alone does not say the scale moved.

### Gaps
- Exact durations, sample size and error reductions in Heer & Robertson could not be read.
- No study found of animation in personal-finance charts specifically.

## 2. Touch interaction with charts on phones

### Takeaway
Best-supported pattern: the whole plot area is the touch target, dragging moves a vertical indicator, the value appears away from the finger, and nothing essential is hidden behind the interaction. The app has this in one chart only, and there the reading disappears when the finger lifts.

### Cited Findings
- Apple HIG: "Let people interact with the data when it makes sense, but don't require interaction to reveal critical information"; Stocks uses a draggable vertical indicator. [R] — [Apple](https://developer.apple.com/design/human-interface-guidelines/charts.md)
- Apple HIG: when marks are too small for a finger, expand the hit target to the entire plot area and let people scrub. Maximize plot width and keep axis labels short in compact spaces. [R] — [Apple](https://developer.apple.com/design/human-interface-guidelines/charts.md)
- Apple HIG: keep a chart simple and reveal detail gradually; keep the same colors, type and layout when a small chart opens into a large one; summarize the main message in text. [R] — [Apple](https://developer.apple.com/design/human-interface-guidelines/charting-data.md)
- Fingers hide what they touch, a documented problem that is worse on small displays. [A] — [Le et al.](https://www.medien.ifi.lmu.de/pubdb/publications/pub/le2016fingerplacement/le2016fingerplacement.pdf)
- Few people interact at all: about 15% clicked a prominent button in "a couple of" 2015 New York Times graphics. The author says the figure is often misread, that 15% "aren't nobody", but that crucial content must not need a click. News readers, not app users. [A] — [Aisch](https://www.vis4.net/blog/in-defense-of-interactive-graphics/)
- WCAG 2.2: targets at least 24×24 CSS px (AA, with a spacing exception), 44×44 at AAA; anything done by dragging needs a non-drag alternative (AA). [A] — [W3C target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html), [W3C new in 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/)
- Linked highlighting: in an eye-tracking study with 53 participants, selections made in one view helped cut through clutter in another. No comprehension gain is reported in the text available. [A] — [study](https://www.researchgate.net/publication/303744048_For_your_eyes_only_Evaluating_a_coordinated_and_multiple_views_tool_with_a_map_a_parallel_coordinated_plot_and_a_table_using_an_eye-tracking_approach)
- Haptics: the W3C implementation report (April 2026) lists vibration as not implemented in WebKit, so no iPhone browser. The `<input switch>` workaround depends on a Safari side effect. [A] — [W3C](https://w3c.github.io/vibration/reports/implementation.html), [caniuse](https://caniuse.com/vibration)

**Current app, tested and read:**
- [T] "Gün gün" line: touch and drag works and the numbers sit above the chart, clear of the finger. On lifting the finger the marker disappears and the numbers jump back to the period total (₺8.600 → ₺10.250).
- [T/C] The line above/below the total (`Spark`) has no tappable element; per-period amounts exist only as `title` tooltips, which do not show on touch.
- [T/C] "Kategori trendleri" bars are plain `<span>`s with `title` only, inside an `aria-hidden` block: a phone user cannot read any middle bar.
- [T] Calendar day cells are about 39×42 px at 360 px wide: fine.
- [C] The treemap already folds tiles too small to tap; column charts already use buttons.

### Inferences
- **Highest value, lowest risk:** (a) keep the last touched day in "Gün gün" until tapped again or tapped outside; (b) make the Özet line tappable/scrubbable, showing that period's amount and selecting it on release; (c) make trend bars readable by touch, reusing the tappable 6-period chart (`CatMini`).
- For (b), ‹ › already gives the non-drag alternative WCAG asks for. Horizontal dragging must leave vertical scrolling free, as "Gün gün" already does (`touch-action: pan-y`).
- Skip pinch-zoom and brush selection. A year is only about 12 points and a period about 30 days, and presets plus the date range already cover it. No supporting evidence was found.
- Skip haptics: absent on iPhone, so at most an Android extra.

### Gaps
- No controlled study found comparing tooltip placement, scrubbing versus tapping, or brush selection on phone charts.
- No NN/g, Datawrapper or Observable page found that directly settles tooltips on touch.
- Touch behavior was tested only in emulated Chromium, not on a real phone or in Safari.

## 3. Which feedback changes spending awareness or behavior, and what backfires?

### Takeaway
Best-supported elements: comparison with one's **own past spending**, goals with monitoring, and feedback covering both ordinary and exceptional purchases. The main risks are precise "you still have X left" figures late in a period, and drawing attention to broken streaks.

### Cited Findings
**Helps**
- Levi (JFQA, 2026), field experiment in an account-aggregation app: a consumption-framed figure shown **with a salient comparison to the user's own past spending** cut discretionary spending about 15% relative to the other treatments over eight months. The working paper reports it persisted eight more months after removal. Sample about 3,100 is [S]. [A] — [paper](https://jfqa.org/wp-content/uploads/2025/10/24988_Personal_Financial_Info.pdf), [Cambridge](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/personal-financial-information-presentation-and-consumer-spending/FB3B05430DC8FFCEC2707C4161E83086)
- Levi & Benartzi (Journal of Finance, 2026): moving from PC-only to mobile access reduced discretionary spending. Identified from staggered app release, not randomized. 11.6% (about $430/month) is a **working-paper** figure, not confirmed in the final version. [A] — [Wiley](https://onlinelibrary.wiley.com/doi/10.1111/jofi.70087), [working paper](https://www.hhs.se/globalassets/swedish-house-of-finance/conference/annual-conference-2020/ma1.pdf)
- Huebner, Fleisch & Ilic (2020), Swiss credit-card field experiment: feedback on ordinary **and** exceptional purchases together reduced spending; feedback on either alone did not. "1,000+ users" and "13.1% less than control" are [S]. [A] — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0747563220302569), [author PDF](https://cocoa.ethz.ch/downloads/2020/08/2376_Walter%20Paper%20-%20Published%20Version.pdf)
- Gargano & Rossi (Journal of Finance, 2024): app users randomly given goal setting saved at a higher rate, without saving less elsewhere; those least inclined to save benefited. The authors point to monitoring as a mechanism. [A] — [Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.13339)
- Lukas & Howard (JCR, 2023): budgets are "wildly optimistic" and compliance is weak, yet spending was still lower six months later. [A] — [St Andrews](https://research-portal.st-andrews.ac.uk/en/publications/the-influence-of-budgets-on-consumer-spending/), [JCR](https://academic.oup.com/jcr/article/49/5/697/6603733)
- Howard, Hardisty, Sussman & Lukas (JMR, 2022), ten studies, N = 6,044: people underpredict spending because they think of typical expenses; prompting them to think of atypical ones corrected it. Tested for one-week predictions; effect on spending not measured. [A] — [SAGE](https://journals.sagepub.com/doi/full/10.1177/00222437211068025)
- D'Acunto, Rossi & Weber: people spending more than peers cut spending by $237/month; cuts were about three times the size of increases. Mostly quasi-experimental. **Needs other people's data, so it does not fit an offline app.** [A] — [CESifo](https://www.cesifo.org/DocDL/cesifo1_wp7533.pdf)

**Backfires**
- Pocheptsova Ghosh & Huang (2022 report; three field studies, two lab): access to budget information can *increase* spending toward the end of the budget period, because people feel certain about what is left. They suggest a range rather than a precise figure. **Working paper**; a circulating "26–33%" is [S]. It pulls against the positive budget result above. [A] — [report](https://cepr.org/system/files/2022-08/Dynamic%20Budget%20Monitoring%20-%20When%20Access%20to%20Budget%20Feedback%20Leads%20to%20Increase%20in%20Spending%20-%20Anastasiya%20Pocheptsova%20Ghosh%20&%20Liang%20Huang.pdf), [summary](https://www.behavioraleconomics.com/the-budgeting-app-trap-when-spending-information-backfires/)
- Ostrich effect, Olafsson & Pagel (Icelandic app data): people log in more after being paid and when balances are higher, and not more when overdrafts are large. [A] — [NBER](https://www.nber.org/papers/w23945)
- Silverman & Barasch (JCR, 2023), seven studies: highlighting a broken streak lowers later engagement whatever the actual behavior; in one experiment 66% (intact) versus 58% (broken) continued. Worse when people blame themselves, milder when the streak can be repaired. [A] — [paper](https://udspace.udel.edu/items/42ce576b-8e1f-429a-8541-e29e48dbcfbb)
- Epstein et al. (CHI 2016), 193 surveyed and 12 interviewed ex-trackers (activity, finances, location): some stop because they learned enough or met a goal, others because tracking felt burdensome, not useful or guilt-producing. [A/S] — [paper](https://depstein.net/assets/pubs/depstein_chi16c.pdf)

**Understanding rather than behavior**
- Kim, Reinecke & Hullman (CHI 2017), controlled experiment: predicting data before seeing it improves recall and comprehension. A 2018 follow-up on uncertainty had only partial support and no transfer. Not tested on personal finance. [A] — [CHI 2017](https://idl.cs.washington.edu/files/2017-ExplainingTheGap-CHI.pdf), [2018](https://idl.cs.washington.edu/files/2018-ImaginingReplications-InfoVis.pdf)

### Inferences
- "Compared with my own past" is the strongest theme and the app's natural strength (▲/▼ badges, previous-period line). What is missing is **one view answering "why is this period different?"**
- **The single new chart I would add:** a sorted difference chart, one horizontal bar per category, right = more and left = less than the previous period, with the total difference as the headline and a tap opening the category. Bars from a shared zero line are easier to read than a waterfall and fit a phone. The choice of form is my inference; the comparison principle is what the evidence supports.
- Cheap refinement backed by Huebner et al.: label how much of the difference comes from unusually large purchases versus everyday ones. The app already detects unusual purchases.
- The app's data is old by the time it is read (statements), so effects from live-tracking apps will probably be smaller here. Do not promise savings.
- The "card limit" in the monthly saving target is close to the "precise amount left" pattern. For a month still in progress, a rounded "yaklaşık" figure is the cautious choice.
- "6 ayın 4'ü tuttu" is a tally, not a consecutive streak, so a miss does not reset it. Keep it, and do not turn it into a flame, chain, badge or "streak lost" message.
- Optional delight: one skippable "guess first" card in the story ("Bu dönem market sizce ne kadardı?" then the real bar beside the guess). Show the gap without a verdict.

### Gaps
- No direct evidence found for what-if simulators, per-category limits as a visual, or forecast lines changing spending.
- No study found that isolates a visual design (ring, bar, line); studies test information, not chart form.
- No Turkish-user evidence found.

## 4. Accessibility of interactive charts

### Takeaway
The basics are good. The gap is that several values can be reached by mouse only, and the one scrubbable chart presents itself to screen readers as a picture.

### Cited Findings
- Chartability (Elavsky, Bennett & Moritz, EuroVis 2022): 50 tests, 14 critical, covering visual, motor, vestibular, neurological and cognitive access. [A] — [paper](https://diglib.eg.org/handle/10.1111/cgf14522), [EU guide](https://data.europa.eu/apps/data-visualisation-guide/intermediate-accessibility-audit-with-chartability)
- That guide: whatever the mouse can do, the keyboard must do; focus should match hover; chart keys must not override screen-reader keys; interactions need to be announced; a table is an acceptable fallback. [A, secondary summary] — [EU guide](https://data.europa.eu/apps/data-visualisation-guide/intermediate-accessibility-audit-with-chartability)
- Zong et al. (EuroVis 2022), 13 blind and visually impaired readers: hierarchical structure and stepping through data were useful, and statistics and trends matter much more than listing how the chart is drawn. Small sample. [A] — [paper](https://vis.csail.mit.edu/pubs/rich-screen-reader-vis-experiences/)
- Apple HIG: label values with context ("June 6", not "6/6"), avoid subjective words, never rely on color alone, separate adjacent colored areas. [R] — [Apple](https://developer.apple.com/design/human-interface-guidelines/charts.md)

### Inferences
- [T/C] "Gün gün" moves with arrow keys but has `role="img"`, so assistive technology has no reason to announce the changing value. `role="slider"` with `aria-valuetext` ("5 Ağustos, ₺8.600") is the natural fit. Not tested with a real screen reader.
- [C] Trend bars are hidden from assistive technology; only last, average and total are exposed. Making them buttons solves touch, keyboard and screen reader together.
- [C] Reduced motion is already respected throughout; any new motion must follow the same rule.
- In a difference chart, direction must also be shown by side, sign and words. The project's rule that spending more is not red already supports this.

### Gaps
- No VoiceOver or TalkBack testing done.

## 5. Which chart types do lay users read best and worst?

### Takeaway
Bars and lines are the safe default. Donut and treemap are fine for "what are the big parts?" but poor for exact comparison. Evidence on lay understanding of Sankey, waterfall and bubble charts is thin or missing.

### Cited Findings
| Chart | Evidence | Strength |
|---|---|---|
| Bars / lines | Apple: prefer common types because people already know them [R] ([HIG](https://developer.apple.com/design/human-interface-guidelines/charting-data.md)); NN/g: length and position are read fastest, angle and area poorly [A] ([NN/g](https://www.nngroup.com/articles/dashboards-preattentive/)) | Strong |
| Donut | As accurate as a pie; angle is the least important cue, so a ring loses little [A] ([Skau & Kosara 2016](https://onlinelibrary.wiley.com/doi/abs/10.1111/cgf.12888)) | Good, for shares only |
| Treemap | Bars somewhat more accurate at low density, but degrade faster as items increase; very elongated rectangles hurt [A] ([2010 study](https://idl.cs.washington.edu/files/2010-Treemaps-InfoVis.pdf)); wrapped bars beat treemaps on all three tasks [A] ([2017 study](https://graphicsinterface.org/wp-content/uploads/gi2017-6.pdf)) | Good |
| Sankey | 85% mean accuracy with college students, better than a raw table [A] ([study](https://shcarton.github.io/assets/pdf/Carton%20et%20al.%20-%202015%20-%20Audience%20Analysis%20for%20Competing%20Memes%20in%20Social%20Me.pdf)); fewer errors than chord, strongly preferred, N = 51 [A] ([CHI 2023](https://dl.acm.org/doi/fullHtml/10.1145/3544548.3581119)) | Moderate; never tested against bars |
| Calendar heat map | A phone study of energy data found the heat map least favored and bars best liked, with lines ahead on analysis questions [A] ([arXiv](https://arxiv.org/pdf/2010.04274)) | Weak to moderate; not a calendar layout |
| Waterfall | Datawrapper: on mobile with long labels, five columns can already be too many; use a vertical layout [A] ([guide](https://www.datawrapper.de/blog/waterfall-charts-guide)) | Expert advice only |
| Radial vs linear time | On phones, performance was similar for observed/average range comparisons [A] ([Brehmer et al. 2019](https://www.microsoft.com/en-us/research/publication/visualizing-ranges-over-time-on-mobile-phones-a-task-based-crowdsourced-evaluation/)) | Good, narrow |

- Apple: if a chart is novel, teach it, for example by introducing its parts one at a time. [R] — [HIG](https://developer.apple.com/design/human-interface-guidelines/charting-data.md)

### Inferences
- Keep bars as the default Özet view; donut and treemap are good optional views because amounts are written out.
- The money flow is defensible as it is: few nodes, amounts written on both sides. Do not add levels to it.
- Do not add bubbles, beeswarm, radial charts or a waterfall. The app already has about ten chart forms, and each new one has a learning cost.
- The heat map's strength is patterns, not amounts. Its tap-to-list day view already covers the weakness.

### Gaps
- No percent-correct comparison of these chart types among lay users on spending data was found.
- Nothing usable found on bubbles, beeswarm or slope charts.

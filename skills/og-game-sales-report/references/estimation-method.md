# Estimation method

The comparison set, the three estimation methods, the synthesis range, the platform split and the revenue view that `og-game-sales-report` applies in workflow step 3. The Szacunek and Gry porównawcze tabs of the template implement it; row numbers below refer to the Szacunek tab.

Contents: 0. Preconditions and fallbacks · 1. Comparison games · 2. Review counts · 3. Methods A, B, C · 4. Synthesis · 5. Platform split · 6. Revenue and budget · 7. Cross-checks · 8. Pitfalls

## 0. Preconditions and fallbacks

The method needs a paid game on Steam with a few hundred purchaser reviews. Check this before collecting data, tell the user which path applies, and blank the rows and chart blocks the path cannot fill. The Executive summary keeps every tile and shows the empty states from [workbook.md](workbook.md) („Executive summary: one layout for every report”); never show a zero.

| Situation | What changes |
| --- | --- |
| PC only (not on consoles) | Leave rows 10–13, 24–25 and the console cross-check rows 57–59 blank (the console tiles then read „bez szacunku”, with „Nie wydano” in row 25), and keep B35 = „tak” when the comparison games' sales are also PC-only or global sales of PC-only games. |
| No external PS5 estimate | Leave B10 empty, so PS5 and Xbox stay blank, and set B35 to „nie” (method B is global, method A then covers PC only, so they must not be averaged). Either report PC only and say so (B9 „Tylko PC: konsole bez szacunku”, consoles „Wydano … – brak danych do szacunku” in row 25), or enter a PS5/Steam ratio from comparison games with a known platform split, labelled „Założenie analityka”, replace C24:E24 with Steam × ratio and set B35 to „tak”. |
| Not on PlayStation or not on Xbox | Clear that platform's row in method A (its tile then reads „bez szacunku”, with „Nie wydano” in row 25); adjust the „ok. 2 × Steam” sanity check. Without PlayStation, Xbox cannot come from PS5: replace C25:E25 with Steam × an Xbox/Steam ratio labelled „Założenie analityka” (from comparison games with a known split) and set B35 by hand. |
| Not on Steam, or console only | Methods A and B do not apply. Report the external estimates, publisher statements and store-rating calibrations (section 7) as a range of independent sources. State that no review-based estimate exists. |
| Free-to-play | Copies are not meaningful. Report players and revenue signals, and drop the sales tiles and the budget coverage. |
| Early access | Align every game in chart 5 to the same milestone (early-access start or 1.0); column D can hold the second curve. Count reviews and sales from the early-access start and say so; the store page shows only the 1.0 date, so take the early-access start from SteamDB or the publisher. Use it for `steamcharts.py --launch` and Gry porównawcze column D, and add the 1.0 curve as an extra series in chart 5. Pick comparison games that also went through early access. |
| Launched less than ~6 months ago | Report a status to date, not a long-run result, and say so in the verdict. Compare with the predecessor and comparison games at the same age (reviews and players N weeks after launch, from `steam_reviews.py --at`), not with their lifetime totals; for an early-access game give both alignments, from the early-access start and from 1.0. Multipliers fitted on long-run totals are uncertain this early („Założenie analityka”), so widen the range: set D40 to the largest of method A high, method B, the highest single-game multiplier (D32) and the highest independent model ÷ Steam's share, and say so in F40. Check for events that inflate reviews in the first weeks (Steam Awards nominations in late November, sales, giveaways). |
| Official sales figure for the target game itself | Anchor on it: see section 3, variant A-anchor. The target game never enters the method-B median (that would count its own figure twice). |
| Only store ratings for consoles | Show consoles as a scenario outside the sum: store ratings × copies per rating from at least 2 comparison pairs on the same store, market and similar date, labelled „Założenie analityka”. Blank B10 and C38 (ratings are not copies), set B35 by hand and call the total „PC” or name the platforms it covers. |
| Other consoles (PS4, Xbox One, Switch) | Keep the four dashboard tiles; count PS4 with PlayStation and Xbox One with Xbox, and put Switch or mobile in the cross-check rows and in Executive summary B26. One row per platform family. When the store shows no ratings (eShop), say the platform is unknown, never zero. |
| Fewer than 3 comparison games with official sales | Show method B but call it indicative (row 33 counts the games). With one game, B35 turns „nie” and the range uses method A alone. |
| No predecessor, subscription or budget | Blank the predecessor columns in the chart blocks, the Abonament tab's rows, and rows 17–18 and 46–48; the budget tiles then show „brak danych”. `xlsx_cells.py` blanks cells; deleting a tab, row or tile is the Drive operator's job after the upload. |

## 1. Comparison games

- Keep the studio's own earlier games, lined up by release date. Also keep games of the same or a related genre released within the last few years that have official sales figures. The window is „Założenie analityka”; ~3 years is a sensible default.
- Flag licensed mega-hits and breakout successes far above the genre norm as outliers, and keep them out of medians.
- Remove games of a clearly different genre or business model (co-op shooters, tower defense, live service), even if they are popular.
- Use one row per game. Sales, subscription players and the platform split sit in separate columns; never put one game on two rows. Rows 5–8 hold the studio's games and the predecessor, and rows 9 onwards the comparison games. Charts 1–2 read these rows.
- Record every figure with its date and definition: copies sold, units sold-in (shipped to retail), players (incl. subscription), or owners modelled by a service.
- The sales median (column H = „tak”) takes only games whose figure is a long-run total, not a "first days" milestone. „Założenie analityka”: about 1.5 years or more after launch. The players median (column I) takes only games that were in the subscription from launch.

## 2. Review counts

- Use **Steam purchaser** reviews for every multiplier, for the target game and every comparison game. „All” reviews include key activations and differ from purchaser reviews by 5–50% between games, which skews medians. The public sources for the multiplier define it on all reviews (see section 3), so on purchaser reviews the equivalent multiplier is higher by roughly All ÷ purchasers (often 5–20%). Say so in the Szacunek tab next to the multiplier, and keep the definition the same everywhere. `scripts/steam_reviews.py` prints both counts.
- For a past date, run `scripts/steam_reviews.py --at YYYY-MM-DD APPID`. It takes the review histogram up to the end of that day and rescales it to today's purchaser count, because the histogram total matches neither „All” nor „Steam purchasers”. Use `purchasers_mid`, and write the lower and upper bounds and the ratio into the source column (Gry porównawcze AB).
- Take comparison games' counts on the date of their sales announcement.
- Take the target game's count on the date of any external platform estimate (row 11).

## 3. Methods

**A: Boxleiter plus platform ratios.** Steam copies = purchaser reviews × multiplier, with low / base / high = ×20 / ×30 / ×50.
- Public basis: for games released from 2020, "around 30x reviews" and typically "20-55x". Older and cheaper games run higher, pricier games lower. Source: VG Insights, 2021, https://gamedeveloper.com/business/how-to-estimate-steam-video-game-sales-in-2021-, sections „Latest view” and „Practical sales estimation”.
- A 2023 test set had a median of about 35, and only ~43% of estimates landed within 30% of the truth. Source: Gamalytic, https://gamalytic.com/blog/how-to-accurately-estimate-steam-sales, section „Review multiples”.
- Using ×30 for newer releases and ×50 as the high variant is „Założenie analityka”.
- Then add other PC stores, PS5 and Xbox with section 5.

**A-anchor: official figure plus growth.** When the publisher announced the target game's own sales on a platform, that figure beats any multiplier. Steam (or PC) copies = official figure + (purchaser reviews today − purchaser reviews on the announcement date, from `steam_reviews.py --at`) × multiplier. Use the game's own copies-per-review at the announcement as the base multiplier and the public ×20–×55 band for low and high. Write it in C22:E22, put the official figure and the dated review count in the cross-check rows with their sources, and relabel B22. The announcement is a floor for that platform only.
  - **All-platform official figure.** Split it before growing it: remove early-access sales (PC only, from the early-access review share; „Założenie analityka” when no figure exists), split the rest by the console share the publisher gave for that period (quote its scope), then grow each platform with its own signal (Steam reviews for PC, the console share for consoles).
  - With an official figure, C38 holds the latest official floor instead of the sum of external estimates; „X+” is the floor, and the next round number may serve as an upper variant labelled „Założenie analityka”.
  - An undated official figure (case-study pages, press kits) gets a date from counters printed next to it (reviews, wishlists, followers) matched against the review histogram; say how it was dated.

**B: comparison-game median.**
- For each median game, divide global copies by its purchaser reviews on the announcement date. The target game is never in the median. All-platform copies per Steam review run high for a PC-heavy target and low for a console-heavy one: prefer median games with a similar PC share, or compare Steam-only copies per review, and set B35 to „nie” when the platform mix differs widely. A predecessor calibrates either method A (as the base multiplier) or method B (as a median game), never both; otherwise the two methods repeat one data point and the report must say they are not independent.
- Target copies = the target's purchaser reviews × the median.
- Rows 31–32 show the lowest and highest single-game multiplier, and row 33 the number of games. Both read the column H flags, so changing the set updates them.
- Report this spread. A leave-one-out median hides it.

**C: players (scenario only).** Divide players including subscription by reviews, and take the median over games in the subscription from launch. The spread is usually ~10×, so present C as an order of magnitude. Prefer a direct measurement of the target game's players (row 60) and show C next to it.

## 4. Synthesis: one range for the whole report

- Method B must have the same platform scope as method A before they are averaged. Record each median game's sales scope (Steam / PC / all platforms) in Gry porównawcze. When the median games report Steam-only sales, set E30 to „Steam”; C35 then converts B to all platforms with method A's ratio (D30 × D26 ÷ D22).
- B35 decides whether method B enters the range. It turns „nie” when B rests on one game or when method A has no console figures; overwrite it when the platform coverage differs. C35 carries B only when B35 = „tak”.
- Lower bound (D38) = the smallest of three values:
  - the sum of external estimates (C38: Steam units from a data service + the external PS5 estimate on its own date). It covers only those two platforms and an older PS5 date, which F38 must say;
  - method A low;
  - method B (C35).
- Central value (D39) = the average of method A base and C35, i.e. method A alone when B35 = „nie”.
- Upper bound (D40) = the larger of method A high and C35.
- These rules keep lower ≤ central ≤ upper. Run `scripts/check_formulas.py --order` to confirm it.
- The lower bound is not a guaranteed minimum, because every part is a model. Say so in F38 and never call it „co najmniej”.
- Mention estimates outside the range (the single-game spread, unverified claims) in F40 and in the limitations, not in the range itself.
- Every dashboard, conclusion and chart reads D38:D40. Write the headline as "about X (range L–U)".
- Prose cells with numbers (Executive summary B4, B9, B30 and Wnioski B5, B21, N21) are typed text. Rewrite them after the last change to D38:D40, then search all tabs for the previous values.

## 5. Platform split

- **Other PC channels** = Steam × (1 − s) / s, where s is the share of PC licences bought directly on Steam (B9). Steam keys sold in other shops count as „other channels” (they show up as the gap between „All” and purchaser reviews); do not confuse s with Steam's share of PC revenue. „Założenie analityka”: Steam is usually the large majority of PC sales. Lower s when the game is also sold in a platform holder's own PC store.
- **PS5** = external PS5 estimate × (purchaser reviews today ÷ purchaser reviews on the estimate's date), in B10 × B12, for the base and high variants; the low variant keeps the estimate as published (C24 = B10).
  - This does not depend on the Boxleiter multiplier, so the platform tile shows a range from the published to the scaled figure.
  - The scaling assumes PS5 sales grow like Steam reviews („Założenie analityka”).
  - Check the result against the PS Store rating calibration (row 58).
- **Xbox** = PS5 ÷ r, with r ≈ 2–3 (B13). „Założenie analityka” for multi-platform releases; a subscription day-one release pushes Xbox purchases lower. Check against the Xbox Store rating calibration, and keep the assumption if the calibration range is too wide.
- **Cross-buy programs** (one purchase valid on console and PC): count the licence once and say where. With Xbox Play Anywhere, count Microsoft Store PC purchases in the Xbox row, not in „other PC channels”.
- Platform tiles and the pie chart show the central value split by method A's platform shares, so they add up to the headline; their low–high lines quote method A's own range.
- **Sanity check**: a multi-platform total of roughly 2 × Steam („Założenie analityka”) fits console-heavy releases; PC-heavy games and long early-access runs sit much closer to 1.2–1.5 × Steam. Tie the check to a known or assumed console share and report the actual ratio in F26.
- On dashboards, show platform figures rounded, each with its low–high range.

## 6. Revenue and budget

- **List price variant**: gross = central copies × list price, and net = gross × 55% (B16).
  - „Założenie analityka”: the share left after regional pricing, discounts, refunds, fraud and the platform's 30% cut. The platform handles VAT.
- **Average price variant**: average gross price per copy = a data service's gross revenue ÷ its units from the same model (B15 = C53/C52), and net = gross × 65% (B19). Check that net revenue does not exceed the model's own gross revenue scaled to all platforms; for old, heavily discounted games the list-price variant often does, so present it as an upper scenario only.
  - The average price already contains discounts and regional pricing. Only the platform cut and refunds remain, so applying 55% would deduct discounts twice. Use about 60% when the service's gross includes VAT („Założenie analityka”).
- **Budget**: the official or reported budget goes into row 17 with its source. Without one, estimate it in rows 67–70; every input is „Założenie analityka” with its basis and a low–high range in column C, and the dashboard says „szacunek”.
  - Team (row 67): the average over the whole production, from studio statements, LinkedIn headcount and credits (MobyGames). The ramp-up is already in the average; do not shorten the years for it as well.
  - Years (row 68): calendar years from the start of real team work to 1.0, early access included. Take the start from the studio's own posts and retrospectives (first demo, team growth), not from the announcement. When sources disagree, the studio's own statement wins and the other figure becomes the low or high variant.
  - Cost per person-year (row 69): the industry's gross pay in the studio's country × employer costs × office overhead (about 20–25%, „Założenie analityka”), in USD at the average rate for the production years. Public pay sources: Poland – Bulldogjob report, GUS; EU – national statistics office and Eurostat labour costs; UK – ONS ASHE (software developers); US – BLS OES (software developers). Name the year and the exchange-rate source.
  - Marketing (row 70): a share of production; higher with an external publisher and a large campaign, lower for a self-published niche game.
  - Give the budget range from the low and high inputs (or ±30% when the inputs have no ranges) in J9.
- **Budget coverage**: call net ÷ budget „pokrycie założonego budżetu” or „zwrot budżetu”, never ROI; row 76 gives profit or loss in USD.
  - The return on the dashboard uses row 74 (average-price variant when it exists). Give its range in N9 from a 60–65% net share and the budget range; the list-price variant is an upper scenario only when its net per copy stays below the average gross price.
  - Show a scenario from any unverified claim (row 47).
  - Break-even copies = budget ÷ (price × net share), for both variants.
  - Exclude DLC and subscription value, and say so.

## 7. Cross-checks

- Data services that also model from Steam reviews (Raijin and similar) are a **second multiplier**, not an independent confirmation. Label them so.
- Independent checks include analyst platform estimates, store-rating calibrations, owner models not based on reviews (PlayTracker), retail chart positions and the publisher's statements.
- Show the gap between Boxleiter base and the second multiplier (row 64). „Założenie analityka”: a gap within the method's own error (about 10–20%) does not change the conclusion; a larger gap goes into the limitations.

## 8. Pitfalls found in practice

- Mixing „All” and purchaser reviews across games moved the median by ~30%.
- Dividing sales from 2024–2026 by today's reviews understates the multiplier. Use announcement-date counts.
- Raw histogram counts are not purchaser counts: one comparison game showed more "purchaser" reviews on a past date than it has today. Use the rescaled `--at` output.
- Scaling PS5 with the Boxleiter multiplier inflated the upper bound by ~20%. PS5 follows its own estimate (section 5).
- A "1 million sold in 2 days" milestone is not comparable to a two-year total. Leave it out of medians and charts, or label the horizon.
- A predecessor's sold-in figure is not copies sold to players; say "sold-in".
- Crowdfunding backers often got the PC game as a reward: they own keys without buying on Steam. Count backers and the reward tiers, and lower B9 accordingly.
- A target launched in a subscription sells fewer copies per review than median games sold only at full price, so method B can run high. Say so in F30 when the median games were not in a subscription.
- An executive's earnings-call comment on a whole segment does not name the game. Use it as context only.
- A journalist's summary is not a quote; attribute it to the outlet.
- Single Google Trends phrases distort comparisons, because one-word titles catch everything. Use topics, and never abbreviations. A topic returns 0 for months without data: leave those cells blank, never plot them as zero.
- Steam Awards nominations (late November) and big sales can produce a burst of short positive reviews; check the histogram week by week before reading a trend.
- Reception can change years after launch (ports, updates). Check `steam_reviews.py --split DATE` around major events and report the before/after % positive.
- Metacritic User Scores rest on small samples. Prefer Steam reviews as the main player signal.

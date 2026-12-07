# Data collection: toolkit and research briefs

What to collect, from where, and the three parallel research briefs `og-game-sales-report` starts in workflow step 2.

## Toolkit

Core tools — the Narzędzia tab lists each with the concrete result it produced:

| Tool | Collect |
| --- | --- |
| Steam store page | release date, price, editions, „About This Game” promises (3–5 USPs with quotes) |
| Trailer (official channel) | launch trailer views and likes on the reading date, message in 2–3 sentences; same for 1–2 comparison games |
| Gameplay (independent long review or video) | 2–3 observations: does play deliver the promise? |
| Steam reviews | counts for „All” and „Steam purchasers”, % positive, last 30 days; histogram for counts on past dates (`scripts/steam_reviews.py`) |
| Metacritic | Metascore and User Score per platform with counts; the predecessor and a comparison game on the same platform |
| SteamDB | followers, all-time peak, „Owner estimations” panel (VG Insights, Gamalytic, PlayTracker), price history |
| PlayStation Store, Xbox/Microsoft Store | star rating and number of ratings for the game and for comparison games with known sales |
| Review-to-sales multiplier | see estimation-method.md |
| Comparison games | sales announcements with date and definition (sold / sold-in / players) |
| Platform split and net-revenue heuristics | see estimation-method.md |
| Publisher financials | earnings releases and call transcripts, 10-K/10-Q (SEC EDGAR full-text search); quote exactly and note whether the game is named |
| Leaks | court or regulator documents (e.g. subscription deal values) |
| Press | interviews and reporting; who said what, first-hand or reported |
| Awards | nominations and wins |
| Paid market-intelligence services | usually unavailable; state the free substitute used (SteamDB panel, Raijin, Sensor Tower/VGI public posts, analyst newsletters) |

Additional tools that proved useful: Raijin (Steam units and gross revenue → average price per copy), SteamCharts (monthly averages, `scripts/steamcharts.py`), OpenCritic, Google Trends (topics), Streams Charts and SullyGnome (Twitch), Circana and GSD public charts, Wayback Machine.

## Research briefs

Start D, B and C at once and A when D has returned the announcement dates (see [agents.md](agents.md)). Each writes `<scratch>/research/<name>/<name>.json` (records: category, game, metric, value, unit, read_date, url, place, quote, notes) and `<name>.md`, and saves raw pages to `raw/`.

**D — comparison games (wave 1).** Candidates of the same or a related genre from the last few years plus the studio's own games; for each, official sales announcements with exact date, figure, definition (sold / sold-in / players / owners), primary link and place; subscription status at launch; outliers and different-genre games with the reason to exclude them. Read each candidate's Steam news (ISteamNews/GetNewsForApp or the store's news hub): developers often announce sales milestones only there. Record whether a figure covers Steam, PC or all platforms. Besides the JSON, write a summary CSV (game, appid, figure, date, definition, url, recommendation: median / chart only / exclude, reason).

**A — Steam, SteamDB, stores (wave 2).** SteamDB followers, peak and owner-estimation panel; rescaled purchaser review counts (`scripts/steam_reviews.py --at`) on D's announcement dates and on the date of any external platform estimate; PS Store and Xbox Store ratings for the game and the comparison games, with a calibration (global copies ÷ store ratings × assumed platform share) as a range; subscription player figures (e.g. Sensor Tower posts) with exact definitions; same-date sales + players pairs for subscription games; price history, average price per copy, premium editions and early access.

**B — reception, finance, press, promise.** Count crowdfunding backers and whether the game was a reward (free keys). Always search the publisher's and studio's own sites (case studies, press kit, portfolio, investor pages) and crowdfunding updates (Kickstarter, Gamefound); they often hold the newest official sales figure. Also read the press releases and Steam posts for the studio's later games: the „from the creators of…” line often gives the earlier game's sales. Verify every quote and its attribution (reported by a journalist vs said by the executive); exact earnings-call wording and whether it names the game; predecessor sales with the definition (sold vs sold-in) and date; budget claims and their basis; launch window (major releases ±3 weeks); price changes before launch; controversy check: review histogram, "review bomb" coverage, phrase the result as evidence found / not found; Metascore by platform for predecessor and comparison game; store-page USPs, trailer views, one gameplay review.

**C — interest and engagement.** Google Trends with topic entities (type „Video game”) for the game, its predecessor and a comparison game in one query, 2019 (or predecessor launch) to today, monthly; a check with aggregated title phrases joined by „+” (variants of the full title, the predecessor phrase excluding the sequel number); never abbreviations, which collide with other titles. Also weekly launch windows on a common scale, Twitch peaks and hours, and the query URLs.

Sources that often block automated reading: SteamDB, Google Trends (HTTP 429), PlayStation Store, X and LinkedIn. Without Trends, chart 8 on Diagramy becomes a timeline of official sales announcements (rename its block and title), while the Executive summary Trends tile shows „brak danych” and its mini chart is deleted. Ask a browser-capable agent, use an archive copy, or record the value as unavailable.

When the user points to earlier reports or research folders, reuse their sourced facts about shared comparison games with the original reading dates, and re-check anything that becomes a headline number.

When results arrive, read the summary, then open the JSON for exact values and places. Re-verify anything that will become a headline number.

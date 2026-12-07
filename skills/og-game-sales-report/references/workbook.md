# Workbook: tabs, filling the template, dashboards and chart data

How `og-game-sales-report` fills [../assets/sales-report-template.xlsx](../assets/sales-report-template.xlsx) in workflow step 4. The finished example is [../assets/example-the-outer-worlds-2.xlsx](../assets/example-the-outer-worlds-2.xlsx); open it whenever a tab's intent is unclear.

## Tabs, in this order

| Tab | Holds |
| --- | --- |
| Executive summary | fixed-layout dashboard (see „Executive summary: one layout for every report”) |
| Wnioski | scorecard: the 2–3 sentence answer, 8 area cards with status (mocna strona / neutralnie / słabo), data limitations, confidence |
| Diagramy | one data block per native chart; each block: title row, „Ustawienia:” row with the chart spec, header, data, source column |
| Szacunek | assumptions with sources, methods A/B/C, „Synteza” range, revenue and budget coverage, cross-checks |
| Ocena | every collected parameter: category, parameter, tool, platform, value, unit, read date, link, place on page, comment; sections 1–9 incl. controversies |
| Gry porównawcze | one row per comparison game (columns A–AH), multipliers and medians as formulas |
| Abonament | subscription context (owner, deals, cannibalisation); for a game added to a subscription after launch, list the periods per platform and that subscribers still buy; without a subscription rename it „Właściciel” and keep the owner and publishing-model section, or blank it |
| Narzędzia | A: core tools with the concrete result each gave; B: additional tools actually used (delete the template's suggestions you did not use; keep the counter in row 38 outside its own range when adding rows); counters |

## Filling the template

Edit the .xlsx with [../scripts/xlsx_cells.py](../scripts/xlsx_cells.py), not with openpyxl: openpyxl drops the native charts and turns empty chart titles into "None" when it saves.

- `xlsx_cells.py dump BOOK.xlsx [TAB]` lists cells; `set BOOK.xlsx edits.json` writes values and formulas while keeping styles and charts; `charts` lists each chart's tab, anchor, title, axis limits and ranges; `chart-set` changes titles and axis limits; `rename` renames a tab when nothing references it.
- Keep the edits in JSON files in the scratch folder, so a rebuild is one command and a reviewer can read what changed.
- Source notes describe the data, not the tool: write „histogram Steam do DD.MM.RRRR przeskalowany do zakupów Steam: dolna–górna, środek, przelicznik”, never a script name.
- Placeholders: `[Gra]`, `[Poprzednia część]`, `[Gra porównawcza]`, `[Studio]`, `[…]`. Replace all of them; search the workbook for `[` before publishing.
- Blue cells are inputs, green are formulas, red are unverified. Never overwrite a formula with a typed number; change the input it reads.
- Gry porównawcze: rows 5–8 hold the studio's games and the predecessor, rows 9–23 the comparison games; Diagramy charts 1–2 read rows 5–12. Set column H/I flags („tak”) instead of editing formulas: the median, the single-game spread (Szacunek rows 31–33) and the count follow the flags. If you move a game to another row, update the Diagramy formulas that name it. Keep column D a real date with format `yyyy.mm`.
- Szacunek: default assumptions (×20/×30/×50, Steam share 90%, PS5:Xbox, 55% and 65%) stay unless evidence says otherwise; B35 decides whether method B enters the range; inputs for the target game are blank. Rows 52–63 are the cross-check sources: replace the bracketed names, links and comments.
- Ocena: clear sections the game does not need rather than leaving „Do uzupełnienia” rows; add rows for any new parameter.
- Dates as real dates formatted `yyyy.mm` (never decimal years). Big-number tiles use number formats such as `0.0" mln kopii"`, `0.00"×"`, so values stay numeric.
- After every rebuild run `check_formulas.py report.xlsx --order "'Szacunek'!D38" "'Szacunek'!D39" "'Szacunek'!D40" --placeholders --notes --layout assets/sales-report-template.xlsx --forbid <previous game's names> <off-limits terms>`; `--notes` catches working notes such as „operator Drive usuwa…” left in cells. It re-evaluates every formula without cached values, checks lower ≤ central ≤ upper, and finds leftover placeholders and names in cells, tab names, chart titles, alt text and leftover shared strings. The terms are the previous game's names plus any names the user put off-limits; the skill ships no list of them. A bracket inside a quoted source (for example „[redacted]”) is not a placeholder; check each hit. Sheets-only formulas (SPARKLINE, and FILTER or ARRAYFORMULA exported as `__xludf.DUMMYFUNCTION`) are skipped and counted; build chart helpers with SUMIFS, COUNTIFS or SUMPRODUCT so they stay checkable. The blank template evaluates with zero errors; a filled report must too.
- Fallback paths (no PS5 estimate, no Steam, free-to-play…) are in [estimation-method.md](estimation-method.md) section 0. On the Executive summary a fallback never removes or relabels a tile: it shows the empty states below. On the other tabs, blank the rows and chart blocks a path cannot fill.

## Executive summary: one layout for every report

People compare several reports side by side, so every Executive summary has the same tiles in the same cells, with the same labels, units and formulas. Only the values, the context sentences and the source lines change. `check_formulas.py --layout assets/sales-report-template.xlsx` fails when a fixed element differs.

| Place | Fixed content |
| --- | --- |
| B1 / I1 | „[Gra] – ocena sprzedaży” / game description, at most 250 characters, wrapped: genre or genre mix · setting (fantasy, sci-fi, historical, contemporary…) · what the game is about in one sentence · mode and perspective, separated by „ · ” |
| B2 | studio / publisher · release dates and platforms · subscriptions · data date |
| B4 | verdict in 1–2 sentences: sales and range, net revenue against budget, the main benchmark |
| Row 7 (result) | SPRZEDAŻ – WSZYSTKIE PLATFORMY (always thousands of copies) · WPŁYW NETTO DLA WYDAWCY (mln USD) · BUDŻET (PRODUKCJA + MARKETING) (mln USD, official or estimate) · ZWROT BUDŻETU (× budget, plus „zysk / strata ok. X mln USD”) |
| Row 13 (reception and engagement) | SZCZYT GRACZY NA STEAMIE (+ mini chart) · ZAINTERESOWANIE – GOOGLE TRENDS (+ mini chart) · KRYTYCY – METASCORE PC · GRACZE – % POZYTYWNYCH NA STEAMIE |
| Row 20–26 (platforms) | STEAM · INNE KANAŁY PC · PLAYSTATION · XBOX: copies from the central value, „X% sprzedaży · netto ok. Y mln USD”, bar, method-A range and notes |
| Rows 11 and 17, B26 | each tile's source line, starting with „Źródło:”; context sentences never go there |
| Rows 28–38 | the five questions in this order: Ile gra sprzedała i ile zarobiła? · Jak ją przyjęto? · Jak zadziałały model wydania i dystrybucja? · Co mówią wydawca i studio? · Możliwe przyczyny (hipotezy); chart „Sprzedaż na tle gier porównawczych” at J29 |
| Rows 40–41 | methods footer, pointer to the detail tabs |

- Never relabel, move, merge or repurpose a tile. When a value does not exist, the tile keeps its label and shows an empty state with the reason in its context line:
  - a platform tile whose Szacunek row 22–25 is empty shows „—” and „bez szacunku – opis niżej” (the formulas do this); its row-25 line says „Nie wydano” or „Wydano DD.MM.RRRR – brak danych do szacunku” with the reason;
  - SPRZEDAŻ – WSZYSTKIE PLATFORMY always shows the sum over the platforms that have an estimate; when a released platform has none (the PC-only fallback), B9 starts with „Tylko PC: konsole bez szacunku” and the verdict says so;
  - a platform outside the four tiles (Switch, mobile) goes into B26 and the answer to the first question, never into a new tile;
  - ZAINTERESOWANIE – GOOGLE TRENDS: F14 is the launch peak as a % of the reference game's peak (predecessor, else the main comparison game; format `0%`), and F15 names both peaks with their months; without Trends data F14 is „brak danych”, F15 gives the reason, the F16 mini chart is deleted (never replaced by another chart) and F17 says „Brak danych Google Trends”;
  - a missing budget, net revenue or return shows „brak danych” (the formulas do this).
- Text lengths: I1 ≤ 250 characters; context lines (rows 9–10, 15–16, 25) ≤ 200. `--layout` lists longer texts as warnings; shorten them, the export clips them.
- Other signals (wishlists, followers, subscription players, official sales announcements) go into context lines, the answers or the Wnioski tab, not into new tiles.
- The budget tile reads Szacunek row 72: the official or reported budget (row 17) wins; otherwise the estimate from rows 67–70 (team × years × cost per person-year × (1 + marketing)), labelled „Założenie analityka”. Without either, the tile says „brak danych” and the verdict says so.
- Net revenue on the dashboard is Szacunek row 74 (average-price variant when it exists). F9 names the variant and the price; the list-price variant (× 55%) is an upper scenario only, and is labelled so whenever its net per copy is above the average gross price. N9 gives the return range (estimation-method.md §6) and the break-even in copies.
- Szacunek rows 66–77 belong to the budget block. When a report already uses those rows, move its content below row 80 and re-point every formula that reads it before applying the layout.

## Dashboard rules

- Answer first: the verdict sentence on top, then tiles, then detail. Questions as section headings.
- Each tile: label, one big number, context line, comparison line (red when worse than the benchmark), source line. 4–8 tiles per screen. Keep the context line under ~200 characters and the comparison line under ~110: longer text is clipped in the PDF export, and the tiles in rows 13–17 also hold the mini charts.
- Platform tiles show rounded copies, share %, a bar (SPARKLINE with two values: platform and remainder) and the low–high range (for consoles: the published external estimate to the scaled one).
- Mini line charts with comparison lines (the game in gold, predecessor purple, comparison game grey) are native charts placed over a tall row, because SPARKLINE draws one series only.
- Wnioski cards: status chip, big number, unit line, 2–3 sentence evidence, basis (tab and section). The template colours the chips by their text with conditional formatting (mocna strona – blue, neutralnie – grey, słabo – red); keep the exact status words, and check after the upload that the colours follow them.
- Big-number formats round: `0.0" mln"` shows 0.82 as „0,8”. Use two decimals below 1 million (or thousands of copies) so the tile matches the sentences.
- Tiles outside the Executive summary (Wnioski cards) may change meaning on a fallback path; then change the label and the number format together: `{"value": …, "numFmt": "0\" tys. kopii\""}` in `xlsx_cells.py set`, or `"style": "<cell>"` to copy a cell's style as it was before the run. A format such as `0.0" mln graczy"` carries its unit; for games under ~0.3 million use thousands.
- Chart 5 has room for rows 87–101 (15 months); for longer early-access curves plot every second month or quarters and say so in the „Ustawienia:” row.
- Blank chart blocks a path cannot fill and list the charts the Drive operator should delete; `xlsx_cells.py` cannot delete charts. `chart-set` can change titles, axis titles, axis limits and data ranges, and delete a series. Chart 1 in the template has a category axis: the Drive operator switches it to a continuous date axis after the upload.
- Big numbers are formulas that read Szacunek; the sentences around them are typed text. After the last number change, rewrite every sentence that quotes the range or a platform figure and search the workbook for the previous values.

## Chart data blocks (Diagramy)

- Never repeat a bound or a reference value on every row to draw a line. Put a line's two endpoints on their own rows under a bold group header row; blank cells break lines.
- Sales by release date (the main chart): one row per game with a short label that states the horizon (e.g. „(2,5 roku)”), group in column C for point colours, the studio's games joined by a line, the target game's range as two horizontal dashed lines plus the central point.
- Multiplier chart: compare like with like — global copies per Steam review for games and for the Boxleiter value converted to all platforms (×30 × total ÷ Steam), plus Boxleiter Steam-only values in grey.
- Same-date sales vs players pairs only; review scores on the same platform; player curves aligned to the first full month after each game's Steam launch.
- Keep the user's blank spacer rows: block start rows in Diagramy are fixed once the user has adjusted them.
- Template chart axes are automatic; set fixed limits only when the data need them, and record them in the block's „Ustawienia:” row.

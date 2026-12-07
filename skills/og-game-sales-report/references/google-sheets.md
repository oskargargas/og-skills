# Publishing to Google Sheets

The procedure and chart specs `og-game-sales-report` gives the Drive-capable subagent in workflow step 5. The orchestrating session usually has no Drive access; a Codex agent with the Google Drive/Sheets connector does the work.

## Before any Drive work

- Drive operators may refuse an upload that another agent asks for. Only the session that talks to the user starts the Drive operator, and its brief quotes the user's own authorization with its date. In practice operators accepted a brief from that session but refused one relayed through a nested report thread, even with the same quote. A nested thread therefore delivers the .xlsx and its chart notes, and the user-facing session publishes it. If the operator still asks for confirmation, ask the user; do not answer for them.
- No Drive-capable agent available: deliver the .xlsx and say that the Sheets version and the chart subtitles are missing.
- The operator reports the target folder's sharing state before the first upload, so the user knows who will see the report.
- The agent and the user usually work under the same Google account, so version history cannot tell them apart. Keep the last exported .xlsx and diff the live sheet against it before every update; carry the user's changes into the local source, and make the reconciled state the new snapshot.

## First publish

1. Upload the local .xlsx to the target folder and convert it to a Google Sheet. Keep the folder's permissions; share nothing.
2. The bundled template already carries 11 native charts; do not create them again. Restore what the import drops: chart subtitles and custom point labels (chart 1 labels each point with column A) from each block's „Ustawienia:” row. Set the Wnioski status-chip fills to match their text and fix big-number formats that round away the headline (see workbook.md). Hide gridlines on both dashboard tabs and make Executive summary the default tab.
3. Read back key cells and the formula error count. Export the dashboard tabs to PDF (Drive exports PDF, not PNG; render PNG pages from the PDF locally when an image is needed) into a scratch folder.

## Updating an existing workbook

1. Check version history for edits made after the last agent update. Keep them: re-apply them to the local source (the user's wording wins) and mention them in the report.
2. Prefer writing ranges: write only the changed cells and edit chart ranges. Read the target range right before writing and stop if it differs from the reconciled snapshot.
3. Replace a whole tab only when its layout changed. Import the new .xlsx as a temporary file, `sheets.copyTo` each tab into the existing spreadsheet, and keep the old tab (renamed) until the new one is verified. Re-enter cross-sheet formulas, because copyTo leaves `#REF!`. Then delete the old tab and only the temporary file ids created in this run. The link and permissions stay; tab `gid`s change, so tell the user that direct tab links need updating.
4. One Drive operator at a time.

## Native chart specs and quirks

- Give every chart its range, type, series colours, axis limits, anchor cell and size; anchor next to its data block (first free column), in the block's title row. Shrink a chart rather than let it overlap the next block; never add or delete rows the user placed.
- Scatter charts ignore series line colours. For dated points with lines use type LINE with a continuous date axis; set colours with the series `colorStyle`.
- Per-point colours (groups, mixed bar meanings) go in `styleOverrides` by point index; legends are then useless — describe colours in the subtitle.
- Lines break at blank cells only with interpolation off.
- Data labels from a text column: custom label data on the point series only.
- Mini charts on dashboards: no title, no legend, minimal axes (dates as „yyyy”), light background, sized to the tile without covering its text.
- Chart ranges include the header row, so series keep their names; hide helper columns that feed a chart.
- SPARKLINE takes one series; for two-part bars pass `{value, remainder}`. After an import the template's sparklines sit inside IFERROR, which hides a broken formula as an empty cell: look at the four platform bars and re-enter them if they are empty (array separators differ by locale).
- Number formats survive import; check `yyyy.mm` dates and suffix formats after every replacement.
- XLSX files (the bundled template included) carry the charts but not their subtitles or custom point labels; after an upload, restore them from each block's „Ustawienia:” row.

## Verification the operator reports

Formula count and errors, the key values read back, chart count per tab with ranges and anchors, export paths, version-history findings, and every deviation from the brief. Look at the exports yourself before reporting to the user.

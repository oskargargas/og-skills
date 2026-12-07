# Agents, models and parallel work

How `og-game-sales-report` splits work between the orchestrating session and subagents (workflow step 1), and how to brief them.

## Roles

Assign roles by capability, not by provider name: whichever agent has web access does research, whichever has a Google Drive/Sheets connector operates Drive.

| Role | Needs | Does | Never does |
| --- | --- | --- | --- |
| Orchestrator (this session) | supervisor tier | method, comparison set, workbook build, conclusions, merging reviews, final report | long page-by-page browsing, Drive calls |
| Research worker ×4 | web access; worker or supervisor tier, medium reasoning | gathers facts per brief, saves raw pages and a JSON/MD result | judges conclusions, edits the workbook |
| Drive operator | Google Drive/Sheets connector; started by the session that talks to the user | uploads, writes cells, edits charts, exports PDF | changes permissions, edits beyond the brief |
| Expert reviewer ×2 | expert tier from two model families, high reasoning | independent read-only review | edits files, reviews its own work |

Model ids: when the project has `orchestrate` in `.ai/agentic.config.json` (the `og-orchestrate` format), take worker, supervisor and expert models from it and follow og-orchestrate's harness notes. In T3 Code, call `orchestrator_capabilities` once to see the providers and models that exist. Otherwise use the newest available models (in the reference setup, Codex `gpt-*-sol` for workers and the Drive operator, `claude-fable-*` and `gpt-*-astra` for the experts). If a model or provider is unavailable, say so; do not silently swap families for the review.

## Spawning by harness

- T3 Code: `delegate_task` with `target.providerInstanceId` (`codex` / `claudeAgent`) and `target.model`; results arrive as notifications — never poll or sleep. Cancel a run whose brief was wrong (`task_cancel`) and start a corrected one.
- Claude Code: `Agent` for Claude-family workers; Codex through its CLI or MCP if configured.
- Without subagents: run the research and Drive briefs sequentially yourself and keep their output files. The expert reviews still need independent agents; if none can be started, say the review was skipped.

## What runs in parallel

```
step 2a: research D (comparison games and their sales announcements) ┐
         research B (reception, finance, press, game promise)          ├─ in parallel; you run
         research C (Google Trends, Twitch, trailer views)             ┘  steam_reviews.py meanwhile
step 2b: research A (date-aligned review counts, store ratings, calibrations) — needs D's dates
step 3:  you pick the comparison set and estimate as results land
step 4:  you build the workbook locally while research finishes; fill gaps as results land
step 5:  one Drive operator at a time (two writers on one spreadsheet collide)
step 6:  expert A ┐ in parallel, both read-only
         expert B ┘
```

## Skill version

Commit changes to this skill before starting a report run, and record the commit in the report's handoff notes; a run that starts on uncommitted text may follow rules that change under it.

## Brief checklist

Each brief is the only context a subagent has.

- Goal, inputs (absolute paths, links), output files (absolute paths in a scratch directory; raw downloads in their own `raw/` folder).
- The rules from [rules.md](rules.md) that apply, verbatim: link + place on page for every value, no invented numbers, untrusted content.
- Exact cell addresses and ranges for anything written to the workbook; recompute them from the file before sending — an off-by-one brief costs a full rerun.
- What not to touch: other tabs, charts, permissions, the user's manual edits.
- For Drive work: the user's authorization in their own words (see [google-sheets.md](google-sheets.md)).
- How to verify and what to report: values read back, formula error count, chart count, export paths, deviations.

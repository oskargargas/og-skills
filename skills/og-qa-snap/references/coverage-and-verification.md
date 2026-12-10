# Coverage calibration and verification

Per-file coverage collapse audit, transparent threshold calibration rules, and final verification checklist that `og-qa-snap` executes in Phase 5.

Contents: 1. Same-machine after-state measurement · 2. Per-file coverage collapse audit · 3. Transparent threshold calibration · 4. Full verification gates · 5. Cleanup of temporary artifacts

## 1. Same-machine after-state measurement

Replay every test and coverage command saved in `<temp>/baseline.json` verbatim on the same machine:

- Record external wall-clock duration and summed per-file reporter duration for every suite or package.
- Record total files, total test cases, passed, failed, skipped, and flaky or retried counts.
- Generate the identical machine-readable per-file and aggregate coverage reports.
- Investigate and fix every new test failure before moving on. Pre-existing failures recorded in `baseline.json` stay labeled as pre-existing.

## 2. Per-file coverage collapse audit

Never rely on aggregate coverage percentages alone. Diff the Phase 0 and Phase 5 per-file coverage reports for every production file:

1. List every production file whose line, statement, function, or branch coverage dropped sharply (for example by more than 20 percentage points) or collapsed to **0%**.
2. Inspect each 0%-collapse file individually. A sudden drop to 0% often reveals that a deleted unit test was the only in-process guard for a real production boundary (such as a worker-handler error sanitizer, fallback parser, or lifecycle hook).
3. Classify each collapse:
   - **Real blind spot:** restore the deleted sole guard or write one focused, high-signal test covering the real production bug boundary, then re-measure.
   - **Dead or unused module:** note as a follow-up candidate outside test purge scope (do not delete production code silently).
   - **Covered by another layer not instrumented in this coverage run** (for example, an E2E or contract suite): verify the covering test exists and document it in the report.

## 3. Transparent threshold calibration

When the cleaned, high-signal suite passes every behavioral check but trips an overly rigid coverage floor:

- **Diagnose the cliff.** High uniform branch floors (such as 90% branches across all files) commonly force defensive-null and synthetic error-plumbing tests (`coverage-padding`) that guard no real bug.
- **Honest calibration.** Separate or adjust line, statement, function, and branch floors cleanly to reflect the healthy post-purge signal level, leaving a small safety margin without re-inviting padding.
- **Forbidden shortcuts.** Never mask a coverage drop by widening `exclude` globs on live production files or inserting synthetic coverage-ignore pragmas (`istanbul ignore`, `v8 ignore`, `pragma: no cover`, `nocov`, or equivalents).
- **Respect `--no-coverage-calibration`.** If the flag is set, leave coverage config files untouched and report the exact threshold gap and recommended floor in the final report.
- **Document transparently.** Record the old floor, new floor, and concrete rationale in the PR description and final report so reviewers evaluate the trade-off openly.

## 4. Full verification gates

Run every applicable repository check discovered in Phase 0 until green:

- Full test suites (unit, integration, component, contract, end-to-end as configured)
- Formatter and linter (including unused imports and dead-code rules)
- Static typechecker or compiler build
- Repository invariant, schema, and contract checks
- Documentation site and component catalogue builds (proving zero protection-graph breakage)
- Production build
- Secret scan and `git diff` review confirming zero unintended production behavior changes

## 5. Cleanup of temporary artifacts

- Verify `git status` contains zero throwaway inventory scripts, purger scripts, baseline JSON files, or verdict dumps.
- Delete the temporary workspace outside the repository once final numbers are captured in the report, unless the user asked to preserve the audit artifacts.

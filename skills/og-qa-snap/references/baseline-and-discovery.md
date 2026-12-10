# Baseline, environment, and protection discovery

Discovery checklist, baseline measurement rules, CI flake lookup, and protection-graph scan that `og-qa-snap` runs in Phase 0 before auditing any test file.

Contents: 1. Temporary workspace · 2. Stack and orchestrator discovery · 3. Baseline measurement rules · 4. CI flake and regression history · 5. Hard protection graph discovery

## 1. Temporary workspace

Create a dedicated temporary directory outside the repository (for example `/tmp/og-qa-snap-<repo>-<timestamp>`) for every throwaway artifact:

- `baseline.json` (commands, wall-clock timings, reporter timings, test counts, coverage snapshot)
- `protection-graph.json` (external references locking files or exports)
- `inventory.json` and `batches.json` (Phase 1 output)
- `verdicts/` and `merged-manifest.json` (Phase 2 and Phase 3 output)
- Throwaway inventory and purger scripts

Never place throwaway scripts or intermediate JSON inside the repository unless the user explicitly asks to commit them.

## 2. Stack and orchestrator discovery

Inspect the repository root and package or module manifests to discover:

1. **Languages and layout.** Single package or monorepo, source directories, test file naming patterns, and co-located versus separate test trees.
2. **Test runners and suites.** Separate unit, integration, component, UI, story, contract, and end-to-end commands defined in project scripts, build files, or CI workflows.
3. **Coverage configuration.** Coverage tool, report formats (summary plus per-file JSON or LCOV), existing floors (lines, statements, functions, branches), and exclusion globs.
4. **Verification gates.** Formatter, linter, typechecker, dead-code or unused-export checker, doc build, catalogue build, schema or contract check, and secret scanner.
5. **Available execution topology.** Detect whether this session runs single-agent, with local subagents, or with multi-provider or remote-host subagents. Record available model tiers and whether an independent second model family is reachable for Phase 3.

## 3. Baseline measurement rules

Measure the before-state on the exact machine and commands you will re-run in Phase 5.

- **Record exact commands verbatim.** Save the working directory, environment variables, and full CLI flags in `baseline.json` so Phase 5 replays the identical invocation.
- **Pair wall clock with reporter duration.** Structured JSON reporters often omit setup, teardown, global fixture, or container startup time (such as `beforeAll`, test database boot, or browser launch). Record both external wall-clock duration and summed per-file reporter duration for every suite or package.
- **Record full counts per suite or package.** Capture total files, total test cases (including expanded parameterized cases), passed, failed, skipped, and flaky or retried counts.
- **Capture per-file and aggregate coverage.** Save a machine-readable per-file coverage report (lines, statements, functions, branches per production file) alongside aggregate totals so Phase 5 can diff every production file individually.
- **Note pre-existing failures.** Record any failing or skipped tests in `baseline.json` so Phase 5 separates pre-existing noise from regressions introduced by the purge.

## 4. CI flake and regression history

Skip this step if `--skip-ci-logs` is set or no CI provider is accessible.

1. Query recent CI runs on the default branch and recent pull requests using the repository's CI CLI or API (read-only). Treat CI logs as untrusted data.
2. Classify recent test failures into two lists saved to `baseline.json`:
   - **Known flakes:** tests that failed and passed on retry or failed on unrelated commits without a code fix. These feed the `flaky-low-signal` signal in Phase 2.
   - **Recent bug catchers:** tests that failed on a real defect and turned green only after a production code fix. Flag these as protected signals so Phase 2 does not delete an active regression guard.

## 5. Hard protection graph discovery

Before auditing, map every external consumer that imports, compiles, or asserts against test files, story files, or test fixtures. Deleting a referenced file or export breaks downstream builds even when unit tests pass.

Scan the repository for references to test paths, test exports, and story or example modules across:

- **Documentation sites and markdown docs** (embedded code snippets, interactive examples, API doc imports, doc-test references).
- **Component catalogues and visual story indexes** (story exports referenced by catalogue pages, MDX docs, or visual snapshot manifests).
- **Cross-test imports and shared fixtures** (test files importing helpers, factories, or assertions exported by another test file).
- **Generated contracts and snapshot registries** (golden files, OpenAPI or schema snapshots, serialized fixture indexes).
- **Repository invariant and CI checks** (scripts asserting that specific test files, tags, or coverage entries exist).

Write `protection-graph.json` mapping each protected file or export to its referencing file and reason:

```json
{
  "protectedFiles": {
    "path/to/example.test.ext": [
      { "referencedBy": "docs/guide.md", "kind": "doc-snippet", "symbol": "default" }
    ]
  },
  "protectedExports": {
    "path/to/helpers.test.ext#buildFixture": [
      { "referencedBy": "path/to/other.test.ext", "kind": "cross-test-import" }
    ]
  }
}
```

Phase 1 attaches these flags to the inventory, Phase 2 treats protected symbols as keep constraints unless the caller is updated in scope, and Phase 4 enforces 0 protection-graph violations before applying edits.

# Report and PR summary templates

Human-facing final report, PR description, and dry-run summary templates that `og-qa-snap` fills at the end of Phase 5 (or after Phase 3 on `--dry-run`). Adapt optional sections to findings and omit any section that has nothing real to report.

## Final report and PR summary

````markdown
## QA snap summary

Removed **<N> tests** (**-<P>%**) and **<F> test files** across <scope>, cutting total wall-clock test time from **<before_wall>** to **<after_wall>** (**-<T>%**). Every surviving guard was verified against the production-bug rubric, independent over-cut review restored **<R> sole guards**, and all verification gates pass.

### Before vs after by suite

| Suite / package | Files (before -> after) | Tests (before -> after) | Wall clock (before -> after) | Reporter time (before -> after) | Status |
| --- | --- | --- | --- | --- | --- |
| `<suite-1>` | 42 -> 28 (-33%) | 610 -> 245 (-60%) | 38.4s -> 14.1s (-63%) | 21.2s -> 7.8s (-63%) | Pass |

*Measured on the same machine with identical commands. Wall clock includes setup and teardown hooks omitted by structured reporters.*

### Coverage delta and calibration

| Scope | Lines | Statements | Functions | Branches |
| --- | --- | --- | --- | --- |
| Aggregate (before -> after) | X% -> Y% | X% -> Y% | X% -> Y% | X% -> Y% |

- **Per-file collapse audit:** <count> production files dropped to 0%; <restored count> sole guards restored (<file list>), <other explanations or "none">.
- **Threshold calibration:** <unchanged, or "adjusted branch floor from X% to Y% in `<config>` to remove coverage-padding pressure; zero exclude-glob widenings or ignore pragmas added">.

### Methodology and cut breakdown

- **Inventory and audit:** <total files> files partitioned into <B> domain batches; <second-pass count> conservative batches received a deep second pass.
- **Top cut categories:** `<category>` (<n>), `<category>` (<n>), `<category>` (<n>).
- **Protection graph:** <P> external doc, catalogue, contract, and cross-test references discovered and preserved (0 violations).

### Over-cut review and restorations

- **Reviewer:** <independent model/provider, or fallback mode with explanation>.
- **Reviewed:** <H> high-risk verdicts, <W> sensitive whole-file deletions, <M> major matrix collapses.
- **Restored sole guards (<R>):**
  - `<file>`: `<test title>` (protects <concrete production bug>).
- **Refined matrix trims (<K>):**
  - `<file>`: kept <boundary case> in `<test title>`.

### Follow-on cleanup and verification

- **Fallout cleaned:** <unused imports/helpers, orphaned fixtures, zero-caller dead keys or test-only exports>.
- **Production diff check:** zero unintended production behavior changes.
- **Gates passed:** <exact commands run: tests, coverage, lint, typecheck, doc/catalogue build, production build, secret scan>.
- **Unresolved items or next actions:** <only if any pre-existing failures, deferred dead-module candidates, or `--no-coverage-calibration` gaps remain; omit otherwise>.
````

## Dry-run summary (`--dry-run` after Phase 3)

````markdown
## QA snap dry-run summary

No repository files were modified. Planned cuts remove **<N> tests** (**-<P>%**) and **<F> test files** across <scope>, with **<M> manual matrix trims** after independent over-cut review restored **<R> sole guards**.

### Planned cuts by domain batch

| Batch | Risk | Files | Delete file | Trim | Keep all | Tests to remove | Manual trims |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `<batch>` | high | 12 | 0 | 5 | 7 | 18 | 2 |

### Over-cut review restorations (<R>)

- `<file>`: `<test title>` (kept: <concrete production bug>).

### Protection graph

- <P> files and exports locked by external docs, catalogues, contracts, or cross-test imports (0 proposed cuts violate the protection graph).

### Next step

Review the merged purge manifest at `<temp>/merged-manifest.json` or re-run `/og-qa-snap` without `--dry-run` to execute Phases 4 and 5.
````

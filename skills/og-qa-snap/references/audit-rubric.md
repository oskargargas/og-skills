# Rubric-driven audit and verdict schema

Core deletion rubric, 12-category delete taxonomy, protection rules, JSON verdict schema, orchestration tiering, and second-pass trigger that `og-qa-snap` uses in Phase 2.

Contents: 1. Core rubric · 2. Delete taxonomy (12 categories) · 3. Keep and protect rules · 4. Read-only JSON verdict schema · 5. Model and effort tiering · 6. Conservative-batch second-pass trigger

## 1. Core rubric

Delete every test that does not name a realistic production bug the team would fix soon.

- Prioritize defect signal, clarity, and speed over test count or coverage percentages.
- Read the full test body and the relevant production code before issuing a verdict. Never judge by test title alone.
- When a parameterized test covers real boundaries inside a bloated table, trim the table via `manualTrims` instead of deleting the whole test.

## 2. Delete taxonomy (12 categories)

Assign one primary category to every cut test or trimmed block:

| Category | Meaning | Action preference |
| --- | --- | --- |
| `coverage-padding` | Branch-chasing defensive null, fallback, or synthetic error plumbing written solely to clear a coverage cliff. | Delete test or case. |
| `type-redundant` | Runtime checks the compiler, type system, or static schema already proves; literal constant or enum mirrors. | Delete test. |
| `mock-mirror` | Assertions on spy call counts, mock invocation order, or echoed stub return values instead of observable behavior. | Delete test unless it guards a real side-effect contract (such as audit logging or external charge prevention). |
| `copy-cosmetic` | Exact wording, punctuation, translations, CSS class names, styling tokens, or visual-only variants without protection-graph links. | Delete test. |
| `duplicate` | Near-identical test or redundant locale, theme, or preset loop that has a verified surviving twin covering the same code path. | Delete duplicate and name the surviving twin. |
| `layer-overlap` | Unit test duplicating a real integration check, or narrow validation, focus, or edge-case E2E test already proven cleanly at a lower layer. | Delete the redundant layer; keep the clearer, faster guard. |
| `bloated-matrix` | Oversized parameterized table or Cartesian product testing combinations with no independent interaction. | Keep test; emit `manualTrims` collapsing to equivalence-class boundary representatives. |
| `exotic-edge` | Contrived or implausible input states that cannot occur in production or would not warrant a fix. | Delete test. |
| `trivial-wrapper` | Thin pass-through verifying that a third-party library or standard-library function behaves as documented. | Delete test. |
| `flaky-low-signal` | Timing-fragile, order-dependent, or environment-sensitive test whose CI noise outweighs its bug-catching value. | Delete test if low signal; keep and flag if it is a sole guard for a real race. |
| `wrong-layer-harness` | Tests exercising the wrong execution layer (for example, SSR string rendering in unit tests) or testing test fixtures and helpers themselves. | Delete test. |
| `dev-tooling-fluff` | Over-tested internal script or build-helper edge cases beyond core CI and repository invariant guards. | Delete fluff; keep core invariant checks. |

## 3. Keep and protect rules

Always keep a test when it is the **sole guard** for any of the following:

- **Security and isolation:** authentication, authorization, role checks, tenant boundaries, sanitization, CSRF or XSS prevention, secret redaction.
- **Data integrity:** persistence invariants, schema migrations, transaction rollbacks, race conditions, idempotency, pagination caps, crash recovery.
- **Sync and protocol correctness:** wire serialization, protocol version compatibility, replay or cutover guards, CRDT or conflict resolution.
- **Core domain algorithms:** non-trivial calculations, state transitions, parsing, or business rules where regressions are subtle and costly.
- **Public API contracts:** documented external endpoints, CLI flags, exported SDK contracts, or golden compatibility fixtures.
- **Recent production bug catchers:** tests flagged in Phase 0 CI history as having caught a real defect fixed in production code.
- **Protection-graph targets:** any test file or export listed in `protection-graph.json`, unless the user explicitly approved updating its external callers.

## 4. Read-only JSON verdict schema

Auditors never edit repository files. Each batch writes one JSON file to `<temp>/verdicts/<batch-id>.json` containing an array of file verdicts:

```json
{
  "batchId": "auth-security",
  "auditor": "model-or-agent-label",
  "files": [
    {
      "file": "path/to/file.test.ext",
      "action": "delete_file | trim | keep_all",
      "risk": "low | medium | high",
      "rationale": "Concise file-level summary grounded in source code.",
      "deleteTests": [
        {
          "id": {
            "file": "path/to/file.test.ext",
            "suitePath": ["SuiteName"],
            "title": "test title",
            "occurrenceIndex": 0
          },
          "category": "duplicate",
          "reason": "Concrete reason naming why no distinct production bug is lost.",
          "survivingTwin": {
            "file": "path/to/twin.test.ext",
            "suitePath": ["TwinSuite"],
            "title": "twin test title",
            "boundaryNote": "Same validation branch in handler.ext:42."
          }
        }
      ],
      "manualTrims": [
        {
          "id": {
            "file": "path/to/file.test.ext",
            "suitePath": ["SuiteName"],
            "title": "matrix test title",
            "occurrenceIndex": 0
          },
          "category": "bloated-matrix",
          "keepCases": ["empty input", "max page cap (201 items for page size 200)", "invalid token"],
          "dropSummary": "Collapse 48-row Cartesian table to 3 equivalence-class boundaries.",
          "editInstructions": "Keep only the 3 rows above; add explicit type annotation on the table array if narrowing breaks compilation."
        }
      ],
      "protectedSkips": [
        {
          "symbol": "exportName",
          "referencedBy": "docs/example.md",
          "reason": "Protection-graph target."
        }
      ]
    }
  ]
}
```

Schema rules:

- `action: "delete_file"` requires `deleteTests: []` and `manualTrims: []`, and is invalid if the file has unresolved `protectedBy` entries.
- `action: "trim"` requires at least one entry in `deleteTests` or `manualTrims`.
- `category: "duplicate"` or `category: "layer-overlap"` requires a populated `survivingTwin` object pointing to a real file and test.
- Every file in `batches.json` must appear in its batch verdict file.

## 5. Model and effort tiering

Match audit reasoning strength to batch risk when multi-model or subagent orchestration is available:

| Batch risk tier | Domain examples | Model and effort tier |
| --- | --- | --- |
| High | Security, auth, persistence, migrations, sync, protocol, E2E flows | Strongest available reasoning model at high effort |
| Medium | Feature logic, application services, UI and component suites | Mid-tier capable model at standard or high effort |
| Low | Pure utilities, formatting helpers, internal dev scripts | Fast model at standard effort |

When running single-agent without subagents, execute batches sequentially using the same risk prioritization and read every high-risk file with full source context.

## 6. Conservative-batch second-pass trigger

An auditor batch can under-cut when it rubber-stamps `keep_all` out of caution or skims test titles instead of inspecting bodies. Trigger a targeted deep second pass on a batch when any of these conditions hold:

- More than 70% of files in a batch with strong `signalsLow` tags were marked `keep_all`.
- Verdict rationales repeat test titles without referencing assertions, mocks, or production code paths.
- Parameterized matrices exceeding 10 rows received no `manualTrims` evaluation.

Run the second pass with a stronger model or deeper body-reading prompt focused specifically on the flagged files, and replace the batch verdict before entering Phase 3.

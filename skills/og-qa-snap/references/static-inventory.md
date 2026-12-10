# Static inventory and signal extraction

Parser-based inventory schema, static signal heuristics, and domain batch partitioning that `og-qa-snap` runs in Phase 1.

Contents: 1. Throwaway parser script · 2. Stable test identity tuple · 3. Low-value static signals · 4. Protective static signals · 5. Domain-cohesive batch partitioning

## 1. Throwaway parser script

Write a short, single-purpose parser script in the temporary workspace suited to each language discovered in Phase 0.

- Prefer a real syntax parser available in the environment (the language's standard AST module, compiler parser API, or tree-sitter grammar) over regex splitting, so nested suites, multiline titles, and parameterized tables parse accurately.
- When a repository mixes languages, emit one normalized `inventory.json` schema across all parsers.
- Merge Phase 0 baseline per-file durations, CI flake flags, recent bug-catcher flags, and `protection-graph.json` entries into each inventory record.

## 2. Stable test identity tuple

Identify every test case with a structure-based tuple rather than line numbers alone, because edits shift line numbers:

- **Standard test files:** `(file, suitePath, title, occurrenceIndex)`
  - `file`: repo-relative path.
  - `suitePath`: ordered array of enclosing suite, class, module, or describe names (empty array at top level).
  - `title`: exact test name or function name as parsed.
  - `occurrenceIndex`: 0-based index disambiguating duplicate `(suitePath, title)` pairs inside the same file.
- **Story, example, or export-driven files:** `(file, exportName)` when tests are declared as named module exports rather than runner calls.

Record per test case:

| Field | Purpose |
| --- | --- |
| `id` | Stable identity tuple above |
| `lineSpan` | `[startLine, endLine]` for fast auditor navigation |
| `tableRows` | Parameterized, table-driven, or matrix case count (`0` if single test) |
| `durationMs` | Baseline duration from Phase 0 reporter when available |
| `signalsLow` | Matched low-value static signal tags |
| `signalsProtect` | Matched protective static signal tags |
| `protectedBy` | Protection-graph references from Phase 0 (empty if unprotected) |
| `ciStatus` | `normal`, `known-flake`, or `recent-bug-catcher` |

## 3. Low-value static signals

Tag tests and files exhibiting any of these static patterns. Signals guide auditor priority and expose conservative batches; they never authorize blind deletion without reading the test body in Phase 2.

| Signal | What to detect statically |
| --- | --- |
| `mock-mirror-density` | Ratio of mock, stub, or spy assertions (call counts, argument echoes, stubbed return checks) exceeds assertions on real observable output. |
| `cosmetic-assertion` | Assertions matching exact UI copy, punctuation, translation strings, CSS class names, inline styles, or icon markup. |
| `zero-assertion-smoke` | Test body contains no explicit assertion or only checks that an object is truthy or renders without throwing. |
| `type-redundant` | Runtime checks on static types, non-null guarantees, or enum and constant values already enforced by the compiler or schema. |
| `oversized-matrix` | Parameterized table, `each` loop, or nested Cartesian product exceeding ~8 rows or combining independent dimensions multiplicatively. |
| `wrong-layer-harness` | Unit test invoking full string/SSR rendering, testing its own mock or fixture helper, or duplicating end-to-end plumbing at the wrong layer. |
| `no-interaction-visual` | UI or story variant that renders static props with zero user interaction or state transition assertions and has no protection-graph link. |
| `duplicate-variant-loop` | Loop repeating identical assertions across multiple locales, themes, breakpoints, or cosmetic presets. |

## 4. Protective static signals

Tag tests and files touching high-consequence boundaries so they route to high-risk batches and higher-reasoning reviewers:

| Signal | What to detect statically |
| --- | --- |
| `auth-security` | Authentication, sessions, tokens, RBAC or ABAC permissions, tenant isolation, CSRF, XSS, input sanitization, secret redaction, or cryptography. |
| `persistence-integrity` | Database queries, schema migrations, transactions, locks, concurrency races, idempotency, pagination boundaries, or crash recovery. |
| `sync-protocol` | Serialization, wire protocols, versioning, state reconciliation, CRDT or merge logic, replay or cutover handling, or queue retries. |
| `core-domain` | Financial calculations, pricing, scheduling, state machines, parsers, or core business invariants. |
| `contract-golden` | Public API schemas, wire compatibility fixtures, CLI flag contracts, or cross-service compatibility checks. |

## 5. Domain-cohesive batch partitioning

Partition all inventoried test files into disjoint batches saved to `batches.json`.

- **Group by domain and risk tier**, never purely alphabetically:
  1. **High-risk batches:** security and auth; persistence, migrations, and recovery; sync, protocol, and core domain algorithms; end-to-end and system flows.
  2. **Medium-risk batches:** feature and application services; component and UI interaction suites; integration suites.
  3. **Low-risk batches:** pure utility unit suites; internal dev tooling, build, and script tests.
- **Keep related suites together.** Place a module's unit tests and its closely related integration tests in the same batch (or cross-reference them explicitly) so the auditor can verify layer overlap and surviving twins accurately.
- **Size batches for deep reading.** Cap each batch so an auditor can read every test body completely (typically 15 to 40 test files or ~1,500 to 4,000 test lines per batch, smaller for dense high-risk or E2E suites). Oversized batches cause title-only skimming.

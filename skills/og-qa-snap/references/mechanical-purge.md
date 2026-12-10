# Mechanical purge, manual trims, and cleanup

Structural purger contract, suite and metadata sync rules, disjoint manual-trim safeguards, and fallout cleanup checklist that `og-qa-snap` executes in Phase 4.

Contents: 1. Structural purger contract · 2. Empty suites and traceability metadata · 3. Disjoint manual-trim execution · 4. Fallout cleanup checklist

## 1. Structural purger contract

Apply whole-file deletions and individual test deletions mechanically using a throwaway AST or structural purger script in the temporary workspace. Never use ad-hoc regexes or raw line-number slices to delete tests.

1. **Exact tuple matching.** Match every `deleteTests` entry strictly by `(file, suitePath, title, occurrenceIndex)` or `(file, exportName)` against the live parsed syntax tree.
2. **Protection-graph check.** Cross-check every target file and export against `protection-graph.json`. Abort immediately if any target is protected.
3. **Mandatory dry-run gate.** Run the purger with `--dry-run` first and assert both:
   - `unmatchedTargets == 0`
   - `protectionViolations == 0`
   If any target fails to match, inspect why (title escaping, nested template strings, dynamic loop name) and fix the matcher before writing any file.
4. **Live application.** Re-run the purger live only after the dry-run gate passes cleanly. Delete whole files marked `delete_file` and remove matched test nodes cleanly without corrupting surrounding formatting or comments belonging to surviving tests.

## 2. Empty suites and traceability metadata

After removing individual test cases:

- **Prune empty suites.** Remove enclosing `describe`, class, module, or nested suite blocks that contain zero surviving tests and no exported helpers referenced elsewhere.
- **Sync file-level metadata.** Update any traceability comments, BDD or flow ID headers, test inventory manifests, or inline snapshot blocks that enumerate tests in the trimmed file so repository invariant checks stay green.
- **Keep shared fixtures intact.** Preserve suite setup and teardown hooks (such as before-all hooks, fixture decorators, or shared helpers) that at least one surviving test in the file still uses.

## 3. Disjoint manual-trim execution

Apply `manualTrims` (parameterized matrix collapses, duplicate locale or theme loop reductions) in disjoint file batches so no two edits touch the same file concurrently.

Guard against three common manual-trim pitfalls:

1. **Narrowed inferred types in statically typed languages.** Shrinking a test-case array or fixture list can narrow an inferred union or literal type, causing compilation failures in helper functions or assertions. Add explicit type annotations on the fixture array or table parameter rather than weakening assertions or inserting unsafe casts.
2. **Boundary-value erosion.** Never shrink a fixture count below the production boundary it tests. For example, if a pagination limit is 200 items, keep 201 items to prove the overflow or next-page cursor boundary rather than trimming the array to 3 items.
3. **Hidden cross-test state coupling.** In sequential suites where an earlier test mutated shared state that a later test relied on, confirm surviving tests run independently after trimming.

## 4. Fallout cleanup checklist

Removing tests exposes orphaned test infrastructure and dead code. Clean up fallout systematically without altering production behavior:

- **Imports and locals:** remove unused imports, local constants, mock factories, and setup helpers left behind in trimmed test files.
- **Orphaned test fixtures and snapshots:** delete test-only fixtures, mock payloads, helper modules, and snapshot files that have zero remaining callers across the repository.
- **Dead test-only exports and keys:** run the repository's dead-code, unused-export, or lint checks to find test-only exports or zero-caller translation and config keys. Remove only items that had zero production callers before the purge.
- **Zero unintended production changes:** inspect `git diff` across all non-test production source files before leaving Phase 4. Only intentional dead-test-only export cleanup or agreed config edits belong outside test directories; revert any accidental production behavior change.

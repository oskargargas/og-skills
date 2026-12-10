# Adversarial over-cut review

Independent review scope, surviving-twin verification, sole-guard restoration criteria, and reviewer brief template that `og-qa-snap` runs as a mandatory gate in Phase 3.

Contents: 1. Mandatory review scope · 2. Reviewer independence protocol · 3. Surviving-twin verification · 4. Sole-guard restoration criteria · 5. Matrix collapse refinement · 6. Reviewer brief template and reconciliation

## 1. Mandatory review scope

Collect every proposed cut from Phase 2 that falls into any of these buckets:

1. Every verdict marked `risk: "high"`.
2. Every whole-file deletion (`action: "delete_file"`) in a sensitive domain: security, auth, tenant isolation, persistence, database, migrations, concurrency, sync, protocol, or end-to-end flows.
3. Every major matrix collapse (`manualTrims` removing more than half of the cases or touching boundary inputs).
4. Every `duplicate` or `layer-overlap` cut in a high-risk or medium-risk domain whose claimed `survivingTwin` lives in a different file or layer.

## 2. Reviewer independence protocol

- **Preferred:** assign the review to an independent model family or provider different from the Phase 2 auditor (cross-provider review) using a high-reasoning model.
- **Fallback when only one provider is reachable:** start a fresh, isolated subagent or clean review pass that receives only the verdict list and repository source paths, never the Phase 2 auditor's reasoning transcript. Record in the Phase 5 report that cross-provider review was unavailable and name the fallback reviewer used.
- **Never skip Phase 3.** Even small purges accidentally cut sole guards when the same auditor grades its own work.

## 3. Surviving-twin verification

For every cut justified as `duplicate` or `layer-overlap`:

1. Open both the candidate test and the claimed `survivingTwin` in source code.
2. Open the production code path under test.
3. Confirm that the surviving twin actually executes the same branch, boundary condition, error status, and side effect, and is not itself scheduled for deletion in another verdict file.
4. Reject the cut and restore the candidate test whenever the twin only checks a happy path, mocks out the target branch, tests a different input class, or was also slated for removal.

## 4. Sole-guard restoration criteria

Restore a test (or whole file) immediately if deleting it leaves any realistic failure mode unguarded, including subtle state transitions that look redundant at first glance:

- **Cutover and replay guards:** replay-mismatch detection, version skew cutover checks, or partial-migration recovery.
- **Pre-initialization and teardown races:** revocation, cancellation, or cleanup triggered before a resource or room finishes initializing.
- **Deleted-entity and pending-state guards:** operations invoked by a deleted caller, expired session, or pending state that must fail closed.
- **Orphan and integrity inference:** parent-child deletion cascades, whole-block orphan detection, or referential integrity recovery.
- **Error-sanitization boundaries:** in-process handler or worker tests proving that internal errors, stack traces, or secrets are stripped before leaving a trust boundary.
- **Pagination and limit caps:** explicit off-by-one boundary tests (such as 201 records against a 200-item page cap) that prove truncation or cursor continuation.

## 5. Matrix collapse refinement

Inspect every `manualTrims` entry in scope:

- Verify that each remaining equivalence class has at least one surviving row (valid nominal, empty or zero, exact boundary, boundary plus one, invalid or unauthorized).
- Verify that combined interaction bugs (where two parameters interact rather than vary independently) keep the interacting pair.
- Refine `keepCases` and `editInstructions` whenever a naive shrink would drop a real boundary or silently weaken a numeric threshold.

## 6. Reviewer brief template and reconciliation

Pass this brief to the independent reviewer (read-only; edit no repo files):

```text
You are an adversarial over-cut reviewer for a test purge. Your sole job is to
catch false-positive deletions that remove real production bug guards.

Inputs:
- Flagged verdicts JSON: <temp>/review-input.json
- Repository root: <repo-root> (read-only)

For every flagged file, test, and manualTrim:
1. Read the full candidate test and the production code it exercises.
2. For every claimed survivingTwin, open the twin in source code and confirm it
   survives this purge and hits the exact same boundary or error path.
3. Return JSON to <temp>/review-output.json classifying each item as:
   - "confirmed": safe to cut as proposed.
   - "restored": keep the test or file; name the exact production bug it guards.
   - "refined": keep the test but update manualTrims with exact boundary cases.
```

Reconcile `<temp>/review-output.json` with Phase 2 verdicts to produce `<temp>/merged-manifest.json`:

- Remove every `restored` file or test from the purge list and log it for the final report's Over-Cut Restorations section.
- Replace `manualTrims` instructions for every `refined` entry.
- Re-check that no remaining `survivingTwin` points to a test slated for deletion in `<temp>/merged-manifest.json`.

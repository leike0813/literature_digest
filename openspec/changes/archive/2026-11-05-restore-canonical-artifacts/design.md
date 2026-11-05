# Design

## Context

See proposal.md for motivation. Runtime references use positional ref_index internally; metadata_json already carries producer metadata. The historical canonical schemas and projections exist in aggregator commits 5748a71 and c5951a3. Existing profile/classification/scoring is retained.

## Decisions

1. Persist UUID reference identities in existing metadata_json. Validate replacement batches before DELETE; retain surviving-row IDs, reject conflicts/duplicates, and backfill missing stored IDs once in the finalize transaction. Explicit extraction invalidation starts a new identity generation.
2. Port historical closed canonical schemas and field projections, not entire files. Keep internal workset indexes. Project missing semantic reviews into unresolved with semantic_review_missing; reject broken reference links instead of dropping evidence.
3. Render JSON before artifact-schema validation and perform shared cross-artifact identity/mention checks before public JSON writes. Preserve score's independent schema/rubric validation. Remove report_md from public JSON and unused payload signatures; report Markdown remains renderer-derived.
4. Switch check/fix together with final rendering. Invalid explicit canonical inputs fail before writes; no bare-array adapter or independently generated fix-mode identity.
5. Add a shared Bash publish-guard.sh to the aggregator. Compare candidate tar trees against target net changes since exact existing publish/sync/init subjects. Check both remote destinations before replacement, including modes lacking local tracking branches. First publication is allowed; unknown baselines require full equality or review.
6. Repeatable --reviewed-target ref=full-sha binds manual reconciliation review to a precise target snapshot. Stale or malformed acknowledgements fail. Vendor generated README belongs to the temporary main candidate, not the skill-root candidate. Recheck only the skill target after Step 2 fetch to avoid treating this run's main commit as an external change. In multi-package runs, advance an existing main acknowledgement in memory only after this process successfully pushes its own main commit; never adopt a fetched external tip as reviewed.
7. Tests exercise nonempty CLI artifacts, partial citation evidence, same-generation identity persistence, rejection without replacement, and temporary local Git publication. No dependency installation, real repository commits, pushes or releases are part of implementation.

## Execution order

Create artifacts, then implement producer persistence/projection and rendered validation together. Aggregator guard and test updates can proceed independently under separate file ownership. Run coordinated targeted regressions once after integration, then actual full/score-only/French digest/reopen smoke and offline publication scenarios. Record exercised results in tasks.md; do not archive automatically.

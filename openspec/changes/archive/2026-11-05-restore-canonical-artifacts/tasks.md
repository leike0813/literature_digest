# Tasks

## 1. Canonical producer

- [x] 1.1 Persist opaque sourceReferenceId with surviving-row reuse, atomic batch validation and stored-row backfill; verify lifecycle boundaries.
- [x] 1.2 Restore closed canonical References/Citation schemas and projections, shared identities, timeline and complete unresolved mention evidence; remove unused report payload arguments.
- [x] 1.3 Validate rendered JSON and cross-artifact relationships before writes; switch check/fix and report contracts without identity synthesis.
- [x] 1.4 Migrate affected runtime callers, fixtures, behavioral regressions and current skill contracts while retaining classification/profiles/v2.

## 2. Publication protection

- [x] 2.1 Implement shared target reconciliation guard, exact-SHA review acknowledgements and both publication entrypoints, including vendor candidates and rechecks.
- [x] 2.2 Add offline local-Git CLI regressions for target corrections, missing tracking branches, modes, review staleness, tree boundaries and vendor skip/nonzero behavior.

## 3. Acceptance

- [x] 3.1 Run targeted producer/profile/scoring/digest regressions and profile projection check, recording exercised results.
- [x] 3.2 Exercise actual full fr-FR analysis, score-only, standalone translated digest and DB reopen/finalize; inspect nonempty canonical outputs and result mirror.
- [x] 3.3 Exercise offline publication scenarios and strict OpenSpec validation; document residual limits without committing, pushing or publishing real repositories.

## Exercised evidence

- Offline aggregator CLI suite: `python -m unittest discover -s tests -p test_publish_guard.py` — 14 tests passed in 13.271s. All Git writes used temporary local fixture repositories.
- Actual CLI smoke: 16 analysis invocations covered full `fr-FR` qualitative analysis, reference core/metadata review, citation submission, DB reopen/finalize and score-only. Observed one canonical reference, one mapped and one unresolved mention with a shared persistent UUID. The score was `literature_score.v2`; all six French headings rendered in both full analysis and a copied standalone digest package. Actual artifacts passed their schemas; repeated finalization preserved References/Citation bytes and stdout matched the result mirror. The throwaway script and synthetic artifacts were removed.
- `openspec validate restore-canonical-artifacts --strict --no-interactive` passed. `scripts/sync_literature_profiles.py --check` exited zero without modifying the projection.
- Preserved limit: publication remains a non-transactional two-step main/skill operation; a target race discovered after main succeeds can block the skill update while main has already advanced. Non-zh/en citation report localization and downstream historical-score/v2 adaptation were not changed.
- Producer integration: the first 110-test run exposed one error-wording assertion; it was replaced with a valid-to-invalid metadata acceptance transition, not new wording. The expanded 112-test run passed 111 tests and exposed one overreaching report-topic assertion: the existing report does not display topic. That assertion was removed without changing the report template. Final targeted rerun `python -m unittest tests.test_render_final_artifacts` passed all 4 tests in 21.829s, including the previously failing method and both new rendered-schema/non-overwrite regressions. Thus all 112 distinct related test cases have passing exercised results across the integrated run and focused rerun; no single final all-green 112-test invocation is claimed.
- Added renderer boundary coverage includes a schema-valid context with an invalid rendered object, and parameterized invalid matching artifacts (missing/wrong/unknown/wrapped/oversized fields) preserving existing public JSON and registry. ID lifecycle, canonical associations, partial semantic-review evidence, check/fix rejection, score/profile/classification and standalone digest cases were exercised in the integration run.
- Unrelated obsolete-path discovery suites were intentionally not rerun; no dependency installation or real-repository commit/push/publication was performed. Change artifacts remain active for review, not archived.

# Tasks

## 1. Profile catalogue

- [x] 1.1 Define eight canonical profiles, shared writing criteria and resolved rubrics; verify weights, keys and retained quantitative criteria in catalogue tests.
- [x] 1.2 Generate the standalone digest projection with a stdlib synchronization command; verify --check detects drift without writing.

## 2. Classification and runtime

- [x] 2.1 Add classification validation, SQLite persistence and source/profile snapshots; verify low confidence, invalid input and idempotent submission behavior.
- [x] 2.2 Route normal and score-only initialization, status and actual stage prerequisites through classification; verify resume and reclassification invalidate stale dependent results and drafts.
- [x] 2.3 Document classification commands, enums, payload and recovery in the analysis skill and stage guidance; verify documented paths and commands against the CLI.

## 3. Profile-driven digest

- [x] 3.1 Replace STEM-specific slots in analysis validation, DB, schema and templates with neutral slots and persisted profile headings; verify multilingual rendering and section coverage.
- [x] 3.2 Update standalone digest validation, templates, classification and heading translation contract; verify all eight profiles, error shape, overrides and independent installation.
- [x] 3.3 Update digest-generation guidance and examples; verify content density, semantic boundaries and selected profile instructions remain executable.

## 4. Profile-driven scoring

- [x] 4.1 Generate review forms from selected resolved rubrics with locked classification and snapshot identity; verify stale or altered forms are rejected.
- [x] 4.2 Render literature_score.v2 with profile-specific dimensions; update affected callers and fixtures and verify aggregation, N/A, evidence and score-only behavior.
- [x] 4.3 Update scoring guidance, schema and parameter descriptions; verify source-grounded evaluation and distinct classification/assessment confidence are documented.
- [x] 4.4 Standardize all eight profiles on six ordered dimensions with weights 25/20/15/15/15/10; split composite dimensions without dropping criteria and constrain the public schema to six items.
- [x] 4.5 Update the current specs and guidance for six dimensions; verify all-profile scoring, N/A retention, invalid dimension counts and the unchanged digest projection.

## 5. Integration acceptance

- [x] 5.1 Correct project AGENTS, README and development docs to match current entrypoints and contracts; review runtime commands and independent-package boundaries.
- [x] 5.2 Run targeted and full unittest suites, profile synchronization check and strict OpenSpec validation; inspect representative humanities, social science, theoretical and review examples and record results.

## Validation results

- Six-dimension revision: 29 catalogue/scoring/classification/rendering tests, 37 analysis-runtime tests and 9 guidance checks pass (75 total). All eight profiles use six dimensions and weights 25/20/15/15/15/10; N/A retains six entries. Schema rejects five or seven entries. Every existing criterion is retained exactly once per profile, the quantitative rubric is unchanged, and digest projection --check passes without regeneration. Strict OpenSpec validation and whitespace checks pass. This revision did not repeat full discovery or real-paper calibration.
- Shared locked uv environment: 54 targeted classification, catalogue, digest, scoring, DB, rendering and guidance tests pass; 37 analysis-runtime tests pass.
- Full discovery: 184 tests, 47 failures and 31 errors. A clean HEAD export has 158 tests with the same 78 failing scenarios; no new failing scenario. Existing failures reference removed digest runtime scripts and documents.
- Catalogue synchronization check, strict OpenSpec validation, Python/JSON syntax and git diff whitespace checks pass.
- Both skill packages run independently. Six synthetic social-science, qualitative, historical, normative, formal and review samples render their selected headings; sample artifacts are under /tmp/literature-profile-smoke-zoktvaho.
- New rubric weights have not been calibrated against real humanities or social-science literature. No dependency installation, Git commit or change archive was performed.

Commands (Python uses `env PYTHONDONTWRITEBYTECODE=1 uv run --project "/home/joshua/.ar" --locked --no-sync --`):

```bash
python -m unittest tests.test_literature_classification tests.test_literature_scoring tests.test_digest_profiles tests.test_literature_profiles tests.test_runtime_db tests.test_render_final_artifacts tests.test_literature_analysis_guidance
python -m unittest tests.test_literature_analysis_runtime
python -m unittest discover -s tests
python scripts/sync_literature_profiles.py --check
openspec validate add-literature-classification-profiles --strict
git diff --check
```

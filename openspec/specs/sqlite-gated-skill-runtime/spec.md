# sqlite-gated-skill-runtime Specification

## Purpose
TBD - created by archiving change preserve-full-guidance-while-slimming-skill-md. Update Purpose after archive.
## Requirements
### Requirement: Gate References SHALL Resolve To Rich Guidance

The gate payload MUST reference documents that carry the detailed guidance for the current action, not summary-only placeholders.

#### Scenario: Gate emits instruction refs
- **WHEN** the gate returns `instruction_refs`
- **THEN** those references resolve to step/contract docs containing substantive operational guidance
- **AND** the agent does not need to fall back to deleted content from an old monolithic `SKILL.md`

#### Scenario: Gate emits current execution note
- **WHEN** the gate returns a current `next_action`
- **THEN** it also returns an `execution_note` that captures the action's most important immediate instruction

### Requirement: Render Mode SHALL Allow Only Output-Directory Override

The DB-authoritative final render mode SHALL allow an explicit output-directory override but SHALL continue rejecting late input-source overrides.

#### Scenario: Final render uses explicit output directory
- **WHEN** `render_and_validate --mode render` receives `--out-dir`
- **THEN** the runtime writes the fixed artifact filenames into that directory
- **AND** it still reads render content only from the database

#### Scenario: Final render rejects late source overrides
- **WHEN** `render_and_validate --mode render` receives `--source-path`, `--preprocess-artifact`, or `--in`
- **THEN** the runtime fails with a schema-compatible error payload

### Requirement: Gate SHALL Route Suspicious Stage-4 Worksets To Split Review

The SQLite-gated runtime MUST expose `persist_reference_entry_splits` as a stage-4 action when grouped-entry suspicion remains after reference workset preparation.

#### Scenario: Stage 4 grouped-entry suspicion

- **GIVEN** `prepare_references_workset` has prepared reference entries and candidates
- **AND** grouped-entry suspicion remains
- **WHEN** gate evaluates the workflow state
- **THEN** `next_action` is `persist_reference_entry_splits`
- **AND** `execution_note` explains that this step only fixes raw entry boundaries

### Requirement: Main-Path Actions SHALL Emit Receipts

The SQLite-gated runtime SHALL persist receipts for successful scripted main-path actions.

#### Scenario: Successful stage action writes receipt
- **WHEN** a main-path action succeeds
- **THEN** the runtime writes or updates an `action_receipts` row for that action

#### Scenario: Upstream rerun invalidates downstream receipts
- **WHEN** an earlier main-path action reruns successfully
- **THEN** the runtime deletes receipts for downstream actions whose outputs are no longer trustworthy

### Requirement: Citation Timeline And Summary SHALL Ground On Persisted Citation Items

Stage-5 aggregate outputs SHALL reference only citation items that completed item-level semantic persistence.

#### Scenario: Timeline references missing citation item
- **WHEN** `persist_citation_timeline` receives a `ref_index` that is absent from `citation_items`
- **THEN** the runtime rejects the payload

#### Scenario: Summary basis references missing citation item
- **WHEN** `persist_citation_summary` receives `basis.key_ref_indexes` containing a `ref_index` absent from `citation_items`
- **THEN** the runtime rejects the payload

### Requirement: Gate separates normal execution commands from repair SQL

The sqlite-gated runtime MUST distinguish normal-path script invocation guidance from repair SQL guidance in its gate payloads.

#### Scenario: Gate emits the correct hint type for the current action

- **WHEN** a gate payload is emitted
- **THEN** non-repair actions surface `command_example`
- **AND** repair actions surface `sql_examples`
- **AND** the two hint types are not redundantly returned together for the same action

### Requirement: Gate SHALL Start New Runs With Runtime Path Confirmation

The SQLite-gated runtime MUST direct new runs to confirm runtime paths before bootstrap.

#### Scenario: DB missing
- **WHEN** `gate_runtime.py` runs and the runtime DB does not exist
- **THEN** it returns `next_action = confirm_runtime_paths`
- **AND** `execution_note` tells the agent to capture shell cwd before calling any skill script.

### Requirement: Render Result Mirror SHALL Use Persisted Result Path

The final render result mirror file MUST use the DB-backed result JSON path.

#### Scenario: Render writes mirror JSON
- **WHEN** `render_and_validate --mode render` completes or fails with a schema-compatible payload
- **THEN** it writes the same JSON object to `runtime_inputs.result_json_path`
- **AND** that mirror path is resolved from SQLite for new runs.

### Requirement: Gate SHALL Route Bootstrap To Runtime Template Persistence

The SQLite-gated runtime SHALL expose `persist_render_templates` as the required action immediately after bootstrap succeeds.

#### Scenario: Bootstrap receipt exists

- **WHEN** `bootstrap_runtime_db` has completed successfully
- **THEN** gate returns `next_action = persist_render_templates`
- **AND** `normalize_source` remains blocked until runtime template paths and receipts exist

### Requirement: Gate And Render SHALL Require Runtime Template Receipts

The runtime SHALL treat persisted runtime templates as a first-class prerequisite for new render workflows.

#### Scenario: Missing template receipt before render

- **WHEN** stage 6 is reached without a `persist_render_templates` receipt in a new workflow
- **THEN** gate does not allow `render_and_validate`
- **AND** render fails with a schema-compatible error payload if invoked anyway

### Requirement: LaTeX Runtime Metadata

The runtime SHALL persist LaTeX normalization metadata for later stages and auditing.

#### Scenario: LaTeX normalization succeeds

- **WHEN** `normalize_source` processes a `.tex` file or LaTeX project directory
- **THEN** `source_documents.normalized_source.metadata_json` includes `source_type`, `detection_method`, `conversion_backend`, and any resolved `main_tex_path` / `included_tex_files` / `bib_files`

### Requirement: Citekey-Aware Citation Workset

The citation workset SHALL allow mentions to carry citekey hints and references to expose citekey aliases through metadata without changing public output schema.

#### Scenario: Reference item has citekey metadata

- **WHEN** a reference item originates from `\bibitem` or `.bib`
- **THEN** its metadata retains the citekey or bibitem key for citekey-first mention mapping

### Requirement: Runtime Diagnostics SHALL Have Active Lifecycle

Runtime errors and warnings SHALL distinguish active diagnostics from historical
audit records without changing the public stdout schema.

#### Scenario: Recovered error does not pollute final payload

- **GIVEN** a stage records a runtime error
- **AND** the same stage is later completed successfully
- **WHEN** final stdout payload is built
- **THEN** the stale error is not returned in `error`
- **AND** the historical error remains available in SQLite for audit.

#### Scenario: Final warnings are aggregated

- **GIVEN** many active warnings share the same warning category
- **WHEN** final stdout payload is built
- **THEN** `warnings` contains a concise category-level string
- **AND** the stdout JSON schema remains unchanged.

### Requirement: Gate SHALL Expose Formal Repair Command

The SQLite-gated runtime SHALL provide a scripted repair command when the gate
routes execution to `repair_db_state`.

#### Scenario: Missing prerequisites route to repair command

- **WHEN** gate detects missing prerequisites for the current stage
- **THEN** `next_action` is `repair_db_state`
- **AND** `command_example.command` invokes `scripts/stage_runtime.py repair_db_state`
- **AND** SQL examples are treated as secondary diagnostic guidance.

### Requirement: Built-In Runtime Templates MAY Auto-Persist

The runtime SHALL allow built-in `zh-*` and `en-*` templates to be persisted
without an agent-authored template payload.

#### Scenario: Chinese or English target language

- **GIVEN** `runtime_inputs.language` starts with `zh` or `en`
- **WHEN** `persist_render_templates` is called without a payload file
- **THEN** the runtime copies the matching repository templates into the
  runtime templates directory
- **AND** records their paths in SQLite.

### Requirement: UTF-8 SHALL Be Explicit For Script IO

Runtime scripts SHALL explicitly use UTF-8 for JSON payload files and terminal
output where supported.

#### Scenario: Non-ASCII payload path or content

- **WHEN** a payload file contains non-ASCII text
- **THEN** the runtime reads and writes it as UTF-8
- **AND** stdout remains valid JSON text.

### Requirement: Runtime SHALL Persist Matching Metadata In SQLite

The SQLite-gated runtime SHALL store literature matching metadata in a dedicated DB table and use that table as the only render source for the public sidecar.

#### Scenario: Matching metadata persistence succeeds

- **WHEN** `persist_outline_and_scopes` receives valid matching metadata
- **THEN** the runtime writes it to SQLite
- **AND** subsequent render reads the DB value instead of recomputing it.

#### Scenario: Invalid matching metadata is rejected

- **WHEN** matching metadata is missing required fields, uses the wrong schema, has non-array fields, has non-string array items, or exceeds field limits
- **THEN** `persist_outline_and_scopes` fails
- **AND** the workflow does not advance.

### Requirement: Runtime SHALL Render And Validate Matching Metadata Artifact

The final render path SHALL materialize, register, and validate `literature_matching_metadata.json`.

#### Scenario: Render registers matching metadata artifact

- **WHEN** `render_and_validate --mode render` completes
- **THEN** `artifact_registry` contains `literature_matching_metadata_path`
- **AND** `build_public_output_payload()` returns that absolute path.

#### Scenario: Check mode validates matching metadata file

- **WHEN** `render_and_validate --mode check` receives a non-empty `literature_matching_metadata_path`
- **THEN** it validates the referenced JSON object against the v1 shape.

### Requirement: DB-Backed Reference Quality Directives

The SQLite-gated runtime SHALL store active Stage 4 reference quality issues in DB and expose them through gate payloads.

#### Scenario: Gate reports hard block directives

- **GIVEN** active `reference_quality_issues` with `severity = "hard_block"`
- **WHEN** `gate_runtime.py` is run
- **THEN** the payload SHALL include `quality_directives.kind = "stage4_reference_quality"`
- **AND** `quality_directives.severity = "hard_block"`
- **AND** every issue SHALL include `issue_id`, `entry_index`, `ref_index`, `reason_code`, `field`, `current_value`, `raw_excerpt`, and `recommendation`.

#### Scenario: Gate reports soft warning review directives

- **GIVEN** active `reference_quality_issues` with only `severity = "warning"`
- **WHEN** `gate_runtime.py` is run
- **THEN** the payload SHALL route to or describe `review_reference_quality`
- **AND** `quality_directives` SHALL explain that every warning must be corrected or explicitly accepted.

### Requirement: Gate Directives Preserve Original Reference Title Language

The SQLite-gated runtime SHALL present Stage 4 quality directives in a way that preserves original reference title language and script.

#### Scenario: Hard-block command guidance avoids translation

- **GIVEN** active Stage 4 `reference_quality_issues`
- **WHEN** `gate_runtime.py` returns `quality_directives` and `command_example`
- **THEN** the execution note and command notes SHALL instruct the agent to recover the original cited title from raw/candidates
- **AND** SHALL explicitly forbid translating, Anglicizing, or romanizing titles to satisfy the quality gate.

### Requirement: Runtime SHALL Persist Deterministic Reference Preprocess Quality

The SQLite-gated runtime SHALL store the deterministic reference preprocess quality snapshot in DB and SHALL use that DB row as the only authority for allowing reference extraction abandonment.

#### Scenario: Quality snapshot is DB-backed

- **WHEN** `prepare_references_workset` completes
- **THEN** `reference_preprocess_quality` contains the schema/version, metric values, triggered signal names, and `file_quality_low`.

#### Scenario: Payload cannot spoof low-quality status

- **WHEN** `decide_reference_extraction` receives `decision = "abandon"`
- **AND** DB state does not contain a deterministic `file_quality_low = true` snapshot
- **THEN** the runtime rejects the action regardless of the payload contents.

### Requirement: Gate SHALL Expose Guarded Reference Extraction Decision

The gate SHALL route low-quality reference preprocess results through `decide_reference_extraction` and SHALL explain that abandonment is optional but only allowed because of the deterministic DB-backed signal.

#### Scenario: Gate emits decision command example

- **GIVEN** workflow state is `stage_4_references / decide_reference_extraction`
- **WHEN** `gate_runtime.py` runs
- **THEN** the payload contains a command example with both `continue` and `abandon` payload examples
- **AND** the execution note states that the gate/runtime will verify the DB-backed low-quality signal.

### Requirement: Runtime SHALL Support Reference-Free Citation Preconditions

When reference extraction has been verified as abandoned, gate and render prerequisites SHALL require Stage 5 action receipts but SHALL NOT require non-empty reference/citation mapping tables.

#### Scenario: Stage 6 allows reference-free render

- **GIVEN** reference extraction is verified abandoned
- **AND** Stage 5 actions completed with receipts
- **WHEN** gate evaluates Stage 6
- **THEN** missing non-empty `reference_items`, `citation_workset_items`, or `citation_items` do not route to repair.

#### Scenario: Normal render remains strict

- **GIVEN** reference extraction is not abandoned
- **WHEN** Stage 6 lacks non-empty reference or citation mapping rows
- **THEN** gate and render prerequisites reject the state as before.

### Requirement: Gate Directives For Placeholder Reference Titles

The SQLite-gated runtime SHALL expose placeholder title hard blocks through the existing Stage 4 quality directive contract.

#### Scenario: Gate reports placeholder title repair instructions

- **GIVEN** active `reference_quality_issues` with `reason_code = "placeholder_title"`
- **WHEN** `gate_runtime.py` is run
- **THEN** the payload SHALL include `quality_directives.kind = "stage4_reference_quality"`
- **AND** the issue SHALL include `entry_index`, `ref_index`, `current_value`, `raw_excerpt`, and `recommendation`
- **AND** the recommendation SHALL tell the agent to recover the cited title from raw/candidates or omit the unrecoverable row.

### Requirement: Gate Guides Rich Reference Metadata Completion

The SQLite-gated runtime SHALL expose missing rich reference metadata evidence through existing Stage 4 quality directives.

#### Scenario: Gate reports rich metadata warning

- **GIVEN** active `reference_quality_issues` with `reason_code = "rich_metadata_evidence_missing"`
- **WHEN** `gate_runtime.py` is run
- **THEN** the payload SHALL route the agent to `review_reference_quality`
- **AND** the issue SHALL include evidence and a recommendation to add supported fields or explicitly accept the warning when unreliable.

### Requirement: DB-Backed Reference Metadata Enrichment

The SQLite-gated runtime SHALL use a DB-backed workset and receipt to prove reference metadata enrichment was prepared and persisted before normal citation analysis.

#### Scenario: Gate requires enrichment receipt in normal mode

- **GIVEN** reference extraction is not abandoned
- **WHEN** gate evaluates Stage 5 or final render prerequisites
- **THEN** it SHALL require `action_receipts.persist_reference_metadata_enrichment`.

#### Scenario: Persist validates against DB workset

- **WHEN** `persist_reference_metadata_enrichment` is called
- **THEN** it SHALL require every submitted `ref_index` to exist in `reference_metadata_enrichment_workset`
- **AND** it SHALL reject missing, duplicate, or unknown `ref_index` values.

#### Scenario: Single-writer subagent policy

- **WHEN** gate returns reference metadata enrichment instructions
- **THEN** it SHALL allow subagent drafting only as an analysis aid
- **AND** it SHALL instruct that only the main agent submits the merged persist payload.

### Requirement: Runtime SHALL Persist Scoring As DB-Backed State

The runtime SHALL persist one normalized computed literature score in SQLite and SHALL use that row as the only semantic source for score rendering.

#### Scenario: Valid scoring payload is persisted

- **WHEN** literature scoring validation and calculation succeed
- **THEN** the normalized result is stored with its rubric identity
- **AND** `persist_literature_score` records a successful action receipt.

#### Scenario: Score artifact is re-rendered

- **WHEN** finalization reruns after valid score state exists
- **THEN** the artifact is rebuilt from SQLite rather than from an agent-authored public JSON file.

### Requirement: Runtime SHALL Persist A Per-Run Rubric Snapshot

Initialization SHALL persist the profile catalogue and score-template snapshot paths. Classification SHALL select and persist the profile and resolved scoring rubric used throughout the run.

#### Scenario: Runtime initializes

- **WHEN** init_runtime persists built-in assets
- **THEN** profile catalogue and score-template paths are available for classification

#### Scenario: Classification completes

- **WHEN** classification is accepted
- **THEN** the selected digest profile and resolved rubric snapshot are persisted for that run

### Requirement: Classification SHALL Be Persisted And Recoverable

SQLite SHALL retain classification and the selected profile snapshot as the authority for digest and scoring. Identical classification submissions SHALL be idempotent. Changed classification SHALL invalidate dependent semantic state, receipts and artifact registrations. Missing classification SHALL route resumed runs to classification before later actions.

#### Scenario: Classification changes

- **WHEN** a run is reclassified
- **THEN** old digest, score and downstream completion state cannot authorize final rendering
- **AND** workflow returns to planning or score-only assessment as appropriate

#### Scenario: Classification is submitted twice

- **WHEN** the same classification and selected definition are submitted again
- **THEN** existing valid downstream state is preserved

#### Scenario: Resume lacks classification

- **WHEN** an existing normalized run has no classification
- **THEN** status requests classification and later semantic submission or rendering is blocked

### Requirement: Digest Rendering SHALL Use Persisted Profile Definitions

Digest persistence SHALL validate neutral structured slots and section coverage. Rendering SHALL read headings and ordered sections from the persisted selected profile, including translated headings when requested, and SHALL read digest content from SQLite.

#### Scenario: Interpretive digest is rendered

- **WHEN** historical or textual interpretation is the persisted profile
- **THEN** rendered headings describe materials, interpretation and boundaries rather than mandatory experimental reproducibility

### Requirement: Gate SHALL Route Mode-Aware Scoring Actions

Workflow and status SHALL require classification after normalization in both modes. Normal mode SHALL score after digest; score-only SHALL score after classification without requiring outline, scopes or digest rows.

#### Scenario: Normal mode reaches scoring

- **WHEN** classification and digest have successful receipts and scoring does not
- **THEN** status returns the scoring action, instruction reference and generated review form contract

#### Scenario: Score-only mode reaches scoring

- **WHEN** normalization and classification succeed with score_only=true
- **THEN** status routes to scoring without requiring outline, scopes or digest rows

### Requirement: Render Preconditions SHALL Depend On Run Mode

Runtime SHALL enforce classification and profile consistency for all renders, plus separate full and score-only prerequisites, while keeping the stable stdout shape.

#### Scenario: Full render prerequisites

- **WHEN** a full run is finalized
- **THEN** classification, selected profile, score state and scoring receipt are required with the existing full-analysis prerequisites

#### Scenario: Score-only render prerequisites

- **WHEN** a score-only run is finalized
- **THEN** normalized source, classification, selected profile, runtime assets, score state and scoring receipt are required
- **AND** digest, references, citation, outline and scope data are not required

### Requirement: Scoring Recovery SHALL Preserve Independent Downstream Work

Receipt invalidation and repair SHALL follow actual data dependencies rather than treating scoring as a dependency of reference or citation semantics.

#### Scenario: Source normalization reruns

- **WHEN** normalized source is replaced
- **THEN** the scoring receipt and all downstream receipts are invalidated.

#### Scenario: Scoring reruns after downstream work

- **WHEN** scoring is persisted again without changing normalized source
- **THEN** final render is invalidated
- **AND** valid reference and citation receipts remain intact.

#### Scenario: Missing score is repaired in an otherwise advanced run

- **WHEN** downstream receipts exist but score state or its receipt is missing
- **THEN** repair routes to scoring first
- **AND** subsequently routes to the first missing downstream action or final render.

### Requirement: Runtime SHALL Persist Source Identity As Structured State

The SQLite runtime SHALL persist the analysis-plan source identity separately from runtime parameters and SHALL expose one deterministic effective identity for reference API resolution.

#### Scenario: Parameter identity takes precedence
- **WHEN** both a valid runtime parameter identity and a persisted analysis-plan identity exist
- **THEN** the effective identity is the runtime parameter identity
- **AND** the identity source is recorded for audit

#### Scenario: No effective identity exists
- **WHEN** neither source provides a valid DOI or arXiv identifier
- **THEN** API resolution is recorded as skipped
- **AND** reference preparation continues normally

### Requirement: Provider Fetches SHALL Be Cached And Auditable

The runtime SHALL persist provider status, bounded response data, response hash, fetch time, and error details per canonical source identifier so repeated preparation in one run is deterministic.

#### Scenario: Stable boundaries are re-prepared
- **WHEN** a provider was already attempted for the effective identifier in the current run
- **THEN** runtime reuses the persisted outcome instead of repeating the network request

#### Scenario: Provider response is malformed or unavailable
- **WHEN** a provider returns an unusable response or request failure
- **THEN** runtime persists a failed or empty fetch outcome
- **AND** emits a warning without setting the workflow error

### Requirement: API Match Decisions SHALL Be DB-Backed

The runtime SHALL persist one resolution decision per local reference entry, including acceptance status, provider record identity, match basis, match score, and normalized candidate data.

#### Scenario: Match is accepted
- **WHEN** a provider candidate satisfies the deterministic completeness, uniqueness, and quality gates
- **THEN** its accepted normalized item is persisted with internal resolution provenance

#### Scenario: Match is unresolved
- **WHEN** a candidate is incomplete, ambiguous, conflicting, or below threshold
- **THEN** the local entry remains unresolved
- **AND** the reason is available in the API audit state

### Requirement: API Resolution Receipts SHALL Respect Reference Invalidation

The runtime SHALL record API resolution as a scripted substep and invalidate match decisions whenever prepared reference boundaries or effective source identity change.

#### Scenario: Split review changes boundaries
- **WHEN** corrected reference boundaries are persisted
- **THEN** prior per-entry match decisions and downstream reference receipts are cleared
- **AND** a cached provider response for the same effective identity remains reusable

#### Scenario: Split workset is filtered by accepted coverage
- **WHEN** API resolution runs against prepared suspect blocks
- **THEN** each suspect block maps to stable local entry indexes
- **AND** prepare receipts and workflow state count only blocks with at least one unresolved entry
- **AND** a submitted partial split review is combined transactionally with runtime-owned keep decisions for fully accepted blocks

#### Scenario: Effective identity changes
- **WHEN** the effective DOI or arXiv identity changes before reference resolution
- **THEN** prior provider cache and match decisions no longer authorize reference persistence

### Requirement: Partial Reference Persistence SHALL Preserve Single-Writer Semantics

API-resolved items and agent-reviewed unresolved items SHALL be combined through one runtime-owned transactional persistence path.

#### Scenario: Agent submits unresolved reviews
- **WHEN** the payload covers every unresolved reference key exactly once
- **THEN** runtime validates the combined set
- **AND** replaces `reference_items` atomically with the complete local-order result

#### Scenario: Agent attempts to submit an API-resolved key
- **WHEN** `reference_reviews[]` includes a protected API-resolved key
- **THEN** runtime rejects it as outside the active workset


## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Runtime SHALL Persist A Per-Run Rubric Snapshot

Initialization SHALL persist the profile catalogue and score-template snapshot paths. Classification SHALL select and persist the profile and resolved scoring rubric used throughout the run.

#### Scenario: Runtime initializes
- **WHEN** init_runtime persists built-in assets
- **THEN** profile catalogue and score-template paths are available for classification

#### Scenario: Classification completes
- **WHEN** classification is accepted
- **THEN** the selected digest profile and resolved rubric snapshot are persisted for that run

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

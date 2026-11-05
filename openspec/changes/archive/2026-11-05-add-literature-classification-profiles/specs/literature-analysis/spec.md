## ADDED Requirements

### Requirement: Analysis SHALL Classify Before Planning And Assessment

Both analysis modes SHALL classify normalized source content before digest or scoring. Normal analysis SHALL continue to planning, digest, scoring and reference analysis; score-only SHALL continue from classification directly to scoring. The agent SHALL use the same persisted classification for digest and assessment.

#### Scenario: Full analysis initializes
- **WHEN** normalization completes in a normal run
- **THEN** the next action is persist_literature_classification and planning follows successful classification

#### Scenario: Digest and scoring share a profile
- **WHEN** digest and scoring are prepared in the same run
- **THEN** they use the same persisted profile and snapshot

## MODIFIED Requirements

### Requirement: Literature Analysis SHALL Support Score-Only Runs

The Skill SHALL accept a boolean score_only parameter with default false and persist the mode at initialization. Score-only SHALL require normalization, classification and assessment, without requiring analysis planning, digest, references or citation analysis.

#### Scenario: Score-only run initializes
- **WHEN** init_runtime receives score_only=true
- **THEN** source normalization completes and the next action is persist_literature_classification
- **AND** successful classification routes to persist_literature_score

#### Scenario: Score-only run succeeds
- **WHEN** scoring succeeds in a score-only run
- **THEN** literature_score_path is a non-empty absolute path
- **AND** digest_path, references_path, citation_analysis_path and literature_matching_metadata_path are empty strings
- **AND** citation_analysis_report_path is absent

#### Scenario: Disallowed score-only action is invoked
- **WHEN** a score-only run invokes analysis plan, digest, references or citation analysis
- **THEN** runtime returns a structured mode error and points to the first incomplete classification or scoring action

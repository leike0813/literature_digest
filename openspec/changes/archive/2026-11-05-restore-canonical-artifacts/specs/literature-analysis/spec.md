# Spec Delta

## ADDED Requirements

### Requirement: Public Reference Identity SHALL Be Producer Owned

The producer SHALL emit source_reference_artifact.v1 with references containing opaque sourceReferenceId, extraction, bibliography and matching. Identity SHALL be persisted independently of position, DOI, title or content, remain stable for surviving references within a runtime generation, and be shared by citation items and timeline sourceReferenceIds.

#### Scenario: Reference review and rendering repeat
- **WHEN** core or metadata review updates a surviving reference or finalization repeats after reopening the runtime
- **THEN** the reference retains its sourceReferenceId and all citation associations use that identity

#### Scenario: Extraction creates a new reference generation
- **WHEN** the runtime explicitly invalidates and clears the reference set before extracting it again
- **THEN** newly created references receive new opaque identities without content-based guesses

#### Scenario: Conflicting identity is submitted internally
- **WHEN** a replacement would duplicate an identity or conflict with a surviving row's identity
- **THEN** persistence rejects it without removing the existing references

### Requirement: Citation Artifact SHALL Preserve Canonical Evidence

The producer SHALL emit citation_analysis_artifact.v1 with meta, summary, timeline, items and unresolved, without report_md or internal reference indexes. Every item and timeline identity SHALL belong to the emitted References artifact. All persisted filtered citation mentions SHALL occur exactly once in item mentions or unresolved.

#### Scenario: Nonempty full analysis completes
- **WHEN** the source contains a mapped citation and an unknown citation
- **THEN** the mapped item and timeline share a References identity and the unknown mention retains its source evidence in unresolved

#### Scenario: Semantic reviews are partial
- **WHEN** a mapped workset mention has no semantic review
- **THEN** analysis still succeeds and preserves that mention in unresolved with reason semantic_review_missing without inventing semantic text

#### Scenario: Citation association is corrupt
- **WHEN** a citation or timeline references a missing reference or omits persisted mention evidence
- **THEN** rendering fails with a structured error before replacing public JSON files

### Requirement: Rendered JSON SHALL Be Validated As Artifacts

References, Citation and matching metadata SHALL be validated after template rendering against their artifact schemas before writing public files. Matching metadata SHALL be a closed flat literature_matching_metadata.v1 object. Citation Markdown SHALL remain an independently derived report.

#### Scenario: Template emits valid JSON with an invalid shape
- **WHEN** rendering produces syntactically valid JSON that violates an artifact schema
- **THEN** finalization returns a structured error without replacing existing public JSON or registering successful output

#### Scenario: Fix receives noncanonical data
- **WHEN** fix receives a bare references array, a reference without identity, or an invalid citation artifact
- **THEN** it rejects the input before overwriting existing artifacts and does not synthesize reference identities

#### Scenario: Preserved profile workflows run
- **WHEN** a full or score-only analysis uses a supported profile, or a digest provides non-Chinese/non-English heading translations
- **THEN** classification gates, six-dimension literature_score.v2 and the selected translated digest headings remain effective

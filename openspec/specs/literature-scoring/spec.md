## Purpose
Define a source-grounded, auditable paper scoring capability that separates observed scientific quality from assessment confidence and renders one stable machine-consumable artifact.

## Requirements
### Requirement: Scoring SHALL Use A Fixed Six-Dimension Rubric

The scorer SHALL select a canonical rubric from the persisted classification. Every profile SHALL use exactly six dimensions weighted 25/20/15/15/15/10 percent in order, with writing quality last. Quantitative empirical assessment SHALL retain its original criteria. Other profiles SHALL use their specialized dimensions. The catalogue SHALL own keys, prompts, ordering, weights and maxima.

#### Scenario: Complete empirical-paper assessment

- **WHEN** a quantitative empirical review is submitted with all criteria scored
- **THEN** runtime computes the original six dimension scores and weighted quality total

#### Scenario: Specialized profiles use the same output size

- **WHEN** any non-quantitative profile is assessed
- **THEN** its review form and public score contain exactly six dimensions with the shared ordered weights
- **AND** its dimension names and criteria describe its own research paradigm

#### Scenario: Review form is generated from the rubric

- **WHEN** the scoring stage is prepared
- **THEN** runtime prepopulates the selected profile, classification and all dimension and criterion definitions in rubric order
- **AND** the agent supplies only semantic answers

#### Scenario: Agent changes a runtime-owned scoring field

- **WHEN** a submitted draft changes a locked classification or rubric field
- **THEN** runtime rejects it with score_review_invalid and locked_field_changed

#### Scenario: Agent submits runtime-owned scoring fields

- **WHEN** a draft changes weights, maxima, names, keys, prompts or ordering
- **THEN** runtime rejects it with score_review_invalid and locked_field_changed

### Requirement: Scoring SHALL Separate Quality And Confidence

The public score artifact SHALL expose `overall_score`, `confidence`, and `confidence_adjusted_score`, where the adjusted score is the product of the first two values.

#### Scenario: Score calculation succeeds

- **WHEN** the semantic scoring payload is valid
- **THEN** `overall_score` is the effective-weighted mean of active dimension scores
- **AND** `confidence` is the effective-weighted mean of active dimension confidences
- **AND** `confidence_adjusted_score` equals `overall_score * confidence`.

#### Scenario: Values require rounding

- **WHEN** a derived score has more precision than the public contract allows
- **THEN** scores are rounded half-up to one decimal place
- **AND** confidence is rounded half-up to two decimal places.

### Requirement: Scoring SHALL Support Inapplicable Criteria

The scorer SHALL distinguish genuinely inapplicable criteria from low scores or weak evidence, using the selected profile's complete criterion set.

#### Scenario: Some criteria in a dimension are inapplicable

- **WHEN** a dimension contains both not_applicable and scored criteria
- **THEN** its score is normalized over applicable maxima and retains its configured weight

#### Scenario: Entire dimension is inapplicable

- **WHEN** every criterion in a dimension is not_applicable
- **THEN** its score and confidence are null, its effective weight is zero and its configured weight is proportionally redistributed with a warning
- **AND** the dimension remains present so the artifact still contains exactly six dimensions

#### Scenario: Nothing is scorable

- **WHEN** all selected dimensions have no applicable criteria
- **THEN** runtime rejects the payload with score_payload_invalid

### Requirement: Scoring SHALL Be Grounded In Normalized Source Evidence

Every positive source quotation submitted as evidence SHALL resolve to the normalized source, and scoring SHALL NOT depend on external reputation or impact signals. The runtime SHALL derive the public evidence line range from the located quotation.

#### Scenario: Evidence matches source lines

- **WHEN** an evidence quote matches the normalized source after NFKC normalization, case folding, whitespace normalization, and punctuation normalization
- **THEN** the runtime accepts that evidence item
- **AND** records the earliest matching source line range.

#### Scenario: Evidence requires fuzzy location

- **WHEN** no exact normalized match exists and the normalized quotation contains at least 8 characters
- **THEN** the runtime searches continuous one-to-five-line windows using character bigrams for 8–11 characters and character trigrams for longer quotations
- **AND** accepts the earliest best match when similarity is at least 0.45.

#### Scenario: Evidence is fabricated or misplaced

- **WHEN** an evidence quote has no acceptable exact or fuzzy source match
- **THEN** the runtime rejects the form with `score_review_invalid`
- **AND** reports the criterion, evidence index, best similarity, and candidate line range.

#### Scenario: Paper does not report a property

- **WHEN** a criterion is scored from the absence of reporting
- **THEN** its evidence quotation array may be empty
- **AND** its reason must explicitly state the observed absence.

### Requirement: Scoring SHALL Validate Complete Canonical Coverage

Runtime SHALL generate a self-describing review form for the selected profile, classification, rubric and source snapshot. The agent SHALL supply only dimension confidence and summaries, criterion applicability, scores, reasons and evidence quotations. Classification SHALL be locked rather than selected again during scoring.

#### Scenario: Review form is prepared

- **WHEN** scoring prerequisites exist
- **THEN** runtime writes distinct original and draft forms and returns their paths, editable fields and submit command

#### Scenario: Prepare is repeated for the same form

- **WHEN** source, classification and rubric snapshots are unchanged
- **THEN** prepare returns the same identity and paths without overwriting the draft

#### Scenario: Form source or rubric is stale

- **WHEN** a submitted form differs from the current source, classification or rubric snapshot
- **THEN** runtime rejects it with score_review_invalid and stale_form

#### Scenario: Coverage or enum is invalid

- **WHEN** a required answer is incomplete, an applicable score is invalid or an inapplicable criterion has a score
- **THEN** runtime rejects the draft with score_review_invalid and identifies the affected field

#### Scenario: Coverage is exact

- **WHEN** all locked definitions match and all editable answers are valid
- **THEN** runtime derives statuses and evidence line ranges and persists the computed literature_score.v2 assessment

### Requirement: Runtime SHALL Render One Stable Score Artifact

Runtime SHALL render, validate and register literature_score.json from DB-backed state. The artifact SHALL use literature_score.v2 and contain literature_classification, rubric_id, the three aggregate values and all six selected dimensions and their criteria. Definitions SHALL match the selected rubric, and the public schema SHALL reject any dimension count other than six.

#### Scenario: Score artifact is rendered

- **WHEN** valid scoring state is finalized
- **THEN** literature_score.json contains the selected classification and complete rubric results
- **AND** artifact_registry records its absolute literature_score_path

#### Scenario: Public dimension count is invalid

- **WHEN** a public score contains fewer or more than six dimensions
- **THEN** schema validation rejects the score

#### Scenario: A criterion is inapplicable

- **WHEN** a canonical criterion is not_applicable
- **THEN** it remains in the artifact with null score, maximum score and reason
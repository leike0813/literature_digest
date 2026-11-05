# literature-classification Specification

## Purpose

Define source-grounded literature classification that selects appropriate digest outlines and assessment rubrics across empirical, interpretive, conceptual, formal and synthetic research while retaining independent skill distribution.

## Requirements
### Requirement: Classification SHALL Describe Discipline And Research Paradigm

The LLM SHALL classify normalized source content using discipline labels, one profile identifier, confidence and a reason. Profiles SHALL be quantitative_empirical, qualitative_empirical, interpretive_historical, conceptual_normative, formal_theoretical, review_synthesis, mixed_methods or general. Selection SHALL follow the main argument and evidence rather than discipline labels alone.

#### Scenario: Quantitative social science

- **WHEN** social science research primarily tests claims with quantitative observations
- **THEN** its discipline labels describe the field and its profile is quantitative_empirical

#### Scenario: Humanities argument

- **WHEN** the source primarily interprets historical texts or develops normative arguments
- **THEN** its profile distinguishes interpretive_historical from conceptual_normative and formal_theoretical

### Requirement: Uncertain Classification SHALL Use General Requirements

Low-confidence classification SHALL select general and emit a classification warning. Classification confidence SHALL NOT directly reduce the research quality score. Invalid classification structure or unknown profile identifiers SHALL fail validation without advancing the workflow.

#### Scenario: Insufficient evidence for a specialized profile

- **WHEN** classification confidence is low
- **THEN** both digest and scoring use general requirements and retain the reason and warning

#### Scenario: Unsupported profile submitted

- **WHEN** a classification names an unknown profile
- **THEN** the runtime returns a structured validation error

### Requirement: Profile Definitions SHALL Support Independent Skill Distribution

One canonical catalogue SHALL define profile descriptions, digest headings and content requirements, rubric dimensions, criteria and weights. Digest-only distribution SHALL contain a generated projection of digest definitions and SHALL run without the analysis skill installed.

#### Scenario: Catalogue projection is checked

- **WHEN** the digest projection differs from its canonical definition
- **THEN** the synchronization check fails without rewriting files

#### Scenario: Digest skill is installed alone

- **WHEN** only the digest skill package is available
- **THEN** classification validation and digest rendering use its local catalogue

# literature-digest Specification

## Purpose

Define the digest-only `literature-digest` skill contract for source normalization, LLM-authored structured summaries, template rendering, and stable Markdown/JSON outputs.

## Requirements
### Requirement: Digest-Only Input And Output Contract

`literature-digest` SHALL read `source_path` and `language` from the prompt payload, SHALL use `source_path` as its only content source, and SHALL emit exactly one stdout JSON object with `digest_path`, provenance, warnings, and error fields.

#### Scenario: Digest succeeds

- **WHEN** a supported source is normalized and a valid structured digest payload is rendered
- **THEN** the skill writes `digest.md` beside `source_path`
- **AND** stdout contains an absolute `digest_path`, `provenance.generated_at`, `provenance.input_hash`, `warnings`, and `error = null`

#### Scenario: Digest fails

- **WHEN** the source cannot be read or normalized, the payload is invalid, or rendering fails
- **THEN** stdout retains the stable result shape with an empty `digest_path` and a structured `error`

### Requirement: Supported Sources SHALL Be Normalized Before Digest Generation

The skill SHALL detect and normalize Markdown, UTF-8 plain text, PDF, a single LaTeX file, and a LaTeX project directory before the LLM writes digest content.

#### Scenario: Supported source is provided

- **WHEN** `source_path` points to any supported source form
- **THEN** normalize mode returns normalized text, an input hash, source metadata, warnings, and error state for downstream digest generation

### Requirement: Digest Content SHALL Use A Fixed Structured Payload

The LLM SHALL submit literature_classification, digest_slots containing tldr.paragraphs and focus/basis/analysis/limits items, plus outline-ordered section_summaries containing source_heading and items. Slot semantics SHALL follow the selected profile. Lists SHALL contain non-empty strings and required slots SHALL be non-empty.

#### Scenario: Structured digest is generated

- **WHEN** the LLM finishes reading and classifying the normalized source
- **THEN** it supplies all five neutral slots and ordered section summaries
- **AND** it does not submit pre-rendered Markdown sections in place of the structured payload

### Requirement: Rendered Digest SHALL Use Fixed Section Structure

The final digest SHALL render TL;DR, the selected profile's four ordered sections, and a section-by-section summary. Titles SHALL come from the selected profile and target language. The renderer SHALL NOT add a top-level title or paper metadata block.

#### Scenario: Chinese digest is rendered

- **WHEN** language starts with zh
- **THEN** the renderer uses the selected profile's Chinese headings between TL;DR and 分章节总结

#### Scenario: English digest is rendered

- **WHEN** language starts with en
- **THEN** the renderer uses the selected profile's English headings between TL;DR and Section-by-Section Summary

### Requirement: Other Languages SHALL Use Agent-Translated Runtime Templates

For a language that starts with neither en nor zh, the agent SHALL supply translated headings for tldr, focus, basis, analysis, limits and section_summaries. Rendering SHALL preserve structural slot identifiers and template behavior, including supported template overrides.

#### Scenario: Another language is requested

- **WHEN** the selected language starts with neither en nor zh
- **THEN** translated headings cover all six sections without changing slot keys or Jinja behavior

### Requirement: LLM And Script Responsibilities SHALL Remain Separate

The LLM SHALL own classification, semantic digest writing and heading translation. Scripts SHALL own source normalization, classification and payload validation, profile selection from the submitted classification, rendering, file output, provenance and stdout JSON stability.

#### Scenario: Digest workflow executes

- **WHEN** the skill produces a digest
- **THEN** no script performs semantic classification, summarization or an external LLM API call
- **AND** the LLM does not bypass the renderer by writing the final artifact directly

### Requirement: Digest Depth SHALL Adapt To Source Length And Information Density

The LLM SHALL choose digest depth from the source's substantive length and information density. Documented item counts SHALL be soft reference ranges, not payload limits or validation thresholds.

#### Scenario: Ordinary paper uses the normal depth

- **WHEN** the source is an ordinary journal or conference paper with conventional content breadth
- **THEN** the digest stays near the documented reference ranges without unnecessary expansion

#### Scenario: Long information-dense source expands

- **WHEN** the source contains substantially more grounded methods, experiments, results, limitations, chapters, or independent subtopics
- **THEN** the LLM expands the relevant slot items and section summaries
- **AND** it may exceed the soft reference ranges without failing or warning solely because of item count

#### Scenario: Long but sparse source does not inflate mechanically

- **WHEN** source length comes mainly from layout, appendices, repetition, or other low-density content
- **THEN** the LLM does not use a page, character, or line threshold to force expansion
- **AND** it avoids padding, synonymous bullets, repeated claims, and unsupported details

### Requirement: Section Summaries SHALL Track Substantive Source Structure

Section summaries SHALL follow reliable source headings in order, split long multi-theme chapters into meaningful subtopics, and use segment labels only when headings cannot be recovered reliably.

#### Scenario: Reliable outline exists

- **WHEN** the source has reliable chapter or section headings
- **THEN** section summaries cover the substantive non-reference structure in order
- **AND** long or information-dense sections receive additional entries or items as needed

#### Scenario: Reliable outline is unavailable

- **WHEN** the source outline cannot be recovered reliably
- **THEN** the LLM uses ordered segment labels and chooses enough segments to preserve substantive coverage
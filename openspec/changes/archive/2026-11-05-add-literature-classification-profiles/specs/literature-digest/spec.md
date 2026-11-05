## MODIFIED Requirements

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

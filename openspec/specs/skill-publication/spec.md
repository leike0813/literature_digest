# skill-publication Specification

## Purpose

Protect developer-owned skill packages from silently overwriting corrections made directly to aggregator snapshots or independently published skill branches, while permitting reviewed source evolution.

## Requirements
### Requirement: Publication SHALL Check Target Corrections Before Replacement

Both publication entrypoints SHALL compare target-side net changes since the latest recognized package publication with the actual candidate package, for aggregator main and the skill branch. Ref alignment alone SHALL NOT imply reconciliation. A missing target SHALL allow initial publication; an existing target without a known baseline SHALL require identical content or explicit review.

#### Scenario: Target branch is aligned but source lacks a correction
- **WHEN** local and remote skill refs match but the candidate would remove a target-side correction
- **THEN** publication fails before modifying main or the skill branch and identifies the target ref, full SHA and paths

#### Scenario: Candidate preserves the correction
- **WHEN** every target-changed path retains the same content, mode or deletion in the candidate
- **THEN** unrelated source upgrades may publish

#### Scenario: Local skill branch is absent
- **WHEN** a remote skill branch contains a correction but no local branch exists
- **THEN** the same reconciliation protection applies

#### Scenario: Alternate publication mode is used
- **WHEN** dry-run, only-main, only-skill-branch or vendor updating is requested
- **THEN** target correction checking still runs and cannot be bypassed by the selected mode

### Requirement: Reviewed Target SHALL Bind To An Exact Snapshot

Both entrypoints SHALL accept repeatable --reviewed-target ref=full-commit-sha acknowledgements only for existing exact remote snapshots. These acknowledgements SHALL NOT bypass existing worktree, alignment or non-forced-push checks.

#### Scenario: Reconciled source evolves in the same file
- **WHEN** source evolution prevents exact content comparison and the operator explicitly acknowledges the current full target SHA
- **THEN** publication may proceed for that target

#### Scenario: Target changes after review
- **WHEN** the target tip differs from the acknowledged full SHA or the acknowledgement is malformed
- **THEN** publication rejects the acknowledgement

#### Scenario: Vendor entry is blocked
- **WHEN** a vendor entry has an unreconciled correction
- **THEN** that entry is skipped without changing its destinations and the batch exits nonzero while independently processing other entries

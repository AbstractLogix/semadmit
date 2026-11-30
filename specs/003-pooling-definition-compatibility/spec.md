# Feature Specification — Pooling definition compatibility

**Feature branch** `codex/lean-core-admission`

**Created** 2026-11-30

**Status** Verified for the focused comparison

## User Scenarios & Testing

### User Story 1 — Establish compatibility before pooling (P1)

A researcher needs a reproducible answer about whether two forecasts measure
the same declared outcome. This is the first requirement for the integration
goal. A later consumer must verify a decision bound to the exact definitions,
policy, and samples before recording a pooled result.

**Independent test**

Run the existing pooling fixtures and a bounded challenge of repeated and
unknown thresholds through the definition check. Compare the results with the
approved expectations and an independent model.

1. **Given** two complete definitions with equivalent fields, **when** checked,
   **then** compatibility passes even when IDs or display metadata differ.
2. **Given** an unknown duration or threshold value, **when** no declared
   field rules out a match, **then** compatibility is missing.
3. **Given** a known mismatch, **when** another field is unknown,
   **then** compatibility fails and both facts remain available for diagnostics.
4. **Given** repeated thresholds, **when** a compatible pairing of rows is
   impossible, **then** compatibility fails. Reordering alone has no effect.

### Edge Cases

- Non-ASCII letters and whitespace, and exact observation-process parameters.
- Unknown numeric fields, exact decimals, and text versus decimal threshold values.
- Different threshold group sizes and unknown values in a different group.
- Multiple known mismatches and unknown fields in both definitions.

## Requirements

### Functional Requirements

- **FR-001** Apply the existing `isoprax/0.1` definition comparison profile to
  validated definitions. Use exact values and carry the three existing outcomes.
- **FR-002** A missing threshold value may account for one row with the same
  metric, operator, sustain, and sustain unit. Preserve every repeated row.
- **FR-003** Retain known mismatch categories and unknown-field information for
  the existing diagnostics. A known mismatch takes precedence over unknowns.
- **FR-004** Check the maintained implementation against an independent model
  on adopted fixtures and a reproducible, bounded challenge set.
- **FR-005** Report which part of the execution path each check covers.

### Key Entities

- **Definition** — Declared event, observation process, window, and thresholds.
- **Comparison** — Compatibility outcome, known mismatch fields, and unknown fields.

## Success Criteria

### Measurable Outcomes

- **SC-001** Every existing valid pooling fixture agrees on the compatibility
  outcome, known mismatch categories, and number of unknown fields.
- **SC-002** The challenge set agrees in every case and exercises positive,
  missing, and failed results, including incorrect pooling of repeated rows.
- **SC-003** The checks provide a repeatable way to expose a comparator that
  fails to reject incompatible duplicate counts or masks a known mismatch
  with an unknown.

## Assumptions

The existing [wire protocol](../001-semantic-oracle-v0-1/contracts/wire-protocol.md#isoprax-subject-and-sample)
and [decision table](../001-semantic-oracle-v0-1/contracts/decision-tables.md#isoprax-pool_predictions)
are normative. Calibration, wire identity, the guarded pooling consumer, and the
Bouleusis integration are further milestones. This feature prepares the
definition comparison that those milestones depend on.

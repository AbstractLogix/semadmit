# Tasks — Pooling definition compatibility

## Phase 1 — Definition comparison

- [x] T001 [US1] Extract the maintained comparator into `src/Pack/Isoprax/DefinitionCompatibility.hs` and use it in `PoolPredictions.hs` (FR-001 to FR-003).
- [x] T002 [US1] Model definition comparison and prove row-count and mismatch properties in `formal/lean/Semadmit/IsopraxDefinition.lean` and `Checks.lean` (FR-002 to FR-004).
- [x] T003 [US1] Check existing fixtures and the bounded challenge with `assurance/check_isoprax_definitions.py` and a focused driver under `test/integration/isoprax/` (SC-001, SC-002).

## Phase 2 — Verification

- [x] T004 Check representative incorrect variants and add the differential command to `.github/workflows/lean-research.yml` (SC-003).
- [x] T005 Run the focused and available repository checks. Record evidence and limits in `converge.md` and link the feature from the research status (FR-005).

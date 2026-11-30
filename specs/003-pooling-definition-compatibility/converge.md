# Verification Record — Pooling definition compatibility

**Date** 2026-11-30

| Requirement | Evidence |
| --- | --- |
| FR-001 and SC-001 | The maintained Haskell comparator and independent Lean reference agreed with all 23 decision fixtures on compatibility, known mismatch categories, and unknown counts by side. |
| FR-002 and SC-002 | The comparators agreed on 1,228 bounded cases. This includes 1,225 pairs of threshold multisets and three directed cases for group separation, permutation, and window mismatch with an unknown duration. |
| FR-003 and SC-003 | In a disposable source copy, a missing-first comparator disagreed with the known-mismatch fixture. Removing the threshold-group size check caused 150 Lean counterexamples in the bounded cases. |
| FR-004 | Both new Lean theorems passed the axiom audit. The focused Haskell driver compiled with `-Wall -Wcompat`. The repeatable comparison is configured in the research workflow. |
| FR-005 | The direct run used GHC 9.8.2, CPython 3.13.14, and Lean 4.19.0. The Python client and independent reference suites passed 59 and 7 tests. |

The checks begin with typed definition fields. The complete pack check covers
wire parsing, canonical diagnostic pointers, calibration, authorization
bindings, and CLI output. The installed Windows Cabal could not start
because of a DLL relocation error. The pinned full pack suite and hosted
workflow remain pending.

The focused milestone satisfies the [specification](spec.md). Before wiring
the consumer, run the complete pack suite and test recomputation against the
exact request. A later Bouleusis run should show that a changed definition,
policy, or sample prevents use of an older authorization.

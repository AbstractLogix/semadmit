# Convergence Record: Semadmit Reusable Core v0.1

**Status**: M0 written contract and fixtures approved on 2026-09-30; implementation gates remain open

Initial Core identity, strict Python parsing/registry modules, and Haskell strict byte parsing/common-envelope validation are present with focused checks. T014 now includes the Haskell pack descriptor and exact-ID registry plus public Python registration exports; T017 adds strict JSON/profile checks and exact common dispatch. Both implementations evaluate registered packs and assemble digest-bound decisions. T022 checks shared positive and negative vectors, including digests, bindings, obligations, and diagnostics. The injectable Haskell `Core.CLI` runner checks single-request output, JSONL framing and recovery, and exit codes. T020 now wires `app/Main.hs` to the available first-party Isoprax pack and checks its full fixture output and status through the application runner. The Measurement pack, guarded consumption, and release remain open. The Isoprax mapping records a historical source snapshot at implementation commit `ff0b2797f43a12373eb07ab39eefbb8e91186051`, inspected at `c212c3485562c710ddcf77128dc6f92b9d2c6f29`. Isoprax's convergence record reported hosted validation for the implementation commit. This is baseline evidence only, not Semadmit protocol, reusable-pack, measurement-pack, or downstream-pack implementation conformance. M0 approved the Semadmit field shapes, numeric representation, normalization, identity projections, diagnostic pointers, measurement rules, generic bindings, typed pack interface, and fixture corpus after independent review on 2026-09-30.

## Scope Change — 2026-09-30

The product goal was clarified as an open-source reusable decision core for use beyond Isoprax. The spec now makes generic Core and its typed pack interface the product, uses the measurement pack as a second first-party domain, and adds an MTG Ducky-style sideboard-evidence pack as a downstream adoption proof. The revised public interface received independent M0 review; this scope change does not establish Ducky integration or implementation.

## Next Gate

T020 is complete: `app/Main.hs` registers the available first-party Isoprax pack and uses the tested `Core.CLI` runner. The pool suite checks every Isoprax fixture's request, full output, and exit code through the application runner. T022 is complete: shared neutral-pack vectors verify positive and negative full decisions through the Haskell and Python evaluators. T023 and T024 are complete: Isoprax subject and component identities match their normative sidecars, and exact calibration matches every M0 ECE trace and legacy binary64 vector. T025 is complete: the Haskell `pool_predictions` operation evaluates direct definition compatibility, calibration obligations, and stable diagnostics against every Isoprax decision fixture. T026–T029 remain open for snapshot-bound admission and independent Python Isoprax conformance. The Measurement pack and Ducky-specific acceptance rules also remain open.

The initial independent review, later implementer audit, and current adversarial recheck are recorded separately in contracts/review.md. The current recheck covers the revised generic bindings, public pack API, host registration/versioning, built-in contracts, neutral extension fixture, vectors, and threat model. Ducky-specific adoption proof remains an M4 gate; no implementation or downstream use is inferred from M0 approval.

## Later Evidence Required

- M2 verified Isoprax bindings consumed from one immutable snapshot, with the mapped baseline and any intentional contract differences covered by normative fixtures.
- M3 measurement fixtures covering all required states and validation classes.
- M4 a separately packaged Ducky-style Python pack against the actual sideboard-evidence gate, with an adoption stop/go report; no Core edits or copied Core logic.
- M5 generated/property/differential/mutation/parser and substitution results with no unexplained mismatch.
- M6 pinned builds, dependency/license inventory, provenance, independent review, discrepancy log, and release-readiness report.

## Guarded Admission Progress - 2026-11-30

Implementation has started for T026 in `src/Pack/Isoprax/Admission.hs`. The
module reevaluates an Isoprax `pool_predictions` request before issuing an
opaque admission value, retains the parsed request and decision, and exposes
the retained values to a consumer only when the supplied current request has
the same canonical bytes. `test/integration/isoprax/PoolMain.hs` now includes
positive use, changed-snapshot rejection, and candidate-decision substitution
cases.

T026 remains open. The required Haskell test could not be run in this Windows
environment: the Cabal process fails to start with “Illegal System DLL
Relocation”. The pinned GHC 9.14.1 compiler was present only as an incomplete
temporary extraction without its settings or package database. Compile and run
`cabal test --offline isoprax-pool` in the pinned environment before marking
this task complete. The new API is a local immutable-value boundary; it does
not provide an atomic transaction with an external mutable data store.

## Independent Python Isoprax Evaluator - 2026-11-30

The independent Python `isoprax/0.1` pack is implemented in
`clients/python/semadmit/packs/isoprax.py`. It validates and normalizes the
closed policy and subject schemas, computes exact rational calibration and
definition compatibility, preserves component identities, and uses the
existing Core evaluator for canonical request and decision bindings. Its
fixture check compares all normative Isoprax decisions and input errors with
the independent expected projections. The Python check passes under CPython
3.14; the package's pinned Python baseline remains 3.13. T027 is closed.

The shared Python diagnostic validator expands the frozen v0.1 pointer
templates for left/right roles and canonical array indices. This is required
for the documented Isoprax unknown-value diagnostics and keeps the descriptor
declaration as the boundary for emitted pointers.

## Isoprax Baseline Adapter - 2026-12-01

`clients/python/isoprax_adapter.py` now maps Isoprax outcome definitions,
prediction samples, and calibration policies into a complete Semadmit v0.1
`pool_predictions` request. The adapter preserves every declared definition
field, maps typed text and decimal thresholds, converts finite binary64 inputs
to shortest round-trip plain decimal strings, and computes the Semadmit policy
digest. Tests compare the complete request against the normative fixture,
verify the resulting request and decision digests, check every nonempty
definition field including both threshold types, and reject invalid score
inputs. All 65 Python tests and Ruff checks pass under CPython 3.14. T028 is
closed; the Python 3.13 baseline and Haskell runtime gates remain outstanding.

The Isoprax integration runner already evaluates all fixture cases, including
ECE equality, empty and absent samples, and threshold multiset permutations.
Guarded admission checks now also reject substitutions in the decision,
request, and policy digests, and reject use after the request snapshot changes.
These Haskell integration checks are written but remain unverified until the
pinned Cabal/GHC environment can execute them, so T029 stays open.

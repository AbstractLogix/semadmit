# Semadmit Lean models

This research package models the state-resolution rule of `semantic-oracle/0.1`.
An operation declares its obligatory checks. Its pack reports one outcome per
check. The model validates the report and computes the state.

| Report condition | Model result |
| --- | --- |
| Missing, duplicate, or undeclared obligation ID | `invalidObligationSet` |
| Empty declaration set or duplicate or empty declared ID | `invalidObligationSet` |
| Valid report with a failure, including when an outcome is missing | `inadmissible` |
| Valid report with a missing outcome and zero failures | `indeterminate` |
| Valid report with every outcome passing | `admissible` |

An absent report entry is a pack error. A reported `missing` outcome means
that evidence could not establish a declared obligation. Core maps invalid
pack reports to `internal.failure`. The model receives typed pack outcomes
for operations that permit all three outcomes.

The normative rule and existing reducers are the
[decision table](../../specs/001-semantic-oracle-v0-1/contracts/decision-tables.md#state-resolution),
[Python state reducer](../../clients/python/semadmit/state.py), and
[Haskell decision module](../../src/Core/Decision.hs). The model returns the
state projection. Sorted outcomes, diagnostics, and binding payloads belong to
the rest of Core.

## Checked properties

| Theorem | Meaning |
| --- | --- |
| `admitted_iff` | A report admits exactly when its coverage checks hold and every reported outcome is a pass. |
| `rejected_iff` | A valid report is inadmissible exactly when a reported obligation fails. |
| `indeterminate_iff` | A valid report is indeterminate exactly when a required outcome is missing and no obligation fails. |
| `invalid_of_bad_report_count` | An omitted or duplicated result for any declared ID is an error. |
| `failure_takes_precedence` | A failed check in a valid report yields inadmissible regardless of the other outcomes. |

The classifier recurses over outcomes. Its proofs characterize each result
through membership or universal quantification over the original list.
The examples include a positive admission and both orders of failure and
missing. Two disposable edits were also tried locally. The build rejected a
classifier that allowed missing to mask failure and a reducer that accepted
reports without checking coverage.

## Isoprax text comparison

`Semadmit.IsopraxText` models the text projection of the
`normalized-key/0.1` contract. It trims U+0009 through U+000D and U+0020
from the ends, then lowers ASCII A–Z. Its input is a list of Unicode scalar
values from a validated string.

Lean proves that normalization preserves the sequence of non-ASCII values
and that two events with different non-ASCII sequences cannot compare
equal. The fixture check exercises event equivalence separately from
calibration, window and threshold comparison, and result binding. The
Haskell comparison invokes the same small text module used by the
[production pack](../../src/Pack/Isoprax/Types.hs).

In a disposable copy of the Lean module, mapping U+00C4 to U+00E4 in
the lowercase function caused the preservation proof to fail.

## Isoprax definition compatibility

`Semadmit.IsopraxDefinition` checks events, observation processes, windows,
and thresholds. The reference searches for a one-to-one pairing of thresholds
with the same normalized group fields. The Haskell comparator uses group
counts for the production check. The models keep known differences and unknown
fields visible. Lean proves that a successful pairing preserves row count and
that a known event mismatch forces failure.

The bounded check compares the output with the maintained Haskell definition
comparator and the adopted fixture expectations. The bridge uses exact
integer units for decimals. The [feature quickstart](../../specs/003-pooling-definition-compatibility/quickstart.md)
documents the scope and commands.

## Reproduce

Use Elan with the package's Lean 4.19.0 toolchain or put that exact release's
`lean` and `lake` on `PATH`. From this directory:

```sh
lean --version
lake build
lake env lean -DwarningAsError=true Checks.lean
```

To repeat the checks on the two mutants, make two disposable copies of
`Semadmit/Obligations.lean`. In the first, replace the classifier's
`| .inadmissible => .inadmissible` arm with
`| .inadmissible => .indeterminate`. In the second, replace
`if validReport declared reported then` with `if true then`.
Run `lean -DwarningAsError=true <copy>.lean` from the directory containing
each copy. Each mutant must produce a proof error.

From the repository root with CPython 3.13:

```sh
PYTHONPATH=clients/python python3 -m assurance.check_lean_projection
PYTHONPATH=clients/python python3 -m assurance.check_isoprax_normalization --haskell
PYTHONPATH=clients/python python3 -m assurance.check_isoprax_definitions
cabal test --offline identity-vectors vertical-slice
```

The Python command compares the real Python evaluator to all 57 existing
fixture-pack vectors. For the 53 decision cases it presents the expected
obligation report to Lean and checks the projected state. The four wire
errors have no Lean projection. The existing Haskell suite uses the same
immutable corpus. Its command requires the pinned GHC and Cabal environment.
Agreement on these cases is implementation evidence within this scope.

## Trusted computing base

The theorem checks trust the Lean kernel and the relevant Lean 4.19.0
definitions. `Checks.lean` audits every listed theorem with `#print axioms`
and requires the observed axiom set `propext` and `Quot.sound`. These are
Lean's propositional extensionality and quotient soundness. The checked
theorems require no classical choice, additional axioms, or native proof
escapes. Lake treats warnings as errors for the model library and the check
commands do the same for the examples.

The conformance observation also depends on the projection script and fixture
interpretation. The models receive scalar values and typed outcomes. Parsing
and cryptographic identity are handled outside these models. A proof for a
future digest-bound certificate will need to specify canonical encoding and
identity assumptions explicitly. Digest equality alone cannot establish
content equality. This slice establishes properties of supplied obligation
outcomes. Evidence authenticity and the scientific validity of the checks
remain properties of the surrounding system.

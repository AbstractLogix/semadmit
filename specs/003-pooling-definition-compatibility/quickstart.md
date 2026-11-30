# Quickstart — Pooling definition compatibility

From the repository root with CPython 3.13, Lean 4.19.0, Lake, and GHC on
`PATH`:

```sh
PYTHONPATH=clients/python python3 -m assurance.check_isoprax_definitions
PYTHONPATH=clients/python python3 -m assurance.check_isoprax_normalization --haskell
PYTHONPATH=clients/python python3 -m assurance.check_lean_projection
(cd formal/lean && lake env lean -DwarningAsError=true Checks.lean)
```

On the pinned Haskell toolchain with its dependencies installed:

```sh
cabal test --offline isoprax-pool
python3 scripts/check_coverage.py
```

The focused definition check sends validated fixture fields to the production
comparator. The pack suite also checks parsing, canonical pointers, and
complete output through the CLI.

To repeat the mutation checks, copy the `Pack/Isoprax` modules into a
disposable import directory. In one copy, remove the group-length comparison
from `knownThresholdMismatch`. In another copy, put the unknown-field guard
before the known-mismatch guard in `comparisonStatus`. Run
`PYTHONPATH=clients/python python3 -m assurance.check_isoprax_definitions --haskell-source <import-directory>`
against each copy. The first creates a Lean counterexample. The second
disagrees with the adopted fixture.

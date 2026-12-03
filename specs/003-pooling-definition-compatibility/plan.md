# Implementation Plan — Pooling definition compatibility

**Branch** `codex/lean-core-admission`

**Spec** [Pooling definition compatibility](spec.md)

## Summary

Make the maintained Isoprax definition check callable in isolation. Compare it
with an independent Lean reference and the existing decision fixtures before
connecting a consumer to the pack.

## Technical context

Lean 4.19.0 and CPython 3.13.14 run the local research checks. The deployed
Haskell pack uses GHC 9.14.1 and Cabal 3.18.1.0. The small definition module
also compiles directly with local GHC 9.8.2, `text`, and `containers`. The
checks need local repository files and no additional runtime dependency.

## Constitution check

- Use the approved semantics and keep Core domain-neutral.
- Reuse production normalization and counted threshold comparison in Haskell.
- Use an independent finite pairing search in Lean for bounded assurance.
- Preserve diagnostic fields and canonical threshold indices in the pack.
- Treat proof, focused agreement, and complete wire execution as distinct evidence.

## Design

1. Move the definition data and pure comparison into
   `src/Pack/Isoprax/DefinitionCompatibility.hs`. Keep the existing public type
   exports in `Types.hs`. Have the pack map the pure comparison to the existing
   obligation and diagnostics. Compute unknown indices in the order of the
   validated input supplied by the pack.
2. Add `formal/lean/Semadmit/IsopraxDefinition.lean`. Reuse the text profile.
   Represent exact decimals in units of 10⁻¹² for the fixture bridge. Enumerate
   possible one-to-one pairings for threshold rows in the bounded model. Prove
   that any successful pairing preserves the total row count and that an event
   mismatch forces a failed comparison.
3. Use the existing fixture corpus and a local differential driver. Transfer
   validated definition data only. For the bounded challenge, enumerate
   multisets of up to three repeated values drawn from absent, text, and
   decimal values. Add cases across different groups and array permutations.
   Observe the Haskell comparator through a direct GHC driver. Check state,
   mismatch fields and unknown counts. Exercise a wrong comparator in a
   disposable source copy to show that the check can catch the regression.
4. Add the differential check to the research workflow. Attempt the pinned
   Haskell pack suite where the environment permits. Record the observed
   boundary before updating the integration status.

## Project structure

- `specs/003-pooling-definition-compatibility/` contains the specification,
  planning decisions, tasks, and verification record.
- `src/Pack/Isoprax/` is the maintained pack.
- `formal/lean/`, `assurance/`, and `test/integration/isoprax/` contain the
  model and focused check.

See [research decisions](research.md), [data model](data-model.md), and
[validation commands](quickstart.md).

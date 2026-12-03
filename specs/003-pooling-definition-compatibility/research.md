# Research Decisions — Pooling definition compatibility

## Keep the existing comparison profile

The pooling experiment found that Unicode lowercasing can change an admission
decision. Use Semadmit's agreed ASCII normalization for this operation. The
public contract also gives exact optional-field semantics and retains threshold
duplicates. These facts determine the comparison covered by this feature.

## Compare two independent methods

The maintained comparator counts known values by group. The reference instead
searches for a one-to-one pairing of rows, with unknowns available only inside
their groups. Search has factorial worst-case work. Use it only on finite
test cases with small lists. The tested Haskell routine remains the pack's
comparison method.

## Run what the workspace supports

Extract a pure module that uses the available GHC with standard packages.
The repository's Bash prerequisites cannot start in this workspace. Resolve
the feature directory from the local feature pointer and validate the same
artifacts with PowerShell. Cabal and the pinned full-pipeline suite have
separate validation commands. The direct test covers a smaller execution path.

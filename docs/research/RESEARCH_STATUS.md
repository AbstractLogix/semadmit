# Formally specified evidence admission

Phase 0 records repository baselines and [prior art](PRIOR_ART.md). Phase 1
checks one contract in [the Lean package](../../formal/lean/README.md). The
slice is an executable state projection of the existing Core
`semantic-oracle/0.1` obligation reducer.

**Decision.** Keep the existing Python implementations and Haskell reference.
The strongest candidate for the next research increment is a narrow chain:
Isoprax states which evidence uses are meaningful, Semadmit decides whether a
specific use is permitted, and Bouleusis applies the result to a bounded
experiment. Lean specifies and checks the admission rule independently.
JEPA belongs in a later predictor comparison. MTG-Ducky is an optional
application once a concrete admission question has independent labels.

## Repository inventory

The GitHub default heads below were checked on 2026-11-30. Direct `git fetch`
failed because the shell could not resolve GitHub. The GitHub service showed
that the locally cached `origin/main` hashes for the five available checkouts
matched the remote heads. The targeted open-item queries returned no entries
for these repositories. Branch discovery and scoped history informed this
inventory. It leaves a complete review of historical branches and issues open.

| Component | Verified default commit | Existing behavior and boundary |
| --- | --- | --- |
| Semadmit | [dfde4ab618d7b3d6ddb9e2611c8b4554f87191e7](https://github.com/AbstractLogix/semadmit/commit/dfde4ab618d7b3d6ddb9e2611c8b4554f87191e7) | Core `semantic-oracle/0.1` decisions, identity bindings, errors, and consumer recomputation. The Python `semadmit/claim/0.1` pack verifies supplied observations against a finite domain and has a separate admission result. Python and Haskell share selected Core conformance vectors. |
| Haskell Semantic Oracle | Same Semadmit revision. Isoprax also carries its own reference under `haskell/semantic-oracle`. | Semadmit's `src/Core` is the standalone reference for covered Core semantics. Its fixtures exercise exact payloads and digests. Isoprax uses its reference in conformance, with Python as the runtime semantic kernel. Semadmit's claim pack has Python-only coverage. |
| Isoprax | [79df12d14a1b931863ea263cf6c827bd7cb9fd71](https://github.com/AbstractLogix/isoprax/commit/79df12d14a1b931863ea263cf6c827bd7cb9fd71) | Outcome and observation-process definitions, calibration and commensurability, and operation-scoped comparison and pooling. The latest main includes the retrieval dependence study design. The provenance handoff retains shared upstream dependencies and supplies no affirmative independence rule. |
| Bouleusis | [fd47277b62ebb22000a03ee69c93e289ebe7cc9d](https://github.com/AbstractLogix/bouleusis/commit/fd47277b62ebb22000a03ee69c93e289ebe7cc9d) | Separate world state `Z` and epistemic state `E`, deterministic causal and debugging environments, acquisition policies, append-only ledger, replay and retractions. A scoped Semadmit claim adapter rechecks results against the bound request. |
| JEPA world-model tutorial | [e522a2ff51a3ba78e9be44cf9e17aa89f9efac59](https://github.com/AbstractLogix/jepa-world-models/commit/e522a2ff51a3ba78e9be44cf9e17aa89f9efac59) | Separate tutorial repo for prediction, uncertainty, planning, and matched decision studies. Isoprax also experiments with JEPA predictor strategies. The remote tutorial's current reports were inspected. |
| MTG-Ducky | [f1391ce4bbf66e0b5f01e993262161905e923074](https://github.com/AbstractLogix/mtg-ducky/commit/f1391ce4bbf66e0b5f01e993262161905e923074) | Meta-evidence, source and legality contracts, and a testing journal make bounded evidence-use evaluations possible. A reviewed Semadmit-native Ducky pack was not established by this review. |
| Abstract Software Research | [7d42ba3a25aeff1bf8f6a454cfb16c0b292e54d5](https://github.com/AbstractLogix/abstractsoftware-research/commit/7d42ba3a25aeff1bf8f6a454cfb16c0b292e54d5) | Methodology and evaluation governance. It defines no admission runtime. |

The Bouleusis checkout tested at
`00fa6b9bf1bda6974cfd4f3bc85fd6f400ab7d17` has the same tree as its verified
main. Its Semadmit compatibility pin is
`de61aa87a5f4470fd64de33c926cff7f92cf8bd6`. The later selector-provenance pack
lies outside that contract. The existing Haskell and Isoprax handoff is
documented in [Semadmit's selector handoff](../isoprax-selector-provenance-handoff.md)
and [Bouleusis compatibility contract](../bouleusis-compatibility.md).

## Phase 0 results

| Check | Locally observed result |
| --- | --- |
| Semadmit Python client, independent reference, and quickstart | 59 client tests and 7 reference tests passed on CPython 3.13.14. The quickstart produced valid/admissible, invalid/inadmissible, and unknown/indeterminate, and rejected a changed result. The public claim wrapper names its third admission status `REQUIRES_SEPARATE_TREATMENT`. |
| Semadmit pinned consumer source | 44 client tests passed on CPython 3.13.14 at the exact Bouleusis pin. |
| Semadmit release coverage and Haskell | The local Windows coverage command ran the 59 client tests, then Python's trace module failed to open source from the embeddable standard-library distribution. The certificate suite had 16 passes, 3 failures, and 1 error around POSIX executable permissions. The installed GHC was 9.8.2 and Cabal failed to start on Windows. CI pins GHC 9.14.1 and Cabal 3.18.1.0. The prior [hosted baseline](../independent-assurance.md) records seven Haskell suites on its own recorded revision. |
| Isoprax commensurability | On clean main, 40 focused tests passed. In the synthetic demo, post-calibration ECE was 0.0352 and 0.0185 for 600 cases per family, below the 0.05 gate. The definitions and observation processes were incompatible, so the pooled result was withheld. A matched observation-process example passed the semantic prerequisite. |
| Bouleusis with the pinned Semadmit host | 209 tests passed and 1 skipped (requires Linux process groups). The deterministic causal demo used an intervention, falsified H1, and supported H7, `power → light`. Both direct-answer controls chose H1. This is one noiseless environment with an exhaustive candidate set. |
| Bouleusis acquisition experiment | Reproduced 144 policy runs across 12 fixtures, two budgets, and six policies. The edge over always-retrieve did not meet the preregistered criterion. The methods chose the same actions and tied on mean bytes and unnecessary-acquisition rate at the tested budgets. |
| JEPA | Remote reports record 0/100 for uniform-start visual JEPA CEM. The momentum-prior planner and the direct visual-momentum policy passed all reported starts. This is reported evidence. There was no local reproduction of that repository. |
| MTG-Ducky | 16 focused meta-evidence and refresh tests passed on the verified main revision with the global coverage options omitted for the subset. This checks an existing candidate application surface. |

The tests other than the pinned Semadmit checks used local offline
environments. Bouleusis and Isoprax suites used CPython 3.14.7 via uv 0.13.7
with available packages because the locked dev installs could not fetch
Windows artifacts. The Bouleusis benchmark CLIs used CPython 3.12.16. The reused test
dependencies included pytest 9.1.1 and Hypothesis 6.165.10. Isoprax also used
rfc8785 0.1.4, NumPy 2.5.2, and SciPy 1.18.1. These results are local
reproductions under the stated environment.

### Reproduce the scoped baseline

Run from each repository root with its documented dependencies installed.
Use the Semadmit pin above for Bouleusis's two environment variables.

```sh
# Semadmit
PYTHONPATH=clients/python python3 -m unittest discover -s clients/python/tests
PYTHONPATH=clients/python python3 -m unittest discover -s assurance -p test_reference_core.py
PYTHONPATH=clients/python python3 examples/claim_quickstart.py
python3 scripts/check_coverage.py

# Isoprax
uv run pytest -o addopts='' -q tests/test_commensurability.py tests/test_commensurability_properties.py
uv run python -m examples.demo_cross_family

# Bouleusis
export BOULEUSIS_SEMADMIT_PYTHON=/path/to/python3.13
export BOULEUSIS_SEMADMIT_PYTHONPATH=/path/to/pinned/semadmit/clients/python
uv run pytest
uv run bouleusis-causal-world --output /tmp/bouleusis-causal.json
uv run python -m bouleusis.benchmarks.debugging.acquisition_cli \
  --jsonl /tmp/bouleusis-voi.jsonl --report /tmp/bouleusis-voi.md

# MTG-Ducky
python -m pytest -o addopts='' -q tests/test_v1_meta_evidence.py tests/test_v1_mtgdecks_refresh.py
```

## Phase 1 evidence and limits

Lean 4.19.0 (`6caaee842e94`), Lake 5.0.0, and CPython 3.13.14 checked five
theorems, ten examples, and the expected axiom dependencies. The conformance
runner checked all 57 Python vectors and projected the 53 decision vectors
into Lean. Omission is an invalid pack report, an explicit missing outcome
is indeterminate when every other check passes, and failure wins over
missing. Two representative proof mutations failed compilation. The new
GitHub workflow is configured for these checks. This session exercised the
commands locally.

The model consumes declared obligation IDs and reported outcomes. A pack
can submit a syntactically valid `pass` for a scientifically unsound check.
A valid model state also cannot prevent a caller bypassing authorization.
The production Python and Haskell reducers remain independent. Agreement
on a projection cannot establish their full equivalence. Parsing,
serialization, digest identity, binding, stale-result prevention, and
ledger retraction are separate proof obligations. A malformed request is
a Core error before the model runs.

## Next experiment

Use Isoprax's existing `pool_predictions` cases and its descriptive-pooling
rules. Keep the policy and score samples fixed within each eligible and
ineligible pair where possible. Vary the outcome definition or observation
process and record what each version permits. Include genuinely eligible
pooling, known incompatibility, missing calibration, and known
incompatibility plus missing calibration. Extend coverage to stale policy
and substituted sample or evidence only when the consumer binding rule is
explicit. Keep overlap cases within Isoprax's existing operation semantics.

| Paired condition | Question |
| --- | --- |
| Calibration-only | How often does comparing well-calibrated scores permit an invalid use? |
| Existing full deterministic Python rules | How much of the effect comes from enforcing the semantic contract? |
| Same rules with Lean model and differential checks | Which deliberate policy mutations are caught and what does verification cost? Expect equal decisions on conforming inputs. |
| Same rules with evidence-guided Bouleusis | When a real choice exists, does acquiring the right missing evidence improve utility per unit cost compared with a fixed policy? |

Register operation-level labels and failure costs before running the held-out
set. Keep a positive control so that an always-abstain system cannot appear
safe by rejecting every case. Record incorrect acceptance, incorrect
rejection, abstention, conditional accuracy, regime-specific regret,
evidence cost, latency, and replay differences. Pair seeds and report
uncertainty against independent generator or human labels. Select sample
sizes after a separate pilot, and freeze the held-out cases and budget
before evaluation. Add a provenance/retraction ablation only when a previous
authorization can be invalidated by an observable change. External
budgeted-causal benchmarks are the next candidate once this bounded example
has a reproducible mismatch or advantage to test.

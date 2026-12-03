# Experimental results

The [protocol](EXPERIMENT_PROTOCOL.md) covers a paired Isoprax pooling
challenge and an independent Bouleusis causal-planning replication. The runs
used synthetic data and no learned model or external API.

## A. Descriptive pooling

The three-seed pilot completed. The evaluation ran eight conditions on each
of 64 separate seeds. The two policies saw the same evidence. The full policy
used the checked Isoprax APIs, then Semadmit's Python Core reducer. For every
permitted case, it obtained an Isoprax token and computed descriptive
pooled ECE through the authorized consumer.

| Measure | Calibration only | Full policy |
| --- | ---: | ---: |
| False permission on known incompatibilities with both samples | 256/256 | 0/256 |
| False permission across all inadmissible cases | 256/384 | 0/384 |
| False refusal on eligible same-target cases | 0/64 | 0/64 |
| Abstentions | 128/512 | 64/512 |
| Exact three-state label agreement | 192/512 | 512/512 |

Changing the event, observation process, horizon, or threshold created
64 false permissions each. These were paired edits of the definition.
The arrays of scores and outcomes stayed fixed. Even the ungated pooled
ECE was at most **0.0234375** across these false permissions, below the
0.05 calibration threshold. Withholding a sample alone produced an
abstention under both policies. Adding a known event mismatch turned that
abstention into a refusal under the full policy. Both policies refused
the miscalibrated condition.

Three Isoprax binding probes passed. The consumer refused an independently
calibrated substitute sample. The authorization factory refused evidence
for changed definition content under the same ID, and refused left and
right evidence with different calibration policies. The unchanged control
computed pooled ECE.

Lean checked the reducer state on all 512 experimental reports and 23
existing Semadmit pooling fixture decisions. Eight wire-error fixtures
were outside that projection. Replaying the evaluation reproduced the
case JSONL byte-for-byte. The kernel checks the reduction over the given
obligations. Isoprax computed the calibration and compatibility
obligations. This was a designed challenge with known labels, so the
error rates describe only these cases.

### Where the reference contracts differ

Two exploratory probes ran against existing Semadmit fixtures after the
paired experiment. Isoprax Python authorized the fixture where the event
names differ only in non-ASCII case. Its Unicode lowercasing made both
names equal. Semadmit's ASCII-only rule expects `inadmissible` on that
fixture. For an unknown window duration, Isoprax withheld pooling and
described a possible bridge. The Semadmit fixture expects
`indeterminate`. Both withhold authorization in that case.

Live Semadmit Haskell pack execution remains pending on the pinned Linux
toolchain. WSL access was denied and Cabal failed to start in the Windows
environment. The Semadmit sides of the probes use recorded expectations
from the versioned fixtures.

The Unicode result is a concrete reason to check the intended normalization
contract before connecting the implementations. A shared Lean model of
the chosen comparison rule would help check the Haskell and Python
boundaries. Existing Isoprax calibration and scoped consumer code already
support this experiment.

[Machine-readable pooling results](results/paired-pooling.json)

## B. Causal planning

All 15 Bouleusis arms ran on the same 100 fresh worlds in each tier, for
3,000 arm-runs. The verifier and ground truth were built into the simulator.
The intervention budget was 16. All passive controls finished 0/100 in
both tiers. Every intervention arm finished 100/100 in tier 2.

| Noisy tier 3 arm | Successes | Mean interventions | Mean search expansions | Mean wall time |
| --- | ---: | ---: | ---: | ---: |
| E. Random selection with verifier | 96/100 | 7.94 | 0 | 1.10 ms |
| L. Random selection | 96/100 | 7.94 | 0 | 1.05 ms |
| G. Expected information gain | 93/100 | 6.16 | 0 | 1.07 ms |
| N. Beam search | 93/100 | 6.16 | 80.1 | 4.29 ms |
| K. MCTS with ledger and verifier | 91/100 | 5.63 | 805.6 | 133.48 ms |

Against the protocol's random-with-verifier control E, G solved two
worlds that E missed and missed five that E solved. The paired difference
was −3 percentage points, with a 95% paired percentile bootstrap interval
of −8 to +2 points over 10,000 seed resamples (bootstrap seed 20261130).
G used 1.78 fewer interventions per run on average. G versus L yielded
the same counts and cost difference, and holds the verifier setting fixed.
On tier 2, G used 2.68 interventions on average and E/L used 2.33.

The experiment shows that interventions matter in these worlds. Selection
policy trades off cost and success in the noisy tier. Keep random selection
as the baseline and choose the policy using the cost of an intervention
and the cost of a failure in the next task.

[Machine-readable causal results](results/causal-planning.json)

## Reproduce

The pooling run used Semadmit's Lean Core model from `df6bdd7` and Isoprax
`79df12d14a1b931863ea263cf6c827bd7cb9fd71`. It used CPython 3.14.7,
Lean 4.19.0 and Lake 5.0.0, with NumPy 2.5.2, SciPy 1.18.1,
scikit-learn 1.9.0, and rfc8785 0.1.4 from available offline environments.
From the Semadmit root with the Isoprax dependencies installed and the
pinned Lean tools on PATH:

```sh
export PYTHONPATH="clients/python:/path/to/isoprax"
python -m assurance.run_pooling_experiment --pilot --output /tmp/pooling-pilot.json
python -m assurance.run_pooling_experiment \
  --output /tmp/pooling-results.json --case-output /tmp/pooling-cases.jsonl
```

The Bouleusis run used the clean tree at
`00fa6b9bf1bda6974cfd4f3bc85fd6f400ab7d17` and CPython 3.12.16. Reproduce
from the Bouleusis root:

```sh
for tier in 2 3; do
  uv run bouleusis compare causal --tier "$tier" --seeds 101:200 \
    --strategy-seed 0 --max-interventions 16 \
    --output "/tmp/bouleusis-tier-$tier-101-200.json" \
    --failures-dir /tmp/bouleusis-experiment-failures
done
```

Compute paired success differences by subtracting the control's per-seed
success indicator from G's on the same seed. The wall times describe this
local run. Both tiers were launched concurrently.

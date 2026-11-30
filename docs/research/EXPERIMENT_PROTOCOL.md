# Evidence admission experiments

## A. Paired descriptive pooling

Test whether a calibration-only rule authorizes a descriptive pooled ECE for
two forecasts that describe different targets. Use Isoprax's checked
calibration, commensurability, and authorization APIs. Pass the resulting
obligation reports to Semadmit's Python reducer and Lean model. Use the
existing Semadmit Isoprax decision vectors as a separate contract check.

The pilot uses seeds 901–903 to check the harness. The evaluation uses seeds
1001–1064. For each seed, construct two disjoint 128-row synthetic cohorts
with 32 rows at each of four score levels, 0.125, 0.375, 0.625, and 0.875.
The positive count in each bin is the target count plus a seeded integer
offset from −1 to 1. Use separate pseudorandom streams for cohort assignment
and shuffle the sample order. Fix the policy at 128 minimum events, four
bins, and ECE at most 0.05.

| Intervention | Expected admission state |
| --- | --- |
| Same event, process, time window, and threshold, with different definition IDs | Admissible |
| Change the right event only | Inadmissible |
| Change the right observation process only | Inadmissible |
| Change the right window duration only | Inadmissible |
| Change the right threshold only | Inadmissible |
| Withhold the right sample | Indeterminate |
| Change the right event and withhold its sample | Inadmissible |
| Invert the outcomes in the right sample | Inadmissible |

The first five conditions use identical score and outcome bytes within each
seed. The interventions define expected labels independently of the API
decisions. The primary measure is false permission among the four known
incompatibility conditions with both calibration samples present. Also
count false permission over all inadmissible cases, false refusal over all
admissible cases, abstention, and exact three-state agreement. Compare
calibration-only with the full policy. The Lean check compares the same
decisions on supplied obligations. Replay the deterministic output and
compare its case digest. Use the cohort seed as the unit of replication.
The rates describe the constructed challenge, so population confidence
intervals would give a misleading impression of generalization.

Check the Isoprax consumer against one unchanged positive control, a
substituted sample that still passes calibration, and definition and policy
changes when combining separately issued evidence tokens. Record which API
rejected each change. The consumer takes a bound policy from its token, so a
caller-supplied policy revision is outside that consumer's input contract.

## B. Matched-budget causal planning

Rerun the maintained Bouleusis `procedural-causal-v1` suite with the next
100 seeds, 101–200 inclusive, in noisy tier 3 and misleading-evidence tier 2.
The existing report evaluates seeds 1–100. Fix the strategy seed to 0 and
cap each arm at 16 interventions. Use all 15 maintained arms on the same
worlds. The primary comparison is tier 3 expected information gain (G)
versus random selection with verification (E). Tier 2 is a saturation
control. Report paired wins and losses, success counts, intervention cost,
search expansions, and mean duration. Inspect other arms descriptively.
These simulator results evaluate planning separately from pooling admission.

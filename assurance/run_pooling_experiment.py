"""Run the controlled pooling experiment against the existing Isoprax APIs."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from random import Random
from typing import Any

from isoprax.commensurability import IncommensurableError, OutcomeDefinition, Threshold, Window
from isoprax.evaluation import (
    authorized_pooled_ece,
    check_calibration_conformance,
    expected_calibration_error,
)
from isoprax.semantic_types import (
    authorize_pooled_comparison,
    establish_calibration,
    establish_commensurability,
)
from semadmit.pack import ObligationOutcome
from semadmit.state import reduce_obligations

from assurance.check_lean_projection import ROOT, check_projections
from clients.python.tests.test_evaluator import operation

POLICY = {"min_events": 128, "n_bins": 4, "max_ece": 0.05}
DECLARE = ("definition.compatibility", "calibration.left", "calibration.right")
ONLY_CALIBRATION = replace(operation(), obligations=DECLARE[1:])
FULL_POOLING = replace(operation(), obligations=DECLARE)
PRIMARY_CASES = {"event", "process", "window", "threshold"}
PILOT = range(901, 904)
EVALUATION = range(1001, 1065)
Sample = tuple[tuple[float, ...], tuple[int, ...]]


@dataclass(frozen=True)
class Case:
    name: str
    expected: str
    right: OutcomeDefinition
    sample: Sample | None


def sample_for(seed: int, side: int) -> Sample:
    rng = Random(seed * 2 + side)
    rows = []
    for score in (0.125, 0.375, 0.625, 0.875):
        positives = int(32 * score) + rng.randint(-1, 1)
        rows.extend((score, outcome) for outcome in [1] * positives + [0] * (32 - positives))
    rng.shuffle(rows)
    scores, outcomes = zip(*rows)
    return scores, outcomes


def definitions() -> tuple[OutcomeDefinition, OutcomeDefinition]:
    left = OutcomeDefinition(
        id="queue-alert-left",
        event="queue latency alert",
        observation_process="monitoring threshold log",
        window=Window(1, "hour", "forecast-time"),
        thresholds=(Threshold("queue_latency_ms", ">", 800),),
    )
    return left, replace(left, id="queue-alert-right")


def cases_for(right: OutcomeDefinition, sample: Sample) -> tuple[Case, ...]:
    other_event = replace(right, event="service restart")
    later = replace(right, window=replace(right.window, duration=24))
    higher_threshold = replace(
        right, thresholds=(replace(right.thresholds[0], value=1000),)
    )
    inverted = (sample[0], tuple(1 - outcome for outcome in sample[1]))
    return (
        Case("same_target", "admissible", right, sample),
        Case("event", "inadmissible", other_event, sample),
        Case("process", "inadmissible", replace(right, observation_process="manual audit"), sample),
        Case("window", "inadmissible", later, sample),
        Case("threshold", "inadmissible", higher_threshold, sample),
        Case("missing_sample", "indeterminate", right, None),
        Case("event_and_missing", "inadmissible", other_event, None),
        Case("miscalibration", "inadmissible", right, inverted),
    )


def calibration(sample: Sample | None) -> tuple[str, float | None]:
    if sample is None:
        return "missing", None
    result = check_calibration_conformance(*sample, **POLICY)
    return ("pass" if result.passes else "fail"), result.ece


def evaluate_pair(
    seed: int, left: OutcomeDefinition, left_sample: Sample, case: Case
) -> dict[str, Any]:
    left_calibration, left_ece = calibration(left_sample)
    right_calibration, right_ece = calibration(case.sample)
    try:
        evidence = establish_commensurability(left, case.right, left_tag=object, right_tag=object)
    except IncommensurableError:
        evidence = None
    obligations = (
        ObligationOutcome(DECLARE[0], "pass" if evidence is not None else "fail"),
        ObligationOutcome(DECLARE[1], left_calibration),
        ObligationOutcome(DECLARE[2], right_calibration),
    )
    calibration_only, _ = reduce_obligations(ONLY_CALIBRATION, obligations[1:])
    full_gate, _ = reduce_obligations(FULL_POOLING, obligations)
    naive_pooled_ece = authorized_ece = None
    if calibration_only == "admissible":
        if case.sample is None:
            raise RuntimeError("calibration-only policy accepted an absent sample")
        naive_pooled_ece = expected_calibration_error(
            left_sample[0] + case.sample[0],
            left_sample[1] + case.sample[1],
            POLICY["n_bins"],
        )
    if full_gate == "admissible":
        if evidence is None or case.sample is None:
            raise RuntimeError("full gate accepted an incomplete authorization")
        token = authorize_pooled_comparison(
            evidence,
            establish_calibration(left, *left_sample, tag=object, **POLICY),
            establish_calibration(case.right, *case.sample, tag=object, **POLICY),
        )
        authorized_ece = authorized_pooled_ece(token, *left_sample, *case.sample)
    return {
        "seed": seed,
        "case": case.name,
        "expected": case.expected,
        "obligations": {item.id: item.outcome for item in obligations},
        "calibration_only": calibration_only,
        "full_gate": full_gate,
        "left_ece": left_ece,
        "right_ece": right_ece,
        "ungated_pooled_ece": naive_pooled_ece,
        "authorized_pooled_ece": authorized_ece,
    }


def binding_probes(seed: int) -> dict[str, str]:
    left, right = definitions()
    left_sample, right_sample = sample_for(seed, 0), sample_for(seed, 1)
    relationship = establish_commensurability(left, right, left_tag=object, right_tag=object)
    left_calibration = establish_calibration(left, *left_sample, tag=object, **POLICY)
    right_calibration = establish_calibration(right, *right_sample, tag=object, **POLICY)
    token = authorize_pooled_comparison(relationship, left_calibration, right_calibration)
    authorized_pooled_ece(token, *left_sample, *right_sample)
    substitute = sample_for(seed + 10000, 1)
    updated_definition = replace(right, event="service restart")
    changed_definition = establish_calibration(updated_definition, *right_sample, tag=object, **POLICY)
    changed_policy = establish_calibration(
        right, *right_sample, tag=object, **(POLICY | {"max_ece": 0.06})
    )
    establish_calibration(right, *substitute, tag=object, **POLICY)
    probes: tuple[tuple[str, str, Callable[[], object]], ...] = (
        (
            "sample",
            "samples do not match",
            lambda: authorized_pooled_ece(token, *left_sample, *substitute),
        ),
        (
            "definition",
            "different definition content",
            lambda: authorize_pooled_comparison(relationship, left_calibration, changed_definition),
        ),
        (
            "policy",
            "calibration policies must match",
            lambda: authorize_pooled_comparison(relationship, left_calibration, changed_policy),
        ),
    )
    results = {"unchanged": "admissible"}
    for name, expected_error, run in probes:
        try:
            run()
        except ValueError as error:
            if expected_error not in str(error):
                raise
            results[name] = str(error)
        else:
            results[name] = "admissible"
    return results


def summarize(rows: list[dict[str, Any]], method: str) -> dict[str, int]:
    return {
        "primary_false_permissions": sum(
            row["case"] in PRIMARY_CASES and row[method] == "admissible" for row in rows
        ),
        "false_permissions": sum(
            row["expected"] == "inadmissible" and row[method] == "admissible" for row in rows
        ),
        "false_refusals": sum(
            row["expected"] == "admissible" and row[method] != "admissible" for row in rows
        ),
        "abstentions": sum(row[method] == "indeterminate" for row in rows),
        "exact_matches": sum(row[method] == row["expected"] for row in rows),
    }


def fixture_cases() -> list[dict[str, Any]]:
    path = ROOT / "conformance/fixtures/isoprax-cases.json"
    vectors = json.loads(path.read_text(encoding="utf-8"))
    if vectors["format"] != "semadmit-isoprax-decision-cases/0.1":
        raise ValueError("unexpected Isoprax fixture version")
    return vectors["cases"]


def fixture_projections(cases: Iterable[dict[str, Any]]) -> Iterable[tuple[list[tuple[str, str]], str]]:
    for case in cases:
        expected = case["expected"]
        if "state" in expected:
            yield [(item["id"], item["outcome"]) for item in expected["obligations"]], expected["state"]


def profile_probes(cases: Iterable[dict[str, Any]]) -> dict[str, dict[str, str]]:
    """Compare reference contracts on two existing fixtures outside the paired experiment."""
    wanted = {"indeterminate-definition-unknown", "inadmissible-non-ascii-event-case-difference"}
    results = {}
    for case in cases:
        if case["id"] not in wanted:
            continue
        request = case["request"]
        policy = request["policy"]
        definitions = []
        calibrations = []
        for role in ("left", "right"):
            subject = request["subjects"][role]
            fields, sample = subject["definition"], subject["sample"]
            if fields["thresholds"]:
                raise ValueError("profile probe only supports definitions without thresholds")
            window = dict(fields["window"])
            if window["duration"] is not None:
                window["duration"] = float(window["duration"])
            definition = OutcomeDefinition(
                fields["id"], fields["event"], fields["observation_process"], window
            )
            definitions.append(definition)
            calibrations.append(
                establish_calibration(
                    definition,
                    list(map(float, sample["scores"])),
                    sample["outcomes"],
                    tag=object,
                    min_events=policy["min_events"],
                    n_bins=policy["n_bins"],
                    max_ece=float(policy["max_ece"]),
                )
            )
        outcome = {"semadmit_fixture": case["expected"]["state"]}
        try:
            relationship = establish_commensurability(*definitions, left_tag=object, right_tag=object)
            authorize_pooled_comparison(relationship, *calibrations)
        except IncommensurableError as error:
            outcome.update(isoprax_python="withheld", reason=str(error))
        else:
            outcome.update(isoprax_python="authorized")
        results[case["id"]] = outcome
    if results.keys() != wanted:
        raise ValueError("missing contract profile probes")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--case-output", type=Path, help="Write the complete case-level JSONL.")
    args = parser.parse_args()
    seeds = PILOT if args.pilot else EVALUATION
    left, right = definitions()
    rows = []
    for seed in seeds:
        left_sample = sample_for(seed, 0)
        rows.extend(
            evaluate_pair(seed, left, left_sample, case)
            for case in cases_for(right, sample_for(seed, 1))
        )
    cases = fixture_cases()
    fixtures = list(fixture_projections(cases))
    projections = [(list(row["obligations"].items()), row["full_gate"]) for row in rows]
    checked = check_projections(DECLARE, [*fixtures, *projections])
    encoded_cases = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows).encode("utf-8")
    result = {
        "schema": "semadmit.paired-pooling-experiment/1",
        "seed_range_inclusive": [seeds[0], seeds[-1]],
        "policy": POLICY,
        "cases": len(rows),
        "denominators": {
            "admissible": sum(row["expected"] == "admissible" for row in rows),
            "inadmissible": sum(row["expected"] == "inadmissible" for row in rows),
            "indeterminate": sum(row["expected"] == "indeterminate" for row in rows),
            "primary_known_incompatibility": sum(row["case"] in PRIMARY_CASES for row in rows),
        },
        "methods": {
            method: summarize(rows, method) for method in ("calibration_only", "full_gate")
        },
        "lean_checks": {"experiment": checked - len(fixtures), "normative": len(fixtures)},
        "binding_probes": binding_probes(seeds[0]),
        "profile_probes": profile_probes(cases),
        "case_jsonl_sha256": hashlib.sha256(encoded_cases).hexdigest(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.case_output is not None:
        args.case_output.parent.mkdir(parents=True, exist_ok=True)
        args.case_output.write_bytes(encoded_cases)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

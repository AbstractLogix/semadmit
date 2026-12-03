"""Independent Python implementation of the Isoprax v0.1 registered pack."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Mapping
from fractions import Fraction
from semadmit.pack import (
    ArtifactSpec,
    ComponentPayload,
    ComponentSpec,
    Diagnostic,
    NormalizedPackRequest,
    ObligationOutcome,
    OperationDescriptor,
    PackDescriptor,
    PackEvaluation,
    PackIdentity,
    PackInputError,
)

_SAFE_INTEGER = 9_007_199_254_740_991
_DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z", re.ASCII)
_POLICY_KEYS = ("min_events", "n_bins", "max_ece", "definition_comparison", "numeric_profile")
_OBLIGATIONS = ("definition.compatibility", "calibration.left", "calibration.right")
_FAILURE_CODES = {
    "min_events": "calibration.min_events",
    "outcome_class": "calibration.outcome_class_missing",
    "variance": "calibration.zero_score_variance",
    "ece": "calibration.ece_exceeded",
}


def _pointer(parent: str, member: str) -> str:
    return parent + "/" + member.replace("~", "~0").replace("/", "~1")


def _problem(code: str, pointer: str) -> PackInputError:
    return PackInputError(code, pointer)


def _object(value: object, path: str) -> dict[str, object]:
    if type(value) is not dict or any(type(key) is not str for key in value):
        raise _problem("input.invalid_type", path)
    return value


def _closed(
    value: object, path: str, required: tuple[str, ...], optional: tuple[str, ...] = ()
) -> dict[str, object]:
    fields = _object(value, path)
    allowed = set(required) | set(optional)
    unknown = sorted(set(fields) - allowed)
    if unknown:
        raise _problem("input.unknown_field", _pointer(path, unknown[0]))
    for name in required:
        if name not in fields:
            raise _problem("input.missing_field", _pointer(path, name))
    return fields


def _text(value: object, path: str, *, nonempty: bool = False) -> str:
    if type(value) is not str:
        raise _problem("input.invalid_type", path)
    if nonempty and not _ascii_trim(value):
        raise _problem("input.invalid_value", path)
    return value


def _ascii_trim(value: str) -> str:
    return value.strip("\t\n\v\f\r ")


def _ascii_lower_trim(value: str) -> str:
    return "".join(chr(ord(char) + 32) if "A" <= char <= "Z" else char for char in _ascii_trim(value))


def _decimal(value: object, path: str, *, nonnegative: bool = False, unit_interval: bool = False) -> str:
    if type(value) is not str:
        raise _problem("input.invalid_type", path)
    unsigned = value[1:] if value.startswith("-") else value
    whole, separator, fraction = unsigned.partition(".")
    if (
        len(value) > 30
        or len(whole) > 16
        or (separator and (len(fraction) > 12 or fraction.endswith("0")))
        or _DECIMAL.fullmatch(value) is None
    ):
        raise _problem("input.invalid_value", path)
    if value == "-0":
        raise _problem("input.invalid_value", path)
    exact = Fraction(value)
    if abs(exact) > _SAFE_INTEGER:
        raise _problem("input.invalid_value", path)
    if nonnegative and exact < 0:
        raise _problem("input.invalid_value", path)
    if unit_interval and not 0 <= exact <= 1:
        raise _problem("input.invalid_value", path)
    return value


def _optional_decimal(
    fields: Mapping[str, object], path: str, key: str, *, nonnegative: bool = False
) -> str | None:
    value = fields.get(key)
    if value is None:
        return None
    return _decimal(value, _pointer(path, key), nonnegative=nonnegative)


def _optional_text(fields: Mapping[str, object], path: str, key: str, default: str = "") -> str:
    value = fields.get(key)
    if value is None:
        return default
    return _text(value, _pointer(path, key))


def _normalize_policy(value: object) -> dict[str, object]:
    path = "/policy"
    fields = _closed(value, path, _POLICY_KEYS)
    minimum, bins = fields["min_events"], fields["n_bins"]
    if type(minimum) is not int:
        raise _problem("input.invalid_type", _pointer(path, "min_events"))
    if not 1 <= minimum <= 100_000:
        raise _problem("input.invalid_value", _pointer(path, "min_events"))
    if type(bins) is not int:
        raise _problem("input.invalid_type", _pointer(path, "n_bins"))
    if not 1 <= bins <= 1_000:
        raise _problem("input.invalid_value", _pointer(path, "n_bins"))
    maximum = _decimal(fields["max_ece"], _pointer(path, "max_ece"), unit_interval=True)
    comparison = _text(fields["definition_comparison"], _pointer(path, "definition_comparison"))
    numeric = _text(fields["numeric_profile"], _pointer(path, "numeric_profile"))
    if comparison != "normalized-key/0.1":
        raise _problem("policy.unsupported", _pointer(path, "definition_comparison"))
    if numeric != "decimal-rational-12/0.1":
        raise _problem("policy.unsupported", _pointer(path, "numeric_profile"))
    return {
        "min_events": minimum,
        "n_bins": bins,
        "max_ece": maximum,
        "definition_comparison": comparison,
        "numeric_profile": numeric,
    }


def _normalize_definition(value: object, path: str) -> dict[str, object]:
    fields = _closed(
        value,
        path,
        ("id", "event", "observation_process", "window"),
        ("thresholds", "description"),
    )
    identifier = _text(fields["id"], _pointer(path, "id"), nonempty=True)
    event = _text(fields["event"], _pointer(path, "event"), nonempty=True)

    process_path = _pointer(path, "observation_process")
    process = _closed(fields["observation_process"], process_path, ("kind",), ("parameters", "raw"))
    kind = _text(process["kind"], _pointer(process_path, "kind"), nonempty=True)
    parameters_value = process.get("parameters", {})
    parameters = _object(parameters_value, _pointer(process_path, "parameters"))
    normalized_parameters: dict[str, str] = {}
    for key in sorted(parameters):
        normalized_parameters[key] = _text(parameters[key], _pointer(_pointer(process_path, "parameters"), key))
    normalized_process = {
        "kind": kind,
        "parameters": normalized_parameters,
        "raw": _optional_text(process, process_path, "raw"),
    }

    window_path = _pointer(path, "window")
    window = _closed(fields["window"], window_path, ("unit", "anchor"), ("duration", "raw"))
    duration = _optional_decimal(window, window_path, "duration", nonnegative=True)
    normalized_window = {
        "duration": duration,
        "unit": _text(window["unit"], _pointer(window_path, "unit"), nonempty=True),
        "anchor": _text(window["anchor"], _pointer(window_path, "anchor"), nonempty=True),
        "raw": _optional_text(window, window_path, "raw"),
    }

    thresholds_value = fields.get("thresholds", [])
    if type(thresholds_value) is not list:
        raise _problem("input.invalid_type", _pointer(path, "thresholds"))
    thresholds = [
        _normalize_threshold(item, _pointer(_pointer(path, "thresholds"), str(index)))
        for index, item in enumerate(thresholds_value)
    ]
    thresholds.sort(key=_threshold_sort_key)
    description = fields.get("description")
    if description is not None:
        description = _text(description, _pointer(path, "description"))
    return {
        "id": identifier,
        "event": event,
        "observation_process": normalized_process,
        "window": normalized_window,
        "thresholds": thresholds,
        "description": description,
    }


def _normalize_threshold(value: object, path: str) -> dict[str, object]:
    fields = _closed(
        value,
        path,
        ("metric", "operator"),
        ("value", "sustain", "sustain_unit", "raw"),
    )
    metric = _text(fields["metric"], _pointer(path, "metric"), nonempty=True)
    operator = _text(fields["operator"], _pointer(path, "operator"), nonempty=True)
    threshold_value = fields.get("value")
    if threshold_value is not None:
        value_path = _pointer(path, "value")
        value_fields = _closed(threshold_value, value_path, ("type", "value"))
        kind = _text(value_fields["type"], _pointer(value_path, "type"), nonempty=True)
        raw = _text(value_fields["value"], _pointer(value_path, "value"))
        if kind == "text":
            threshold_value = {"type": "text", "value": raw}
        elif kind == "decimal":
            threshold_value = {"type": "decimal", "value": _decimal(raw, _pointer(value_path, "value"))}
        else:
            raise _problem("input.invalid_value", _pointer(value_path, "type"))
    return {
        "metric": metric,
        "operator": operator,
        "value": threshold_value,
        "sustain": _optional_decimal(fields, path, "sustain", nonnegative=True),
        "sustain_unit": _optional_text(fields, path, "sustain_unit"),
        "raw": _optional_text(fields, path, "raw"),
    }


def _threshold_sort_key(row: Mapping[str, object]) -> tuple[object, ...]:
    value = row["value"]
    if value is None:
        value_key: tuple[object, ...] = (0,)
    elif value["type"] == "text":
        value_key = (1, value["value"])
    else:
        value_key = (2, Fraction(value["value"]))
    return (
        _ascii_lower_trim(row["metric"]),
        _ascii_trim(row["operator"]),
        value_key,
        None if row["sustain"] is None else Fraction(row["sustain"]),
        _ascii_lower_trim(row["sustain_unit"]),
        row["raw"],
    )


def _normalize_sample(value: object, path: str) -> dict[str, object] | None:
    if value is None:
        return None
    fields = _closed(value, path, ("scores", "outcomes"))
    scores, outcomes = fields["scores"], fields["outcomes"]
    if type(scores) is not list:
        raise _problem("input.invalid_type", _pointer(path, "scores"))
    if len(scores) > 100_000:
        raise _problem("limit.exceeded", _pointer(_pointer(path, "scores"), "100000"))
    if type(outcomes) is not list:
        raise _problem("input.invalid_type", _pointer(path, "outcomes"))
    if len(outcomes) > 100_000:
        raise _problem("limit.exceeded", _pointer(_pointer(path, "outcomes"), "100000"))
    if len(scores) != len(outcomes):
        raise _problem("input.invalid_value", _pointer(path, "outcomes"))
    normalized_scores: list[str] = []
    for index, score in enumerate(scores):
        normalized_scores.append(
            _decimal(score, _pointer(_pointer(path, "scores"), str(index)), unit_interval=True)
        )
    normalized_outcomes: list[int] = []
    for index, outcome in enumerate(outcomes):
        item_path = _pointer(_pointer(path, "outcomes"), str(index))
        if type(outcome) is not int:
            raise _problem("input.invalid_type", item_path)
        if outcome not in (0, 1):
            raise _problem("input.invalid_value", item_path)
        normalized_outcomes.append(outcome)
    return {"scores": normalized_scores, "outcomes": normalized_outcomes}


def _normalize_subjects(value: object) -> dict[str, object]:
    fields = _closed(value, "/subjects", ("left", "right"))
    result: dict[str, object] = {}
    for role in ("left", "right"):
        path = _pointer("/subjects", role)
        subject = _closed(fields[role], path, ("definition", "sample"))
        result[role] = {
            "definition": _normalize_definition(subject["definition"], _pointer(path, "definition")),
            "sample": _normalize_sample(subject["sample"], _pointer(path, "sample")),
        }
    return result


def _definition_key(definition: Mapping[str, object]) -> tuple[object, ...]:
    process, window = definition["observation_process"], definition["window"]
    thresholds = tuple(
        (
            _ascii_lower_trim(row["metric"]),
            _ascii_trim(row["operator"]),
            None if row["value"] is None else (row["value"]["type"], row["value"]["value"] if row["value"]["type"] == "text" else Fraction(row["value"]["value"])),
            None if row["sustain"] is None else Fraction(row["sustain"]),
            _ascii_lower_trim(row["sustain_unit"]),
        )
        for row in definition["thresholds"]
    )
    return (
        _ascii_lower_trim(definition["event"]),
        _ascii_lower_trim(process["kind"]),
        tuple(sorted(process["parameters"].items())),
        _ascii_lower_trim(process["raw"]),
        None if window["duration"] is None else Fraction(window["duration"]),
        _ascii_lower_trim(window["unit"]),
        _ascii_lower_trim(window["anchor"]),
        thresholds,
    )


def _threshold_base_key(row: Mapping[str, object]) -> tuple[object, ...]:
    return (
        _ascii_lower_trim(row["metric"]),
        _ascii_trim(row["operator"]),
        row["sustain"],
        _ascii_lower_trim(row["sustain_unit"]),
    )


def _threshold_value_key(row: Mapping[str, object]) -> tuple[str, object] | None:
    value = row["value"]
    if value is None:
        return None
    if value["type"] == "text":
        return ("text", value["value"])
    return ("decimal", Fraction(value["value"]))


def _thresholds_can_agree(left: list[dict[str, object]], right: list[dict[str, object]]) -> bool:
    if len(left) != len(right):
        return False

    def count_rows(
        rows: list[dict[str, object]],
    ) -> tuple[
        dict[tuple[object, ...], Counter[tuple[str, object]]],
        dict[tuple[object, ...], int],
        dict[tuple[object, ...], int],
    ]:
        concrete: dict[tuple[object, ...], Counter[tuple[str, object]]] = defaultdict(Counter)
        wildcards: dict[tuple[object, ...], int] = defaultdict(int)
        totals: dict[tuple[object, ...], int] = defaultdict(int)
        for row in rows:
            base = _threshold_base_key(row)
            value = _threshold_value_key(row)
            totals[base] += 1
            if value is None:
                wildcards[base] += 1
            else:
                concrete[base][value] += 1
        return concrete, wildcards, totals

    left_concrete, left_wildcards, left_totals = count_rows(left)
    right_concrete, right_wildcards, right_totals = count_rows(right)
    for base in left_totals.keys() | right_totals.keys():
        if left_totals[base] != right_totals[base]:
            return False

        left_excess = 0
        right_excess = 0
        for value in left_concrete[base].keys() | right_concrete[base].keys():
            left_count = left_concrete[base][value]
            right_count = right_concrete[base][value]
            left_excess += max(left_count - right_count, 0)
            right_excess += max(right_count - left_count, 0)

        # Opposite-side wildcards absorb unmatched concrete values. The remaining
        # wildcards match each other; equal row totals guarantee those counts agree.
        if left_excess > right_wildcards[base] or right_excess > left_wildcards[base]:
            return False
    return True


def _definition_comparison(
    left: Mapping[str, object], right: Mapping[str, object]
) -> tuple[str, list[Diagnostic]]:
    left_key, right_key = _definition_key(left), _definition_key(right)
    left_window, right_window = left["window"], right["window"]
    mismatches: list[tuple[str, str]] = []
    if left_key[0] != right_key[0]:
        mismatches.append(("/subjects/right/definition/event", "definition.event_mismatch"))
    if left_key[1:4] != right_key[1:4]:
        mismatches.append(("/subjects/right/definition/observation_process", "definition.observation_process_mismatch"))
    window_duration_mismatch = (
        left_window["duration"] is not None
        and right_window["duration"] is not None
        and Fraction(left_window["duration"]) != Fraction(right_window["duration"])
    )
    if (
        left_key[5:7] != right_key[5:7]
        or window_duration_mismatch
    ):
        mismatches.append(("/subjects/right/definition/window", "definition.window_mismatch"))
    if not _thresholds_can_agree(left["thresholds"], right["thresholds"]):
        mismatches.append(("/subjects/right/definition/thresholds", "definition.thresholds_mismatch"))

    unknown_paths: list[str] = []
    for role, definition in (("left", left), ("right", right)):
        if definition["window"]["duration"] is None:
            unknown_paths.append(f"/subjects/{role}/definition/window/duration")
        for index, row in enumerate(definition["thresholds"]):
            if row["value"] is None:
                unknown_paths.append(f"/subjects/{role}/definition/thresholds/{index}/value")
    diagnostics = [
        Diagnostic("definition.compatibility", path, code) for path, code in mismatches
    ]
    diagnostics.extend(
        Diagnostic("definition.compatibility", path, "definition.unknown")
        for path in unknown_paths
    )
    if mismatches:
        return "fail", diagnostics
    if unknown_paths:
        return "missing", diagnostics
    return "pass", diagnostics


def _ece(policy_bins: int, scores: list[str], outcomes: list[int]) -> Fraction:
    total = len(scores)
    groups: dict[int, list[tuple[Fraction, int]]] = defaultdict(list)
    for raw_score, outcome in zip(scores, outcomes, strict=True):
        score = Fraction(raw_score)
        groups[min(int(score * policy_bins), policy_bins - 1)].append((score, outcome))
    result = Fraction(0)
    for values in groups.values():
        count = len(values)
        mean_score = sum((score for score, _ in values), Fraction(0)) / count
        mean_outcome = Fraction(sum(outcome for _, outcome in values), count)
        result += Fraction(count, total) * abs(mean_score - mean_outcome)
    return result


def _calibration(
    policy: Mapping[str, object], role: str, sample: Mapping[str, object] | None
) -> tuple[str, list[Diagnostic]]:
    if sample is None:
        return "missing", [
            Diagnostic(f"calibration.{role}", f"/subjects/{role}/sample", "calibration.sample_missing")
        ]
    scores, outcomes = sample["scores"], sample["outcomes"]
    if not scores:
        failures = [("min_events", "calibration.min_events")]
    else:
        values = _ece(policy["n_bins"], scores, outcomes)
        failures = []
        if len(scores) < policy["min_events"]:
            failures.append(("min_events", "calibration.min_events"))
        if len(set(outcomes)) < 2:
            failures.append(("outcome_class", "calibration.outcome_class_missing"))
        if len(set(scores)) < 2:
            failures.append(("variance", "calibration.zero_score_variance"))
        if values > Fraction(policy["max_ece"]):
            failures.append(("ece", "calibration.ece_exceeded"))
    return (
        "fail" if failures else "pass",
        [
            Diagnostic(
                f"calibration.{role}",
                f"/subjects/{role}/sample",
                _FAILURE_CODES[name],
            )
            for name, _ in failures
        ],
    )


class IsopraxPack:
    descriptor = PackDescriptor(
        "isoprax/0.1",
        ("semantic-oracle/0.1",),
        {
            "pool_predictions": OperationDescriptor(
                subject_roles=("left", "right"),
                policy_artifact=ArtifactSpec("policy", "isoprax/0.1/policy", "normalized-policy"),
                subject_artifacts={
                    "left": ArtifactSpec("subject", "isoprax/0.1/subject", "normalized-subject"),
                    "right": ArtifactSpec("subject", "isoprax/0.1/subject", "normalized-subject"),
                },
                evidence_artifact=None,
                components=(
                    ComponentSpec("left", "definition", ArtifactSpec("definition", "isoprax/0.1/definition", "component-payload"), 1, 1),
                    ComponentSpec("left", "sample", ArtifactSpec("sample", "isoprax/0.1/sample", "component-payload"), 0, 1),
                    ComponentSpec("right", "definition", ArtifactSpec("definition", "isoprax/0.1/definition", "component-payload"), 1, 1),
                    ComponentSpec("right", "sample", ArtifactSpec("sample", "isoprax/0.1/sample", "component-payload"), 0, 1),
                ),
                obligations=_OBLIGATIONS,
                diagnostic_pointers={
                    "definition.event_mismatch": ("/subjects/right/definition/event",),
                    "definition.observation_process_mismatch": ("/subjects/right/definition/observation_process",),
                    "definition.window_mismatch": ("/subjects/right/definition/window",),
                    "definition.thresholds_mismatch": ("/subjects/right/definition/thresholds",),
                    "definition.unknown": ("/subjects/{left,right}/definition/window/duration", "/subjects/{left,right}/definition/thresholds/{canonical-index}/value"),
                    "calibration.sample_missing": ("/subjects/{left,right}/sample",),
                    "calibration.min_events": ("/subjects/{left,right}/sample",),
                    "calibration.outcome_class_missing": ("/subjects/{left,right}/sample",),
                    "calibration.zero_score_variance": ("/subjects/{left,right}/sample",),
                    "calibration.ece_exceeded": ("/subjects/{left,right}/sample",),
                },
                input_schemas={"policy": {}, "subjects": {}, "evidence": []},
                validation_order={"policy": _POLICY_KEYS, "subjects": ("left", "right"), "evidence": ("id",)},
                array_order={"/subjects/{role}/definition/thresholds": "set:semantic", "/evidence": "set:id"},
                resource_limits={"evidence_items": 0, "prediction_rows": 100_000},
            )
        },
    )

    def validate(
        self, operation: str, policy: object, subjects: object, evidence: object
    ) -> NormalizedPackRequest:
        if operation != "pool_predictions":
            raise _problem("protocol.unsupported_operation", "/operation")
        normalized_policy = _normalize_policy(policy)
        normalized_subjects = _normalize_subjects(subjects)
        if type(evidence) is not list:
            raise _problem("input.invalid_type", "/evidence")
        if evidence:
            raise _problem("input.invalid_value", "/evidence/0")
        return NormalizedPackRequest(normalized_policy, normalized_subjects, [])

    def decode(self, request: NormalizedPackRequest) -> dict[str, object]:
        return {"policy": request.policy, "subjects": request.subjects, "evidence": request.evidence}

    def component_payloads(
        self, request: dict[str, object], identities: PackIdentity
    ) -> tuple[ComponentPayload, ...]:
        result: list[ComponentPayload] = []
        for role in ("left", "right"):
            subject = request["subjects"][role]
            definition = subject["definition"]
            definition_digest = identities.digest("definition", "isoprax/0.1/definition", definition)
            result.append(ComponentPayload(role, "definition", "definition", "isoprax/0.1/definition", definition))
            sample = subject["sample"]
            if sample is not None:
                payload = {
                    "definition_digest": definition_digest,
                    "scores": sample["scores"],
                    "outcomes": sample["outcomes"],
                }
                result.append(ComponentPayload(role, "sample", "sample", "isoprax/0.1/sample", payload))
        return tuple(result)

    def evaluate(self, operation: str, request: dict[str, object]) -> PackEvaluation:
        if operation != "pool_predictions":
            raise RuntimeError("registered operation was not validated")
        subjects, policy = request["subjects"], request["policy"]
        compatibility, compatibility_diagnostics = _definition_comparison(
            subjects["left"]["definition"], subjects["right"]["definition"]
        )
        left_state, left_diagnostics = _calibration(policy, "left", subjects["left"]["sample"])
        right_state, right_diagnostics = _calibration(policy, "right", subjects["right"]["sample"])
        obligations = tuple(
            ObligationOutcome(identifier, outcome)
            for identifier, outcome in (
                ("definition.compatibility", compatibility),
                ("calibration.left", left_state),
                ("calibration.right", right_state),
            )
        )
        return PackEvaluation(
            obligations,
            tuple(compatibility_diagnostics + left_diagnostics + right_diagnostics),
        )


def isoprax_pack() -> IsopraxPack:
    """Build a fresh pack instance for an explicit host registry."""
    return IsopraxPack()

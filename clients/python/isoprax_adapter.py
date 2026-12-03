"""Map Isoprax outcome definitions and prediction samples to Semadmit v0.1."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from decimal import Decimal
from numbers import Integral, Real

from semadmit.identity import artifact_digest

_SAFE_INTEGER = (1 << 53) - 1


def _field(value: object, name: str) -> object:
    if isinstance(value, Mapping):
        if name not in value:
            raise ValueError(f"missing Isoprax field: {name}")
        return value[name]
    try:
        return getattr(value, name)
    except AttributeError as error:
        raise ValueError(f"missing Isoprax field: {name}") from error


def _decimal_text(value: object, field: str) -> str:
    if isinstance(value, bool):
        raise TypeError(f"{field} must be a finite number, not a boolean")
    if isinstance(value, Integral):
        integer = int(value)
        if abs(integer) > _SAFE_INTEGER:
            raise ValueError(f"{field} is outside the Semadmit safe-integer range")
        return str(integer)
    if not isinstance(value, Real):
        raise TypeError(f"{field} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite")
    if number == 0:
        return "0"
    # Python's repr gives the shortest round-tripping binary64 decimal. Expand
    # that exact spelling to the profile's required plain-decimal representation.
    rendered = format(Decimal(repr(number)), "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return rendered


def _definition_to_wire(definition: object) -> dict[str, object]:
    process = _field(definition, "observation_process")
    parameters_value = _field(process, "parameters")
    if isinstance(parameters_value, Mapping):
        parameters = dict(parameters_value)
    else:
        try:
            pairs = list(parameters_value)  # Isoprax stores ordered key/value pairs.
        except (TypeError, ValueError) as error:
            raise TypeError("observation_process.parameters must be a string mapping") from error
        if any(not isinstance(pair, Sequence) or isinstance(pair, (str, bytes)) or len(pair) != 2 for pair in pairs):
            raise TypeError("observation_process.parameters must contain key/value pairs")
        keys = [pair[0] for pair in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("observation_process.parameters must not contain duplicate keys")
        parameters = dict(pairs)
    if any(type(key) is not str or type(value) is not str for key, value in parameters.items()):
        raise TypeError("observation_process.parameters keys and values must be strings")

    window = _field(definition, "window")
    duration = _field(window, "duration")
    thresholds: list[dict[str, object]] = []
    for threshold in _field(definition, "thresholds"):
        raw_value = _field(threshold, "value")
        if raw_value is None:
            value: dict[str, str] | None = None
        elif type(raw_value) is str:
            value = {"type": "text", "value": raw_value}
        else:
            value = {"type": "decimal", "value": _decimal_text(raw_value, "threshold.value")}
        sustain = _field(threshold, "sustain")
        thresholds.append(
            {
                "metric": _field(threshold, "metric"),
                "operator": _field(threshold, "operator"),
                "value": value,
                "sustain": None if sustain is None else _decimal_text(sustain, "threshold.sustain"),
                "sustain_unit": _field(threshold, "sustain_unit"),
                "raw": _field(threshold, "raw"),
            }
        )

    return {
        "id": _field(definition, "id"),
        "event": _field(definition, "event"),
        "observation_process": {
            "kind": _field(process, "kind"),
            "parameters": parameters,
            "raw": _field(process, "raw"),
        },
        "window": {
            "duration": None if duration is None else _decimal_text(duration, "window.duration"),
            "unit": _field(window, "unit"),
            "anchor": _field(window, "anchor"),
            "raw": _field(window, "raw"),
        },
        "thresholds": thresholds,
        "description": _field(definition, "description"),
    }


def _sample_to_wire(sample: object) -> dict[str, object]:
    scores = _field(sample, "scores")
    outcomes = _field(sample, "outcomes")
    if not isinstance(scores, Sequence) or isinstance(scores, (str, bytes, bytearray)):
        raise TypeError("prediction sample scores must be a sequence")
    if not isinstance(outcomes, Sequence) or isinstance(outcomes, (str, bytes, bytearray)):
        raise TypeError("prediction sample outcomes must be a sequence")
    if len(scores) != len(outcomes):
        raise ValueError("prediction sample scores and outcomes must have equal length")
    normalized_outcomes: list[int] = []
    for outcome in outcomes:
        if isinstance(outcome, bool) or not isinstance(outcome, Integral) or int(outcome) not in (0, 1):
            raise ValueError("prediction sample outcomes must be binary integers")
        normalized_outcomes.append(int(outcome))
    return {
        "scores": [_decimal_text(score, "prediction score") for score in scores],
        "outcomes": normalized_outcomes,
    }


def build_isoprax_request(
    left_definition: object,
    left_sample: object | None,
    right_definition: object,
    right_sample: object | None,
    policy: object,
) -> dict[str, object]:
    """Build a canonical-profile request from Isoprax model objects.

    Float fields use their shortest binary64 decimal spelling expanded to plain
    decimal. The Semadmit evaluator then checks the stricter decimal-rational
    profile, field ranges, semantic keys, and the policy digest.
    """
    minimum = _field(policy, "min_events")
    bins = _field(policy, "n_bins")
    if isinstance(minimum, bool) or not isinstance(minimum, Integral):
        raise TypeError("policy.min_events must be an integer")
    if isinstance(bins, bool) or not isinstance(bins, Integral):
        raise TypeError("policy.n_bins must be an integer")
    policy_value = {
        "min_events": int(minimum),
        "n_bins": int(bins),
        "max_ece": _decimal_text(_field(policy, "max_ece"), "policy.max_ece"),
        "definition_comparison": "normalized-key/0.1",
        "numeric_profile": "decimal-rational-12/0.1",
    }
    request: dict[str, object] = {
        "protocol": "semantic-oracle/0.1",
        "pack": "isoprax/0.1",
        "operation": "pool_predictions",
        "policy_digest": artifact_digest("policy", "isoprax/0.1/policy", policy_value),
        "policy": policy_value,
        "subjects": {
            "left": {
                "definition": _definition_to_wire(left_definition),
                "sample": None if left_sample is None else _sample_to_wire(left_sample),
            },
            "right": {
                "definition": _definition_to_wire(right_definition),
                "sample": None if right_sample is None else _sample_to_wire(right_sample),
            },
        },
        "evidence": [],
    }
    return request

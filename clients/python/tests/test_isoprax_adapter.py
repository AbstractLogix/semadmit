"""Field-by-field checks for the Isoprax-to-Semadmit baseline adapter."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from isoprax_adapter import build_isoprax_request
from semadmit.evaluator import Evaluator
from semadmit.pack import PackRegistry
from semadmit.packs.isoprax import IsopraxPack

REPOSITORY = Path(__file__).resolve().parents[3]
FIXTURES = REPOSITORY / "conformance" / "fixtures" / "isoprax-cases.json"


def _definition(identifier: str = "definition-1") -> SimpleNamespace:
    return SimpleNamespace(
        id=identifier,
        event="prediction",
        observation_process=SimpleNamespace(kind="forecast", parameters=(), raw=""),
        window=SimpleNamespace(duration=1.0, unit="day", anchor="study-start", raw=""),
        thresholds=(),
        description=None,
    )


def _sample() -> SimpleNamespace:
    return SimpleNamespace(scores=(0.25, 0.75), outcomes=(0, 1))


def _policy() -> SimpleNamespace:
    return SimpleNamespace(min_events=2, n_bins=2, max_ece=0.25)


class IsopraxAdapterChecks(unittest.TestCase):
    def test_adapter_maps_every_v01_fixture_field_and_reproduces_decision(self) -> None:
        corpus = json.loads(FIXTURES.read_text(encoding="utf-8"))
        expected = corpus["cases"][0]
        request = build_isoprax_request(_definition(), _sample(), _definition(), _sample(), _policy())

        self.assertEqual(request, expected["request"])
        evaluator = Evaluator(PackRegistry((IsopraxPack(),)))
        result = evaluator.evaluate(request)
        self.assertEqual(result["decision_digest"], expected["expected"]["decision_digest"])
        self.assertEqual(result["payload"]["request_digest"], expected["expected"]["request_digest"])
        self.assertEqual(result["payload"]["state"], "admissible")

    def test_adapter_maps_each_definition_component_and_threshold_type(self) -> None:
        definition = _definition("definition-2")
        definition.event = "custom event"
        definition.observation_process = SimpleNamespace(
            kind="sensor", parameters=(("site", "west"), ("channel", "temperature")), raw="sensor log"
        )
        definition.window = SimpleNamespace(duration=1e-7, unit="hours", anchor="event-start", raw="window text")
        definition.thresholds = (
            SimpleNamespace(
                metric="temperature",
                operator=">=",
                value=12.5,
                sustain=2.0,
                sustain_unit="minutes",
                raw="temperature >= 12.5",
            ),
            SimpleNamespace(
                metric="state", operator="==", value="critical", sustain=None, sustain_unit="", raw="state == critical"
            ),
        )
        definition.description = "complete definition mapping"

        request = build_isoprax_request(definition, None, definition, None, _policy())
        mapped = request["subjects"]["left"]["definition"]
        self.assertEqual(
            mapped,
            {
                "id": "definition-2",
                "event": "custom event",
                "observation_process": {
                    "kind": "sensor",
                    "parameters": {"site": "west", "channel": "temperature"},
                    "raw": "sensor log",
                },
                "window": {
                    "duration": "0.0000001",
                    "unit": "hours",
                    "anchor": "event-start",
                    "raw": "window text",
                },
                "thresholds": [
                    {
                        "metric": "temperature",
                        "operator": ">=",
                        "value": {"type": "decimal", "value": "12.5"},
                        "sustain": "2",
                        "sustain_unit": "minutes",
                        "raw": "temperature >= 12.5",
                    },
                    {
                        "metric": "state",
                        "operator": "==",
                        "value": {"type": "text", "value": "critical"},
                        "sustain": None,
                        "sustain_unit": "",
                        "raw": "state == critical",
                    },
                ],
                "description": "complete definition mapping",
            },
        )

    def test_adapter_rejects_non_numeric_or_non_finite_score(self) -> None:
        for bad_score in (True, float("inf"), float("nan")):
            with self.subTest(bad_score=bad_score):
                sample = SimpleNamespace(scores=(bad_score,), outcomes=(0,))
                with self.assertRaises((TypeError, ValueError)):
                    build_isoprax_request(_definition(), sample, _definition(), sample, _policy())

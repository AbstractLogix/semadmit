"""Parity checks for the independent Python Isoprax pack implementation."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from semadmit.evaluator import Evaluator
from semadmit.pack import PackRegistry
from semadmit.packs.isoprax import IsopraxPack, _thresholds_can_agree

REPOSITORY = Path(__file__).resolve().parents[3]
FIXTURES = REPOSITORY / "conformance" / "fixtures" / "isoprax-cases.json"


class IsopraxPackChecks(unittest.TestCase):
    def test_threshold_wildcards_match_multisets_without_exponential_search(self) -> None:
        wildcard = {
            "metric": "score",
            "operator": ">=",
            "value": None,
            "sustain": None,
            "sustain_unit": "",
        }
        concrete = [
            {
                **wildcard,
                "value": {"type": "text", "value": f"value-{index}"},
            }
            for index in range(1_100)
        ]

        self.assertTrue(_thresholds_can_agree([wildcard.copy() for _ in concrete], concrete))
        self.assertFalse(
            _thresholds_can_agree(
                [
                    {**wildcard, "value": {"type": "text", "value": "a"}},
                    {**wildcard, "value": {"type": "text", "value": "a"}},
                ],
                [
                    {**wildcard, "value": {"type": "text", "value": "a"}},
                    {**wildcard, "value": {"type": "text", "value": "b"}},
                ],
            )
        )

    def test_all_normative_isoprax_decision_fixtures(self) -> None:
        corpus = json.loads(FIXTURES.read_text(encoding="utf-8"))
        self.assertEqual(corpus["format"], "semadmit-isoprax-decision-cases/0.1")
        evaluator = Evaluator(PackRegistry((IsopraxPack(),)))
        for case in corpus["cases"]:
            with self.subTest(case=case["id"]):
                result = evaluator.evaluate(case["request"])
                expected = case["expected"]
                if "error" in expected:
                    self.assertEqual(result, expected["error"], case["id"])
                    continue
                self.assertEqual(result.get("kind"), "decision", (case["id"], result))
                payload = result["payload"]
                bindings = payload["bindings"]
                projected = {
                    "state": payload["state"],
                    "request_digest": payload["request_digest"],
                    "policy_digest": payload["policy_digest"],
                    "subject_digests": {item["role"]: item["digest"] for item in bindings["subjects"]},
                    "component_digests": {
                        f'{item["subject_role"]}/{item["name"]}': item["digest"]
                        for item in bindings["components"]
                    },
                    "evidence_digests": {item["id"]: item["digest"] for item in bindings["evidence"]},
                    "obligations": payload["obligations"],
                    "diagnostics": payload["diagnostics"],
                    "decision_digest": result["decision_digest"],
                    "verification": (
                        "admitted" if payload["state"] == "admissible" else "verified-without-admission"
                    ),
                }
                self.assertEqual(projected, expected, case["id"])

"""Parity checks for the independent Python Isoprax pack implementation."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from semadmit.evaluator import Evaluator
from semadmit.pack import PackRegistry
from semadmit.packs.isoprax import IsopraxPack

REPOSITORY = Path(__file__).resolve().parents[3]
FIXTURES = REPOSITORY / "conformance" / "fixtures" / "isoprax-cases.json"


class IsopraxPackChecks(unittest.TestCase):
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

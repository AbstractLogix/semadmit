"""Check the Lean state projection against existing Core parity vectors."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from clients.python.tests.test_evaluator import FixturePack
from semadmit.evaluator import Evaluator
from semadmit.pack import PackRegistry

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "formal/lean"
VECTORS = ROOT / "test/integration/vertical_slice/vectors.json"
STATES = {"admissible", "inadmissible", "indeterminate"}
OUTCOMES = {"pass", "fail", "missing"}


def identifier_literal(value: str) -> str:
    """Limit generated source to plain identifier strings in this projection."""
    if re.fullmatch(r"[A-Za-z0-9_.-]+", value) is None:
        raise ValueError(f"unsupported obligation identifier: {value!r}")
    return f'"{value}"'


def binding_string(value: str) -> str:
    """Render exact Unicode identity strings as Lean string literals."""
    escaped: list[str] = []
    for character in value:
        codepoint = ord(character)
        if character == '"':
            escaped.append('\\"')
        elif character == "\\":
            escaped.append("\\\\")
        elif character == "\n":
            escaped.append("\\n")
        elif character == "\r":
            escaped.append("\\r")
        elif character == "\t":
            escaped.append("\\t")
        elif codepoint < 0x20 or 0x7F <= codepoint < 0xA0:
            escaped.append(f"\\u{{{codepoint:x}}}")
        else:
            escaped.append(character)
    return '"' + "".join(escaped) + '"'


def artifact_term(artifact: dict[str, str]) -> str:
    fields = " ".join(
        binding_string(artifact[key]) for key in ("kind", "schema", "digest")
    )
    return f"(ArtifactRef.mk {fields})"


def request_binding_term(request: dict[str, object], payload: dict[str, object]) -> str:
    bindings = payload["bindings"]
    policy = policy_artifact(
        "policy", f'{request["pack"]}/policy', payload["policy_digest"]
    )
    subjects = [
        "SubjectRef.mk " + binding_string(item["role"]) + " " + artifact_term(item)
        for item in bindings["subjects"]
    ]
    evidence = [
        "EvidenceRef.mk " + binding_string(item["id"]) + " " + artifact_term(item)
        for item in bindings["evidence"]
    ]
    return "RequestBinding.mk " + " ".join(
        (
            binding_string(payload["protocol"]),
            binding_string(payload["pack"]),
            binding_string(payload["operation"]),
            binding_string(payload["request_digest"]),
            artifact_term(policy),
            "[" + ", ".join(subjects) + "]",
            "[" + ", ".join(evidence) + "]",
        )
    )


def policy_artifact(kind: str, schema: str, digest: str) -> dict[str, str]:
    """Construct the policy artifact identity declared by the fixture pack."""
    return {"kind": kind, "schema": schema, "digest": digest}


def check_lean_examples(examples: list[str]) -> None:
    subprocess.run(["lake", "build"], cwd=PACKAGE, check=True)
    with TemporaryDirectory(dir=PACKAGE / ".lake") as directory:
        source = Path(directory) / "Examples.lean"
        source.write_text("\n".join(examples) + "\n", encoding="utf-8")
        subprocess.run(
            ["lake", "env", "lean", "-DwarningAsError=true", str(source.relative_to(PACKAGE))],
            cwd=PACKAGE,
            check=True,
        )


def check_projections(
    declared_ids: Iterable[str], cases: Iterable[tuple[Iterable[tuple[str, str]], str]]
) -> int:
    """Have Lean check state projections over typed, normalized outcomes."""
    declared = ", ".join(map(identifier_literal, declared_ids))
    examples = [
        "import Semadmit",
        "open Semadmit",
        "open Semadmit.BoundAdmission",
        "",
    ]
    for obligations, state in cases:
        if state not in STATES:
            raise ValueError(f"unexpected state: {state!r}")
        reported = []
        for identifier, outcome in obligations:
            if outcome not in OUTCOMES:
                raise ValueError(f"unexpected outcome: {outcome!r}")
            reported.append(f"⟨{identifier_literal(identifier)}, .{outcome}⟩")
        examples.append(
            f"example : evaluate [{declared}] [{', '.join(reported)}] = .ok .{state} := rfl"
        )
    count = len(examples) - 4
    if count == 0:
        raise ValueError("no Core decisions to project")
    check_lean_examples(examples)
    return count


def main() -> None:
    corpus = json.loads(VECTORS.read_text(encoding="utf-8"))
    if corpus["format"] != "semadmit-core-parity-cases/0.1":
        raise ValueError("unexpected Core parity corpus version")
    pack = FixturePack()
    evaluator = Evaluator(PackRegistry((pack,)))
    operation = pack.descriptor.operations["check"]
    if set(operation.allowed_outcomes) != OUTCOMES:
        raise ValueError("fixture pack has left the Lean outcome profile")
    projections = []
    bound_projections = []
    for case in corpus["cases"]:
        expected = case["expected"]
        if evaluator.evaluate(case["request"]) != expected:
            raise ValueError(f"Python result differs from vector {case['id']!r}")
        if expected["kind"] == "error":
            # Wire errors have no normalized report to project.
            continue
        payload = expected["payload"]
        projections.append(
            ([(item["id"], item["outcome"]) for item in payload["obligations"]], payload["state"])
        )
        binding = request_binding_term(case["request"], payload)
        obligations = ", ".join(
            f'Obligation.mk {binding_string(item["id"])} .{item["outcome"]}'
            for item in payload["obligations"]
        )
        expected_decision = (
            f'BoundDecision.mk ({binding}) .{payload["state"]} [{obligations}]'
        )
        declared = ", ".join(map(identifier_literal, operation.obligations))
        bound_projections.append(
            "example : evaluateBound "
            f"({binding}) [{declared}] [{obligations}] = .ok ({expected_decision}) := rfl"
        )
    count = check_projections(operation.obligations, projections)
    check_lean_examples(
        ["import Semadmit", "open Semadmit", "open Semadmit.BoundAdmission", "", *bound_projections]
    )
    print(
        f"Checked {count} Lean state projections, {len(bound_projections)} request-bound decisions, "
        f"and all {len(corpus['cases'])} Python results."
    )


if __name__ == "__main__":
    main()

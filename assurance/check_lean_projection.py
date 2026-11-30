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
    examples = ["import Semadmit", "open Semadmit", ""]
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
    count = len(examples) - 3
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
    count = check_projections(operation.obligations, projections)
    print(f"Checked {count} Lean state projections and all {len(corpus['cases'])} Python results.")


if __name__ == "__main__":
    main()

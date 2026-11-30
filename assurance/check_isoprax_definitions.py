"""Compare the production definition check with a bounded Lean reference."""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
from collections.abc import Callable
from fractions import Fraction
from itertools import combinations_with_replacement, product

from assurance.check_isoprax_normalization import FIXTURES, points
from assurance.check_lean_projection import ROOT, check_lean_examples

OUTCOMES = {"pass": 0, "fail": 1, "missing": 2}
FIELDS = {
    "definition.event_mismatch": "event",
    "definition.observation_process_mismatch": "process",
    "definition.window_mismatch": "window",
    "definition.thresholds_mismatch": "thresholds",
}
Result = tuple[int, list[int], int, int]


def units(value: str) -> int:
    scaled = Fraction(value) * 10**12
    if scaled.denominator != 1:
        raise ValueError(f"decimal outside the fixture bridge profile: {value!r}")
    return scaled.numerator


def option(value, encode: Callable, *, lean: bool) -> str:
    if value is None:
        return "none" if lean else "Nothing"
    constructor = "some" if lean else "Just"
    return f"({constructor} ({encode(value)}))"


def threshold_term(row: dict, *, lean: bool) -> str:
    def encode_value(value: dict) -> str:
        if value["type"] == "text":
            return f"{'.text' if lean else 'Left'} {points(value['value'])}"
        if value["type"] == "decimal":
            return f"{'.decimal' if lean else 'Right'} ({units(value['value'])})"
        raise ValueError(f"unexpected threshold value type: {value['type']!r}")

    metric, operator = points(row["metric"]), points(row["operator"])
    value = option(row.get("value"), encode_value, lean=lean)
    sustain = option(row.get("sustain"), units, lean=lean)
    unit = points(row.get("sustain_unit") or "")
    if lean:
        return f"⟨{metric}, {operator}, {value}, {sustain}, {unit}⟩"
    return f"({metric}, {operator}, {value}, {sustain}, {unit}, {points(row.get('raw') or '')})"


def definition_term(definition: dict, *, lean: bool) -> str:
    event = points(definition["event"])
    process = definition["observation_process"]
    kind, process_raw = points(process["kind"]), points(process.get("raw") or "")
    parameters = [(points(k), points(v)) for k, v in (process.get("parameters") or {}).items()]
    window = definition["window"]
    duration = option(window.get("duration"), units, lean=lean)
    unit, anchor = points(window["unit"]), points(window["anchor"])
    thresholds = ", ".join(threshold_term(row, lean=lean) for row in definition.get("thresholds", []))
    if lean:
        return f"⟨{event}, {kind}, {parameters}, {process_raw}, {duration}, {unit}, {anchor}, [{thresholds}]⟩"
    identifier = points(definition["id"])
    description = option(definition.get("description"), points, lean=False)
    window_raw = points(window.get("raw") or "")
    return (f"({identifier}, {event}, ({kind}, {parameters}, {process_raw}), "
            f"({duration}, {unit}, {anchor}, {window_raw}), [{thresholds}], {description})")


def fixture_definitions() -> list[tuple[str, dict, dict, Result]]:
    corpus = json.loads(FIXTURES.read_text(encoding="utf-8"))
    if corpus["format"] != "semadmit-isoprax-decision-cases/0.1":
        raise ValueError("unexpected Isoprax fixture version")
    cases = []
    for case in corpus["cases"]:
        expected = case["expected"]
        if "state" not in expected:
            continue
        subjects = case["request"]["subjects"]
        obligations = {item["id"]: item["outcome"] for item in expected["obligations"]}
        diagnostics = [
            item for item in expected["diagnostics"]
            if item["obligation_id"] == "definition.compatibility"
        ]
        codes = {item["code"] for item in diagnostics}
        unsupported = codes - FIELDS.keys() - {"definition.unknown"}
        if unsupported:
            raise ValueError(f"unrecognized compatibility diagnostics: {unsupported}")
        mismatches = [index for index, code in enumerate(FIELDS) if code in codes]
        unknown = [
            sum(item["code"] == "definition.unknown" and
                item["pointer"].startswith(f"/subjects/{role}/") for item in diagnostics)
            for role in ("left", "right")
        ]
        result = (OUTCOMES[obligations["definition.compatibility"]], mismatches, *unknown)
        cases.append((case["id"], subjects["left"]["definition"], subjects["right"]["definition"], result))
    if not cases:
        raise ValueError("no compatibility fixtures")
    return cases


def challenge(left: dict, right: dict) -> list[tuple[str, dict, dict, Result | None]]:
    values = (None, {"type": "text", "value": "1"}, {"type": "text", "value": "2"},
              {"type": "decimal", "value": "1"})
    row_sets = [
        [{"metric": "signal", "operator": ">", "value": value} for value in combo]
        for size in range(4)
        for combo in combinations_with_replacement(values, size)
    ]
    cases = [
        (f"multiset-{index}", {**left, "thresholds": a}, {**right, "thresholds": b}, None)
        for index, (a, b) in enumerate(product(row_sets, repeat=2))
    ]
    known = {"metric": "signal", "operator": ">", "value": values[-1]}
    other_group = {"metric": "other signal", "operator": ">", "value": None}
    cases.append(("unknown-in-other-group", {**left, "thresholds": [known]},
                  {**right, "thresholds": [other_group]}, (1, [3], 0, 1)))
    same_group = {**known, "value": values[1]}
    cases.append(("permuted-values", {**left, "thresholds": [known, same_group]},
                  {**right, "thresholds": [same_group, known]}, (0, [], 0, 0)))
    unknown_window = {**right, "window": {**right["window"], "duration": None, "unit": "year"}}
    cases.append(("window-unit-mismatch-with-missing-duration", left, unknown_window, (1, [2], 0, 1)))
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--haskell-source", default="src", help="Haskell import directory")
    args = parser.parse_args()
    fixtures = fixture_definitions()
    _, left, right, _ = next(case for case in fixtures if case[0] == "admissible-ece-equality")
    cases = fixtures + challenge(left, right)
    haskell_input = "".join(
        f"({definition_term(a, lean=False)}, {definition_term(b, lean=False)})\n"
        for _, a, b, _ in cases
    )
    haskell = subprocess.run(
        ["runghc", f"-i{args.haskell_source}", "test/integration/isoprax/DefinitionMain.hs"],
        cwd=ROOT,
        input=haskell_input,
        capture_output=True,
        text=True,
        encoding="ascii",
        check=True,
        timeout=120,
    )
    prelude = [
        "import Semadmit",
        "open Semadmit IsopraxDefinition",
        "def project (a b : Definition) : Outcome × List Mismatch × Nat × Nat :=",
        "  let result := IsopraxDefinition.compare a b",
        "  (result.outcome, result.mismatches, result.leftUnknowns, result.rightUnknowns)",
    ]
    names = tuple(FIELDS.values())
    statuses = tuple(OUTCOMES)
    definitions: dict[str, str] = {}
    examples = []
    for (identifier, a, b, expected), output in zip(cases, haskell.stdout.splitlines(), strict=True):
        result = ast.literal_eval(output)
        if expected is not None and result != expected:
            raise ValueError(f"Haskell disagrees on {identifier}: {result!r} vs {expected!r}")
        status, mismatches, left_unknowns, right_unknowns = result
        if not (0 <= status < len(statuses) and all(0 <= i < len(names) for i in mismatches)
                and min(left_unknowns, right_unknowns) >= 0):
            raise ValueError(f"invalid Haskell output for {identifier}")
        fields = ", ".join(f".{names[index]}" for index in mismatches)
        left_term = definition_term(a, lean=True)
        right_term = definition_term(b, lean=True)
        left_name = definitions.setdefault(left_term, f"input{len(definitions)}")
        right_name = definitions.setdefault(right_term, f"input{len(definitions)}")
        examples.append(
            f"example : project {left_name} {right_name} = "
            f"(.{statuses[status]}, [{fields}], {left_unknowns}, {right_unknowns}) := rfl"
        )
    declarations = [f"def {name} : Definition := {term}" for term, name in definitions.items()]
    check_lean_examples(prelude + declarations + examples)
    print(f"Lean and Haskell agreed on {len(fixtures)} decision fixtures "
          f"and {len(cases) - len(fixtures)} bounded compatibility cases.")


if __name__ == "__main__":
    main()

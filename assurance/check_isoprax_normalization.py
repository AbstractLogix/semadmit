"""Check the normalized-key/0.1 text projection against Lean and Haskell."""

from __future__ import annotations

import argparse
import ast
import json
import string
import subprocess

from assurance.check_lean_projection import ROOT, check_lean_examples

FIXTURES = ROOT / "conformance/fixtures/isoprax-cases.json"
ASCII_SPACE = "\t\n\v\f\r "
LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)
UNICODE_PROBES = (0x85, 0xA0, 0xC4, 0xE4, 0x130, 0x308, 0x2028, 0x3000, 0x1F600)


def event_fixtures() -> list[tuple[str, str, str, bool]]:
    vectors = json.loads(FIXTURES.read_text(encoding="utf-8"))
    if vectors["format"] != "semadmit-isoprax-decision-cases/0.1":
        raise ValueError("unexpected Isoprax fixture version")
    cases = []
    for case in vectors["cases"]:
        expected = case["expected"]
        if "state" not in expected:
            continue  # A wire error has no event comparison outcome.
        subjects = case["request"]["subjects"]
        left = subjects["left"]["definition"]["event"]
        right = subjects["right"]["definition"]["event"]
        equivalent = all(
            item["code"] != "definition.event_mismatch" for item in expected["diagnostics"]
        )
        cases.append((case["id"], left, right, equivalent))
    return cases


def points(text: str) -> list[int]:
    return list(map(ord, text))


def check_haskell(vectors: dict[str, tuple[list[int], list[int]]]) -> None:
    result = subprocess.run(
        ["runghc", "-isrc", "test/integration/isoprax/NormalizationMain.hs"],
        cwd=ROOT,
        input="".join(f"{points(text)}\n" for text in vectors),
        capture_output=True,
        text=True,
        encoding="ascii",
        check=True,
        timeout=90,
    )
    for (text, expected), output in zip(vectors.items(), result.stdout.splitlines(), strict=True):
        if ast.literal_eval(output) != expected:
            raise ValueError(f"Haskell normalization differs on scalar values {points(text)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--haskell", action="store_true", help="Also run the production Haskell helper.")
    args = parser.parse_args()
    cases = event_fixtures()
    if not cases:
        raise ValueError("no Isoprax event comparisons found")
    probes = ["", ASCII_SPACE, ASCII_SPACE + "Ab" + ASCII_SPACE, "A\u0308", "\u00c4"]
    for value in (*range(128), *UNICODE_PROBES):
        character = chr(value)
        probes.extend((character, character + "Az" + character, "Az" + character + "Zb"))
    for _, left, right, _ in cases:
        probes.extend((left, right))

    vectors = {}
    for text in dict.fromkeys(probes):
        trimmed = text.strip(ASCII_SPACE)
        vectors[text] = (points(trimmed), points(trimmed.translate(LOWER)))

    examples = ["import Semadmit", "open Semadmit.IsopraxText", ""]
    for text, (trimmed, normalized) in vectors.items():
        examples.append(f"example : asciiTrim {points(text)} = {trimmed} := rfl")
        examples.append(f"example : normalize {points(text)} = {normalized} := rfl")
    for identifier, left, right, equivalent in cases:
        if (vectors[left][1] == vectors[right][1]) != equivalent:
            raise ValueError(f"text reference differs from the event fixture {identifier}")
        result = str(equivalent).lower()
        examples.append(f"example : eventEquivalent {points(left)} {points(right)} = {result} := rfl")

    check_lean_examples(examples)
    print(f"Lean checked {len(vectors)} text inputs and {len(cases)} event decisions.")
    if args.haskell:
        check_haskell(vectors)
        print(f"Production Haskell text functions agreed on all {len(vectors)} inputs.")


if __name__ == "__main__":
    main()

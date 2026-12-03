import Std

namespace Semadmit.IsopraxText

/-- The input is a list of Unicode scalar values supplied by the wire parser. -/
def asciiWhitespace (point : Nat) : Bool :=
  decide ((9 ≤ point ∧ point ≤ 13) ∨ point = 32)

def asciiTrim (points : List Nat) : List Nat :=
  (((points.dropWhile asciiWhitespace).reverse).dropWhile asciiWhitespace).reverse

def asciiLower (point : Nat) : Nat :=
  if 65 ≤ point ∧ point ≤ 90 then point + 32 else point

/-- The text projection of the Isoprax normalized-key/0.1 profile. -/
def normalize (points : List Nat) : List Nat :=
  (asciiTrim points).map asciiLower

def eventEquivalent (left right : List Nat) : Bool :=
  decide (normalize left = normalize right)

def nonAscii (points : List Nat) : List Nat :=
  points.filter fun point => decide (128 ≤ point)

private theorem nonAscii_reverse (points : List Nat) :
    nonAscii points.reverse = (nonAscii points).reverse :=
  List.filter_reverse

private theorem nonAscii_dropWhitespace (points : List Nat) :
    nonAscii (points.dropWhile asciiWhitespace) = nonAscii points := by
  induction points with
  | nil => rfl
  | cons point rest ih =>
    by_cases space : asciiWhitespace point = true
    · have ascii : (9 ≤ point ∧ point ≤ 13) ∨ point = 32 := of_decide_eq_true space
      have small : ¬ 128 ≤ point := by omega
      simp [List.dropWhile_cons, space, nonAscii, List.filter_cons, small] at ih ⊢
      exact ih
    · simp [List.dropWhile_cons, space]

private theorem nonAscii_mapLower (points : List Nat) :
    nonAscii (points.map asciiLower) = nonAscii points := by
  induction points with
  | nil => rfl
  | cons point rest ih =>
    unfold nonAscii at ih ⊢
    simp only [List.map_cons, List.filter_cons, ih]
    by_cases large : 128 ≤ point
    · have notUpper : ¬ (65 ≤ point ∧ point ≤ 90) := by omega
      simp [asciiLower, notUpper]
    · have loweredSmall : ¬ 128 ≤ asciiLower point := by
        unfold asciiLower
        split <;> omega
      simp [large, loweredSmall]

/-- Normalization preserves every non-ASCII value in its original order. -/
theorem normalize_preserves_nonAscii (points : List Nat) :
    nonAscii (normalize points) = nonAscii points := by
  simp only [normalize, asciiTrim, nonAscii_mapLower, nonAscii_reverse,
    nonAscii_dropWhitespace, List.reverse_reverse]

/-- A difference in the non-ASCII subsequence cannot be hidden by this profile. -/
theorem different_nonAscii_events (left right : List Nat)
    (different : nonAscii left ≠ nonAscii right) : eventEquivalent left right = false := by
  cases equivalent : eventEquivalent left right with
  | false => rfl
  | true =>
    have same : normalize left = normalize right := of_decide_eq_true equivalent
    exact False.elim (different (by
      simpa only [normalize_preserves_nonAscii] using congrArg nonAscii same))

end Semadmit.IsopraxText

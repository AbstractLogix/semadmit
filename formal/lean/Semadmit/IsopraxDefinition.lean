import Semadmit.IsopraxText
import Semadmit.Obligations

namespace Semadmit.IsopraxDefinition

open IsopraxText

inductive ThresholdValue where
  | text (value : List Nat)
  | decimal (value : Int)
  deriving DecidableEq

/-- Decimal fields use exact units of 10⁻¹². Text fields contain Unicode scalar values. -/
structure Threshold where
  metric : List Nat
  operator : List Nat
  value : Option ThresholdValue
  sustain : Option Int
  sustainUnit : List Nat

structure Definition where
  event : List Nat
  processKind : List Nat
  processParameters : List (List Nat × List Nat)
  processRaw : List Nat
  duration : Option Int
  windowUnit : List Nat
  windowAnchor : List Nat
  thresholds : List Threshold

inductive Mismatch where
  | event | process | window | thresholds
  deriving DecidableEq

structure Comparison where
  mismatches : List Mismatch
  leftUnknowns : Nat
  rightUnknowns : Nat

def Comparison.outcome (result : Comparison) : Outcome :=
  if !result.mismatches.isEmpty then .fail
  else if result.leftUnknowns + result.rightUnknowns > 0 then .missing
  else .pass

/-- A known pair must agree. An absent field remains possible at this stage. -/
private def canAgree [DecidableEq α] : Option α → Option α → Bool
  | some a, some b => decide (a = b)
  | _, _ => true

private def rowsAgree (a b : Threshold) : Bool :=
  decide (normalize a.metric = normalize b.metric ∧
    asciiTrim a.operator = asciiTrim b.operator ∧
    a.sustain = b.sustain ∧ normalize a.sustainUnit = normalize b.sustainUnit) &&
    canAgree a.value b.value

private def picks : List Threshold → List (Threshold × List Threshold)
  | [] => []
  | first :: rest =>
    (first, rest) :: (picks rest).map (fun (selected, remainder) => (selected, first :: remainder))

/-- An independent search for a compatible bijection, used on bounded examples. -/
def thresholdsCanAgree : List Threshold → List Threshold → Bool
  | [], right => right.isEmpty
  | first :: rest, right =>
    (picks right).any (fun (selected, remainder) =>
      rowsAgree first selected && thresholdsCanAgree rest remainder)

private def processesAgree (a b : Definition) : Bool :=
  decide (normalize a.processKind = normalize b.processKind ∧
    normalize a.processRaw = normalize b.processRaw) &&
    -- The parser supplies distinct parameter keys.
    (decide (a.processParameters.length = b.processParameters.length) &&
      a.processParameters.all (fun entry => decide (entry ∈ b.processParameters)))

private def windowsAgree (a b : Definition) : Bool :=
  decide (normalize a.windowUnit = normalize b.windowUnit ∧
    normalize a.windowAnchor = normalize b.windowAnchor) &&
    canAgree a.duration b.duration

private def unknownCount (definition : Definition) : Nat :=
  (if definition.duration.isNone then 1 else 0) +
    (definition.thresholds.filter (fun row => row.value.isNone)).length

def compare (left right : Definition) : Comparison :=
  { mismatches :=
      (if eventEquivalent left.event right.event then [] else [.event]) ++
      (if processesAgree left right then [] else [.process]) ++
      (if windowsAgree left right then [] else [.window]) ++
      (if thresholdsCanAgree left.thresholds right.thresholds then [] else [.thresholds])
    leftUnknowns := unknownCount left
    rightUnknowns := unknownCount right }

private theorem picks_remove_one (right : List Threshold) (result : Threshold × List Threshold)
    (found : result ∈ picks right) : result.2.length + 1 = right.length := by
  induction right generalizing result with
  | nil => simp [picks] at found
  | cons first rest ih =>
    simp only [picks, List.mem_cons, List.mem_map] at found
    rcases found with same | ⟨⟨selected, remainder⟩, inRest, same⟩
    · subst result
      simp
    · subst result
      have shorter := ih (selected, remainder) inRest
      simp only [List.length_cons] at *
      omega

theorem pairing_preserves_row_count (left right : List Threshold)
    (possible : thresholdsCanAgree left right = true) : left.length = right.length := by
  induction left generalizing right with
  | nil => cases right <;> simp_all [thresholdsCanAgree]
  | cons first rest ih =>
    rw [thresholdsCanAgree] at possible
    obtain ⟨⟨selected, remainder⟩, found, compatible⟩ := List.any_eq_true.mp possible
    simp only [Bool.and_eq_true] at compatible
    have paired := ih remainder compatible.2
    calc
      (first :: rest).length = remainder.length + 1 := congrArg (· + 1) paired
      _ = right.length := picks_remove_one right (selected, remainder) found

theorem event_mismatch_fails (left right : Definition)
    (mismatch : eventEquivalent left.event right.event = false) :
    (compare left right).outcome = .fail := by
  simp [compare, Comparison.outcome, mismatch]

end Semadmit.IsopraxDefinition

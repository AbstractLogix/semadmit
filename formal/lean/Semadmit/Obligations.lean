import Std

namespace Semadmit

inductive Outcome where
  | pass | fail | missing
  deriving DecidableEq, Repr

inductive State where
  | admissible | inadmissible | indeterminate
  deriving DecidableEq, Repr

structure Obligation where
  id : String
  outcome : Outcome
  deriving Repr

inductive DecisionError where
  | invalidObligationSet
  deriving Repr

def reportCount (id : String) (reported : List Obligation) : Nat :=
  (reported.filter fun item => item.id == id).length

/-- The operation declares a nonempty set of nonempty IDs. A valid pack report
    gives one outcome for each declared ID and contains no other IDs. -/
def validReport (declared : List String) (reported : List Obligation) : Bool :=
  (!declared.isEmpty &&
    (declared.all fun id =>
      (id != "" && (declared.filter (· == id)).length == 1) &&
        reportCount id reported == 1)) &&
    (reported.all fun item => declared.contains item.id)

private def classify : List Outcome → State
  | [] => .admissible
  | .pass :: rest => classify rest
  | .fail :: _ => .inadmissible
  | .missing :: rest =>
    match classify rest with
    | .inadmissible => .inadmissible
    | .admissible | .indeterminate => .indeterminate

/-- Core state projection for an operation that allows all three outcomes.
    Protocol validation and decision payload construction happen outside this model. -/
def evaluate (declared : List String) (reported : List Obligation) :
    Except DecisionError State :=
  if validReport declared reported then
    .ok (classify (reported.map Obligation.outcome))
  else
    .error .invalidObligationSet

private theorem classify_admissible_iff (outcomes : List Outcome) :
    classify outcomes = .admissible ↔ ∀ o ∈ outcomes, o = .pass := by
  induction outcomes with
  | nil => simp [classify]
  | cons head rest ih =>
    have allPassCons : (∀ o ∈ head :: rest, o = .pass) ↔
        head = .pass ∧ ∀ o ∈ rest, o = .pass := by
      constructor
      · intro h
        exact ⟨h head (by simp), fun o ho => h o (by simp [ho])⟩
      · intro h o ho
        rcases List.mem_cons.mp ho with same | inRest
        · exact same.trans h.1
        · exact h.2 o inRest
    rw [allPassCons]
    cases head with
    | pass => simpa [classify] using ih
    | fail => simp [classify]
    | missing => cases h : classify rest <;> simp [classify, h]

private theorem classify_inadmissible_iff (outcomes : List Outcome) :
    classify outcomes = .inadmissible ↔ Outcome.fail ∈ outcomes := by
  induction outcomes with
  | nil => simp [classify]
  | cons head rest ih =>
    cases head with
    | pass => simpa [classify, List.mem_cons] using ih
    | fail => simp [classify]
    | missing => cases h : classify rest <;> simp_all [classify, List.mem_cons]

private theorem classify_indeterminate_iff (outcomes : List Outcome) :
    classify outcomes = .indeterminate ↔
      Outcome.fail ∉ outcomes ∧ Outcome.missing ∈ outcomes := by
  induction outcomes with
  | nil => simp [classify]
  | cons head rest ih =>
    cases head with
    | pass => simpa [classify, List.mem_cons] using ih
    | fail => simp [classify, List.mem_cons]
    | missing =>
      have failed := classify_inadmissible_iff rest
      cases h : classify rest <;> simp_all [classify, List.mem_cons]

theorem admitted_iff (declared : List String) (reported : List Obligation) :
    evaluate declared reported = .ok .admissible ↔
      validReport declared reported = true ∧
        ∀ item ∈ reported, item.outcome = .pass := by
  have allPassMap : (∀ o ∈ reported.map Obligation.outcome, o = .pass) ↔
      ∀ item ∈ reported, item.outcome = .pass := by
    constructor
    · intro h item hi
      exact h item.outcome (List.mem_map.mpr ⟨item, hi, rfl⟩)
    · intro h o ho
      obtain ⟨item, hi, rfl⟩ := List.mem_map.mp ho
      exact h item hi
  cases hv : validReport declared reported <;>
    simp [evaluate, hv, classify_admissible_iff, allPassMap]

theorem rejected_iff (declared : List String) (reported : List Obligation) :
    evaluate declared reported = .ok .inadmissible ↔
      validReport declared reported = true ∧
        ∃ item ∈ reported, item.outcome = .fail := by
  cases hv : validReport declared reported <;>
    simp [evaluate, hv, classify_inadmissible_iff, List.mem_map]

theorem indeterminate_iff (declared : List String) (reported : List Obligation) :
    evaluate declared reported = .ok .indeterminate ↔
      validReport declared reported = true ∧
        (¬ ∃ item ∈ reported, item.outcome = .fail) ∧
        ∃ item ∈ reported, item.outcome = .missing := by
  cases hv : validReport declared reported <;>
    simp [evaluate, hv, classify_indeterminate_iff, List.mem_map]

theorem invalid_of_bad_report_count (declared : List String) (reported : List Obligation)
    (id : String) (mandatory : id ∈ declared) (wrongCount : reportCount id reported ≠ 1) :
    evaluate declared reported = .error .invalidObligationSet := by
  cases hv : validReport declared reported with
  | false => simp [evaluate, hv]
  | true =>
    simp only [validReport, Bool.and_eq_true] at hv
    have found := List.all_eq_true.mp hv.1.2 id mandatory
    simp only [Bool.and_eq_true, beq_iff_eq] at found
    exact False.elim (wrongCount found.2)

/-- A known failure takes precedence over every missing outcome in a valid report. -/
theorem failure_takes_precedence (declared : List String) (reported : List Obligation)
    (valid : validReport declared reported = true) (item : Obligation)
    (present : item ∈ reported) (failed : item.outcome = .fail) :
    evaluate declared reported = .ok .inadmissible :=
  (rejected_iff declared reported).mpr ⟨valid, item, present, failed⟩

end Semadmit

import Semadmit

open Semadmit
open Semadmit.BoundAdmission

def fixtureRequest : RequestBinding :=
  { protocol := "semantic-oracle/0.1"
    pack := "isoprax/0.1"
    operation := "pool_predictions"
    requestDigest := "sha256:request"
    policy := { kind := "policy", schema := "isoprax/0.1/policy", digest := "sha256:policy" }
    subjects :=
      [ { role := "left", artifact := { kind := "subject", schema := "isoprax/0.1/subject", digest := "sha256:left" } }
      , { role := "right", artifact := { kind := "subject", schema := "isoprax/0.1/subject", digest := "sha256:right" } } ]
    evidence := [] }

example : validBinding fixtureRequest = true := by decide

example : evaluateBound fixtureRequest ["definition"] [⟨"definition", .pass⟩] =
    .ok ⟨fixtureRequest, .admissible, [⟨"definition", .pass⟩]⟩ := rfl

example : evaluateBound fixtureRequest ["evidence.required"]
    [⟨"evidence.required", .missing⟩] =
    .ok ⟨fixtureRequest, .indeterminate, [⟨"evidence.required", .missing⟩]⟩ := rfl

def invalidFixtureRequest : RequestBinding := { fixtureRequest with operation := "" }

example : validBinding invalidFixtureRequest = false := by decide

example : evaluateBound invalidFixtureRequest ["definition"]
    [⟨"definition", .pass⟩] = .error .invalidRequestBinding :=
  rejects_invalid_binding invalidFixtureRequest ["definition"]
    [⟨"definition", .pass⟩] (by decide)

example : evaluate ["definition", "calibration"]
    [⟨"calibration", .pass⟩, ⟨"definition", .pass⟩] = .ok .admissible := rfl

example : evaluate ["definition", "calibration"]
    [⟨"calibration", .missing⟩, ⟨"definition", .fail⟩] = .ok .inadmissible := rfl

example : evaluate ["definition", "calibration"]
    [⟨"definition", .fail⟩, ⟨"calibration", .missing⟩] = .ok .inadmissible := rfl

example : evaluate ["definition", "calibration"]
    [⟨"definition", .pass⟩, ⟨"calibration", .missing⟩] = .ok .indeterminate := rfl

example : evaluate ["definition", "calibration"] [⟨"definition", .pass⟩] =
    .error .invalidObligationSet := rfl

example : evaluate ["definition"]
    [⟨"definition", .pass⟩, ⟨"definition", .pass⟩] = .error .invalidObligationSet := rfl

example : evaluate ["definition"]
    [⟨"definition", .pass⟩, ⟨"unregistered", .pass⟩] = .error .invalidObligationSet := rfl

example : evaluate ["definition", "definition"] [⟨"definition", .pass⟩] =
    .error .invalidObligationSet := rfl

example : evaluate [""] [⟨"", .pass⟩] = .error .invalidObligationSet := rfl

example : evaluate [] [] = .error .invalidObligationSet := rfl

/-- info: 'Semadmit.admitted_iff' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms admitted_iff

/-- info: 'Semadmit.rejected_iff' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms rejected_iff

/-- info: 'Semadmit.indeterminate_iff' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms indeterminate_iff

/-- info: 'Semadmit.invalid_of_bad_report_count' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms invalid_of_bad_report_count

/-- info: 'Semadmit.failure_takes_precedence' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms failure_takes_precedence

/-- info: 'Semadmit.BoundAdmission.successful_decision_preserves_binding' depends on axioms: [propext] -/
#guard_msgs in
#print axioms successful_decision_preserves_binding

/-- info: 'Semadmit.BoundAdmission.successful_decision_preserves_policy' depends on axioms: [propext] -/
#guard_msgs in
#print axioms successful_decision_preserves_policy

/-- info: 'Semadmit.BoundAdmission.successful_decision_preserves_operation' depends on axioms: [propext] -/
#guard_msgs in
#print axioms successful_decision_preserves_operation

/-- info: 'Semadmit.BoundAdmission.successful_decision_preserves_subjects' depends on axioms: [propext] -/
#guard_msgs in
#print axioms successful_decision_preserves_subjects

/-- info: 'Semadmit.BoundAdmission.successful_decision_preserves_evidence' depends on axioms: [propext] -/
#guard_msgs in
#print axioms successful_decision_preserves_evidence

/-- info: 'Semadmit.BoundAdmission.deterministic' does not depend on any axioms -/
#guard_msgs in
#print axioms deterministic

/-- info: 'Semadmit.BoundAdmission.rejects_invalid_binding' depends on axioms: [propext] -/
#guard_msgs in
#print axioms rejects_invalid_binding

/-- info: 'Semadmit.IsopraxText.normalize_preserves_nonAscii' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms IsopraxText.normalize_preserves_nonAscii

/-- info: 'Semadmit.IsopraxText.different_nonAscii_events' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms IsopraxText.different_nonAscii_events

/-- info: 'Semadmit.IsopraxDefinition.pairing_preserves_row_count' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms IsopraxDefinition.pairing_preserves_row_count

/-- info: 'Semadmit.IsopraxDefinition.event_mismatch_fails' depends on axioms: [propext, Quot.sound] -/
#guard_msgs in
#print axioms IsopraxDefinition.event_mismatch_fails

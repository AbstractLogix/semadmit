import Semadmit

open Semadmit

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

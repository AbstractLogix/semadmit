import Semadmit.Obligations

namespace Semadmit.BoundAdmission

/-- A typed artifact reference. The digest is opaque here: canonical encoding,
    hash syntax, and digest recomputation are protocol-model responsibilities. -/
structure ArtifactRef where
  kind : String
  schema : String
  digest : String
  deriving DecidableEq, Repr

/-- One role-bound subject identity from the request. -/
structure SubjectRef where
  role : String
  artifact : ArtifactRef
  deriving DecidableEq, Repr

/-- A caller-declared evidence identity. This model preserves the identity but
    does not authenticate its issuer or prove its empirical content. -/
structure EvidenceRef where
  id : String
  artifact : ArtifactRef
  deriving DecidableEq, Repr

/-- The identity-bearing fields of an already parsed and validated request. -/
structure RequestBinding where
  protocol : String
  pack : String
  operation : String
  requestDigest : String
  policy : ArtifactRef
  subjects : List SubjectRef
  evidence : List EvidenceRef
  deriving DecidableEq, Repr

def validArtifact (artifact : ArtifactRef) : Bool :=
  !artifact.kind.isEmpty && !artifact.schema.isEmpty && !artifact.digest.isEmpty

/-- This model checks presence and role uniqueness, not the external JSON
    schema or cryptographic validity of caller-provided digests. -/
def validBinding (request : RequestBinding) : Bool :=
  !request.protocol.isEmpty && !request.pack.isEmpty && !request.operation.isEmpty &&
    !request.requestDigest.isEmpty && validArtifact request.policy &&
    (request.subjects.all fun subject =>
      !subject.role.isEmpty && validArtifact subject.artifact) &&
    decide ((request.subjects.map SubjectRef.role).Nodup) &&
    (request.evidence.all fun evidence =>
      !evidence.id.isEmpty && validArtifact evidence.artifact) &&
    decide ((request.evidence.map EvidenceRef.id).Nodup)

inductive BindingError where
  | invalidRequestBinding
  | invalidObligationReport
  deriving DecidableEq, Repr

structure BoundDecision where
  binding : RequestBinding
  state : State
  obligations : List Obligation
  deriving Repr

/-- Add request binding to the core state projection. It fails closed on a
    malformed identity context or an invalid obligation report. -/
def evaluateBound (request : RequestBinding) (declared : List String)
    (reported : List Obligation) : Except BindingError BoundDecision :=
  if validBinding request then
    match Semadmit.evaluate declared reported with
    | .ok state => .ok { binding := request, state := state, obligations := reported }
    | .error _ => .error .invalidObligationReport
  else
    .error .invalidRequestBinding

theorem rejects_invalid_binding (request : RequestBinding) (declared : List String)
    (reported : List Obligation) (invalid : validBinding request = false) :
    evaluateBound request declared reported = .error .invalidRequestBinding := by
  simp [evaluateBound, invalid]

/-- Repeating the same already validated inputs is deterministic by construction. -/
theorem deterministic (request : RequestBinding) (declared : List String)
    (reported : List Obligation) :
    evaluateBound request declared reported = evaluateBound request declared reported := rfl

theorem successful_decision_preserves_binding
    (request : RequestBinding) (declared : List String) (reported : List Obligation)
    (decision : BoundDecision)
    (evaluated : evaluateBound request declared reported = .ok decision) :
    decision.binding = request := by
  unfold evaluateBound at evaluated
  by_cases valid : validBinding request = true
  · simp [valid] at evaluated
    cases core : Semadmit.evaluate declared reported with
    | error error => simp [core] at evaluated
    | ok state =>
      simp [core] at evaluated
      cases evaluated
      rfl
  · have invalid : validBinding request = false := by
      cases value : validBinding request <;> simp_all
    simp [invalid] at evaluated

theorem successful_decision_preserves_policy
    (request : RequestBinding) (declared : List String) (reported : List Obligation)
    (decision : BoundDecision)
    (evaluated : evaluateBound request declared reported = .ok decision) :
    decision.binding.policy = request.policy := by
  have bound := successful_decision_preserves_binding request declared reported decision evaluated
  exact congrArg RequestBinding.policy bound

theorem successful_decision_preserves_operation
    (request : RequestBinding) (declared : List String) (reported : List Obligation)
    (decision : BoundDecision)
    (evaluated : evaluateBound request declared reported = .ok decision) :
    decision.binding.operation = request.operation := by
  have bound := successful_decision_preserves_binding request declared reported decision evaluated
  exact congrArg RequestBinding.operation bound

theorem successful_decision_preserves_subjects
    (request : RequestBinding) (declared : List String) (reported : List Obligation)
    (decision : BoundDecision)
    (evaluated : evaluateBound request declared reported = .ok decision) :
    decision.binding.subjects = request.subjects := by
  have bound := successful_decision_preserves_binding request declared reported decision evaluated
  exact congrArg RequestBinding.subjects bound

theorem successful_decision_preserves_evidence
    (request : RequestBinding) (declared : List String) (reported : List Obligation)
    (decision : BoundDecision)
    (evaluated : evaluateBound request declared reported = .ok decision) :
    decision.binding.evidence = request.evidence := by
  have bound := successful_decision_preserves_binding request declared reported decision evaluated
  exact congrArg RequestBinding.evidence bound

end Semadmit.BoundAdmission

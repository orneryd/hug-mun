import EpochGate
namespace Axes
open Lean EpochGate

-- The three independent proposals are identity, status and span.role (timing).
-- The other fields are source checks rather than model decisions.
structure Input where
  span : Span
  identity : String
  status : String
  previous : Nat
  priorScope : String
  schedule : Bool
  deriving FromJson

def aligned (a : Input) : Prop :=
  a.identity = "S" ∧ a.priorScope = a.span.scope ∧
  0 < a.previous ∧ a.previous ≤ a.span.turn ∧
  (a.previous = a.span.turn ∨ a.span.role = "H")

def factual (a : Input) : Prop :=
  aligned a ∧ a.status = "A" ∧ a.schedule = false

def scheduled (a : Input) : Prop :=
  aligned a ∧ (a.status = "P" ∨ a.status = "A") ∧ a.schedule = true ∧
  a.span.role = "S"

instance (a : Input) : Decidable (factual a) := by unfold factual aligned; infer_instance
instance (a : Input) : Decidable (scheduled a) := by unfold scheduled aligned; infer_instance

def observed (a : Input) : Option Nat :=
  if factual a then finish a.span else none

def projected (a : Input) : Option Nat :=
  if scheduled a then finish a.span else none

theorem evidence (a : Input) (n : Nat) (h : observed a = some n) :
    factual a ∧ finish a.span = some n := by
  unfold observed at h
  split at h <;> simp_all

theorem completeGate (a : Input) (n : Nat) :
    observed a = some n ↔ factual a ∧ allowed a.span ∧ a.span.day + EpochGate.length a.span = n := by
  constructor
  · intro h
    exact ⟨(evidence a n h).1, admission a.span n (evidence a n h).2⟩
  · rintro ⟨f, ok, eq⟩
    simp [observed, f, finish, ok, eq]

theorem sameEntity (a : Input) (n : Nat) (h : observed a = some n) :
    a.identity = "S" ∧ a.span.same = true := by
  obtain ⟨f,⟨_,_,_,_,same,_⟩,_⟩ := (completeGate a n).mp h
  exact ⟨f.1.1,same⟩

theorem noTransferWithoutCompletion (a : Input) (n : Nat) (h : observed a = some n)
    (older : a.previous < a.span.turn) :
    a.priorScope = a.span.scope ∧ a.span.role = "H" ∧
    a.span.ended = true ∧ a.span.immediate = true := by
  obtain ⟨⟨⟨_,scope,_,_,branch⟩,_,_⟩,ok⟩ := evidence a n h
  have role := branch.resolve_left (Nat.ne_of_lt older)
  exact ⟨scope,role,(handoff a.span n ok role).2⟩

theorem noForeignInput (a : Input) (bad : a.identity ≠ "S" ∨ a.priorScope ≠ a.span.scope) :
    observed a = none ∧ projected a = none := by
  rcases bad with h | h <;> simp [observed, projected, scheduled, factual, aligned,h]

theorem noFuture (a : Input) (bad : a.span.turn < a.previous) :
    observed a = none ∧ projected a = none := by
  simp [observed, projected, factual, scheduled, aligned, Nat.not_le.mpr bad]

theorem plansStaySeparate (a : Input) (h : a.status ≠ "A") :
    observed a = none := by simp [observed, factual,h]

theorem notBoth (a : Input) (n : Nat) (h : projected a = some n) :
    observed a = none := by
  cases eq : a.schedule
  · simp [projected, scheduled, eq] at h
  · simp [observed, factual, eq]

theorem timeCannotOverrideGap (a : Input) (h : a.span.role = "H") (gap : a.span.immediate = false) :
    observed a = none := by simp [observed, noImplicitTransfer a.span h gap]

theorem boundedStop (a : Input) (n : Nat) (h : observed a = some n) :
    a.span.day < n ∧ n ≤ 3652059 := nonEmpty a.span n (evidence a n h).2

theorem exactLength (a : Input) (n : Nat) (h : observed a = some n) :
    n - a.span.day = a.span.amount * a.span.factor := by
  rw [← ((completeGate a n).mp h).2.2]
  simp [EpochGate.length]

end Axes

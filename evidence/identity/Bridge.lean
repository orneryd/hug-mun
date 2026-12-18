import EpochGate
namespace Bridge
open Lean EpochGate

structure Edge where
  span : Span
  priorScope : String
  priorSubject : String
  subject : String
  priorTurn : Nat
  priorEnd : Nat
  schedule : Bool
  deriving FromJson

def ready (e : Edge) : Prop :=
  e.priorScope = e.span.scope ∧ e.priorSubject = e.subject ∧
  e.subject ≠ "" ∧ e.priorTurn > 0 ∧ e.priorTurn < e.span.turn ∧
  e.priorEnd = e.span.day ∧ e.span.role = "H" ∧ e.schedule = false
instance (e : Edge) : Decidable (ready e) := by unfold ready; infer_instance

def successor (e : Edge) : Option Nat :=
  if ready e then finish e.span else none

-- Scheduling has its own output. It never creates an observed successor.
def projection (e : Edge) : Option Nat :=
  if e.schedule && e.span.role == "S" then finish e.span else none

theorem checked (e : Edge) (n : Nat) (h : successor e = some n) :
    ready e ∧ finish e.span = some n := by
  unfold successor at h
  split at h <;> simp_all

theorem distinctSubjects (e : Edge) (h : e.priorSubject ≠ e.subject) :
    successor e = none := by simp [successor, ready, h]

theorem noFuturePredecessor (e : Edge) (h : e.priorTurn ≥ e.span.turn) :
    successor e = none := by simp [successor, ready, Nat.not_lt.mpr h]

theorem anchoredAtPreviousEnd (e : Edge) (n : Nat) (h : successor e = some n) :
    e.span.day = e.priorEnd ∧ n = e.priorEnd + EpochGate.length e.span := by
  obtain ⟨⟨_,_,_,_,_,atEnd,_,_⟩,ok⟩ := checked e n h
  exact ⟨atEnd.symm, by rw [atEnd]; exact (admission e.span n ok).2.symm⟩

theorem projectionsSeparate (e : Edge) (n : Nat) (h : projection e = some n) :
    successor e = none := by
  cases eq : e.schedule
  · simp [projection,eq] at h
  · simp [successor,ready,eq]

end Bridge

import Lean
open Lean
namespace ActionDate

structure Evidence where
  candidates : Nat
  nominated : Bool
  linkedAction : Bool
  originalPlan : Bool
  replacement : Bool
  uncertain : Bool
  requested : Nat
  accepted : Bool
  deriving FromJson

inductive Route where
  | skip
  | separate
  | clarify
  | retain
  deriving DecidableEq

def route (x : Evidence) : Route :=
  if x.accepted ∨ x.candidates ≠ 1 ∨ x.nominated = false ∨ x.uncertain then .skip
  else if x.linkedAction then .separate
  else if x.originalPlan ∧ x.replacement ∧ x.requested = 3 then .clarify
  else if x.requested = 4 then .retain else .separate

theorem unique (x : Evidence) (h : route x ≠ .skip) :
    x.candidates = 1 ∧ x.nominated ∧ x.uncertain = false ∧ x.accepted = false := by
  unfold route at h
  split at h <;> simp_all

theorem preserve (x : Evidence) (h : x.accepted = true) : route x = .skip := by
  simp [route,h]

theorem separateActions (x : Evidence) (h : x.linkedAction = true)
    (active : route x ≠ .skip) : route x = .separate := by
  unfold route at *
  split at active <;> simp_all

theorem clarification (x : Evidence) (h : route x = .clarify) :
    x.originalPlan ∧ x.replacement ∧ x.requested = 3 ∧ x.linkedAction = false := by
  unfold route at h
  split at h
  · contradiction
  split at h
  · contradiction
  split at h
  · simp_all
  split at h <;> contradiction

theorem onlyPlan (x : Evidence) (h : route x = .retain) :
    x.requested = 4 ∧ x.linkedAction = false := by
  unfold route at h
  split at h
  · contradiction
  split at h
  · contradiction
  split at h
  · contradiction
  split at h <;> simp_all

end ActionDate

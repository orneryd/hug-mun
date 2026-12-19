import Lean
open Lean
namespace ScheduleRevision

-- Days are valid YYYYMMDD values, or MMDD when the year is missing.
-- The evidence tick is distinct from either scheduled day.
structure Link where
  oldId : Nat
  newId : Nat
  oldScope : Nat
  newScope : Nat
  oldDay : Nat
  newDay : Nat
  earlier : Nat
  reported : Nat
  since : Nat
  untilTick : Nat
  cut : Nat
  grounded : Bool
  parents : Nat
  children : Nat
  deriving FromJson

def linked (x : Link) : Bool :=
  decide (x.grounded ∧ x.oldId ≠ x.newId ∧ 0 < x.oldScope ∧ x.oldScope = x.newScope ∧
    x.earlier < x.reported ∧ x.reported ≤ x.since ∧ x.since ≤ x.cut ∧
    (x.untilTick = 0 ∨ x.cut < x.untilTick) ∧ x.parents = 1 ∧ x.children = 1 ∧
    10000 ≤ x.oldDay ∧ 10000 ≤ x.newDay ∧ x.oldDay ≠ x.newDay)

theorem sameScope (x : Link) (h : linked x = true) :
    x.oldScope = x.newScope ∧ x.oldId ≠ x.newId ∧ x.grounded := by
  simp only [linked,decide_eq_true_eq] at h
  exact ⟨h.2.2.2.1,h.2.1,h.1⟩

theorem ordered (x : Link) (h : linked x = true) :
    x.earlier < x.reported ∧ x.reported ≤ x.since ∧ x.since ≤ x.cut := by
  simp only [linked,decide_eq_true_eq] at h
  obtain ⟨_,_,_,_,a,b,c,_⟩ := h
  exact ⟨a,b,c⟩

theorem withdrawal (x : Link) (positive : 0 < x.untilTick) (past : x.untilTick ≤ x.cut) :
    linked x = false := by
  simp [linked, Nat.ne_of_gt positive, Nat.not_lt.mpr past]

theorem uniqueBothWays (x : Link) (h : linked x = true) :
    x.parents = 1 ∧ x.children = 1 := by
  simp only [linked,decide_eq_true_eq] at h
  obtain ⟨_,_,_,_,_,_,_,_,a,b,_⟩ := h
  exact ⟨a,b⟩

theorem differentFullDays (x : Link) (h : linked x = true) :
    10000 ≤ x.oldDay ∧ 10000 ≤ x.newDay ∧ x.oldDay ≠ x.newDay := by
  simp only [linked,decide_eq_true_eq] at h
  obtain ⟨_,_,_,_,_,_,_,_,_,_,d⟩ := h
  exact d

structure Offer where
  requested : Nat
  explicitChange : Bool
  anchor : Bool
  attached : Bool
  standalone : Bool
  day : Nat
  deriving FromJson

def role (x : Offer) : Nat :=
  if x.requested = 4 ∧ x.explicitChange ∧ x.anchor ∧ (x.attached ∨ x.standalone)
  then 4 else 0

def exactDay (x : Offer) : Nat :=
  if role x = 4 ∧ x.attached ∧ 10000 ≤ x.day then x.day else 0

theorem onlySchedule (x : Offer) (h : role x ≠ 0) :
    role x = 4 ∧ x.requested = 4 ∧ x.explicitChange ∧ x.anchor := by
  unfold role at *
  split at h <;> simp_all

theorem independent (x : Offer) (h : x.requested = 4 ∧ x.explicitChange ∧
    x.anchor ∧ x.standalone) : role x = 4 := by
  simp [role,h.1,h.2.1,h.2.2.1,h.2.2.2]

theorem noUnlinkedArithmetic (x : Offer) (h : x.attached = false) :
    exactDay x = 0 := by simp [exactDay,h]

theorem noInferredYear (x : Offer) (h : x.day < 10000) :
    exactDay x = 0 := by simp [exactDay,Nat.not_le.mpr h]

theorem appendPreserves (history : List Nat) (id previous : Nat)
    (h : previous ∈ history) : previous ∈ history ++ [id] := by simp [h]

end ScheduleRevision

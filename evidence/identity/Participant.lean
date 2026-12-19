import Lean
open Lean
namespace Participant

-- One evidence-local role edge. Mode 1 is asserted and 2 is intended.
structure Edge where
  actor : Nat
  role : Nat
  mode : Nat
  wanted : Nat
  who : Nat
  actual : Bool
  deriving FromJson

def supports (e : Edge) : Bool :=
  decide (0 < e.who ∧ e.actor = e.who ∧ 0 < e.wanted ∧ e.wanted = e.role ∧
    (e.mode = 1 ∨ (e.mode = 2 ∧ e.actual = false)))

theorem subjectRequired (e : Edge) (h : supports e = true) :
    e.actor = e.who ∧ 0 < e.who := by
  simp [supports] at h
  exact ⟨h.2.1,h.1⟩

theorem noRoleTransfer (e : Edge) (h : supports e = true) : e.wanted = e.role := by
  simp [supports] at h
  exact h.2.2.2.1

theorem noIntentAsFact (e : Edge) (h : supports e = true) (a : e.actual = true) :
    e.mode = 1 := by
  simp [supports,a] at h
  exact h.2.2.2.2

-- Keys are scoped event identifiers. Zero means unresolved.
structure Pair where
  left : Nat
  right : Nat
  earlier : Nat
  later : Nat
  firstDay : Nat
  nextDay : Nat
  role : Nat
  otherRole : Nat
  revision : Bool
  deriving FromJson

-- 0 unknown, 1 compatible, 2 separate, 3 rescheduled, 4 conflict.
def relation (p : Pair) : Nat :=
  if p.left = 0 ∨ p.right = 0 then 0
  else if p.left ≠ p.right then 2
  else if p.role ≠ p.otherRole ∨ p.role = 0 ∨ p.firstDay < 10000 ∨ p.nextDay < 10000 then 0
  else if p.firstDay = p.nextDay then 1
  else if p.role = 4 ∧ p.revision ∧ p.earlier < p.later then 3
  else 4

theorem replacement (p : Pair) (h : relation p = 3) :
    p.left = p.right ∧ p.left ≠ 0 ∧ p.role = 4 ∧ p.otherRole = 4 ∧
    p.revision = true ∧ p.earlier < p.later ∧ p.firstDay ≠ p.nextDay := by
  unfold relation at h
  split at h <;> try contradiction
  split at h <;> try contradiction
  split at h <;> try contradiction
  split at h <;> try contradiction
  split at h <;> simp_all

theorem noImplicitChange (p : Pair) (h : p.revision = false) : relation p ≠ 3 := by
  intro a
  have t := (replacement p a).2.2.2.2.1
  simp [h] at t

theorem distinct (p : Pair) (a : p.left ≠ 0) (b : p.right ≠ 0)
    (c : p.left ≠ p.right) : relation p = 2 := by
  simp [relation,a,b,c]

theorem noMissingKey (p : Pair) (a : p.left = 0 ∨ p.right = 0) : relation p = 0 :=
  if_pos a

theorem incomplete (p : Pair) (a : p.left = p.right)
    (b : p.firstDay < 10000 ∨ p.nextDay < 10000) : relation p = 0 := by
  rcases b with h|h <;> simp [relation,a,h]

theorem dispute (p : Pair) (a : p.left = p.right) (b : p.right ≠ 0)
    (c : p.role = p.otherRole) (d : p.otherRole ≠ 0)
    (e : 10000 ≤ p.firstDay) (f : 10000 ≤ p.nextDay)
    (g : p.firstDay ≠ p.nextDay) (h : p.revision = false) :
    relation p = 4 := by
  simp [relation,a,b,c,d,Nat.not_lt.mpr e,Nat.not_lt.mpr f,g,h]

end Participant

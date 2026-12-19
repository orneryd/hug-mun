import Lean
open Lean
namespace NominalPlan

-- The parser supplies local evidence, not a claim about attendance.
structure Phrase where
  definite : Bool
  activity : Bool
  direct : Bool
  blocked : Bool
  stamp : Nat
  deriving FromJson

def proposed (p : Phrase) : Nat :=
  if p.definite ∧ p.activity ∧ p.direct ∧ p.blocked = false then p.stamp else 0

theorem requiresEvidence (p : Phrase) (h : proposed p ≠ 0) :
    p.definite ∧ p.activity ∧ p.direct ∧ p.blocked = false ∧ proposed p = p.stamp := by
  unfold proposed at *
  split at h <;> simp_all

theorem noInventedYear (p : Phrase) (h : p.stamp < 10000) :
    proposed p < 10000 := by
  unfold proposed
  split <;> omega

theorem rejectUnsafe (p : Phrase) (h : p.blocked = true) : proposed p = 0 := by
  simp [proposed,h]

structure Request where
  plan : Nat
  scope : Nat
  expected : Nat
  grounded : Bool
  topic : Bool
  owner : Nat
  wantedOwner : Nat
  ordinal : Nat
  wantedOrdinal : Nat
  requested : Nat
  extraRole : Bool
  existing : Bool
  deriving FromJson

def context (x : Request) : Bool :=
  decide (0 < x.plan ∧ 0 < x.scope ∧ x.scope = x.expected ∧ x.grounded ∧ x.topic ∧
    (x.wantedOwner = 0 ∨ x.wantedOwner = x.owner) ∧
    (x.wantedOrdinal = 0 ∨ x.wantedOrdinal = x.ordinal))

inductive Use where
  | omit
  | related
  | schedule
  | exact (day : Nat)
  deriving DecidableEq

def usePlan (x : Request) : Use :=
  if context x then
    if x.requested = 4 ∧ x.extraRole = false ∧ x.existing = false
    then .schedule else .related
  else .omit

theorem scopeMatches (x : Request) (h : context x = true) :
    x.scope = x.expected ∧ x.grounded ∧ x.topic := by
  simp only [context,decide_eq_true_eq] at h
  exact ⟨h.2.2.1,h.2.2.2.1,h.2.2.2.2.1⟩

theorem ownerMatches (x : Request) (h : context x = true) (a : x.wantedOwner ≠ 0) :
    x.wantedOwner = x.owner := by
  simp only [context,decide_eq_true_eq] at h
  exact h.2.2.2.2.2.1.resolve_left a

theorem ordinalMatches (x : Request) (h : context x = true) (a : x.wantedOrdinal ≠ 0) :
    x.wantedOrdinal = x.ordinal := by
  simp only [context,decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.resolve_left a

theorem scheduleOnly (x : Request) (h : usePlan x = .schedule) :
    context x ∧ x.requested = 4 ∧ x.extraRole = false ∧ x.existing = false := by
  unfold usePlan at h
  split at h
  · split at h <;> simp_all
  · contradiction

theorem noExact (x : Request) (d : Nat) : usePlan x ≠ .exact d := by
  unfold usePlan
  split <;> simp
  split <;> simp

theorem positive (x : Request) (h : context x = true) (s : x.requested = 4)
    (r : x.extraRole = false) (e : x.existing = false) : usePlan x = .schedule := by
  simp [usePlan,h,s,r,e]

end NominalPlan

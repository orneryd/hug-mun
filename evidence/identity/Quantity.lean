import Lean
namespace Quantity
open Lean

structure Input where
  scope : String
  turn : Nat
  days : Nat
  sourceRole : String
  vote : String
  origin : String
  target : String
  queryScope : String
  asOf : Nat
  requested : String
  first : String
  last : String
  deriving FromJson

def family (r : String) : String :=
  if r = "D" then "activity"
  else if r = "L" ∨ r = "R" then "delay"
  else if r = "G" ∨ r = "B" then "gap"
  else ""

def value (x : Input) : Int :=
  if x.vote = "R" then -(Int.ofNat x.days) else Int.ofNat x.days

-- A proposal is about the kind of number. A direct answer requires resolved endpoints.
def agreed (x : Input) : Prop :=
  x.scope ≠ "" ∧ 0 < x.turn ∧ 0 < x.days ∧ x.days ≤ 6993 ∧
  x.sourceRole = x.vote ∧ family x.vote ≠ ""

def binds (x : Input) : Prop :=
  x.queryScope = x.scope ∧ x.turn ≤ x.asOf ∧ x.requested = family x.vote ∧
  x.origin ≠ "" ∧ x.target ≠ "" ∧ x.origin ≠ x.target ∧
  x.first = x.origin ∧ x.last = x.target

instance (x : Input) : Decidable (agreed x) := by unfold agreed; infer_instance
instance (x : Input) : Decidable (binds x) := by unfold binds; infer_instance

def proposal (x : Input) := if agreed x then some (value x) else none
def answer (x : Input) := if binds x then proposal x else none

theorem gate (x : Input) (n : Int) : answer x = some n ↔
    agreed x ∧ binds x ∧ value x = n := by
  unfold answer proposal
  by_cases a : agreed x <;> by_cases b : binds x <;> simp [a,b]

theorem noSubstitution (x : Input) (h : x.requested ≠ family x.vote) :
    answer x = none := by simp [answer,binds,h]

theorem lateIsNotElapsed (x : Input) (r : x.vote = "L" ∨ x.vote = "R")
    (q : x.requested = "gap") : answer x = none := by
  apply noSubstitution
  rcases r with h|h <;> simp [family,h,q]

theorem disagreement (x : Input) (h : x.sourceRole ≠ x.vote) :
    proposal x = none ∧ answer x = none := by simp [answer,proposal,agreed,h]

theorem ordered (x : Input) (n : Int) (h : answer x = some n) :
    x.first = x.origin ∧ x.last = x.target ∧ x.first ≠ x.last := by
  obtain ⟨_,⟨_,_,_,_,_,d,l,r⟩,_⟩ := (gate x n).mp h
  exact ⟨l,r,by simpa [l,r] using d⟩

theorem reversed (x : Input) (a : x.first = x.target) :
    answer x = none := by
  cases h : answer x with
  | none => rfl
  | some n =>
    obtain ⟨_,_,d⟩ := ordered x n h
    exact False.elim (d (a.trans (ordered x n h).2.1.symm))

theorem unresolved (x : Input) (h : x.origin = "" ∨ x.target = "") :
    answer x = none := by rcases h with h|h <;> simp [answer, binds,h]

theorem asOfScope (x : Input) (n : Int) (h : answer x = some n) :
    x.scope = x.queryScope ∧ 0 < x.turn ∧ x.turn ≤ x.asOf := by
  obtain ⟨⟨_,p,_⟩,⟨s,t,_⟩,_⟩ := (gate x n).mp h
  exact ⟨s.symm,p,t⟩

theorem early (x : Input) (n : Int) (h : answer x = some n) (r : x.vote = "R") :
    n = -(Int.ofNat x.days) ∧ n < 0 := by
  obtain ⟨⟨_,_,p,_⟩,_,v⟩ := (gate x n).mp h
  simp [value,r] at v ⊢
  omega

theorem positive (x : Input) (n : Int) (h : answer x = some n) (r : x.vote ≠ "R") :
    n = Int.ofNat x.days ∧ 0 < n := by
  obtain ⟨⟨_,_,p,_⟩,_,v⟩ := (gate x n).mp h
  simp [value,r] at v ⊢
  omega

end Quantity

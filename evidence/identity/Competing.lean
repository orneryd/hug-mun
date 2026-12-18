import Lean
namespace Competing
open Lean

-- A zero year denotes an unstated year. Days and months are validated upstream.
structure Plan where
  turn : Nat
  units : String
  count : Nat
  year : Nat
  month : Nat
  day : Nat
  deriving FromJson

structure Pair where
  a : Plan
  b : Plan
  shared : Nat
  deriving FromJson

def different (a b : Plan) : Prop :=
  a.month ≠ b.month ∨ a.day ≠ b.day ∨ (a.year ≠ 0 ∧ b.year ≠ 0 ∧ a.year ≠ b.year)

instance (a b : Plan) : Decidable (different a b) := by
  unfold different
  infer_instance

def competing (x : Pair) : Bool := decide (
  x.a.turn ≠ x.b.turn ∧ x.a.units = x.b.units ∧ x.a.count ≠ x.b.count ∧
  different x.a x.b ∧ x.shared ≥ 2)

def withhold (proposals : List Pair) (prior : Option Nat) : Option Nat :=
  if proposals.any competing then none else prior

theorem distinct (x : Pair) (h : competing x) :
    x.a.turn ≠ x.b.turn ∧ x.a.units = x.b.units ∧ x.a.count ≠ x.b.count ∧
    different x.a x.b ∧ x.shared ≥ 2 := of_decide_eq_true h

theorem unspecified_year (x : Pair) (m : x.a.month = x.b.month) (d : x.a.day = x.b.day)
    (y : x.a.year = 0 ∨ x.b.year = 0) : competing x = false := by
  rcases y with a | b
  · simp [competing, different, m, d, a]
  · simp [competing, different, m, d, b]

theorem preserve (xs : List Pair) (prior : Option Nat)
    (h : xs.any competing = false) : withhold xs prior = prior := by
  simp [withhold,h]

theorem block (xs : List Pair) (prior : Option Nat) (x : Pair)
    (mem : x ∈ xs) (h : competing x) : withhold xs prior = none := by
  have yes : xs.any competing = true := List.any_eq_true.mpr ⟨x,mem,h⟩
  simp [withhold,yes]

theorem noNewGap (xs : List Pair) (prior : Option Nat) (n : Nat)
    (h : withhold xs prior = some n) : prior = some n := by
  unfold withhold at h
  split at h
  · contradiction
  · exact h

end Competing

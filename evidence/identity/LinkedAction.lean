import Lean
open Lean
namespace LinkedAction

structure Check where
  scope : Nat
  queryScope : Nat
  key : Nat
  dateOwner : Nat
  role : Nat
  wantedRole : Nat
  ordinal : Nat
  wantedOrdinal : Nat
  source : Bool
  certain : Bool
  consistent : Bool
  direct : Bool
  deriving FromJson

def eligible (x : Check) : Bool :=
  decide (0 < x.scope ∧ x.scope = x.queryScope ∧ x.key > 0 ∧ x.dateOwner = x.key ∧
    x.role > 0 ∧ x.wantedRole = x.role ∧
    (x.wantedOrdinal = 0 ∨ x.wantedOrdinal = x.ordinal) ∧
    x.source ∧ x.certain ∧ x.consistent ∧ x.direct)

theorem noBorrowing (x : Check) (h : eligible x) : x.dateOwner = x.key := by
  simp only [eligible, decide_eq_true_eq] at h
  exact h.2.2.2.1

theorem role (x : Check) (h : eligible x) : x.wantedRole = x.role ∧ x.role > 0 := by
  simp only [eligible, decide_eq_true_eq] at h
  exact ⟨h.2.2.2.2.2.1,h.2.2.2.2.1⟩

theorem sameScope (x : Check) (h : eligible x) : x.scope = x.queryScope := by
  simp only [eligible, decide_eq_true_eq] at h
  exact h.2.1

theorem sequence (x : Check) (h : eligible x) (o : x.wantedOrdinal ≠ 0) :
    x.wantedOrdinal = x.ordinal := by
  simp only [eligible, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.1.resolve_left o

theorem supported (x : Check) (h : eligible x) :
    x.source ∧ x.certain ∧ x.consistent ∧ x.direct := by
  simp only [eligible, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2

def select (keys : List Nat) (existing : Nat) : Nat :=
  if existing ≠ 0 then existing else
  match keys with
  | [x] => x
  | _ => 0

theorem preserve (xs : List Nat) (k : Nat) (h : k ≠ 0) : select xs k = k := by
  simp [select,h]

theorem ambiguous (x y : Nat) (xs : List Nat) : select (x::y::xs) 0 = 0 := by
  simp [select]

theorem one (x : Nat) : select [x] 0 = x := by simp [select]

end LinkedAction

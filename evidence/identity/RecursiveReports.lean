import Lean
namespace RecursiveReports

-- A fragment is allowed to filter an existing route set, never create a route.
def narrow (pool hits : List Nat) (hard conflict : Bool) : List Nat :=
  if conflict then [] else if hard then pool.filter hits.contains else pool

theorem subset {pool hits : List Nat} {hard conflict : Bool} {i : Nat}
    (h : i ∈ narrow pool hits hard conflict) : i ∈ pool := by
  unfold narrow at h
  split at h
  · contradiction
  · split at h
    · exact (List.mem_filter.mp h).1
    · exact h

theorem qualified (pool hits : List Nat) :
    narrow pool hits false false = pool := by rfl

theorem conflictBlocks (pool hits : List Nat) (hard : Bool) :
    narrow pool hits hard true = [] := by rfl

theorem supported {pool hits : List Nat} {i : Nat}
    (h : i ∈ narrow pool hits true false) : i ∈ hits := by
  simp [narrow] at h
  exact h.2

-- Input durations already passed their own eligibility checks.
def reconcile (a b : Option Nat) : Option Nat :=
  match a,b with
  | none, x => x
  | x, none => x
  | some x, some y => if x = y then some x else none

theorem noNewValue {a b : Option Nat} {n : Nat} (h : reconcile a b = some n) :
    a = some n ∨ b = some n := by
  cases a <;> cases b <;> simp [reconcile] at h ⊢
  · exact h
  · exact h
  · exact Or.inl h.2

theorem disagreement {a b : Nat} (h : a ≠ b) :
    reconcile (some a) (some b) = none := by simp [reconcile,h]

theorem keepIfMissing (a : Option Nat) : reconcile a none = a := by cases a <;> rfl

end RecursiveReports

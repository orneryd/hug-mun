import Lead
namespace Neighbor
open Lean

structure Input where
  scope : String
  sourceScope : String
  event : Nat
  source : Nat
  day : Nat
  kind : String
  witness : Bool
  clean : Bool
  vote : String
  want : String
  deriving FromJson

def distance (x : Input) := x.event - x.source + (x.source - x.event)

def linked (x : Input) : Bool := decide (
  (x.kind = "self" ∧ distance x = 0) ∨
  (x.kind = "near" ∧ 0 < distance x ∧ distance x ≤ 2) ∨
  (x.kind = "far" ∧ distance x > 2))

def eligible (x : Input) : Bool := decide (
  x.scope ≠ "" ∧ x.scope = x.sourceScope ∧ 0 < x.event ∧ 0 < x.source ∧
  linked x = true ∧ x.witness ∧ x.clean ∧ 0 < x.day ∧ x.day ≤ 3652059)

def accept (x : Input) : Option Nat :=
  if eligible x ∧ x.vote = x.want ∧ (x.want = "A" ∨ x.want = "P") then some x.day else none

def agree : List Nat → Option Nat
  | [] => none
  | a :: rest => if ∀ d ∈ rest, d = a then some a else none

def extend (prior : Nat) (days : List Nat) : Option Nat :=
  if prior = 0 then agree days else some prior

def guarded (rows : List Input) : Option Nat :=
  if agree ((rows.filter eligible).map Input.day) = none then none
  else agree (rows.filterMap accept)

theorem supported (x : Input) (d : Nat) (h : accept x = some d) :
    x.scope ≠ "" ∧ x.scope = x.sourceScope ∧ 0 < x.event ∧ 0 < x.source ∧
    linked x = true ∧ x.witness ∧ x.clean ∧ 0 < d ∧ d ≤ 3652059 := by
  unfold accept at h
  split at h
  · rename_i ok
    have eq := Option.some.inj h
    rw [← eq]
    exact of_decide_eq_true ok.1
  · contradiction

theorem nearby (x : Input) (d : Nat) (h : accept x = some d) (k : x.kind = "near") :
    0 < distance x ∧ distance x ≤ 2 := by
  have p := (supported x d h).2.2.2.2.1
  simpa [linked,k] using p

theorem roles (x : Input) (d : Nat) (h : accept x = some d) :
    x.vote = x.want ∧ (x.want = "A" ∨ x.want = "P") := by
  unfold accept at h
  split at h
  · rename_i ok
    exact ok.2
  · contradiction

theorem preserved (p : Nat) (ds : List Nat) (h : p ≠ 0) :
    extend p ds = some p := by simp [extend,h]

theorem unanimous (ds : List Nat) (d : Nat) (h : agree ds = some d) :
    d ∈ ds ∧ ∀ a ∈ ds, a = d := by
  cases ds with
  | nil => simp [agree] at h
  | cons a xs =>
    simp only [agree] at h
    split at h
    · rename_i ok
      have eq := Option.some.inj h
      subst d
      exact ⟨by simp, fun b hb => (List.mem_cons.mp hb).elim id (ok b)⟩
    · contradiction

theorem conflict (ds : List Nat) (a b : Nat) (ha : a ∈ ds) (hb : b ∈ ds) (hne : a ≠ b) :
    agree ds = none := by
  cases eq : agree ds with
  | none => rfl
  | some d =>
    have ok := (unanimous ds d eq).2
    exact False.elim (hne ((ok a ha).trans (ok b hb).symm))

theorem veto (xs : List Input) (a b : Input) (ha : a ∈ xs) (hb : b ∈ xs)
    (ea : eligible a) (eb : eligible b) (diff : a.day ≠ b.day) :
    guarded xs = none := by
  have ma := List.mem_map_of_mem (f := Input.day) (List.mem_filter.mpr ⟨ha,ea⟩)
  have mb := List.mem_map_of_mem (f := Input.day) (List.mem_filter.mpr ⟨hb,eb⟩)
  simp [guarded, conflict _ _ _ ma mb diff]

end Neighbor

import Lean
namespace Recheck
open Lean
structure Edge where
  src : Nat
  dst : Nat
  hard : Bool
  deriving FromJson

def step (es : List Edge) (xs : List Nat) :=
  xs ++ (es.filter (fun e => decide (e.src ∈ xs))).map Edge.dst

def expand (es : List Edge) (xs : List Nat) : Nat → List Nat
  | 0 => xs
  | n+1 => step es (expand es xs n)

inductive Reached (es : List Edge) (seeds : List Nat) : Nat → Prop
  | base (x) (h : x ∈ seeds) : Reached es seeds x
  | via (e : Edge) (edge : e ∈ es) (src : Reached es seeds e.src) : Reached es seeds e.dst

theorem monotone (es : List Edge) (a b : List Nat) (h : ∀ x, x ∈ a → x ∈ b)
    (v : Nat) (r : Reached es a v) : Reached es b v := by
  induction r with
  | base x hx => exact .base x (h x hx)
  | via e edge _ ih => exact .via e edge ih

theorem retained (es : List Edge) (xs : List Nat) (n x : Nat)
    (h : x ∈ expand es xs n) : x ∈ expand es xs (n+1) := by
  exact List.mem_append_left _ h

theorem confinement (es : List Edge) (xs : List Nat) (n x : Nat)
    (h : x ∈ expand es xs n) : Reached es xs x := by
  induction n generalizing x with
  | zero => exact .base x h
  | succ n ih =>
    simp only [expand,step,List.mem_append,List.mem_map,List.mem_filter,decide_eq_true_eq] at h
    rcases h with prev | ⟨e,⟨inGraph,fromPrev⟩,rfl⟩
    · exact ih x prev
    · exact .via e inGraph (ih e.src fromPrev)

def certify (es : List Edge) (seeds nodes : List Nat) (cap : Nat) : Option (List Nat) :=
  let out := nodes.filter (fun x => decide (x ∈ expand es seeds nodes.length))
  if out.length ≤ cap ∧ (seeds.all (fun x => decide (x ∈ out))) ∧
      ((step es out).all (fun x => decide (x ∈ out)))
    then some out else none

theorem checked (es : List Edge) (seeds nodes out : List Nat) (cap : Nat)
    (ok : certify es seeds nodes cap = some out) :
    out.length ≤ cap ∧ (∀ x ∈ seeds, x ∈ out) ∧
    (∀ x ∈ step es out, x ∈ out) ∧ (∀ x ∈ out, Reached es seeds x) := by
  unfold certify at ok
  dsimp only at ok
  split at ok
  · rename_i valid
    simp only [List.all_eq_true,decide_eq_true_eq] at valid
    injection ok with eq
    subst out
    refine ⟨valid.1,valid.2.1,valid.2.2,?_⟩
    intro x h
    exact confinement es seeds nodes.length x (of_decide_eq_true (List.mem_filter.mp h).2)
  · contradiction

theorem complete (es : List Edge) (seeds nodes out : List Nat) (cap : Nat)
    (ok : certify es seeds nodes cap = some out) (x : Nat) :
    x ∈ out ↔ Reached es seeds x := by
  obtain ⟨_,base,closed,sound⟩ := checked es seeds nodes out cap ok
  refine ⟨sound x,?_⟩
  intro reached
  induction reached with
  | base y h => exact base y h
  | via e edge _ ih =>
    apply closed e.dst
    apply List.mem_append_right
    exact List.mem_map.mpr ⟨e,List.mem_filter.mpr ⟨edge,decide_eq_true ih⟩,rfl⟩

theorem overflow (es : List Edge) (seeds nodes out : List Nat) (cap : Nat)
    (large : cap < out.length) : certify es seeds nodes cap ≠ some out := by
  intro ok
  exact Nat.not_le_of_lt large (checked es seeds nodes out cap ok).1

end Recheck

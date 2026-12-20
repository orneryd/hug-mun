import EventYear
namespace Elapsed
open EventYear

def accept (choices : List Nat) (supported eligible : Bool) : Option Nat :=
  agreed choices (!(supported && eligible))

variable {xs : List Nat} {s e : Bool} {v : Nat}

theorem evidence (h : accept xs s e = some v) : s = true ∧ e = true := by
  cases s <;> cases e <;> simp [accept, blocked] at *

theorem witness (h : accept xs s e = some v) : v ∈ xs := supported h

theorem noConflict (h : accept xs s e = some v) :
    ∀ x ∈ xs, x = v := unanimous h

theorem assumption (xs : List Nat) (eligible : Bool) :
    accept xs false eligible = none := by simp [accept, blocked]

theorem rejectsAmbiguous {x y : Nat} (a : x ∈ xs) (b : y ∈ xs) (ne : x ≠ y) :
    accept xs s e = none := disagree a b ne _

-- Narrowing a set of possible distances without removing every witness
-- cannot change a verified answer.
theorem refine {ys : List Nat} (h : accept xs s e = some v)
    (sub : ∀ d ∈ ys, d ∈ xs) (nonempty : ys ≠ []) : accept ys s e = some v := by
  obtain ⟨rfl,rfl⟩ := evidence h
  cases ys with
  | nil => contradiction
  | cons y tail =>
    have hy := noConflict h y (sub y (.head _))
    subst y
    exact constant v tail (fun d hd => noConflict h d (sub d (.tail _ hd)))

-- A date earlier than the first boundary, followed by a whole intervening
-- year, cannot be within 365 days of the second boundary.
theorem adjacent (a first second b : Nat) (x : a < first)
    (year : first + 365 ≤ second) (y : second ≤ b) : 365 < b - a := by omega

-- Two interpretations of one unqualified clock, 12 hours apart, cannot
-- both be inside a half-open 720-minute receipt window.
theorem halfDay (a b limit : Nat) (apart : a + 720 ≤ b)
    (short : limit ≤ 720) : ¬ (a < limit ∧ b < limit) := by omega


abbrev Handle := Nat × Nat
abbrev Side := Option Handle

def join (a b : Side) : Option (Handle × Handle) :=
  match a,b with
  | some x, some y => if x = y then none else some (x,y)
  | _,_ => none

theorem sourced {a b : Side} {x y : Handle} (h : join a b = some (x,y)) :
    a = some x ∧ b = some y ∧ x ≠ y := by
  cases a <;> cases b <;> simp [join] at *
  obtain ⟨ne,rfl,rfl⟩ := h
  exact ⟨rfl,rfl,ne⟩

theorem cannotReuse (a : Side) : join a a = none := by
  cases a <;> simp [join]

def pairs (l r u v : Side) : List (Handle × Handle) :=
  [join l r, join u v, join l v, join u r].filterMap id |>.eraseDups

end Elapsed

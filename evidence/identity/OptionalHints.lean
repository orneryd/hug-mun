import Lean
open Lean
namespace OptionalHints

structure Row where
  uid : Nat
  passage : String
  hint : String
  deriving FromJson, DecidableEq

structure Case where
  base : Nat
  proposed : Nat
  pools : List (List Row)
  deriving FromJson

def render (proposed : Nat) (r : Row) : Row :=
  if proposed ≤ 16000 then r else {r with hint := ""}

def project (r : Row) := (r.uid,r.passage)
def view (n : Nat) (xs : List Row) := xs.map (render n)
def size (base proposed : Nat) := if proposed ≤ 16000 then proposed else base

theorem literal (n : Nat) (r : Row) :
    project (render n r) = project r := by
  unfold render
  split <;> rfl

theorem invariant (n : Nat) (xs : List Row) :
    (view n xs).map project = xs.map project := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    change project (render n r) :: (view n rs).map project = project r :: rs.map project
    rw [literal,ih]

theorem sameOrder (n m : Nat) (xs : List Row) :
    (view n xs).map project = (view m xs).map project := by
  rw [invariant,invariant]

theorem sameLength (n : Nat) (xs : List Row) :
    (view n xs).length = xs.length := by
  simp [view]

theorem missing (n : Nat) (r : Row) (h : r.hint = "") :
    render n r = r := by
  simp [render, ← h]

theorem oversized (n : Nat) (r : Row) (h : 16000 < n) :
    (render n r).hint = "" := by
  simp [render,Nat.not_le.mpr h]

theorem retained (n : Nat) (r : Row) (h : n ≤ 16000) :
    (render n r).hint = r.hint := by
  simp [render,h]

theorem budget (base n : Nat) (h : base ≤ 16000) :
    size base n ≤ 16000 := by
  unfold size
  split <;> assumption

def atIndex (n i : Nat) (xs : List Row) :=
  if i = 0 then none else ((view n xs).map project)[i-1]?

theorem abstain (n : Nat) (xs : List Row) :
    atIndex n 0 xs = none := by
  simp [atIndex]

theorem stableIndex (n m i : Nat) (xs : List Row) :
    atIndex n i xs = atIndex m i xs := by
  simp only [atIndex,invariant]

theorem outside (n i : Nat) (xs : List Row) (h : xs.length < i) :
    atIndex n i xs = none := by
  unfold atIndex
  split
  · rfl
  · apply List.getElem?_eq_none
    rw [List.length_map,sameLength]
    omega

end OptionalHints

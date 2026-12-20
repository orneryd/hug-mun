namespace ActionWindows

def inside (i start stop : Nat) : Prop := start ≤ i ∧ i < stop

theorem coverage (n i : Nat) (h : i < n) :
    inside i (i / 4 * 4) (min n (i / 4 * 4 + 8)) := by
  unfold inside
  omega

theorem sameLane (j k : Nat) (earlier : j < k) (lane : j % 2 = k % 2) :
    4*j + 8 ≤ 4*k := by omega

theorem overlap (i j k : Nat)
    (left : inside i (4*j) (4*j+8)) (right : inside i (4*k) (4*k+8)) :
    j ≤ k + 1 ∧ k ≤ j + 1 := by
  unfold inside at *
  omega

abbrev Address := Nat × Nat × Nat

def merge (x y : Address) : List Address := if x = y then [x] else [x,y]

theorem duplicate (x : Address) : merge x x = [x] := by simp [merge]

theorem distinctReports (s t u i j : Nat) (h : t ≠ u) :
    merge (s,t,i) (s,u,j) = [(s,t,i),(s,u,j)] := by simp [merge,h]

theorem preserve (x y z : Address) : z ∈ merge x y ↔ z = x ∨ z = y := by
  unfold merge
  split
  · subst y
    simp
  · simp

def consensus : List Nat → Option Nat
  | [] => none
  | x :: xs => if xs.all (· == x) then some x else none

theorem allAgree (xs : List Nat) (v : Nat) (h : consensus xs = some v) :
    ∀ y ∈ xs, y = v := by
  cases xs with
  | nil => simp [consensus] at h
  | cons a rest =>
    simp [consensus, List.all_eq_true] at h
    simp [h.2] at *
    exact h

theorem noGuess (xs : List Nat) (a b : Nat) (ha : a ∈ xs) (hb : b ∈ xs) (ne : a ≠ b) :
    consensus xs = none := by
  cases h : consensus xs with
  | none => rfl
  | some v => exact False.elim (ne ((allAgree xs v h a ha).trans (allAgree xs v h b hb).symm))

theorem conditionalTruth (xs : List Nat) (v trueValue : Nat)
    (h : consensus xs = some v) (source : trueValue ∈ xs) :
    trueValue = v := allAgree xs v h trueValue source

theorem impossibleHop (a b d : Int) (h : a-b < d ∧ b-a < d) :
    ¬ (a+d ≤ b ∨ b+d ≤ a) := by omega

end ActionWindows

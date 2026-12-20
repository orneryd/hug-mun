namespace EventYear

-- Years supplied by other claims and elapsed days over possible calendars
-- use the same gate. Empty support and disagreement both mean abstention.
def agreed (xs : List Nat) (blocked : Bool) : Option Nat :=
  match xs with
  | [] => none
  | x :: rest => if blocked then none else if rest.all (· == x) then some x else none

theorem supported {xs : List Nat} {b : Bool} {v : Nat}
    (ok : agreed xs b = some v) : v ∈ xs := by
  cases xs with
  | nil => simp [agreed] at ok
  | cons a as =>
    simp only [agreed] at ok
    split at ok
    · contradiction
    · split at ok
      · cases ok
        exact .head _
      · contradiction

theorem unanimous {xs : List Nat} {b : Bool} {v : Nat}
    (ok : agreed xs b = some v) : ∀ y ∈ xs, y = v := by
  cases xs with
  | nil => simp [agreed] at ok
  | cons a as =>
    simp only [agreed] at ok
    split at ok
    · contradiction
    · split at ok
      · rename_i h
        cases ok
        intro y hy
        rcases List.mem_cons.mp hy with h' | h'
        · exact h'
        · exact eq_of_beq (List.all_eq_true.mp h y h')
      · contradiction

theorem disagree {xs : List Nat} {x y : Nat} (hx : x ∈ xs) (hy : y ∈ xs)
    (hne : x ≠ y) (b : Bool) : agreed xs b = none := by
  cases h : agreed xs b with
  | none => rfl
  | some v => exact False.elim (hne ((unanimous h x hx).trans (unanimous h y hy).symm))

theorem blocked (xs : List Nat) : agreed xs true = none := by
  cases xs <;> rfl

theorem noEvidence (b : Bool) : agreed [] b = none := rfl

theorem constant (v : Nat) (xs : List Nat) (h : ∀ y ∈ xs, y = v) :
    agreed (v :: xs) false = some v := by
  have hall : xs.all (· == v) = true := List.all_eq_true.mpr fun y hy => by simp [h y hy]
  simp [agreed, hall]

-- The strict projection has no branch that can consume a hypothetical year.
def verified (partialYear : Bool) (ds : List Nat) := agreed ds partialYear

theorem conditionalOnly (ds : List Nat) : verified true ds = none := blocked ds

theorem appendConsistent {ds : List Nat} {v : Nat} (h : agreed ds false = some v) :
    agreed (v :: ds) false = some v := constant v ds (unanimous h)

end EventYear

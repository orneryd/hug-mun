import Lean

namespace ReportChoice

-- Take the surviving IDs from the field comparisons. A required clock
-- that is unavailable prevents assignment even for a unique identifier.
def assign (missingClock : Bool) (ids : List Nat) : Nat :=
  if missingClock then 0 else
    match ids with
    | [v] => v
    | _ => 0

theorem unknown (xs : List Nat) : assign true xs = 0 := by
  simp [assign]

theorem issued (m : Bool) (xs : List Nat) (h : assign m xs ≠ 0) :
    m = false ∧ xs = [assign m xs] := by
  cases m with
  | true => simp [unknown] at h
  | false =>
    cases xs with
    | nil => simp [assign] at h
    | cons x xs =>
      cases xs with
      | nil => simp [assign]
      | cons => simp [assign] at h

theorem multiple (m : Bool) (a b : Nat) (xs : List Nat) :
    assign m (a :: b :: xs) = 0 := by
  cases m <;> rfl

theorem incompatible (m : Bool) : assign m [] = 0 := by
  cases m <;> rfl

end ReportChoice

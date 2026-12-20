import AssertionChoice

namespace DualEvidence
open AssertionChoice

-- The provisional index may rank existing source IDs. It cannot supply dates.
def rank (keep : Nat → Bool) (xs : List Nat) :=
  xs.filter keep ++ xs.filter (fun i => !(keep i))

theorem protectedList (keep : Nat → Bool) (xs : List Nat) :
    (rank keep xs).Perm xs := by
  induction xs with
  | nil => simp [rank]
  | cons x xs ih =>
    cases h : keep x with
    | true =>
      simpa [rank, h] using List.Perm.cons x ih
    | false =>
      simp only [rank, List.filter_cons, h, Bool.not_false, Bool.false_eq_true,
        if_false, if_true]
      exact (List.perm_middle).trans (List.Perm.cons x ih)

theorem sameSources (keep : Nat → Bool) (xs : List Nat) (i : Nat) :
    i ∈ rank keep xs ↔ i ∈ xs := (protectedList keep xs).mem_iff

-- Every accepted duration must use the immutable bank at the two original IDs.
theorem grounded (bank : Nat → Candidate) (p q : Nat → Bool)
    {xs ys : List Nat} {i j n : Nat} (hi : i ∈ rank p xs) (hj : j ∈ rank q ys)
    (h : checked (bank i) (bank j) = some n) :
    i ∈ xs ∧ j ∈ ys ∧ i ≠ j ∧ (bank i).ok ∧ (bank j).ok ∧
    ∃ a b, (bank i).tick = some a ∧ (bank j).tick = some b ∧
    n = a - b + (b - a) := by
  have d := (distinct h).2.2
  exact ⟨(sameSources p xs i).mp hi, (sameSources q ys j).mp hj,
    fun e => d (congrArg (fun k => (bank k).pick) e),
    (admitted h).1, (admitted h).2.1, complete h⟩

end DualEvidence

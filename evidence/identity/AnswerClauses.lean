namespace AnswerClauses

variable {α : Type} (keep : α → Bool)

-- One fixed candidate order. No claim about a new graph traversal.
theorem refillCount (xs : List α) (k : Nat) :
    ((xs.take k).filter keep).length ≤ ((xs.filter keep).take k).length := by
  rw [List.length_take]
  apply Nat.le_min.mpr
  constructor
  · exact Nat.le_trans (List.length_filter_le keep (xs.take k)) (by rw [List.length_take]; exact Nat.min_le_left _ _)
  · have t := congrArg (List.filter keep) (List.take_append_drop k xs)
    rw [List.filter_append] at t
    rw [← t, List.length_append]
    exact Nat.le_add_right _ _

theorem eligible (xs : List α) (x : α) (k : Nat)
    (h : x ∈ (xs.filter keep).take k) : x ∈ xs ∧ keep x = true :=
  List.mem_filter.mp (List.mem_of_mem_take h)

-- A trusted answer requires a separate check, even for a fluent direct reply.
inductive Role where
  | direct | quoted | correction | deferred | question | uncertain
  deriving DecidableEq

def admitted (r : Role) (source requested : Nat) (verified : Prop) : Prop :=
  r = .direct ∧ source = requested ∧ verified

theorem review (r : Role) (s q : Nat) (v : Prop) (h : r ≠ .direct) :
    ¬ admitted r s q v := fun a => h a.1

theorem wrongObservation (r : Role) (s q : Nat) (v : Prop) (h : s ≠ q) :
    ¬ admitted r s q v := fun a => h a.2.1

theorem directInsufficient (s : Nat) : ¬ admitted .direct s s False :=
  fun a => a.2.2

-- The same wording cannot determine two different underlying observations.
theorem indistinguishable (f : α → Nat) (report : α) (a b : Nat) (h : a ≠ b) :
    ¬ (f report = a ∧ f report = b) :=
  fun eq => h (eq.1.symm.trans eq.2)

end AnswerClauses

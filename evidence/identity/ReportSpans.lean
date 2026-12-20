import Lean
namespace ReportSpans

-- Positive ordinals in the immutable graph export, in (report, span) order.
def valid (bound prev : Nat) : List Nat → Bool
  | [] => true
  | x :: xs => decide (prev < x ∧ x ≤ bound) && valid bound x xs

theorem inside {n p : Nat} {xs : List Nat} (h : valid n p xs = true) :
    ∀ i ∈ xs, p < i ∧ i ≤ n := by
  induction xs generalizing p with
  | nil => simp
  | cons x xs ih =>
    simp only [valid, Bool.and_eq_true, decide_eq_true_eq] at h
    intro i hi
    rcases List.mem_cons.mp hi with e | r
    · exact e.symm ▸ h.1
    · obtain ⟨gt, le⟩ := ih h.2 i r
      exact ⟨Nat.lt_trans h.1.1 gt, le⟩

theorem increasing {n p : Nat} {xs : List Nat} (h : valid n p xs = true) :
    xs.Pairwise (· < ·) := by
  induction xs generalizing p with
  | nil => exact .nil
  | cons x xs ih =>
    simp only [valid, Bool.and_eq_true] at h
    exact .cons (fun y hy => (inside h.2 y hy).1) (ih h.2)

theorem unique {n p : Nat} {xs : List Nat} (h : valid n p xs = true) :
    xs.Nodup := by
  exact (increasing h).imp (fun hlt => Nat.ne_of_lt hlt)

-- If lookup uses the same immutable bank, the reader cannot introduce a new source.
theorem provenance {α : Type} (bank : Nat → α) {n : Nat} {xs : List Nat}
    (h : valid n 0 xs = true) {x : α} (hx : x ∈ xs.map bank) :
    ∃ i, 0 < i ∧ i ≤ n ∧ bank i = x := by
  obtain ⟨i,hi,e⟩ := List.mem_map.mp hx
  exact ⟨i,(inside h i hi).1,(inside h i hi).2,e⟩

end ReportSpans

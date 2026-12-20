import OperationRouter

namespace ReopenSource

def address (lo hi a b body clip : Nat) : Bool :=
  decide (lo ≤ a ∧ a < b ∧ b ≤ hi ∧ body = hi - lo ∧ clip = b - a)

theorem contained (lo hi a b body clip : Nat) (ok : address lo hi a b body clip = true) :
    a - lo + clip ≤ body ∧ 0 < clip := by
  simp [address] at ok
  omega

theorem recover (lo hi a b body clip : Nat) (ok : address lo hi a b body clip = true) :
    lo + (a - lo) = a ∧ a + clip = b := by
  simp [address] at ok
  omega

theorem rejectOutside (lo hi a b body clip : Nat) (bad : a < lo ∨ b > hi ∨ b ≤ a) :
    address lo hi a b body clip = false := by
  simp [address]
  omega

theorem repack (spent cap n : Nat) (budget : spent ≤ cap) (fits : n ≤ cap - spent) :
    spent + n ≤ cap := by omega

def selection (limit : Nat) : List Nat → List Nat
  | [] => []
  | x :: xs =>
    let rest := selection limit xs
    if x < limit then x :: rest.filter (· != x) else rest

theorem unique (limit : Nat) (xs : List Nat) : (selection limit xs).Nodup := by
  induction xs with
  | nil => simp [selection]
  | cons x xs ih =>
    simp only [selection]
    split
    · exact List.nodup_cons.mpr ⟨by simp, ih.filter _⟩
    · exact ih

theorem noNewSource (limit i : Nat) (xs : List Nat) (h : i ∈ selection limit xs) :
    i ∈ xs ∧ i < limit := by
  induction xs with
  | nil => simp [selection] at h
  | cons x xs ih =>
    simp only [selection] at h
    split at h
    · rename_i lt
      rcases List.mem_cons.mp h with eq | rest
      · subst i
        exact ⟨by simp, lt⟩
      · have f := ih (List.mem_filter.mp rest).1
        exact ⟨List.mem_cons_of_mem _ f.1, f.2⟩
    · exact ⟨List.mem_cons_of_mem _ (ih h).1, (ih h).2⟩

theorem laterEvidence (before after : Int → Prop) (refines : ∀ t, after t → before t)
    (lo hi : Int) (covers : ∀ t, before t → lo ≤ t ∧ t ≤ hi) :
    ∀ t, after t → lo ≤ t ∧ t ≤ hi := fun t h => covers t (refines t h)

theorem travelWindow (depart arrive outward inward seen : Int)
    (first : depart + outward ≤ seen) (last : seen + inward ≤ arrive) :
    depart + outward ≤ seen ∧ seen ≤ arrive - inward := by omega

end ReopenSource

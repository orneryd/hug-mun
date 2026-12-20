import Lean
namespace IsolatedPick

-- Local ranks start at one. Zero is never an assertion.
def accept (rank count : Nat) (allowed : Bool) : Nat :=
  if allowed ∧ 0 < rank ∧ rank ≤ count then rank else 0

theorem selected {r n : Nat} {b : Bool} (h : accept r n b ≠ 0) :
    b = true ∧ 0 < r ∧ r ≤ n ∧ accept r n b = r := by
  unfold accept at *
  split
  · rename_i ok
    exact ⟨ok.1, ok.2.1, ok.2.2, rfl⟩
  · rename_i no
    simp [no] at h

theorem abstain (n : Nat) (b : Bool) : accept 0 n b = 0 := by
  simp [accept]

theorem blocked (r n : Nat) : accept r n false = 0 := by
  simp [accept]

theorem absent {r n : Nat} (h : n < r) (b : Bool) : accept r n b = 0 := by
  simp [accept, Nat.not_le_of_lt h]

theorem consensus {same total r n : Nat}
    (h : accept r n (decide (0 < total ∧ same = total)) ≠ 0) :
    0 < total ∧ same = total := by
  simpa using (selected h).1

-- Positive readings come from distinct eligible sources. Zero pads absent replies.
def vote (a b c : Nat) : Nat :=
  if a = b then a else if c = a ∨ c = b then c else 0

theorem majority {a b c x : Nat}
    (h : (a = x ∧ b = x) ∨ (a = x ∧ c = x) ∨ (b = x ∧ c = x)) :
    vote a b c = x := by
  unfold vote
  split
  · omega
  · split <;> omega

theorem backed {a b c : Nat} (h : vote a b c ≠ 0) :
    let x := vote a b c
    (a = x ∧ b = x) ∨ (a = x ∧ c = x) ∨ (b = x ∧ c = x) := by
  simp only [vote] at *
  by_cases ab : a = b
  · rw [if_pos ab]
    exact Or.inl ⟨rfl, ab.symm⟩
  rw [if_neg ab] at *
  by_cases ca : c = a ∨ c = b
  · rw [if_pos ca]
    omega
  rw [if_neg ca] at h
  contradiction

theorem oneSource (a : Nat) : vote a 0 0 = 0 := by
  simp [vote]

theorem noAgreement {a b c : Nat} (ab : a ≠ b) (ca : c ≠ a) (cb : c ≠ b) :
    vote a b c = 0 := by
  simp [vote,ab,ca,cb]

end IsolatedPick

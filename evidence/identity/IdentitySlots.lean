namespace IdentitySlots

def supports (actor action obj conflict neg strict : Bool) : Bool :=
  action && obj && !(conflict || neg) && (actor || !strict)

theorem actorRequired {a b c d e : Bool} (h : supports a b c d e true = true) :
    a = true := by
  simp [supports] at h
  exact h.2

theorem noConflict (a b c e f : Bool) : supports a b c true e f = false := by
  simp [supports]

theorem noNegation (a b c d f : Bool) : supports a b c d true f = false := by
  simp [supports]

theorem needsActionObject {a b c d e f : Bool} (h : supports a b c d e f = true) :
    b = true ∧ c = true := by
  simp [supports] at h
  exact h.1.1

-- Three channel slots. Zero is abstention and cannot support a source.
def vote (a b c : Nat) : Nat :=
  if a ≠ 0 ∧ (a = b ∨ a = c) then a else if b ≠ 0 ∧ b = c then b else 0

def retain (a b c : Nat) : Nat :=
  if vote a b c = 0 then a else vote a b c

def backed (a b c : Nat) : Nat :=
  if vote a b c = c then c else 0

theorem twoAgree {a b c : Nat} (h : vote a b c ≠ 0) :
    (vote a b c = a ∧ vote a b c = b) ∨
    (vote a b c = a ∧ vote a b c = c) ∨
    (vote a b c = b ∧ vote a b c = c) := by
  by_cases hx : a ≠ 0 ∧ (a = b ∨ a = c)
  · have e : vote a b c = a := by unfold vote; exact if_pos hx
    rcases hx.2 with hab | hac
    · exact Or.inl ⟨e,e.trans hab⟩
    · exact Or.inr (Or.inl ⟨e,e.trans hac⟩)
  · by_cases hy : b ≠ 0 ∧ b = c
    · have e : vote a b c = b := by unfold vote; rw [if_neg hx, if_pos hy]
      exact Or.inr (Or.inr ⟨e,e.trans hy.2⟩)
    · simp only [vote, if_neg hx, if_neg hy] at h
      contradiction

theorem replacement {a b c : Nat} (h : retain a b c ≠ a) :
    b = c ∧ b ≠ 0 ∧ retain a b c = b := by
  have nz : vote a b c ≠ 0 := by
    intro eq
    simp [retain, eq] at h
  have e : retain a b c = vote a b c := by simp [retain, nz]
  rw [e] at h ⊢
  rcases twoAgree nz with ha | ha | ha <;> omega

theorem staysSelected (a b c : Nat) : backed a b c = c ∨ backed a b c = 0 := by
  unfold backed
  split <;> simp

theorem requireOther {a b c : Nat} (h : backed a b c ≠ 0) :
    (a = c ∨ b = c) ∧ c ≠ 0 := by
  unfold backed at h
  split at h
  · rename_i eq
    unfold vote at eq
    split at eq
    · omega
    · split at eq <;> omega
  · contradiction

end IdentitySlots

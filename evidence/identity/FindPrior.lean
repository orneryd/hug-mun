namespace FindPrior

-- Time is discrete. Empty tails are omitted by the writer.
def inside (lo hi t : Nat) : Prop := lo ≤ t ∧ t < hi

theorem coverage {a b l h t : Nat} (valid : a ≤ l ∧ l < h ∧ h ≤ b) :
    inside a b t ↔ inside a l t ∨ inside l h t ∨ inside h b t := by
  unfold inside
  omega

theorem exclusive {a b l h t : Nat} (valid : a ≤ l ∧ l < h ∧ h ≤ b) :
    ¬ (inside a l t ∧ inside l h t) ∧ ¬ (inside l h t ∧ inside h b t) ∧
    ¬ (inside a l t ∧ inside h b t) := by
  unfold inside
  omega

def revise (prior : Nat → Nat) (l h value t : Nat) :=
  if l ≤ t ∧ t < h then value else prior t

theorem exactlyChanged (prior : Nat → Nat) {l h value t : Nat}
    (diff : ∀ x, inside l h x → prior x ≠ value) :
    revise prior l h value t ≠ prior t ↔ inside l h t := by
  unfold revise
  split
  · rename_i yes
    exact iff_of_true (Ne.symm (diff t yes)) yes
  · rename_i no
    exact iff_of_false (fun neq => neq rfl) no

theorem laterUnchanged (prior : Nat → Nat) {l h value t : Nat} (later : h ≤ t) :
    revise prior l h value t = prior t := by
  unfold revise
  split
  · omega
  · rfl

def accept {I : Type} (eligible : I → Prop) (chosen : I)
    (authorized explicit vote : Bool) : Prop :=
  authorized = true ∧ explicit = true ∧ vote = true ∧ eligible chosen ∧
    ∀ x, eligible x → x = chosen

theorem ambiguityBlocks {I : Type} {eligible : I → Prop} {x y : I}
    (left : eligible x) (right : eligible y) (distinct : x ≠ y)
    (chosen : I) (auth intent vote : Bool) : ¬ accept eligible chosen auth intent vote := by
  rintro ⟨_, _, _, _, only⟩
  exact distinct ((only x left).trans (only y right).symm)

theorem authorityRequired {I : Type} (eligible : I → Prop) (chosen : I)
    (intent vote : Bool) : ¬ accept eligible chosen false intent vote := by
  intro h
  cases h.1

end FindPrior

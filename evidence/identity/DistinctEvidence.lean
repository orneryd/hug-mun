namespace DistinctEvidence

-- Each ID can denote several source addresses. A resolution chooses one per ID.
def Covers (asked : Nat → Prop) (denotes : Nat → Nat → Prop)
    (visible : Nat → Prop) : Prop :=
  ∀ i, asked i → ∀ p, denotes i p → visible p

def Possible (asked : Nat → Prop) (denotes : Nat → Nat → Prop)
    (visible : Nat → Prop) : Prop :=
  ∀ i, asked i → ∃ p, denotes i p ∧ visible p

variable {asked visible : Nat → Prop} {denotes : Nat → Nat → Prop}
    {chosen : Nat → Nat}

theorem lower (assigned : ∀ i, asked i → denotes i (chosen i))
    (all : Covers asked denotes visible) :
    ∀ i, asked i → visible (chosen i) :=
  fun i h => all i h (chosen i) (assigned i h)

theorem upper (assigned : ∀ i, asked i → denotes i (chosen i))
    (hit : ∀ i, asked i → visible (chosen i)) :
    Possible asked denotes visible :=
  fun i h => ⟨chosen i, assigned i h, hit i h⟩

theorem noGuess (missing : ¬ Possible asked denotes visible)
    (assigned : ∀ i, asked i → denotes i (chosen i)) :
    ¬ (∀ i, asked i → visible (chosen i)) :=
  fun hit => missing (upper assigned hit)

-- A duplicated external identifier may point to two different replies.
theorem ambiguous :
    ∃ (need : Nat → Prop) (ids : Nat → Nat → Prop) (read : Nat → Prop),
      Possible need ids read ∧ ¬ Covers need ids read := by
  refine ⟨fun i => i = 0, fun _ p => p ≤ 1, fun p => p = 0, ?_, ?_⟩
  · exact fun _ _ => ⟨0, Nat.zero_le 1, rfl⟩
  · intro h
    have bad : 1 = 0 := h 0 rfl 1 (by decide)
    contradiction

-- Both representations retain source order and use a fixed cost per encoded
-- entry conditional on its prefix. The bounds concern serialized units only.
def cost (size : Nat → Nat) : Nat → Nat
  | 0 => 0
  | n+1 => cost size n + size n

theorem prefixCost {short raw : Nat → Nat} (h : ∀ i, short i ≤ raw i) (n : Nat) :
    cost short n ≤ cost raw n := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih => exact Nat.add_le_add ih (h n)

theorem prefixFits {short raw : Nat → Nat} {n budget : Nat}
    (h : ∀ i, short i ≤ raw i) (fits : cost raw n ≤ budget) :
    cost short n ≤ budget :=
  Nat.le_trans (prefixCost h n) fits

theorem citationsStay {need : Nat → Prop} {n m : Nat}
    (extended : n ≤ m) (covered : ∀ i, need i → i < n) :
    ∀ i, need i → i < m :=
  fun i h => Nat.lt_of_lt_of_le (covered i h) extended

-- Text reuse never transfers the earlier speaker, date or reply identity.
structure Account where
  key : Nat
  payload : Nat
  reply : Nat

theorem repeatedText :
    ∃ a b : Account, a.payload = b.payload ∧ a.key ≠ b.key ∧ a.reply ≠ b.reply :=
  ⟨⟨0,1,2⟩, ⟨1,1,3⟩, rfl, by decide, by decide⟩

end DistinctEvidence

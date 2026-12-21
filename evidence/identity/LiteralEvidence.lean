namespace LiteralEvidence

-- The predicate covers all admissible histories, not just a single pair of reports.
def Settled (possible : Nat → Nat → Prop) (d : Nat) : Prop :=
  (∃ a b, possible a b) ∧ ∀ a b, possible a b → b - a = d

variable {p q : Nat → Nat → Prop} {d e : Nat}

theorem uniqueGap (h : Settled p d) (k : Settled p e) : d = e := by
  obtain ⟨a,b,t⟩ := h.1
  exact (h.2 a b t).symm.trans (k.2 a b t)

theorem narrowed (h : Settled p d) (sub : ∀ a b, q a b → p a b)
    (live : ∃ a b, q a b) : Settled q d :=
  ⟨live, fun a b t => h.2 a b (sub a b t)⟩

theorem noHistories (empty : ∀ a b, ¬ p a b) : ¬ Settled p d := by
  intro h
  obtain ⟨a,b,t⟩ := h.1
  exact empty a b t

def sample (a b : Nat) : Prop := a = 1 ∧ (b = 2 ∨ b = 3)

theorem constantOrder : ∀ a b, sample a b → a < b := by
  intro a b h
  unfold sample at h
  omega

theorem variableGap : ¬ Settled sample d := by
  intro h
  have x := h.2 1 2 ⟨rfl,Or.inl rfl⟩
  have y := h.2 1 3 ⟨rfl,Or.inr rfl⟩
  omega

end LiteralEvidence

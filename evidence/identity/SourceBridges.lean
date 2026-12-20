namespace SourceBridges

structure Offer where
  source : Nat
  target : Nat
  firstSeen : Nat
  secondSeen : Nat
  old : Nat
  fresh : Nat

/-- A retrieval hint never certifies event identity or time of occurrence. -/
def allowed (x : Offer) (cut : Nat) (strict : Bool) : Bool :=
  x.source != x.target && decide (x.firstSeen ≤ cut) && decide (x.secondSeen ≤ cut) &&
    decide (0 < x.fresh) && (decide (0 < x.old) || (!strict && decide (2 ≤ x.fresh)))

theorem visible {x : Offer} {t : Nat} {s : Bool} (h : allowed x t s = true) :
    x.source ≠ x.target ∧ x.firstSeen ≤ t ∧ x.secondSeen ≤ t := by
  simp [allowed] at h
  exact ⟨h.1.1.1.1, h.1.1.1.2, h.1.1.2⟩

theorem strictEvidence {x : Offer} {t : Nat} (h : allowed x t true = true) :
    0 < x.old ∧ 0 < x.fresh := by
  simp [allowed] at h
  exact ⟨h.2,h.1.2⟩

theorem relaxedOnly {x : Offer} {t : Nat}
    (h : allowed x t false = true) (k : allowed x t true = false) :
    x.old = 0 ∧ 2 ≤ x.fresh := by
  simp [allowed] at h k
  obtain ⟨⟨⟨⟨a,b⟩,c⟩,d⟩,e⟩ := h
  have v := k a b c d
  omega

theorem contained {x : Offer} {t : Nat} (h : allowed x t true = true) :
    allowed x t false = true := by
  simp [allowed] at h ⊢
  exact ⟨h.1,Or.inl h.2⟩

theorem later {x : Offer} {t u : Nat} {s : Bool} (h : allowed x t s = true)
    (k : t ≤ u) : allowed x u s = true := by
  simp [allowed] at h ⊢
  obtain ⟨⟨⟨⟨a,b⟩,c⟩,d⟩,e⟩ := h
  exact ⟨⟨⟨⟨a,Nat.le_trans b k⟩,Nat.le_trans c k⟩,d⟩,e⟩

end SourceBridges

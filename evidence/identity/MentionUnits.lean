namespace MentionUnits

structure Span where
  lo : Nat
  hi : Nat
  proper : lo < hi

def next (a b : Span) : Prop := a.hi ≤ b.lo

def contains (parent child : Span) : Prop :=
  parent.lo ≤ child.lo ∧ child.hi ≤ parent.hi

variable {a b c : Span}

theorem noReuse (a : Span) : ¬ next a a := Nat.not_le.mpr a.proper

theorem noDoubleCredit (h : contains a b) : ¬ next a b ∧ ¬ next b a := by
  exact ⟨fun p => noReuse b (Nat.le_trans h.2 p), fun p => noReuse b (Nat.le_trans p h.1)⟩

theorem transitive (ab : next a b) (bc : next b c) : next a c :=
  Nat.le_trans ab (Nat.le_trans (Nat.le_of_lt b.proper) bc)

theorem earlierEnd (h : a.hi ≤ b.hi) (hb : next b c) : next a c :=
  Nat.le_trans h hb

def written (xs : List Span) : Prop := xs.Pairwise next

theorem preserveWitness {old more : Span → Prop} (h : ∀ x, old x → more x)
    {xs : List Span} (w : written xs) (p : ∀ x ∈ xs, old x) :
    written xs ∧ ∀ x ∈ xs, more x :=
  ⟨w, fun x member => h x (p x member)⟩

theorem clocksIndependent :
    ∃ a b : Span, ∃ ta tb : Nat, next a b ∧ tb < ta :=
  ⟨⟨0,1,by decide⟩,⟨1,2,by decide⟩,5,3,by exact Nat.le_refl 1,by decide⟩

end MentionUnits

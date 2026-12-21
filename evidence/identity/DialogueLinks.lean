namespace DialogueLinks

inductive Role where
  | user | assistant | report
  deriving DecidableEq

def adjacent (first second : Role) (i j cut : Nat) : Prop :=
  first = .user ∧ second = .assistant ∧ j = i + 1 ∧ j ≤ cut

theorem noLookahead (a b : Role) (i j cut : Nat)
    (future : cut < j) : ¬ adjacent a b i j cut := by
  intro h
  exact Nat.not_le_of_lt future h.2.2.2

theorem uniqueReply (a b c : Role) (i j k cut : Nat)
    (h : adjacent a b i j cut) (g : adjacent a c i k cut) : j = k :=
  h.2.2.1.trans g.2.2.1.symm

theorem noWitnessReply (a : Role) (i j cut : Nat) :
    ¬ adjacent .report a i j cut := by
  intro h
  cases h.1

-- Lines are predicates on words. A retained witness must belong to the same turn.
abbrev Line := Nat → Prop
def covers (before after : Nat → Line → Prop) : Prop :=
  ∀ t l, before t l → ∃ r, after t r ∧ ∀ w, l w → r w

theorem preserveMatch (before after : Nat → Line → Prop) (h : covers before after)
    (t : Nat) (want : Line)
    (old : ∃ l, before t l ∧ ∀ w, want w → l w) :
    ∃ r, after t r ∧ ∀ w, want w → r w := by
  obtain ⟨l, present, ok⟩ := old
  obtain ⟨r, retained, includes⟩ := h t l present
  exact ⟨r, retained, fun w hw => includes w (ok w hw)⟩

theorem unresolved {W R V : Type} (observed : W → R) (answer : W → V)
    (x y : W) (same : observed x = observed y) (diff : answer x ≠ answer y)
    (solve : R → V) :
    ¬ (solve (observed x) = answer x ∧ solve (observed y) = answer y) := by
  rintro ⟨hx, hy⟩
  exact diff (hx.symm.trans ((congrArg solve same).trans hy))

end DialogueLinks

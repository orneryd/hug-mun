namespace SupportGroups

-- A fixed target observation and registry are implicit in 'enough'.
-- Other premises are a finite list in canonical order. A withdrawal retains a sublist.
variable {I : Type} (enough : List I → Prop)

def minimal (group : List I) : Prop :=
  enough group ∧ ∀ part, part.Sublist group → enough part → part = group

def stored (initial group : List I) : Prop :=
  group.Sublist initial ∧ minimal enough group

def retains (initial remaining : List I) : Prop :=
  ∃ group, stored enough initial group ∧ group.Sublist remaining

theorem admitsMinimal (n : Nat) (xs : List I) (bound : xs.length ≤ n)
    (supported : enough xs) : ∃ group, group.Sublist xs ∧ minimal enough group := by
  induction n using Nat.strongRecOn generalizing xs with
  | ind n ih =>
    by_cases smaller : ∃ ys, ys.Sublist xs ∧ enough ys ∧ ys ≠ xs
    · obtain ⟨ys, sub, valid, different⟩ := smaller
      have strict : ys.length < n := by
        have le := sub.length_le
        have ne : ys.length ≠ xs.length := fun same => different (sub.eq_of_length same)
        omega
      obtain ⟨group, part, small⟩ := ih ys.length strict ys (Nat.le_refl _) valid
      exact ⟨group, part.trans sub, small⟩
    · refine ⟨xs, List.Sublist.refl _, supported, ?_⟩
      intro ys sub valid
      exact Classical.byContradiction fun different => smaller ⟨ys, sub, valid, different⟩

theorem withdrawalComplete {initial remaining : List I} (sub : remaining.Sublist initial)
    (decision : enough remaining) : retains enough initial remaining := by
  obtain ⟨g, visible, small⟩ :=
    admitsMinimal enough remaining.length remaining (Nat.le_refl _) decision
  exact ⟨g, ⟨visible.trans sub, small⟩, visible⟩

theorem withdrawalSound {initial remaining : List I}
    (monotone : ∀ a b, List.Sublist a b → b.Sublist initial → enough a → enough b)
    (sub : remaining.Sublist initial) (retained : retains enough initial remaining) :
    enough remaining := by
  obtain ⟨g, ⟨_, adequate, _⟩, visible⟩ := retained
  exact monotone g remaining visible sub adequate

theorem agreement {initial remaining : List I}
    (monotone : ∀ a b, List.Sublist a b → b.Sublist initial → enough a → enough b)
    (sub : remaining.Sublist initial) : retains enough initial remaining ↔ enough remaining :=
  ⟨withdrawalSound enough monotone sub, withdrawalComplete enough sub⟩

theorem partialGroupLost {group remaining : List I} {x : I}
    (needed : x ∈ group) (missing : x ∉ remaining) : ¬ group.Sublist remaining :=
  fun sub => missing (sub.subset needed)

-- A smaller explanation can be invalidated while a larger minimal one remains.
def exampleRule (xs : List Nat) : Prop := 1 ∈ xs ∨ (2 ∈ xs ∧ 3 ∈ xs)

theorem shortestCanFail :
    minimal exampleRule [1] ∧ minimal exampleRule [2,3] ∧
    ¬ [1].Sublist [2,3] ∧ exampleRule [2,3] := by
  have single : minimal exampleRule [1] := by
    refine ⟨by simp [exampleRule], ?_⟩
    intro part sub valid
    have h : 1 ∈ part := valid.elim id (fun pair => by
      have falseMem := sub.subset pair.1
      simp at falseMem)
    have pos := List.length_pos_of_mem h
    have le := sub.length_le
    apply sub.eq_of_length
    simp at le ⊢
    omega
  refine ⟨single, ?_, partialGroupLost (x := 1) (by simp) (by simp), by simp [exampleRule]⟩
  refine ⟨by simp [exampleRule], ?_⟩
  intro part sub valid
  cases sub with
  | cons _ sub =>
    have bad : exampleRule [3] := by
      exact valid.elim (fun x => Or.inl (sub.subset x))
        (fun p => Or.inr ⟨sub.subset p.1, sub.subset p.2⟩)
    simp [exampleRule] at bad
  | cons₂ _ sub =>
    cases sub with
    | cons _ rest =>
      cases rest
      simp [exampleRule] at valid
    | cons₂ _ rest =>
      cases rest
      rfl

end SupportGroups

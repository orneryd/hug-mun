namespace RequestLinks

structure Part where
  history : Nat
  episode : Nat
  turn : Nat
  terms : Nat → Prop

def allowed (a b : Part) :=
  a.history = b.history ∧ a.episode = b.episode ∧ a.turn < b.turn

def localVote (query : Nat → Prop) (a b : Part) :=
  allowed a b ∧ ∃ t, query t ∧ a.terms t ∧ b.terms t

def paired (query : Nat → Prop) (links : List (Part × Part)) :=
  ∃ pair ∈ links, localVote query pair.1 pair.2

theorem sameHistory {q a b} (h : localVote q a b) :
    a.history = b.history := h.1.1

theorem noBackward {q a b} (h : localVote q a b) :
    ¬ b.turn ≤ a.turn := Nat.not_le.mpr h.1.2.2

theorem keepsDirect {q direct more} (h : paired q direct) :
    paired q (direct ++ more) := by
  obtain ⟨p,mem,vote⟩ := h
  exact ⟨p,List.mem_append_left _ mem,vote⟩

theorem noCrossPair {q : Nat → Prop} {links : List (Part × Part)}
    (h : ∀ p ∈ links, ∀ t, q t → p.1.terms t → ¬ p.2.terms t) :
    ¬ paired q links := by
  rintro ⟨p,mem,_,t,wanted,left,right⟩
  exact h p mem t wanted left right

theorem noEvidenceForEmpty (q) : ¬ paired q [] := by
  simp [paired]

theorem voteWithoutOccurrence :
    ∃ (a b : Part) (q : Nat → Prop) (occurred : Prop),
      localVote q a b ∧ ¬ occurred :=
  ⟨⟨1,1,0,fun _ => True⟩, ⟨1,1,1,fun _ => True⟩,fun _ => True,False,
    ⟨⟨rfl,rfl,by decide⟩,0,True.intro,True.intro,True.intro⟩,id⟩

def passageVote (query : Nat → Prop) (a b : Part) :=
  allowed a b ∧ (∃ t, a.terms t ∧ b.terms t) ∧ ∃ w, query w ∧ b.terms w

theorem sharedImpliesPassage {q a b} (h : localVote q a b) : passageVote q a b := by
  obtain ⟨bound,t,wanted,left,right⟩ := h
  exact ⟨bound,⟨t,left,right⟩,t,wanted,right⟩

theorem passageCanAdd :
    ∃ (a b : Part) (q : Nat → Prop), passageVote q a b ∧ ¬ localVote q a b := by
  refine ⟨⟨1,1,0,fun t => t = 1⟩,⟨1,1,1,fun t => t = 1 ∨ t = 2⟩,
    fun w => w = 2, ⟨⟨rfl,rfl,by decide⟩,⟨1,rfl,Or.inl rfl⟩,2,rfl,Or.inr rfl⟩,?_⟩
  rintro ⟨_,_,left,right,_⟩
  exact (by decide : (2 : Nat) ≠ 1) (left.symm.trans right)

end RequestLinks

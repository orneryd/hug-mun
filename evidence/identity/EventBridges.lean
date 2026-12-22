import Std

namespace EventBridges

def span (a b i : Nat) : Prop :=
  a ≠ b ∧ ((a ≤ i ∧ i ≤ b) ∨ (b ≤ i ∧ i ≤ a))

def onPath (L R : Nat → Prop) (i : Nat) : Prop :=
  ∃ a b, L a ∧ R b ∧ span a b i

theorem distinct {a b i : Nat} (h : span a b i) : a ≠ b := h.1

theorem symmetric {a b i : Nat} (h : span a b i) : span b a i :=
  ⟨Ne.symm h.1, h.2.symm⟩

theorem endpoints {a b : Nat} (h : a ≠ b) : span a b a ∧ span a b b := by
  unfold span
  omega

theorem bounds {L R : Nat → Prop} {lo hi i : Nat}
    (bound : ∀ x, L x ∨ R x → lo ≤ x ∧ x ≤ hi)
    (h : onPath L R i) : span lo hi i := by
  obtain ⟨a,b,l,r,path⟩ := h
  have := bound a (.inl l)
  have := bound b (.inr r)
  unfold span at *
  omega

-- When both extremes are left matches, an independent right match divides the
-- interval. If it coincides with an extreme, the other segment covers it.
theorem split {lo hi i x : Nat} (h : span lo hi i) : span lo x i ∨ span hi x i := by
  unfold span at *
  omega

theorem covered {L R : Nat → Prop} {lo hi i : Nat}
    (a : L lo ∨ R lo) (b : L hi ∨ R hi)
    (l : ∃ x, L x) (r : ∃ x, R x)
    (h : span lo hi i) : onPath L R i := by
  rcases a with al|ar <;> rcases b with bl|br
  · obtain ⟨x,hx⟩ := r
    rcases split (x := x) h with p|p
    · exact ⟨lo,x,al,hx,p⟩
    · exact ⟨hi,x,bl,hx,p⟩
  · exact ⟨lo,hi,al,br,h⟩
  · exact ⟨hi,lo,bl,ar,symmetric h⟩
  · obtain ⟨x,hx⟩ := l
    rcases split (x := x) h with p|p
    · exact ⟨x,lo,hx,ar,symmetric p⟩
    · exact ⟨x,hi,hx,br,symmetric p⟩

theorem missingRight {L R : Nat → Prop} (absent : ∀ b, ¬ R b) (i : Nat) :
    ¬ onPath L R i := by
  rintro ⟨_,b,_,r,_⟩
  exact absent b r

theorem retain {old extra : Nat → Prop} {k : Nat} (h : old k) :
    old k ∨ extra k := Or.inl h

theorem mentionOrderIsInsufficient :
    ∃ a b ta tb : Nat, a < b ∧ span a b a ∧ ta > tb := by
  exact ⟨0,1,2,1,by decide,(endpoints (by decide)).1,by decide⟩

end EventBridges

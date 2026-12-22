-- Membership after a complete read of the requested streams.
namespace DialVotes

inductive Axis where
  | activity | intent | day | walk
  deriving DecidableEq

def delivered (seed standing : Prop) (hit : Axis → Prop) : Prop :=
  seed ∨ standing ∨ ∃ a b, a ≠ b ∧ hit a ∧ hit b

theorem retainsSeeds (s p : Prop) (h : Axis → Prop) (hs : s) :
    delivered s p h := Or.inl hs

theorem standingOutsideActivity (s p : Prop) (h : Axis → Prop) (hp : p) :
    delivered s p h := Or.inr (Or.inl hp)

theorem otherRoute (s p : Prop) (h : Axis → Prop) (hi : h .intent) (hd : h .day) :
    delivered s p h :=
  Or.inr (Or.inr ⟨.intent, .day, by decide, hi, hd⟩)

theorem oneAxisInsufficient (h : Axis → Prop) (a : Axis)
    (only : ∀ b, h b → b = a) : ¬ delivered False False h := by
  rintro (hs | hp | ⟨b, c, ne, hb, hc⟩)
  · exact hs
  · exact hp
  · exact ne ((only b hb).trans (only c hc).symm)

theorem moreHitsPreserve (s p : Prop) (h k : Axis → Prop)
    (more : ∀ a, h a → k a) (x : delivered s p h) : delivered s p k := by
  rcases x with hs | hp | ⟨a, b, ne, ha, hb⟩
  · exact Or.inl hs
  · exact Or.inr (Or.inl hp)
  · exact Or.inr (Or.inr ⟨a, b, ne, more a ha, more b hb⟩)

end DialVotes
#print axioms DialVotes.retainsSeeds
#print axioms DialVotes.standingOutsideActivity
#print axioms DialVotes.otherRoute
#print axioms DialVotes.oneAxisInsufficient
#print axioms DialVotes.moreHitsPreserve

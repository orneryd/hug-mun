import Std
namespace ActorContext

-- Proposals are a separate output. Neither the raw record nor its verified actor changes.
def propose (known same earlier safe : Bool) (distinct : Nat) : Bool :=
  !known && same && earlier && safe && decide (distinct = 1)

theorem exactRule {k s e a n} :
    propose k s e a n = true ↔ k = false ∧ s = true ∧ e = true ∧ a = true ∧ n = 1 := by
  simp [propose, and_assoc]

theorem noOverwrite {s e a n} : propose true s e a n = false := by simp [propose]

theorem otherSpeaker {k e a n} : propose k false e a n = false := by simp [propose]

theorem unavailable {k s a n} : propose k s false a n = false := by simp [propose]

theorem unsafeText {k s e n} : propose k s e false n = false := by simp [propose]

theorem competing {k s e a n} (h : n ≠ 1) : propose k s e a n = false := by
  simp [propose,h]

end ActorContext

namespace ActorContext

def protect (xs : List Nat) (t : Nat) : List Nat :=
  if t ∈ xs then t :: xs.erase t else xs

theorem inventory (xs : List Nat) (t : Nat) : (protect xs t).Perm xs := by
  unfold protect
  split
  · exact (List.perm_cons_erase ‹t ∈ xs›).symm
  · exact List.Perm.refl _

theorem outsider {xs : List Nat} {t : Nat} (h : t ∉ xs) : protect xs t = xs := by
  simp [protect,h]

end ActorContext

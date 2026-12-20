import Intact

namespace AnswerSpans

open Intact

-- Holding domains and route constraints fixed, a decisive subset needs new evidence.
theorem pivotal {W F I : Type} {read : W → F → Prop} {entity : W → I}
    {old subset : F → Prop} {x y z : I}
    (hx : possible read entity old x) (hy : possible read entity old y) (ne : x ≠ y)
    (unique : ∀ i, possible read entity subset i → i = z) :
    ∃ f, subset f ∧ ¬ old f := by
  classical
  apply Classical.byContradiction
  intro h
  have sub : ∀ f, subset f → old f := by
    intro f hf
    exact Classical.byContradiction fun no => h ⟨f, hf, no⟩
  exact ambiguity sub hx hy ne ⟨z, unique⟩

def left (n c w : Nat) := min (n - w) (c - w / 2)

theorem inside (n c w : Nat) (fits : w ≤ n) : left n c w + w ≤ n := by
  unfold left
  omega

theorem width (n c w : Nat) : left n c w + w - left n c w = w := by
  omega

theorem charge (handles a b limit : Nat) (same : a = b)
    (fits : handles + a ≤ limit) : handles + b ≤ limit := by
  omega

end AnswerSpans

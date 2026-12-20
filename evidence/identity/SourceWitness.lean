import Lean

namespace SourceWitness

-- The parser supplies an ordinal only for a bound date with an explicit year.
-- The local test includes the role, scope and lexical checks.
structure Bound where
  ordinal : Option Nat
  key : List Nat
  localOK : Bool
  deriving Lean.FromJson

def delta (x y : Nat) := x - y + (y - x)

def pointer (a b : Bound) : Option Nat := do
  let x ← a.ordinal
  let y ← b.ordinal
  return delta x y

def verified (a b : Bound) : Option Nat :=
  if a.localOK ∧ b.localOK ∧ a.key ≠ b.key then pointer a b else none

theorem evidence {a b : Bound} {v : Nat} (h : verified a b = some v) :
    a.localOK ∧ b.localOK ∧ a.key ≠ b.key ∧ pointer a b = some v := by
  unfold verified at h
  split at h
  · rename_i ok
    exact ⟨ok.1, ok.2.1, ok.2.2, h⟩
  · contradiction

theorem bothDates {a b : Bound} {v : Nat} (h : verified a b = some v) :
    ∃ x y, a.ordinal = some x ∧ b.ordinal = some y ∧ v = delta x y := by
  have hp := (evidence h).2.2.2
  cases ha : a.ordinal <;> cases hb : b.ordinal <;>
    simp [pointer, ha, hb] at hp ⊢
  exact hp.symm

theorem cannotReuse (a b : Bound) (h : a.key = b.key) :
    verified a b = none := by
  simp [verified, h]

theorem symmetric (a b : Bound) : verified a b = verified b a := by
  have ph : pointer a b = pointer b a := by
    cases ha : a.ordinal <;> cases hb : b.ordinal <;>
      simp [pointer, ha, hb, delta, Nat.add_comm]
  simp only [verified, ph]
  have eq : (a.localOK ∧ b.localOK ∧ a.key ≠ b.key) ↔
      (b.localOK ∧ a.localOK ∧ b.key ≠ a.key) :=
    ⟨fun h => ⟨h.2.1, h.1, Ne.symm h.2.2⟩, fun h => ⟨h.2.1, h.1, Ne.symm h.2.2⟩⟩
  simp only [eq]

def movement (word literal : Nat) (unique : Bool) :=
  if unique ∧ word = literal then word else 0

theorem direct {w l : Nat} {u : Bool} (h : movement w l u ≠ 0) :
    u ∧ w = l ∧ l ≠ 0 := by
  unfold movement at h
  split at h
  · rename_i ok
    exact ⟨ok.1, ok.2, ok.2 ▸ h⟩
  · contradiction

end SourceWitness

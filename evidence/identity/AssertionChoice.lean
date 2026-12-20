import Lean
namespace AssertionChoice

-- The bank maps a positive local pick to an assertion and optional civil day.
structure Candidate where
  pick : Nat
  tick : Option Nat
  ok : Bool
  deriving Lean.FromJson

def elapsed (a b : Candidate) : Option Nat :=
  if a.pick ≠ 0 ∧ b.pick ≠ 0 ∧ a.pick ≠ b.pick then do
    let x ← a.tick
    let y ← b.tick
    return x - y + (y - x)
  else none

def checked (a b : Candidate) :=
  if a.ok ∧ b.ok then elapsed a b else none

theorem admitted {a b : Candidate} {n : Nat} (h : checked a b = some n) :
    a.ok ∧ b.ok ∧ elapsed a b = some n := by
  unfold checked at h
  split at h
  · rename_i ok
    exact ⟨ok.1, ok.2, h⟩
  · contradiction

theorem distinct {a b : Candidate} {n : Nat} (h : checked a b = some n) :
    a.pick ≠ 0 ∧ b.pick ≠ 0 ∧ a.pick ≠ b.pick := by
  have k := (admitted h).2.2
  unfold elapsed at k
  split at k
  · assumption
  · contradiction

theorem complete {a b : Candidate} {n : Nat} (h : checked a b = some n) :
    ∃ x y, a.tick = some x ∧ b.tick = some y ∧ n = x - y + (y - x) := by
  have k := (admitted h).2.2
  have d := distinct h
  cases ha : a.tick <;> cases hb : b.tick <;>
    simp [elapsed, d, ha, hb] at k ⊢
  exact k.symm

theorem noReuse (a b : Candidate) (h : a.pick = b.pick) :
    checked a b = none := by
  simp [checked, elapsed, h]

def movement (selected original : Nat) := if selected = original then selected else 0

theorem observed {s o : Nat} (h : movement s o ≠ 0) : s = o ∧ o ≠ 0 := by
  unfold movement at h
  split at h
  · rename_i eq
    exact ⟨eq, eq ▸ h⟩
  · contradiction

end AssertionChoice

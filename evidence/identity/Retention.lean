import Lean
namespace Retention

structure Check where
  original : Nat
  proposed : Nat
  verified : Nat
  deriving Lean.FromJson

def retain (c : Check) : Nat :=
  if c.original = 0 ∨ (c.proposed ≠ 0 ∧ c.proposed = c.verified)
  then c.proposed else c.original

theorem replacement (c : Check) (h : c.original ≠ 0) (changed : retain c ≠ c.original) :
    retain c = c.verified ∧ retain c = c.proposed ∧ c.verified ≠ 0 := by
  unfold retain at *
  split <;> grind

theorem vacancy (c : Check) (h : c.original = 0) : retain c = c.proposed := by
  simp [retain,h]

theorem preserve (c : Check) (h : c.original ≠ 0) (missing : c.verified = 0) :
    retain c = c.original := by
  simp [retain,h,missing]

end Retention

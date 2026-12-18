import Promotion

namespace Tiers
open Lean

structure Request where
  count : Nat
  profile : String
  checked : Bool
  evidence : Promotion.Request
  deriving FromJson

-- checked is scoped to this evidence revision. The scheduler may defer
-- review but can never populate the evidence fields from access counters.
def queue (r : Request) : Bool :=
  r.profile == "review_tier" && 3 ≤ r.count && !r.checked

def eligible (r : Request) : Bool := Promotion.verified r.evidence

def decision (r : Request) := (queue r, eligible r)

theorem noSelfSupport (r : Request) (n : Nat) (p : String) (b : Bool) :
    eligible { r with count := n, profile := p, checked := b } = eligible r := rfl

theorem reviewOnlyOnce (r : Request) : queue {r with checked := true} = false := by
  simp [queue]

theorem threshold {r : Request} (h : queue r) :
    3 ≤ r.count ∧ r.profile = "review_tier" := by
  simp [queue] at h
  grind

theorem twoSources {r : Request} (h : eligible r) :
    r.evidence.pair.before.source ≠ r.evidence.pair.after.source := by
  have h' := (Promotion.needsReports (Promotion.needsAuthority h).1).1
  exact (Promotion.sources h').2.2.1

theorem cannotOverrideConflict {r : Request} {c : Promotion.Claim}
    (m : c ∈ r.evidence.conflicts) (active : Promotion.live c r.evidence.pair.known)
    (bad : c.value ≠ r.evidence.left.value) : eligible r = false := by
  cases e : eligible r with
  | false => rfl
  | true => exact False.elim (bad (Promotion.noConflict e m active).1)

end Tiers

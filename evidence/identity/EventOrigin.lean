import Lean
open Lean
namespace EventOrigin

-- A relay may share an earlier report's root. This is not witness validation.
structure Link where
  uid : Nat
  root : Nat
  received : Nat
  cited : Nat
  retained : Bool
  named : Bool
  deriving FromJson

def origin (r : Link) : Nat :=
  if r.retained ∧ r.named ∧ r.root > 0 ∧ r.cited < r.received then r.root else r.uid

theorem onlyEarlier (r : Link) (h : origin r ≠ r.uid) :
    r.retained ∧ r.named ∧ r.root > 0 ∧ r.cited < r.received := by
  unfold origin at h
  split at h <;> simp_all

theorem relayAddsNoOrigin (r : Link) (seen : List Nat)
    (prior : r.root ∈ seen) (relay : origin r ≠ r.uid) (k : Nat) :
    k ∈ origin r :: seen ↔ k ∈ seen := by
  have eq : origin r = r.root := if_pos (onlyEarlier r relay)
  rw [eq, List.mem_cons]
  constructor
  · rintro (h|h)
    · exact h.symm ▸ prior
    · exact h
  · exact Or.inr

end EventOrigin

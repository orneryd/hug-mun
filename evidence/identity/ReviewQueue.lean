namespace ReviewQueue

-- A serialized publisher, immutable old versions, and no revision ID reuse.
-- Gate stands for the independent policy and constrained write together.
structure Version where
  number : Nat
  state : Nat → Nat

structure Request where
  base : Nat
  lo : Nat
  hi : Nat
  value : Nat
  approval : Bool
  gate : Bool

def publish (v : Version) (r : Request) : Version :=
  if r.base = v.number ∧ r.approval = true ∧ r.gate = true ∧ r.lo < r.hi then
    ⟨v.number + 1, fun t => if r.lo ≤ t ∧ t < r.hi then r.value else v.state t⟩
  else v

theorem stale (v : Version) (r : Request) (h : r.base ≠ v.number) :
    publish v r = v := by
  simp [publish,h]

theorem noOverride (v : Version) (r : Request) (h : r.gate = false) :
    publish v r = v := by
  simp [publish,h]

theorem outside (v : Version) (r : Request) (t : Nat) (h : t < r.lo ∨ r.hi ≤ t) :
    (publish v r).state t = v.state t := by
  unfold publish
  split
  · exact if_neg (by omega)
  · rfl

theorem inside (v : Version) (r : Request) (t : Nat)
    (h : (publish v r).number ≠ v.number) (lo : r.lo ≤ t) (hi : t < r.hi) :
    (publish v r).state t = r.value := by
  unfold publish at *
  split at h <;> simp_all

theorem retry (v : Version) (r : Request) :
    publish (publish v r) r = publish v r := by
  by_cases h : r.base = v.number ∧ r.approval = true ∧ r.gate = true ∧ r.lo < r.hi
  · apply stale
    simp [publish,h]
  · simp [publish,h]

theorem competingApproval (v : Version) (first delayed : Request)
    (same : delayed.base = v.number)
    (changed : (publish v first).number ≠ v.number) :
    publish (publish v first) delayed = publish v first :=
  stale _ _ (by rw [same]; exact Ne.symm changed)

-- The visible revision chain is newest first. Each entry is immutable.
def asOf (cut : Nat) : List (Nat × Version) → Option Version
  | [] => none
  | (received, v) :: past => if received ≤ cut then some v else asOf cut past

theorem beforeReceipt (cut received : Nat) (v : Version) (past : List (Nat × Version))
    (earlier : cut < received) :
    asOf cut ((received,v) :: past) = asOf cut past := by
  simp [asOf, Nat.not_le.mpr earlier]

theorem atReceipt (received : Nat) (v : Version) (past : List (Nat × Version)) :
    asOf received ((received,v) :: past) = some v := by
  simp [asOf]

end ReviewQueue

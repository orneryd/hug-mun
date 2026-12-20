namespace ConstraintIngest

structure Interval where
  lo : Nat
  hi : Nat

def apart (a b : Interval) : Prop := a.hi ≤ b.lo ∨ b.hi ≤ a.lo

theorem adjacent (a b : Interval) (touch : a.hi = b.lo) : apart a b :=
  Or.inl (Nat.le_of_eq touch)

theorem noSharedInstant {a b : Interval} (separate : apart a b)
    {t : Nat} (ha : a.lo ≤ t ∧ t < a.hi) (hb : b.lo ≤ t ∧ t < b.hi) : False := by
  unfold apart at separate
  omega

structure Claim where
  refId : Nat
  time : Interval
  value : Nat

def accepts (old proposed : Claim) (authorized vote : Bool) : Prop :=
  vote = true ∧ authorized = true ∧ old.refId = proposed.refId ∧
    old.time.lo = proposed.time.lo ∧ old.time.hi = proposed.time.hi ∧
    old.value ≠ proposed.value

theorem modelAloneInsufficient (old proposed : Claim) (vote : Bool) :
    ¬ accepts old proposed false vote := by
  intro h
  cases h.2.1

theorem preservesNeighbors {old proposed : Claim} {authorized vote : Bool}
    (gate : accepts old proposed authorized vote) (neighbor : Interval)
    (prior : apart old.time neighbor) : apart proposed.time neighbor := by
  obtain ⟨_, _, _, lo, hi, _⟩ := gate
  unfold apart at *
  rw [← lo, ← hi]
  exact prior

-- The candidate is a distinct relationship, even for a repeated value.
theorem secondPointer {I : Type} (visible : I → Prop)
    (atMostOne : ∀ i j, visible i → visible j → i = j)
    {a b : I} (ha : visible a) (different : a ≠ b) : ¬ visible b :=
  fun hb => different (atMostOne a b ha hb)

end ConstraintIngest

namespace SpeakerPaths

-- Pages count completed deliveries. Capping a cursor cannot add evidence.
def shown (depth budget cap : Nat) : Prop := depth ≤ min budget cap

theorem withinBudget {depth budget cap : Nat} (h : shown depth budget cap) :
    depth ≤ budget := Nat.le_trans h (Nat.min_le_left _ _)

theorem sharedPrefix {depth budget cap : Nat} (h : budget ≤ cap) :
    shown depth budget cap ↔ depth ≤ budget := by
  simp [shown, Nat.min_eq_left h]

-- Release every endpoint at the last required page, including buffered pages.
theorem atomic {left right budget cap : Nat} :
    shown (max left right) budget cap ↔
      shown left budget cap ∧ shown right budget cap := by
  unfold shown
  omega

theorem noDiscard {α : Type} {xs ys : List α} (perm : xs.Perm ys) (x : α) :
    x ∈ xs ↔ x ∈ ys := perm.mem_iff

-- A strict receipt chain need not order occurrences, even if neither report
-- predates its event. Here the later receipt describes an earlier occurrence.
theorem receiptOnly {a b c : Nat} (ab : a < b) (bc : b < c) : a < c :=
  Nat.lt_trans ab bc

theorem reversedEvents (a b : Nat) (_h : a < b) (ha : 0 < a) :
    ∃ x y : Nat, x ≤ a ∧ y ≤ b ∧ y < x :=
  ⟨a, 0, Nat.le_refl _, Nat.zero_le _, ha⟩

end SpeakerPaths

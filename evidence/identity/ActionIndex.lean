import MeasurePaths

namespace ActionIndex

open MeasurePaths

-- The anchor is a statement ID, not a declaration of event identity.
def visibleAt (links : List Link) (seed cut : Nat) (item : Link) : Prop :=
  item ∈ links ∧ eligible seed cut item

theorem extend (xs ys : List Link) (seed cut : Nat) (item : Link)
    (h : visibleAt xs seed cut item) : visibleAt (xs ++ ys) seed cut item :=
  ⟨List.mem_append_left _ h.1, h.2⟩

theorem availableButAmbiguous (xs : List Link) (seed cut : Nat) (a b : Link)
    (x : visibleAt xs seed cut a) (y : visibleAt xs seed cut b)
    (different : a.b ≠ b.b) :
    ¬ unique xs seed cut a ∧ ¬ unique xs seed cut b := by
  constructor
  · intro u
    exact different (congrArg Link.b (u.2.2 b y.1 y.2))
  · intro u
    exact different (congrArg Link.b (u.2.2 a x.1 x.2).symm)

theorem laterReport (xs : List Link) (seed cut : Nat) (item : Link)
    (future : cut < item.start) : ¬ visibleAt xs seed cut item :=
  fun h => Nat.not_le.mpr future h.2.2.1

-- A cap on new destinations and two independent size limits.
structure Window where
  chars : Nat
  displaced : Nat
  used : Nat

def accept (w : Window) (cost credit cap : Nat) : Window :=
  if w.used < 3 ∧ credit ≤ w.chars ∧ w.displaced + credit ≤ 2048 ∧
      w.chars - credit + cost ≤ cap then
    ⟨w.chars - credit + cost, w.displaced + credit, w.used + 1⟩
  else w

def valid (w : Window) (cap : Nat) : Prop :=
  w.chars ≤ cap ∧ w.displaced ≤ 2048 ∧ w.used ≤ 3

theorem bounds (w : Window) (cost credit cap : Nat) (h : valid w cap) :
    valid (accept w cost credit cap) cap := by
  unfold accept
  split
  · simp only [valid]
    omega
  · exact h

theorem atomicSkip (w : Window) (cost credit cap : Nat)
    (tooLarge : cap < w.chars - credit + cost) :
    accept w cost credit cap = w := by
  unfold accept
  split <;> first | rfl | omega

-- Two eligible full statements do not both fit in a one-statement budget.
theorem orderMatters :
    ∃ a b cap : Nat, a ≠ b ∧
    (accept (accept ⟨0,0,0⟩ a 0 cap) b 0 cap).chars = a ∧
    (accept (accept ⟨0,0,0⟩ b 0 cap) a 0 cap).chars = b := by
  exact ⟨3,4,5,by decide⟩

end ActionIndex

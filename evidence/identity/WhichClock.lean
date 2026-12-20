namespace WhichClock

-- For any feasible placement, bounds on a minus b justify strict order
-- or equality of ticks. A tick is not a unique occurrence identifier.
theorem before (a b high : Int) (bound : a - b ≤ high) (h : high < 0) :
    a < b := by omega

theorem after (a b low : Int) (bound : low ≤ a - b) (h : 0 < low) :
    b < a := by omega

theorem sameTick (a b : Int) (lo : 0 ≤ a - b) (hi : a - b ≤ 0) :
    a = b := by omega

-- This needs attained extrema. Loose bounds alone cannot establish ambiguity.
theorem undecided (d : Bool → Int) (a : d false < 0) (b : 0 ≤ d true) :
    ¬ ∃ p : Prop, ∀ w, (d w < 0 ↔ p) := by
  rintro ⟨p, stable⟩
  exact (Int.not_lt.mpr b) ((stable true).mpr ((stable false).mp a))

-- A common shift preserves the joint order even when separate ranges overlap.
theorem jointOnly (shift : Bool → Int) (wide : shift false + 1 ≤ shift true) :
    (∀ w, shift w < shift w + 1) ∧ ¬ (∀ v w, shift v < shift w + 1) := by
  constructor
  · intro w
    omega
  · intro mixed
    exact (Int.not_lt.mpr wide) (mixed true false)

-- Times can be fixed even though a vehicle changes across alternatives.
theorem distinctQuestions :
    ∃ (t : Bool → Nat) (car : Bool → Bool),
      (∀ w, t w < 12) ∧ car false ≠ car true := by
  exact ⟨fun _ => 10, id, fun _ => (by decide : (10 : Nat) < 12), by decide⟩

-- Reading a subset suffices exactly when it distinguishes every pair
-- of histories that would yield different answers.
theorem separates {H F V R : Type} (see : H → F → V) (answer : H → R)
    (ask : F → Prop) :
    (∀ a b, (∀ f, ask f → see a f = see b f) → answer a = answer b) ↔
    (∀ a b, answer a ≠ answer b → ¬ (∀ f, ask f → see a f = see b f)) := by
  constructor
  · intro h a b diff same
    exact diff (h a b same)
  · intro h a b same
    exact Classical.byContradiction (fun diff => h a b diff same)

end WhichClock

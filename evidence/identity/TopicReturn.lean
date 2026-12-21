namespace TopicReturn

-- A mention edge runs from a newer position to an earlier one.
def Link (atTurn parent : Nat) (terms : Nat → Nat → Prop) : Prop :=
  parent < atTurn ∧ ∃ w, terms parent w ∧ terms atTurn w

theorem noRoundTrip (a b : Nat) (t : Nat → Nat → Prop)
    (h : Link a b t) : ¬ Link b a t := by
  intro reverse
  exact Nat.lt_asymm h.1 reverse.1

theorem twoHopsEarlier (a b c : Nat) (t : Nat → Nat → Prop)
    (ab : Link a b t) (bc : Link b c t) : c < a :=
  Nat.lt_trans bc.1 ab.1

-- A history maps each observation to an entity. Soundness is conditional
-- on the histories considered, never inferred from being on the same topic.
abbrev History := Nat → Nat
def confirmed (valid : History → Prop) (a b : Nat) : Prop :=
  (∃ w, valid w) ∧ ∀ w, valid w → w a = w b

theorem noEmptyApproval (a b : Nat) :
    ¬ confirmed (fun _ => False) a b := by
  rintro ⟨⟨_, impossible⟩, _⟩
  exact impossible

theorem agreementWithinModel (valid : History → Prop) (a b : Nat)
    (proof : confirmed valid a b) (actual : History) (compatible : valid actual) :
    actual a = actual b := proof.2 actual compatible

theorem disagreementBlocks (valid : History → Prop) (a b : Nat)
    (w : History) (ok : valid w) (different : w a ≠ w b) :
    ¬ confirmed valid a b := fun h => different (h.2 w ok)

theorem choosingWithinEligible (valid : History → Prop) (a : Nat) (pool : List Nat)
    (gated : ∀ b ∈ pool, confirmed valid a b) (chosen : Nat) (inside : chosen ∈ pool)
    (actual : History) (compatible : valid actual) :
    actual a = actual chosen := (gated chosen inside).2 actual compatible

end TopicReturn

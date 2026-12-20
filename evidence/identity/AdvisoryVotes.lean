/- A matching report casts a vote only when its subject was independently assigned.
   Withdrawal here deletes a vote. Recomputing the identities is a different operation. -/
namespace AdvisoryVotes
variable {R I : Type}

def Lead (vote : R → I → Prop) (candidate : I) : Prop :=
  (∃ r, vote r candidate) ∧ ∀ r other, vote r other → other = candidate

def Stable (vote : R → I → Prop) (candidate : I) : Prop :=
  (∃ a b, a ≠ b ∧ vote a candidate ∧ vote b candidate) ∧
  ∀ r other, vote r other → other = candidate

def dropReport (vote : R → I → Prop) (removed : R) (r : R) (v : I) : Prop :=
  r ≠ removed ∧ vote r v

variable {vote : R → I → Prop} {x y : I}

theorem stable_leads (s : Stable vote x) : Lead vote x := by
  obtain ⟨⟨a, _, _, ha, _⟩, u⟩ := s
  exact ⟨⟨a, ha⟩, u⟩

theorem single_withdrawal (s : Stable vote x) (r : R) :
    Lead (dropReport vote r) x := by
  obtain ⟨⟨a, b, ne, ha, hb⟩, u⟩ := s
  refine ⟨?_, fun i v h => u i v h.2⟩
  by_cases h : a = r
  · exact ⟨b, fun e => ne (h.trans e.symm), hb⟩
  · exact ⟨a, h, ha⟩

theorem enough_votes (lead : Lead vote x)
    (safe : ∀ r, Lead (dropReport vote r) x) : Stable vote x := by
  obtain ⟨⟨a, ha⟩, u⟩ := lead
  obtain ⟨b, ne, hb⟩ := (safe a).1
  exact ⟨⟨a, b, Ne.symm ne, ha, hb⟩, u⟩

theorem disagreement_blocks {a b : R} (hx : vote a x) (hy : vote b y)
    (ne : x ≠ y) : ¬ ∃ z, Lead vote z := by
  rintro ⟨z, _, u⟩
  exact ne ((u a x hx).trans (u b y hy).symm)

theorem unanimous_can_be_wrong :
    ∃ vote : Bool → Bool → Prop, ∃ truth guess : Bool, Stable vote guess ∧ truth ≠ guess := by
  exact ⟨fun _ v => v = true, false, true, ⟨⟨false, true, by decide, rfl, rfl⟩,
    fun _ _ h => h⟩, by decide⟩
end AdvisoryVotes

namespace EventDelivery

structure Span where
  source : Nat
  lo : Nat
  hi : Nat

def Contains (quote field : Span) :=
  quote.source = field.source ∧ quote.lo ≤ field.lo ∧
  field.lo < field.hi ∧ field.hi ≤ quote.hi

structure Offer where
  quote : Span
  fields : List Span
  challenged : Bool
  fullBytes : Nat
  sentBytes : Nat

def Eligible (r : Offer) :=
  r.fields ≠ [] ∧ r.challenged = false ∧ r.sentBytes < r.fullBytes ∧
  ∀ f ∈ r.fields, Contains r.quote f

theorem visible {r : Offer} {f} (h : Eligible r) (m : f ∈ r.fields) :
    Contains r.quote f := h.2.2.2 f m

theorem differentSource {a b : Span} (h : a.source ≠ b.source) :
    ¬ Contains a b := fun same => h same.1

theorem challengedFull {r : Offer} (h : r.challenged = true) :
    ¬ Eligible r := by
  intro eligible
  have h' := eligible.2.1
  simp [h] at h'

theorem emptyFull {r : Offer} (h : r.fields = []) :
    ¬ Eligible r := fun e => e.1 h

theorem extend {a b c : Span} (h : Contains a b)
    (src : c.source = a.source) (l : c.lo ≤ a.lo) (r : a.hi ≤ c.hi) :
    Contains c b :=
  ⟨src.trans h.1, Nat.le_trans l h.2.1, h.2.2.1, Nat.le_trans h.2.2.2 r⟩

theorem originalFits (rows : List Offer)
    (ok : ∀ r ∈ rows, Eligible r ∨ r.sentBytes = r.fullBytes) :
    (rows.map Offer.sentBytes).sum ≤ (rows.map Offer.fullBytes).sum := by
  induction rows with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    have head : r.sentBytes ≤ r.fullBytes := by
      rcases ok r (List.mem_cons_self ..) with h | e
      · exact Nat.le_of_lt h.2.2.1
      · exact Nat.le_of_eq e
    have tail := ih (fun x m => ok x (List.mem_cons_of_mem _ m))
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add head tail

theorem pointerInsufficient :
    ∃ q f : Span, q.source = f.source ∧ ¬ Contains q f := by
  refine ⟨⟨1,0,3⟩, ⟨1,4,6⟩, rfl, ?_⟩
  simp [Contains]

end EventDelivery

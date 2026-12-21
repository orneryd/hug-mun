namespace ReplyDelta

def novel (query parent reply : Nat → Prop) (term : Nat) :=
  query term ∧ reply term ∧ ¬ parent term

def repeated (query parent reply : Nat → Prop) (term : Nat) :=
  query term ∧ reply term ∧ parent term

theorem disjoint {q p r t} (h : novel q p r t) :
    ¬ repeated q p r t := fun h' => h.2.2 h'.2.2

theorem partition {q p r : Nat → Prop} {t} (hq : q t) (hr : r t) :
    novel q p r t ∨ repeated q p r t := by
  by_cases h : p t
  · exact Or.inr ⟨hq, hr, h⟩
  · exact Or.inl ⟨hq, hr, h⟩

theorem smallerParent {q p r : Nat → Prop} {t} (h : novel q p r t)
    {small : Nat → Prop} (sub : ∀ x, small x → p x) :
    novel q small r t := ⟨h.1, h.2.1, fun a => h.2.2 (sub t a)⟩

theorem fromSpan {q p r span : Nat → Prop} {t} (h : novel q p span t)
    (sub : ∀ x, span x → r x) : novel q p r t :=
  ⟨h.1, sub t h.2.1, h.2.2⟩

-- Each member of the ordered list is the fee for a whole message.
def charge : List Nat → Nat → Nat
  | [], _ => 0
  | x :: xs, room =>
    if x ≤ room then x + charge xs (room - x) else charge xs room

theorem withinBudget (fees : List Nat) (room : Nat) :
    charge fees room ≤ room := by
  induction fees generalizing room with
  | nil => exact Nat.zero_le _
  | cons x xs ih =>
    simp only [charge]
    split
    · have h := ih (room - x)
      omega
    · exact ih room

theorem preservesFirst {first more : Nat → Prop} {k} (h : first k) :
    first k ∨ more k := Or.inl h

theorem exclusion {limit : Nat} {fee : Nat → Nat} {k}
    (large : limit < fee k) (pages : Nat → Nat → Prop)
    (bounded : ∀ i x, pages i x → fee x ≤ limit) :
    ¬ ∃ i, pages i k := by
  rintro ⟨i, h⟩
  exact Nat.not_le.mpr large (bounded i k h)

end ReplyDelta

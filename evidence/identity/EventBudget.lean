namespace EventBudget

-- Allocation is append-only. Price includes the next source handle.
structure Item where
  report : Nat
  position : Nat
  price : Nat

def spend (items : List Item) := (items.map Item.price).sum

def take (items : List Item) (x : Item) (limit : Nat) : List Item :=
  if spend items + x.price ≤ limit then items ++ [x] else items

theorem retained (items : List Item) (x : Item) (limit : Nat) :
    items.Sublist (take items x limit) := by
  unfold take
  split
  · exact List.sublist_append_left _ _
  · exact List.Sublist.refl _

theorem bounded (items : List Item) (x : Item) (limit : Nat) (ok : spend items ≤ limit) :
    spend (take items x limit) ≤ limit := by
  unfold take
  split
  · rename_i fits
    simpa [spend] using fits
  · exact ok

theorem wholeRun (offers items : List Item) (limit : Nat) (ok : spend items ≤ limit) :
    let result := offers.foldl (fun xs x => take xs x limit) items
    items.Sublist result ∧ spend result ≤ limit := by
  induction offers generalizing items with
  | nil => exact ⟨List.Sublist.refl _,ok⟩
  | cons x xs ih =>
    obtain ⟨keep, fits⟩ := ih _ (bounded items x limit ok)
    exact ⟨(retained items x limit).trans keep, fits⟩

-- With n additional reports to consider, this cap preserves their equal shares.
theorem share (available price n : Nat) (fits : price ≤ available / (n+1)) :
    price + n * (available / (n+1)) ≤ available := by
  have h := Nat.mul_div_le available (n+1)
  rw [Nat.add_mul,Nat.one_mul] at h
  omega

-- A sequence witness is a strictly increasing list of supported turn numbers.
def witness (visible : Nat → Prop) (xs : List Nat) : Prop :=
  xs.Pairwise (· < ·) ∧ ∀ t ∈ xs, visible t

theorem noReuse {visible : Nat → Prop} {xs : List Nat} (h : witness visible xs) :
    xs.Nodup :=
  h.1.imp (fun lt => Nat.ne_of_lt lt)

theorem expanded {small large : Nat → Prop} {xs : List Nat}
    (more : ∀ t, small t → large t) (h : witness small xs) : witness large xs :=
  ⟨h.1, fun t member => more t (h.2 t member)⟩

end EventBudget

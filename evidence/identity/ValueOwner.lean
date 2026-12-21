namespace ValueOwner

structure Evidence where
  source : Nat
  owner : Nat
  value : Nat
  qualified : Prop

def Eligible (owner : Nat) (x : Evidence) := owner = x.owner ∧ ¬ x.qualified

def Located (cut left right : Nat) := right ≤ cut ∨ cut ≤ left

variable {x y : Evidence} {q cut left right : Nat}

theorem excludesOther (h : Eligible q x) (d : x.owner ≠ y.owner) :
    ¬ Eligible q y := fun e => d (h.1.symm.trans e.1)

theorem qualified (flag : x.qualified) : ¬ Eligible q x :=
  fun h => h.2 flag

theorem crossing (a : left < cut) (b : cut < right) : ¬ Located cut left right := by
  rintro (h | h)
  · exact (Nat.not_le_of_lt b) h
  · exact (Nat.not_le_of_lt a) h

-- Address identity cannot be replaced by equality of values.
theorem repeated :
    ∃ a b : Evidence, a.value = b.value ∧ a.source ≠ b.source ∧
      Eligible a.owner a ∧ ¬ Eligible a.owner b := by
  exact ⟨⟨0,0,4,False⟩, ⟨1,1,4,False⟩, rfl, Nat.zero_ne_one,
    ⟨rfl, fun h => h⟩, fun h => Nat.zero_ne_one h.1⟩

def revisit (keep : Nat → Bool) (xs : List Nat) :=
  xs.filter keep ++ xs.filter (fun i => !(keep i))

theorem keepsAddresses (f : Nat → Bool) (xs : List Nat) (i : Nat) :
    i ∈ revisit f xs ↔ i ∈ xs := by
  cases h : f i <;> simp [revisit, h]

theorem preservesCount (f : Nat → Bool) (xs : List Nat) :
    (revisit f xs).length = xs.length := by
  unfold revisit
  rw [List.length_append]
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    cases h : f a <;> simp [h,List.filter] <;> omega

theorem fixedPrefix (first tail : List Nat) (x : Nat) (h : x ∈ first) :
    x ∈ first ++ tail := List.mem_append_left _ h

theorem addressable (xs : List Nat) (i : Nat) (h : i ∈ xs) :
    ∃ front back : List Nat, xs = front ++ i :: back := List.append_of_mem h

end ValueOwner

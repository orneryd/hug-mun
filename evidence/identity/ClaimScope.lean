namespace ClaimScope

abbrev Entry := (String × Bool) × Nat

def allowed (target : String) (x : Entry) : Bool :=
  target != "" && x.1.1 == target && !x.1.2

def choose (t : String) (xs : List Entry) (multi : Bool) : Option Entry :=
  if multi || xs.length == 1 then
    match xs.filter (allowed t) with
    | [x] => some x
    | _ => none
  else none

variable {t : String} {xs : List Entry} {m : Bool} {x : Entry}

theorem singleton (h : choose t xs m = some x) : xs.filter (allowed t) = [x] := by
  unfold choose at h
  split at h
  · split at h
    · rename_i y eq
      cases h
      exact eq
    · contradiction
  · contradiction

theorem fromSource (h : choose t xs m = some x) : x ∈ xs ∧ allowed t x = true := by
  apply List.mem_filter.mp
  rw [singleton h]
  exact .head _

theorem sameRole (h : choose t xs m = some x) : x.1.1 = t := by
  have h' := (fromSource h).2
  simp [allowed] at h'
  exact h'.1.2

theorem unblocked (h : choose t xs m = some x) : x.1.2 = false := by
  have h' := (fromSource h).2
  simp [allowed] at h'
  exact h'.2

theorem soleEligible (h : choose t xs m = some x) {y : Entry} (hy : y ∈ xs)
    (ha : allowed t y = true) : y = x := by
  have p : y ∈ xs.filter (allowed t) := List.mem_filter.mpr ⟨hy,ha⟩
  rw [singleton h] at p
  exact List.mem_singleton.mp p

theorem ambiguous {y : Entry} (hx : x ∈ xs) (hy : y ∈ xs) (hd : x ≠ y)
    (ax : allowed t x = true) (ay : allowed t y = true) : choose t xs m = none := by
  cases h : choose t xs m with
  | none => rfl
  | some v => exact False.elim (hd ((soleEligible h hx ax).trans (soleEligible h hy ay).symm))

theorem cannotSupplyOccurrence (h : choose "O" xs m = some x) : x.1.1 ≠ "D" ∧ x.1.1 ≠ "S" ∧ x.1.1 ≠ "B" := by
  rw [sameRole h]
  decide

end ClaimScope

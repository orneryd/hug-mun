namespace DateLinks

abbrev Entry := Nat × Nat

def top (xs : List Entry) (x : Entry) : Bool :=
  decide (0 < x.1) && xs.all (fun y => y.2 == x.2 || decide (y.1 < x.1))

def pick (xs : List Entry) : Option Entry :=
  match xs.filter (top xs) with
  | [x] => some x
  | _ => none

def checked (picked sameRole risk : Bool) := picked && sameRole && !risk

def pair (a b i j : Nat) (split : Bool) : Bool :=
  a != 0 && b != 0 && i != 0 && j != 0 && (a != b || (split && i != j))

variable {xs : List Entry} {x y : Entry}

theorem selected (h : pick xs = some x) : x ∈ xs ∧ top xs x = true := by
  apply List.mem_filter.mp
  unfold pick at h
  split at h
  · rename_i v eq
    cases h
    rw [eq]
    exact .head _
  · contradiction

theorem positive (h : pick xs = some x) : 0 < x.1 := by
  have v := (selected h).2
  simp [top] at v
  exact v.1

theorem beatsOther (h : pick xs = some x) (m : y ∈ xs) (d : y.2 ≠ x.2) :
    y.1 < x.1 := by
  have v := (selected h).2
  simp [top] at v
  exact (v.2 y.1 y.2 m).resolve_left d

theorem tiedCannotWin (m : y ∈ xs) (d : y.2 ≠ x.2) (eq : y.1 = x.1) :
    pick xs ≠ some x := by
  intro h
  exact (Nat.ne_of_lt (beatsOther h m d)) eq

theorem roleAndRisk (p k r : Bool) (h : checked p k r = true) :
    p = true ∧ k = true ∧ r = false := by
  simpa [checked, and_assoc] using h

theorem distinctLinks (a i j : Nat) (s : Bool) (h : pair a a i j s = true) :
    s = true ∧ i ≠ j := by
  simp [pair] at h
  exact h.2

theorem noReuse (a i : Nat) (s : Bool) : pair a a i i s = false := by
  simp [pair]

theorem present (a b i j : Nat) (s : Bool) (h : pair a b i j s = true) :
    a ≠ 0 ∧ b ≠ 0 ∧ i ≠ 0 ∧ j ≠ 0 := by
  simp [pair] at h
  exact ⟨h.1.1.1.1,h.1.1.1.2,h.1.1.2,h.1.2⟩


abbrev Handles := List Nat

def resolve (prior : Handles) (keep conflict : Bool) (common : List Handles) (allow : Bool) : Handles :=
  if keep then prior else
    match common with
    | [v] => if allow then v else if conflict then [0,0,0,0] else prior
    | _ => if conflict then [0,0,0,0] else prior

theorem preserve (p : Handles) (c : Bool) (xs : List Handles) (a : Bool) :
    resolve p true c xs a = p := by simp [resolve]

theorem veto (p : Handles) (xs : List Handles) :
    resolve p false true xs false = [0,0,0,0] := by
  simp only [resolve, Bool.false_eq_true, if_false]
  split <;> simp

theorem replacement {p : Handles} {k c a : Bool} {xs : List Handles}
    (h : resolve p k c xs a ≠ p) (nz : resolve p k c xs a ≠ [0,0,0,0]) :
    a = true ∧ xs = [resolve p k c xs a] := by
  unfold resolve at *
  split
  · simp_all
  · split
    · split <;> simp_all <;> split at h <;> simp_all
    · split <;> simp_all

def retained (xs : List Handles) : List Handles := xs.eraseDups.take 2

theorem budget (xs : List Handles) : (retained xs).length ≤ 2 := by
  simp [retained]
  omega

end DateLinks

namespace FieldFollow

-- Display addresses are exchange positions within one immutable history.
theorem preserved {x : Nat} {first more : List Nat} (h : x ∈ first) :
    x ∈ first ++ more := List.mem_append_left _ h

theorem budget {first more : List Nat} {cap : Nat} (h : more.length ≤ cap) :
    (first ++ more).length ≤ first.length + cap := by
  rw [List.length_append]
  exact Nat.add_le_add_left h _

theorem noDuplicate {first more : List Nat}
    (a : first.Nodup) (b : more.Nodup)
    (disjoint : ∀ x ∈ first, x ∉ more) : (first ++ more).Nodup := by
  induction first with
  | nil => exact b
  | cons x xs ih =>
    have h := List.nodup_cons.mp a
    apply List.nodup_cons.mpr
    refine ⟨?_, ih h.2 (fun y hy => disjoint y (by simp [hy]))⟩
    intro hx
    exact (List.mem_append.mp hx).elim h.1 (disjoint x (by simp))

theorem noNewFull {n equal asked : Nat} (partialRead : equal < n)
    (limit : asked ≤ max equal (3*n/4)) : asked < n := by omega

-- Each state counts what has actually been returned. A rejected byte cost
-- consumes no display slot. A permitted read consumes exactly one.
structure Usage where
  items : Nat
  bytes : Nat

def Fits (u cap : Usage) := u.items ≤ cap.items ∧ u.bytes ≤ cap.bytes

def take (u cap : Usage) (cost : Nat) : Usage :=
  if u.items < cap.items ∧ u.bytes + cost ≤ cap.bytes
  then ⟨u.items+1,u.bytes+cost⟩ else u

theorem keepsCap (u cap : Usage) (c : Nat) (h : Fits u cap) : Fits (take u cap c) cap := by
  unfold take
  split
  · next ok => exact ⟨ok.1,ok.2⟩
  · exact h

theorem skip (u cap : Usage) (c : Nat) (h : cap.bytes < u.bytes+c) :
    take u cap c = u := by
  unfold take
  split
  · next ok => exact False.elim ((Nat.not_le_of_lt h) ok.2)
  · rfl

theorem charged (u cap : Usage) (c : Nat) (s : u.items < cap.items)
    (b : u.bytes + c ≤ cap.bytes) : (take u cap c).items = u.items+1 := by
  unfold take
  rw [if_pos ⟨s,b⟩]

theorem batch (u cap : Usage) (costs : List Nat) (h : Fits u cap) :
    Fits (costs.foldl (fun acc c => take acc cap c) u) cap := by
  induction costs generalizing u with
  | nil => exact h
  | cons c cs ih => exact ih _ (keepsCap u cap c h)

end FieldFollow

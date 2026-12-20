namespace ActionDials

/-- The stream puts protected messages before the interleaved action searches.
Seen messages do not consume another slot. -/
def collect (seen : List Nat) (limit : Nat) : List Nat → List Nat
  | [] => []
  | x :: xs =>
    if x ∈ seen then collect seen limit xs
    else match limit with
    | 0 => []
    | n + 1 => x :: collect (x :: seen) n xs

theorem step (x n : Nat) (seen xs : List Nat) :
    collect seen n (x :: xs) =
      if x ∈ seen then collect seen n xs
      else match n with
      | 0 => []
      | k + 1 => x :: collect (x :: seen) k xs := by
  rw [collect.eq_def]

theorem budget (stream seen : List Nat) (n : Nat) :
    (collect seen n stream).length ≤ n := by
  induction stream generalizing seen n with
  | nil => simp [collect]
  | cons x xs ih =>
    rw [step]
    split
    · exact ih _ _
    · cases n with
      | zero => simp
      | succ n => exact Nat.succ_le_succ (ih _ _)

theorem origin (stream seen : List Nat) (n v : Nat)
    (h : v ∈ collect seen n stream) : v ∈ stream ∧ v ∉ seen := by
  induction stream generalizing seen n with
  | nil => simp [collect] at h
  | cons x xs ih =>
    rw [step] at h
    split at h
    · obtain ⟨a,b⟩ := ih _ _ h
      exact ⟨List.mem_cons_of_mem _ a,b⟩
    · cases n with
      | zero => simp at h
      | succ n =>
        simp only [List.mem_cons] at h
        rcases h with rfl | hv
        · exact ⟨by simp,by assumption⟩
        · obtain ⟨a,b⟩ := ih (x :: seen) n hv
          exact ⟨List.mem_cons_of_mem _ a, fun k => b (List.mem_cons_of_mem _ k)⟩

theorem unique (stream seen : List Nat) (n : Nat) :
    (collect seen n stream).Nodup := by
  induction stream generalizing seen n with
  | nil => simp [collect]
  | cons x xs ih =>
    rw [step]
    split
    · exact ih _ _
    · cases n with
      | zero => simp
      | succ n =>
        exact List.nodup_cons.mpr ⟨fun h => (origin xs (x::seen) n x h).2 (by simp),ih _ _⟩

theorem first (x n : Nat) (xs : List Nat) :
    (collect [] (n + 1) (x :: xs)).head? = some x := by
  simp [collect]

end ActionDials

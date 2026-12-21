namespace EventRoutes

-- One immutable snapshot. A price covers the record, excluding dynamic status.
structure Row where
  id : Nat
  bytes : Nat

def pack : Nat → List Row → List Row
  | _, [] => []
  | budget, r :: rs =>
    if r.bytes ≤ budget then r :: pack (budget - r.bytes) rs
    else pack budget rs

theorem bounded (rows : List Row) (budget : Nat) :
    ((pack budget rows).map Row.bytes).sum ≤ budget := by
  induction rows generalizing budget with
  | nil => simp [pack]
  | cons r rs ih =>
    simp only [pack]
    split
    · simp only [List.map_cons, List.sum_cons]
      have h := ih (budget - r.bytes)
      omega
    · exact ih budget

theorem subset (rows : List Row) (budget : Nat) {r : Row}
    (m : r ∈ pack budget rows) : r ∈ rows := by
  induction rows generalizing budget with
  | nil => simp [pack] at m
  | cons x xs ih =>
    simp only [pack] at m
    split at m
    · rcases List.mem_cons.mp m with h | h
      · exact List.mem_cons.mpr (.inl h)
      · exact List.mem_cons.mpr (.inr (ih _ h))
    · exact List.mem_cons.mpr (.inr (ih _ m))

theorem cannotIntroduce {original ranked : List Row} (h : original.Perm ranked)
    {budget : Nat} {r : Row} (m : r ∈ pack budget ranked) : r ∈ original :=
  h.mem_iff.mpr (subset ranked budget m)

theorem preserveTail {original ranked : List Row} (h : original.Perm ranked)
    {r : Row} (m : r ∈ original) : r ∈ ranked := h.mem_iff.mp m

theorem unaffordableFirst (budget : Nat) (r : Row) (rs : List Row)
    (h : budget < r.bytes) : pack budget (r :: rs) = pack budget rs := by
  simp [pack, Nat.not_le.mpr h]

theorem missingFromPool {seen pool target : Nat → Prop}
    {i : Nat} (wanted : target i) (missing : ¬seen i) (outside : ¬pool i) :
    ¬ (∀ k, target k → seen k ∨ pool k) := by
  intro complete
  exact (complete i wanted).elim missing outside

end EventRoutes

namespace ReplyPaths

-- A path vote needs both structural reach and independent pool membership.
def eligible (pool near : List Nat) (key : Nat) : Prop :=
  key ∈ pool ∧ key ∈ near

theorem outsidePool {pool near : List Nat} {key : Nat} (absent : key ∉ pool) :
    ¬ eligible pool near key := fun h => absent h.1

theorem outsidePath {pool near : List Nat} {key : Nat} (absent : key ∉ near) :
    ¬ eligible pool near key := fun h => absent h.2

-- Extra delivery can preserve witness coverage even though it need not
-- preserve exactness or settle a contradiction.
def covers (want seen : List Nat) : Prop := ∀ k ∈ want, k ∈ seen

theorem extendCoverage {want seen : List Nat} (more : List Nat)
    (h : covers want seen) : covers want (seen ++ more) := by
  intro k hk
  exact List.mem_append.mpr (.inl (h k hk))

theorem noEviction (whole more : List Nat) {key : Nat} (h : key ∈ whole) :
    key ∈ whole ++ more := List.mem_append.mpr (.inl h)

-- A fixed header and complete serialized rows with verified prices.
theorem keepBudget {spent fee limit : Nat} (valid : spent ≤ limit)
    (fits : fee ≤ limit - spent) : spent + fee ≤ limit := by
  omega

end ReplyPaths

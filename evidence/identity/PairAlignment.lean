namespace PairAlignment

/-- Zero is an unmatched line. A match consumes one available reference. -/
def valid (pool : List Nat) : List Nat → Bool
  | [] => true
  | 0 :: rest => valid pool rest
  | k :: rest => decide (k ∈ pool) && valid (pool.filter (· != k)) rest

theorem available (pool picks : List Nat) (ok : valid pool picks)
    (k : Nat) (nonzero : k ≠ 0) (mem : k ∈ picks) : k ∈ pool := by
  induction picks generalizing pool with
  | nil => simp at mem
  | cons a xs ih =>
    cases a with
    | zero =>
      simp [nonzero] at mem
      exact ih pool ok mem
    | succ n =>
      simp [valid] at ok
      rcases List.mem_cons.mp mem with h | h
      · exact h.symm ▸ ok.1
      · exact (List.mem_filter.mp (ih _ ok.2 h)).1

theorem once (pool picks : List Nat) (ok : valid pool picks) :
    (picks.filter (· != 0)).Nodup := by
  induction picks generalizing pool with
  | nil => simp
  | cons a xs ih =>
    cases a with
    | zero => simpa using ih pool ok
    | succ n =>
      simp [valid] at ok
      have absent : n+1 ∉ xs := by
        intro h
        have bad := available _ _ ok.2 _ (Nat.succ_ne_zero n) h
        simp at bad
      simpa [absent] using ih _ ok.2

/-- Scan unused references in order, consuming exactly one bit per comparison. -/
def scan : List Nat → List Bool → Option (Nat × List Bool)
  | [], bs => some (0,bs)
  | _::_, [] => none
  | k::_, true::bs => some (k,bs)
  | _::ks, false::bs => scan ks bs

theorem skipRejected (k : Nat) (ks : List Nat) (bs : List Bool) :
    scan (k::ks) (false::bs) = scan ks bs := rfl

theorem takeFirst (k : Nat) (ks : List Nat) (bs : List Bool) :
    scan (k::ks) (true::bs) = some (k,bs) := rfl

def follows (pool : List Nat) (bs : List Bool) : List Nat → Bool
  | [] => bs.isEmpty
  | x::xs =>
    match scan pool bs with
    | none => false
    | some (picked,rest) =>
      picked == x && follows (if x == 0 then pool else pool.filter (· != x)) rest xs

/-- Empty histories and disagreements both withhold a relation. -/
def agreed (xs : List Nat) (k : Nat) : Prop := xs ≠ [] ∧ ∀ x ∈ xs, x = k

theorem empty (k : Nat) : ¬ agreed [] k := by simp [agreed]

theorem unique (xs : List Nat) (a b : Nat) (ha : agreed xs a) (hb : agreed xs b) :
    a = b := by
  cases xs with
  | nil => exact (empty a ha).elim
  | cons x xs => exact (ha.2 x (by simp)).symm.trans (hb.2 x (by simp))

theorem abstain (xs : List Nat) (x y : Nat) (hx : x ∈ xs) (hy : y ∈ xs)
    (different : x ≠ y) (k : Nat) : ¬ agreed xs k :=
  fun h => different ((h.2 x hx).trans (h.2 y hy).symm)

theorem restrict (joint independent : List Nat) (k : Nat)
    (sub : joint ⊆ independent) (live : joint ≠ []) (h : agreed independent k) :
    agreed joint k := ⟨live, fun x hx => h.2 x (sub hx)⟩

def decideRelation : List Nat → Nat
  | [] => 0
  | x::xs => if xs.all (· == x) then x+1 else 0

theorem certified (xs : List Nat) (k : Nat) :
    decideRelation xs = k+1 ↔ agreed xs k := by
  cases xs with
  | nil => simp [decideRelation,agreed]
  | cons x xs =>
    simp [decideRelation,agreed]
    split <;> simp_all <;> rintro rfl <;> assumption

end PairAlignment

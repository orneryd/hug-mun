namespace TimelineAxes

def select (xs : List Nat) (i : Option Nat) : Option Nat := i.bind (xs[·]?)

theorem abstain (xs : List Nat) : select xs none = none := rfl

theorem sourceOnly (xs : List Nat) (i : Option Nat) (a : Nat)
    (h : select xs i = some a) : a ∈ xs := by
  cases i with
  | none => simp [select] at h
  | some j =>
    change xs[j]? = some a at h
    exact List.mem_of_getElem? h

def valid (keys : List (Nat × Nat)) (order : List Nat) : Prop :=
  order.Perm (List.range keys.length) ∧
  ∀ i < keys.length, (keys[i]?.map Prod.fst = some 0) → order[i]? = some i

theorem once (keys : List (Nat × Nat)) (order : List Nat) (h : valid keys order) :
    order.Nodup := h.1.nodup_iff.mpr List.nodup_range

theorem allLines (keys : List (Nat × Nat)) (order : List Nat) (h : valid keys order)
    (i : Nat) : i ∈ order ↔ i < keys.length := h.1.mem_iff.trans List.mem_range

theorem fixedUnknown (keys : List (Nat × Nat)) (order : List Nat) (h : valid keys order)
    (i : Nat) (hi : i < keys.length) (miss : keys[i]?.map Prod.fst = some 0) :
    order[i]? = some i := h.2 i hi miss

def narrow (ids : List Nat) (reply : Nat → Nat) (a : Nat) :=
  ids.filter fun i => reply i == a

theorem exactBranch (ids : List Nat) (reply : Nat → Nat) (a i : Nat) :
    i ∈ narrow ids reply a ↔ i ∈ ids ∧ reply i = a := by simp [narrow]

theorem keepTruth (ids : List Nat) (reply : Nat → Nat) (i : Nat) (h : i ∈ ids) :
    i ∈ narrow ids reply (reply i) := (exactBranch ..).mpr ⟨h,rfl⟩

theorem stable (ids : List Nat) (reply fact : Nat → Nat) (a v : Nat)
    (h : ∀ i ∈ ids, fact i = v) :
    ∀ i ∈ narrow ids reply a, fact i = v :=
  fun i hi => h i ((exactBranch ..).mp hi).1

theorem exclusive (ids : List Nat) (reply : Nat → Nat) (a b i : Nat)
    (ha : i ∈ narrow ids reply a) (hb : i ∈ narrow ids reply b) : a = b :=
  ((exactBranch ..).mp ha).2.symm.trans ((exactBranch ..).mp hb).2

end TimelineAxes

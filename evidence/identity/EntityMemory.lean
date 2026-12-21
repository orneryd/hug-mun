/- Retrieval histories are scoped by conversation, provisional owner key and revision.
   The upstream parser supplies those identifiers. This model cannot validate them. -/
namespace EntityMemory

structure Key where
  conversation : Nat
  owner : Nat
  revision : Nat
deriving DecidableEq

structure Item where
  recorded : Nat
  link : Option Key
  address : Nat

def eligible (k : Key) (atTime : Nat) (r : Item) : Bool :=
  decide (r.recorded ≤ atTime ∧ r.link = some k)

def scope (k : Key) (atTime : Nat) (xs : List Item) : List Item :=
  xs.filter (eligible k atTime)

theorem exactOwner {xs : List Item} {k : Key} {t : Nat} {r : Item}
    (h : r ∈ scope k t xs) : r.recorded ≤ t ∧ r.link = some k := by
  simpa [eligible] using (List.mem_filter.mp h).2

theorem laterArrival (k : Key) (t : Nat) (xs : List Item) (r : Item)
    (later : t < r.recorded) : scope k t (xs ++ [r]) = scope k t xs := by
  simp [scope, eligible, Nat.not_le.mpr later]

theorem unbound (k : Key) (t : Nat) (xs : List Item) (r : Item)
    (unknown : r.link = none) : scope k t (xs ++ [r]) = scope k t xs := by
  simp [scope, eligible, unknown]

theorem distinctRevision {old new : Key} {xs : List Item} {r : Item} {u v : Nat}
    (change : old.revision ≠ new.revision) (before : r ∈ scope old u xs) :
    r ∉ scope new v xs := by
  intro after
  have same := Option.some.inj ((exactOwner before).2.symm.trans (exactOwner after).2)
  exact change (congrArg Key.revision same)

theorem independentUpdate {α : Type} (step : α → Item → α) (initial : α)
    (k : Key) (t : Nat) (xs : List Item) (r : Item) (other : r.link ≠ some k) :
    (scope k t (xs ++ [r])).foldl step initial = (scope k t xs).foldl step initial := by
  simp [scope, eligible, other]

theorem preserveReads {X : Type} (required first next : List X)
    (h : ∀ x ∈ required, x ∈ first) : ∀ x ∈ required, x ∈ first ++ next := by
  intro x hx
  exact List.mem_append_left next (h x hx)

end EntityMemory

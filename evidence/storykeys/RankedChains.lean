-- IDs are scoped to a snapshot. Orders list IDs in decreasing RRF relevance.
namespace RankedChains

abbrev Scope := Nat → Bool

def pick (child : Scope) : List Nat → Option Nat
  | [] => none
  | k :: rest => if child k then some k else pick child rest

def selected (children : Scope → Prop) (orders : List Nat → Prop) (k : Nat) : Prop :=
  ∃ c xs, children c ∧ orders xs ∧ pick c xs = some k

def delivered (split dials : Nat → Prop) (children : Scope → Prop)
    (orders : List Nat → Prop) (k : Nat) : Prop :=
  split k ∨ dials k ∨ selected children orders k

variable {c : Scope} {xs : List Nat} {k j : Nat} {split dials : Nat → Prop}
    {children : Scope → Prop} {orders : List Nat → Prop}

theorem belongs (h : pick c xs = some k) : k ∈ xs ∧ c k = true := by
  induction xs with
  | nil => cases h
  | cons a tail ih =>
    simp only [pick] at h
    split at h
    · rename_i ok
      cases h
      exact ⟨List.mem_cons_self, ok⟩
    · exact ⟨List.mem_cons_of_mem a (ih h).1, (ih h).2⟩

theorem firstEligible (pre rest : List Nat) (outside : ∀ x ∈ pre, c x = false)
    (yes : c k = true) : pick c (pre ++ k :: rest) = some k := by
  induction pre with
  | nil =>
    change pick c (k :: rest) = some k
    rw [pick, if_pos yes]
  | cons a tail ih =>
    have skip := outside a List.mem_cons_self
    change pick c (a :: (tail ++ k :: rest)) = some k
    have no : c a ≠ true := fun eq => Bool.noConfusion (skip.symm.trans eq)
    rw [pick, if_neg no]
    exact ih (fun x mem => outside x (List.mem_cons_of_mem a mem))

theorem onePerPhrase (h : pick c xs = some k) (h' : pick c xs = some j) : k = j :=
  Option.some.inj (h.symm.trans h')

theorem retain (base : split k ∨ dials k) : delivered split dials children orders k := by
  rcases base with a | b
  · exact Or.inl a
  · exact Or.inr (Or.inl b)

theorem noDisplacement {more : List Nat → Prop} (inc : ∀ l, orders l → more l)
    (h : delivered split dials children orders k) :
    delivered split dials children more k := by
  rcases h with a | b | ⟨s, order, hs, ho, hp⟩
  · exact Or.inl a
  · exact Or.inr (Or.inl b)
  · exact Or.inr (Or.inr ⟨s, order, hs, inc order ho, hp⟩)

theorem cutoff (receipt : Nat → Nat) (cut : Nat)
    (base : ∀ n, split n ∨ dials n → receipt n ≤ cut)
    (admitted : ∀ s, children s → ∀ n, s n = true → receipt n ≤ cut)
    (h : delivered split dials children orders k) : receipt k ≤ cut := by
  rcases h with a | b | ⟨s, _, hs, _, hp⟩
  · exact base k (Or.inl a)
  · exact base k (Or.inr b)
  · exact admitted s hs k (belongs hp).2

-- Receipt order need not agree with relevance. A middle report can win.
def three : Scope := fun n => decide (1 ≤ n ∧ n ≤ 3)
theorem recoverInterior : pick three [4, 2, 1, 3] = some 2 := by decide
theorem missedInterior : pick three [4, 1, 2, 3] ≠ some 2 := by decide
end RankedChains

#print axioms RankedChains.belongs
#print axioms RankedChains.firstEligible
#print axioms RankedChains.onePerPhrase
#print axioms RankedChains.retain
#print axioms RankedChains.noDisplacement
#print axioms RankedChains.cutoff
#print axioms RankedChains.recoverInterior
#print axioms RankedChains.missedInterior

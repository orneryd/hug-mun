import Std

namespace MatchedVolume

structure Swap where
  beforeRows : Nat
  afterRows : Nat
  beforeBytes : Nat
  afterBytes : Nat
  aligned : beforeRows = afterRows

def delta (s : Swap) : Int := (s.afterBytes : Int) - s.beforeBytes

theorem matchedCount (fixed : Nat) (swaps : List Swap) :
    fixed + (swaps.map Swap.beforeRows).sum = fixed + (swaps.map Swap.afterRows).sum := by
  induction swaps with
  | nil => rfl
  | cons h t ih =>
    simp only [List.map_cons, List.sum_cons]
    rw [h.aligned]
    omega

theorem balance (swaps : List Swap) :
    (swaps.map delta).sum =
      ((swaps.map Swap.afterBytes).sum : Int) - (swaps.map Swap.beforeBytes).sum := by
  induction swaps with
  | nil => simp
  | cons h t ih =>
    simp only [List.map_cons, List.sum_cons, Int.natCast_add, ih]
    unfold delta at *
    omega

theorem exactBytes (fixed : Nat) (swaps : List Swap) (h : (swaps.map delta).sum = 0) :
    fixed + (swaps.map Swap.beforeBytes).sum = fixed + (swaps.map Swap.afterBytes).sum := by
  rw [balance] at h
  omega

theorem scarce (inside outside : Nat) (h : outside < inside) :
    inside - min inside outside > 0 := by omega

def window (a b i : Nat) := a ≤ i + 1 ∧ i ≤ b + 1

theorem spanKept (a b i : Nat) (h : a ≤ i ∧ i ≤ b) : window a b i := by
  unfold window
  omega

theorem prunedOutside (a b i : Nat) : ¬ window a b i ↔ i + 1 < a ∨ b + 1 < i := by
  unfold window
  omega

abbrev View := Nat → Prop
def unionOf (a b : View) : View := fun k => a k ∨ b k
def closed (edge : Nat → Nat → Prop) (a : View) :=
  ∀ i j, a i → edge i j → a j

theorem protect (base extra : View) (k : Nat) (h : base k) : unionOf base extra k :=
  Or.inl h

theorem closedMerge (edge : Nat → Nat → Prop) (a b : View)
    (ha : closed edge a) (hb : closed edge b) : closed edge (unionOf a b) := by
  intro i j h e
  cases h with
  | inl h => exact Or.inl (ha i j h e)
  | inr h => exact Or.inr (hb i j h e)

theorem noLossIff (need wide kept : View) :
    (∀ i, need i → wide i → kept i) ↔ ¬ ∃ i, need i ∧ wide i ∧ ¬ kept i := by
  constructor
  · rintro h ⟨i,n,w,k⟩
    exact k (h i n w)
  · intro absent i n w
    exact Classical.byContradiction (fun k => absent ⟨i,n,w,k⟩)

theorem noUniversalShortcut (wide kept : View) (i : Nat) (hw : wide i) (hk : ¬ kept i) :
    ∃ need : View, (∀ k, need k → wide k) ∧ ¬ (∀ k, need k → kept k) := by
  refine ⟨fun k => k = i, ?_, ?_⟩
  · intro k e
    exact e.symm ▸ hw
  · exact fun all => hk (all i rfl)

end MatchedVolume

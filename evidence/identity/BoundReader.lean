/- A candidate refers to one position within a single reported identifier.
   A source reference or an ambiguous placement cannot populate the position. -/
namespace BoundReader

structure Fragment where
  source : Nat
  symbol : Nat
  placements : List Nat
  reference : Bool

def contributes (r i : Nat) (f : Fragment) : Prop :=
  f.source = r ∧ f.reference = false ∧ f.placements = [i]

def identifies (r i v : Nat) (claims : List Fragment) : Prop :=
  (∃ f ∈ claims, contributes r i f ∧ f.symbol = v) ∧
  ∀ f ∈ claims, contributes r i f → f.symbol = v

theorem noGuess {r i v : Nat} {claims : List Fragment}
    (missing : ∀ f ∈ claims, ¬ contributes r i f) : ¬ identifies r i v claims := by
  rintro ⟨⟨f, h, e, _⟩, _⟩
  exact missing f h e

theorem noBorrow {r i : Nat} {f : Fragment} (elsewhere : f.source ≠ r) :
    ¬ contributes r i f := fun h => elsewhere h.1

theorem referenceExcluded {r i : Nat} {f : Fragment} (ref : f.reference = true) :
    ¬ contributes r i f := by
  intro h
  have := ref.symm.trans h.2.1
  contradiction

theorem competingPositions {r i a b : Nat} {xs : List Nat} {f : Fragment}
    (options : f.placements = a :: b :: xs) : ¬ contributes r i f := by
  intro h
  have := options.symm.trans h.2.2
  simp at this

theorem disagreement {r i v : Nat} {fs : List Fragment} {f g : Fragment}
    (a : f ∈ fs) (b : g ∈ fs) (x : contributes r i f) (y : contributes r i g)
    (different : f.symbol ≠ g.symbol) : ¬ identifies r i v fs :=
  fun h => different ((h.2 f a x).trans (h.2 g b y).symm)

theorem uniqueSymbol {r i u v : Nat} {fs : List Fragment}
    (one : identifies r i u fs) (two : identifies r i v fs) : u = v := by
  obtain ⟨f, m, here, eq⟩ := one.1
  exact eq.symm.trans (two.2 f m here)

end BoundReader

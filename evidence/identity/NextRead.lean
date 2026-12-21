namespace NextRead

-- Each permitted joint history says whether two accounts describe one object.
def necessary (worlds : List Bool) : Prop :=
  worlds ≠ [] ∧ ∀ b ∈ worlds, b = true

theorem noVacuousIdentity : ¬ necessary [] := fun h => h.1 rfl

theorem disagreementBlocks {w : List Bool} (h : false ∈ w) : ¬ necessary w := by
  intro n
  have bad := n.2 false h
  cases bad

theorem narrower {w v : List Bool} (n : necessary w) (nonempty : v ≠ [])
    (subset : ∀ b ∈ v, b ∈ w) : necessary v :=
  ⟨nonempty, fun b hb => n.2 b (subset b hb)⟩

theorem newAlternativeCanReopen (w : List Bool) :
    ¬ necessary (false :: w) := disagreementBlocks (by simp)

-- A selector may remove candidates but cannot recover an absent address.
def complete (need page : Nat → Prop) : Prop :=
  ∀ i, need i → page i

theorem poolBound {need pool page : Nat → Prop} (inside : ∀ i, page i → pool i)
    (ok : complete need page) : complete need pool :=
  fun i hi => inside i (ok i hi)

theorem missingFromUnion {need base extra : Nat → Prop} {i : Nat}
    (required : need i) (a : ¬ base i) (b : ¬ extra i) :
    ¬ complete need (fun j => base j ∨ extra j) :=
  fun ok => (ok i required).elim a b

end NextRead

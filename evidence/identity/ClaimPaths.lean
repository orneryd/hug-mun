namespace ClaimPaths

-- An empty field is unknown. This is an eligibility test, never an identity relation.
def compatible (left right : List Nat) : Prop :=
  left = [] ∨ right = [] ∨ ∃ v, v ∈ left ∧ v ∈ right

structure Frame where
  noun : List Nat
  actor : List Nat
  year : List Nat

def link (a b : Frame) : Prop :=
  (∃ n, n ∈ a.noun ∧ n ∈ b.noun) ∧ compatible a.actor b.actor ∧ compatible a.year b.year

theorem requiresAnchor {a b : Frame} (h : link a b) : a.noun ≠ [] := by
  obtain ⟨⟨n, ha, _⟩, _⟩ := h
  intro empty
  simp [empty] at ha

theorem disjointBlocks {x y : List Nat} (left : x ≠ []) (right : y ≠ [])
    (apart : ∀ v, v ∈ x → v ∉ y) : ¬ compatible x y := by
  rintro (h | h | ⟨v, a, b⟩)
  · exact left h
  · exact right h
  · exact apart v a b

theorem actorConflict {a b : Frame} (left : a.actor ≠ []) (right : b.actor ≠ [])
    (apart : ∀ v, v ∈ a.actor → v ∉ b.actor) : ¬ link a b :=
  fun h => disjointBlocks left right apart h.2.1

theorem yearConflict {a b : Frame} (left : a.year ≠ []) (right : b.year ≠ [])
    (apart : ∀ v, v ∈ a.year → v ∉ b.year) : ¬ link a b :=
  fun h => disjointBlocks left right apart h.2.2

theorem unknownCannotBridge :
    compatible [1] [] ∧ compatible [] [2] ∧ ¬ compatible [1] [2] := by
  simp [compatible]

theorem alternativeBlocks {I : Type} (eligible : I → Prop) {a b : I}
    (ha : eligible a) (hb : eligible b) (different : a ≠ b) :
    ¬ ∃ selected, eligible selected ∧ ∀ i, eligible i → i = selected := by
  rintro ⟨_, _, only⟩
  exact different ((only a ha).trans (only b hb).symm)

end ClaimPaths

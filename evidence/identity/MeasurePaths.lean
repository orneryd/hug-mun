namespace MeasurePaths

-- Identifiers stand for exact strings in the supplied inventory.
structure Detail where
  source : Nat
  lo : Nat
  hi : Nat
  unit : Nat
  value : Nat
  activity : Nat
  qualified : Bool

structure Slice where
  source : Nat
  lo : Nat
  hi : Nat

def visible (s : Slice) (d : Detail) : Prop :=
  s.source = d.source ∧ s.lo ≤ d.lo ∧ d.lo < d.hi ∧ d.hi ≤ s.hi

def covers (s : Slice) (d : Detail) (u n : Nat) : Prop :=
  visible s d ∧ d.unit = u ∧ d.value = n

theorem noClippedValue {s : Slice} {d : Detail} {u n : Nat}
    (partialView : d.lo < s.lo ∨ s.hi < d.hi) : ¬ covers s d u n := by
  rintro ⟨⟨_, h, _, k⟩, _, _⟩
  omega

theorem unitRequired {s : Slice} {d : Detail} {u n : Nat} (h : d.unit ≠ u) :
    ¬ covers s d u n := fun found => h found.2.1

theorem wrongSource {s : Slice} {d : Detail} {u n : Nat} (h : s.source ≠ d.source) :
    ¬ covers s d u n := fun found => h found.1.1

theorem preservingSpan {s t : Slice} {d : Detail} {u n : Nat}
    (found : covers s d u n) (same : t.source = s.source)
    (left : t.lo ≤ s.lo) (right : s.hi ≤ t.hi) : covers t d u n := by
  obtain ⟨⟨h, h₁, h₂, h₃⟩, e, v⟩ := found
  exact ⟨⟨same.trans h, Nat.le_trans left h₁, h₂, Nat.le_trans h₃ right⟩, e, v⟩

-- Even an exact, visible amount and unit cannot establish activity identity.
theorem differentActivity :
    ∃ (s : Slice) (a b : Detail), covers s a 4 12 ∧ covers s b 4 12 ∧
      a.activity ≠ b.activity ∧ b.qualified = true := by
  refine ⟨⟨1, 0, 40⟩, ⟨1, 2, 6, 4, 12, 1, false⟩, ⟨1, 22, 26, 4, 12, 2, true⟩, ?_⟩
  simp [covers,visible]

structure Link where
  a : Nat
  b : Nat
  start : Nat
  stop : Nat

def eligible (seed cut : Nat) (l : Link) : Prop :=
  (seed = l.a ∨ seed = l.b) ∧ l.start ≤ cut ∧ cut < l.stop

def unique (links : List Link) (seed cut : Nat) (l : Link) : Prop :=
  l ∈ links ∧ eligible seed cut l ∧ ∀ k ∈ links, eligible seed cut k → l = k

theorem expired {l : Link} {seed cut : Nat} (past : l.stop ≤ cut) :
    ¬ eligible seed cut l := fun hit => (Nat.not_lt_of_le past) hit.2.2

theorem ambiguous {a b : Link} {ls : List Link} {seed cut : Nat}
    (other : b ∈ ls) (valid : eligible seed cut b) (different : a ≠ b) :
    ¬ unique ls seed cut a := fun one => different (one.2.2 b other valid)

theorem eitherEnd {l : Link} {t : Nat} (start : l.start ≤ t) (stop : t < l.stop) :
    eligible l.a t l ∧ eligible l.b t l :=
  ⟨⟨Or.inl rfl, start, stop⟩, ⟨Or.inr rfl, start, stop⟩⟩

end MeasurePaths

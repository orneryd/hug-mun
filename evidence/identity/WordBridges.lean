namespace WordBridges

structure Span where
  lo : Nat
  hi : Nat
  proper : lo < hi

def encloses (x y : Span) : Prop := x.lo ≤ y.lo ∧ y.hi ≤ x.hi

-- A hit records one occurrence of a registered name with all its possible keys.
structure Hit where
  span : Span
  keys : Nat → Prop

def preferred (hits : List Hit) (x : Hit) (k : Nat) : Prop :=
  x ∈ hits ∧ (∀ i, x.keys i ↔ i = k) ∧
  ∀ y ∈ hits, encloses x.span y.span ∧ y.keys k

variable {hits : List Hit} {x y : Hit} {i j : Nat}

theorem uniqueKey (a : preferred hits x i) (b : preferred hits y j) : i = j :=
  (b.2.1 i).mp (a.2.2 y b.1).2

theorem outsideBlocks (seen : y ∈ hits) (out : ¬ encloses x.span y.span) :
    ¬ preferred hits x i :=
  fun a => out (a.2.2 y seen).1

theorem otherKeyBlocks (seen : y ∈ hits) (different : ¬ y.keys i) :
    ¬ preferred hits x i :=
  fun a => different (a.2.2 y seen).2

theorem ambiguousBlocks (one : x.keys i) (two : x.keys j) (distinct : i ≠ j) (k : Nat) :
    ¬ preferred hits x k := by
  intro a
  exact distinct (((a.2.1 i).mp one).trans ((a.2.1 j).mp two).symm)

def support (src a b : Nat) : Prop := src ≠ a ∧ src ≠ b ∧ a ≠ b

theorem noSelfSupport (s b : Nat) : ¬ support s s b := fun a => a.1 rfl

theorem oneGroupInsufficient (s a : Nat) : ¬ support s a a := fun h => h.2.2 rfl

end WordBridges

namespace AssertionLinks

-- A provisional edge is a permission to read context only.
structure Span where
  owner : Nat
  idx : Nat
  actor : Option Nat
  year : Option Nat
  qualified : Bool

def compatible (x y : Option Nat) : Prop :=
  ∀ a b, x = some a → y = some b → a = b

def link (x y : Span) : Prop :=
  x.owner = y.owner ∧ y.idx < x.idx ∧ x.idx ≤ y.idx + 3 ∧
    compatible x.actor y.actor ∧ compatible x.year y.year

theorem earlier {a b c : Span} (ab : link a b) (bc : link b c) :
    c.idx < a.idx ∧ a.owner = c.owner :=
  ⟨Nat.lt_trans bc.2.1 ab.2.1, ab.1.trans bc.1⟩

theorem disjointActors {a b : Span} {x y : Nat}
    (p : a.actor = some x) (q : b.actor = some y) (ne : x ≠ y) :
    ¬ link a b := fun l => ne (l.2.2.2.1 x y p q)

theorem disjointYears {a b : Span} {x y : Nat}
    (p : a.year = some x) (q : b.year = some y) (ne : x ≠ y) :
    ¬ link a b := fun l => ne (l.2.2.2.2 x y p q)

-- The source records in a delivered packet are still the originals.
def deliver (ok : Bool) (limit price : Nat) (a b : Span) : List Span :=
  if ok ∧ price ≤ limit then [a,b] else []

theorem together (ok : Bool) (limit price : Nat) (a b : Span) :
    deliver ok limit price a b = [] ∨ deliver ok limit price a b = [a,b] := by
  unfold deliver
  split <;> simp

theorem oversized (ok : Bool) (limit price : Nat) (a b : Span) (large : limit < price) :
    deliver ok limit price a b = [] := by
  simp [deliver, Nat.not_le.mpr large]

theorem noBorrowedYear {a b : Span} (unknown : b.year = none) {limit price : Nat}
    (fits : price ≤ limit) :
    (deliver true limit price a b).map Span.year = [a.year,none] := by
  simp [deliver, fits, unknown]

theorem qualification {a b : Span} (flag : b.qualified = true) {limit price : Nat}
    (fits : price ≤ limit) :
    (deliver true limit price a b).map Span.qualified = [a.qualified,true] := by
  simp [deliver, fits, flag]

end AssertionLinks

-- Source visibility and membership, assuming a fixed annotation snapshot.
namespace ActivityTree
structure Report where
  parent : Option Nat
  activity : Nat
  receipt : Nat

def eligible (p cut : Nat) (r : Report) : Prop :=
  r.parent = some p ∧ r.receipt ≤ cut

def boundary (rows : Report → Prop) (p cut : Nat) (r : Report) : Prop :=
  rows r ∧ eligible p cut r ∧
    ((∀ y, rows y → eligible p cut y → y.activity = r.activity → r.receipt ≤ y.receipt) ∨
     (∀ y, rows y → eligible p cut y → y.activity = r.activity → y.receipt ≤ r.receipt))

def returned (rows base : Report → Prop) (choice : Option Nat) (cut : Nat) (r : Report) : Prop :=
  base r ∨ ∃ p, choice = some p ∧ boundary rows p cut r

variable {rows base : Report → Prop} {choice : Option Nat} {cut p q : Nat} {r : Report}

theorem noDisplacement (h : base r) : returned rows base choice cut r := Or.inl h

theorem noChoice : returned rows base none cut r ↔ base r := by
  constructor
  · rintro (old | ⟨_, impossible, _⟩)
    · exact old
    · cases impossible
  · exact fun old => Or.inl old

theorem visible (prior : ∀ y, base y → y.receipt ≤ cut)
    (h : returned rows base choice cut r) : r.receipt ≤ cut := by
  rcases h with old | ⟨_, _, _, ok, _⟩
  · exact prior r old
  · exact ok.2

theorem scopedAddition (h : returned rows base (some p) cut r) (fresh : ¬ base r) :
    rows r ∧ r.parent = some p := by
  obtain ⟨k, eq, belongs, ok, _⟩ := h.resolve_left fresh
  cases eq
  exact ⟨belongs, ok.1⟩

theorem otherParent (diff : p ≠ q) (owner : r.parent = some q)
    (h : returned rows base (some p) cut r) : base r := by
  rcases h with old | ⟨_, eq, _, ok, _⟩
  · exact old
  · cases eq
    exact False.elim (diff (Option.some.inj (ok.1.symm.trans owner)))

-- A middle observation can be absent even with an exact parent binding.
theorem interior (a b : Report) (ha : rows a) (hb : rows b)
    (ea : eligible p cut a) (eb : eligible p cut b)
    (sa : a.activity = r.activity) (sb : b.activity = r.activity)
    (lo : a.receipt < r.receipt) (hi : r.receipt < b.receipt) :
    ¬ boundary rows p cut r := by
  rintro ⟨_, _, first | last⟩
  · exact Nat.not_le.mpr lo (first a ha ea sa)
  · exact Nat.not_le.mpr hi (last b hb eb sb)

def winner (votes : Nat → Nat) (p : Nat) : Prop :=
  2 ≤ votes p ∧ ∀ q, p ≠ q → votes q < votes p

theorem uniqueWinner (votes : Nat → Nat) (x : winner votes p) (y : winner votes q) :
    p = q := by
  by_cases eq : p = q
  · exact eq
  · exact False.elim (Nat.lt_asymm (x.2 q eq) (y.2 p (Ne.symm eq)))

-- If two distinct parents are still missing, even an ideal choice of one
-- parent cannot complete the set. This applies to full child reads too.
theorem oneParentLimit (expand : Report → Prop)
    (scope : ∀ x, expand x → ¬ base x → x.parent = choice)
    (a b : Report) (diff : a.parent ≠ b.parent)
    (ma : ¬ base a) (mb : ¬ base b) : ¬ (expand a ∧ expand b) := by
  rintro ⟨ha, hb⟩
  exact diff ((scope a ha ma).trans (scope b hb mb).symm)

end ActivityTree
#print axioms ActivityTree.noDisplacement
#print axioms ActivityTree.noChoice
#print axioms ActivityTree.visible
#print axioms ActivityTree.scopedAddition
#print axioms ActivityTree.otherParent
#print axioms ActivityTree.interior
#print axioms ActivityTree.uniqueWinner
#print axioms ActivityTree.oneParentLimit

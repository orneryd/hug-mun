import ActivityTree

-- Each aspect has its own distinct-source counts at the same snapshot.
namespace MultiParent
open ActivityTree

abbrev Counts := Nat → Nat → Nat

def added (counts : Counts) (active : Nat → Prop) (p : Nat) : Prop :=
  ∃ i, active i ∧ winner (counts i) p

def deliver (rows base : Report → Prop) (old : Option Nat) (cut : Nat)
    (counts : Counts) (active : Nat → Prop) (r : Report) : Prop :=
  returned rows base old cut r ∨ ∃ p, added counts active p ∧ boundary rows p cut r

variable {rows base : Report → Prop} {old : Option Nat} {cut i j p q : Nat}
  {counts : Counts} {active more : Nat → Prop} {r a b : Report}

theorem retain (h : returned rows base old cut r) :
    deliver rows base old cut counts active r := Or.inl h

theorem monotone (inc : ∀ k, active k → more k)
    (h : deliver rows base old cut counts active r) :
    deliver rows base old cut counts more r := by
  rcases h with prior | ⟨k, ⟨n, hn, w⟩, edge⟩
  · exact Or.inl prior
  · exact Or.inr ⟨k, ⟨n, inc n hn, w⟩, edge⟩

theorem noPooling (low : ∀ k, active k → counts k p < 2) :
    ¬ added counts active p := by
  rintro ⟨k, ok, hits, _⟩
  exact Nat.not_le.mpr (low k ok) hits

theorem tie (diff : p ≠ q) (eq : counts i p = counts i q) :
    ¬ winner (counts i) p := by
  intro w
  exact Nat.ne_of_lt (w.2 q diff) eq.symm

theorem separateVotes (diff : p ≠ q)
    (x : winner (counts i) p) (y : winner (counts j) q) : i ≠ j := by
  intro same
  cases same
  exact diff (uniqueWinner _ x y)

theorem twoChains (hi : active i) (hj : active j)
    (x : winner (counts i) p) (y : winner (counts j) q)
    (ha : boundary rows p cut a) (hb : boundary rows q cut b) :
    deliver rows base old cut counts active a ∧ deliver rows base old cut counts active b :=
  ⟨Or.inr ⟨p, ⟨i, hi, x⟩, ha⟩, Or.inr ⟨q, ⟨j, hj, y⟩, hb⟩⟩

theorem scopedAdditionOnly (h : deliver rows base old cut counts active r)
    (missing : ¬ returned rows base old cut r) :
    rows r ∧ ∃ k, added counts active k ∧ r.parent = some k := by
  obtain ⟨k, chosen, row, eligibleRow, _⟩ := h.resolve_left missing
  exact ⟨row, k, chosen, eligibleRow.1⟩

theorem cutoff (prior : ∀ y, base y → y.receipt ≤ cut)
    (h : deliver rows base old cut counts active r) : r.receipt ≤ cut := by
  rcases h with hr | ⟨_, _, _, ok, _⟩
  · exact visible prior hr
  · exact ok.2

-- Even a second vote for the correct parent cannot recover an interior report.
theorem stillInterior (missing : ¬ returned rows base old cut r)
    (owner : r.parent = some p) (ha : rows a) (hb : rows b)
    (ea : eligible p cut a) (eb : eligible p cut b)
    (sa : a.activity = r.activity) (sb : b.activity = r.activity)
    (lo : a.receipt < r.receipt) (hi : r.receipt < b.receipt) :
    ¬ deliver rows base old cut counts active r := by
  intro h
  obtain ⟨k, _, edge⟩ := h.resolve_left missing
  have eq := Option.some.inj (edge.2.1.1.symm.trans owner)
  cases eq
  exact interior a b ha hb ea eb sa sb lo hi edge
end MultiParent

#print axioms MultiParent.retain
#print axioms MultiParent.monotone
#print axioms MultiParent.noPooling
#print axioms MultiParent.tie
#print axioms MultiParent.separateVotes
#print axioms MultiParent.twoChains
#print axioms MultiParent.scopedAdditionOnly
#print axioms MultiParent.cutoff
#print axioms MultiParent.stillInterior

import Std

/- One proposal. The host supplies passage addresses, admitted scope,
   checked adjacency and assignments of query terms to clue types. -/
namespace FacetPaths

inductive Axis where
  | object | person | place | date
  deriving DecidableEq

structure View where
  pending : Nat → Prop
  visible : Nat → Prop
  pair : Nat → Nat → Prop
  neighbor : Nat → Nat → Prop
  hit : Nat → Nat → Axis → Prop

def Connection (v : View) (x y : Nat) : Prop :=
  x ≠ y ∧ v.visible y ∧ (v.pair x y ∨ v.neighbor x y)

def Lead (v : View) (x : Nat) : Prop :=
  v.pending x ∧ ∃ i a b, v.hit x i a ∧ a ≠ b ∧
    (v.hit x i b ∨ ∃ y j, Connection v x y ∧ v.hit y j b)

theorem inScope {v : View} {x : Nat} (h : Lead v x) : v.pending x := h.1

theorem needsLocal {v : View} {x : Nat} (h : Lead v x) : ∃ i a, v.hit x i a := by
  obtain ⟨_, i, a, _, h, _⟩ := h
  exact ⟨i,a,h⟩

theorem singleAxisFails {v : View} {x : Nat} {a : Axis}
    (only : ∀ k i b, v.hit k i b → b = a) : ¬ Lead v x := by
  rintro ⟨_, i, b, c, hb, hne, hc | ⟨y,j,_,hc⟩⟩
  · exact hne ((only x i b hb).trans (only x i c hc).symm)
  · exact hne ((only x i b hb).trans (only y j c hc).symm)

theorem localSuffices {v : View} {x i : Nat} {a b : Axis}
    (p : v.pending x) (left : v.hit x i a) (right : v.hit x i b)
    (distinct : a ≠ b) : Lead v x :=
  ⟨p,i,a,b,left,distinct,Or.inl right⟩

theorem oneHopSuffices {v : View} {x y i j : Nat} {a b : Axis}
    (p : v.pending x) (link : Connection v x y) (left : v.hit x i a)
    (right : v.hit y j b) (distinct : a ≠ b) : Lead v x :=
  ⟨p,i,a,b,left,distinct,Or.inr ⟨y,j,link,right⟩⟩

theorem splitNeedsDirectEdge {v : View} {x : Nat} (h : Lead v x)
    (one : ∀ i a b, v.hit x i a → v.hit x i b → a = b) :
    ∃ y, x ≠ y ∧ v.visible y ∧ (v.pair x y ∨ v.neighbor x y) := by
  obtain ⟨_, i, a, b, ha, ne, hb | ⟨y,_,link,_⟩⟩ := h
  · exact False.elim (ne (one i a b ha hb))
  · exact ⟨y,link⟩

theorem monotone {v w : View} {x : Nat} (h : Lead v x)
    (p : v.pending x → w.pending x)
    (facts : ∀ k i a, v.hit k i a → w.hit k i a)
    (links : ∀ y, Connection v x y → Connection w x y) : Lead w x := by
  obtain ⟨pending,i,a,b,ha,ne,hb | ⟨y,j,link,hb⟩⟩ := h
  · exact localSuffices (p pending) (facts x i a ha) (facts x i b hb) ne
  · exact oneHopSuffices (p pending) (links y link) (facts x i a ha) (facts y j b hb) ne

-- Even matching all four axes leaves event ownership underdetermined
-- when no premise ties a hit or an edge to a real-world event.
theorem allCluesCanMislead :
    ∃ (v : View) (event : Nat → Nat), Lead v 0 ∧ (∀ a, v.hit 0 0 a) ∧ event 0 ≠ event 1 := by
  let v : View := ⟨(· = 0), (· = 1), fun _ _ => False, fun _ _ => False, fun _ _ _ => True⟩
  exact ⟨v, id, localSuffices (i := 0) (a := .person) (b := .date)
    (v := v) rfl trivial trivial (by decide), fun _ => trivial, by decide⟩

end FacetPaths

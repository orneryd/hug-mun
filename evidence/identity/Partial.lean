import Fields
namespace Partial
open Fields

def agrees (x y : String) : Prop := x = "" ∨ y = "" ∨ x = y
instance (x y : String) : Decidable (agrees x y) := by unfold agrees; infer_instance

def compatible (q x : Event) : Bool := decide (
  q.scope ≠ "" ∧ q.scope = x.scope ∧ x.turn > 0 ∧ q.safe ∧ x.safe ∧
  agrees q.actor x.actor ∧ agrees q.action x.action ∧ agrees q.object x.object ∧
  (q.count = 0 ∨ x.count = 0 ∨ q.count = x.count) ∧
  ¬(q.plan ∧ x.occurred) ∧ ¬(q.occurred ∧ x.plan) ∧
  (q.relation = "in" ∨ agrees q.relation x.relation) ∧
  (q.month = 0 ∨ x.month = 0 ∨ q.month = x.month) ∧
  (q.day = 0 ∨ x.day = 0 ∨ q.day = x.day) ∧
  (q.year = 0 ∨ x.year = 0 ∨ q.year = x.year))

-- Report links never establish when the events themselves occurred.
def link (a b : Event) : Bool := decide (
  a.scope ≠ "" ∧ a.scope = b.scope ∧ 0 < a.turn ∧ a.turn < b.turn)

def witness (a b : Event) (overlap : Nat) (copy : Bool) : Bool := decide (
  (link a b ∨ link b a) ∧ compatible a b ∧ compatible b a ∧
  overlap ≥ 2 ∧ ¬copy)

def confirms (q a b : Event) (ok : Bool) : Bool :=
  ok && compatible q a && fits {q with actor := a.actor, action := a.action, object := a.object} a &&
  fits a b && exactDay b && decide (a.ordinal = b.ordinal)

theorem same_day (q a b : Event) (ok : Bool) (h : confirms q a b ok) :
    exactDay b ∧ a.ordinal = b.ordinal := by
  simp only [confirms, Bool.and_eq_true, decide_eq_true_eq] at h
  exact ⟨h.1.2,h.2⟩

structure Decision where
  a : Event
  b : Event
  alternatives : Nat
  left : Nat
  right : Nat
  deriving Lean.FromJson

def resolve (p : Decision) : Option Nat :=
  gap p.a p.b (decide (p.alternatives ≠ 1 ∨ p.left = 0 ∨ p.right = 0 ∨
    p.left = p.right ∨ p.left = p.a.turn ∨ p.left = p.b.turn ∨
    p.right = p.a.turn ∨ p.right = p.b.turn))

theorem no_conflict (q x : Event) (h : compatible q x) :
    q.scope = x.scope ∧ agrees q.actor x.actor ∧ agrees q.action x.action ∧
    agrees q.object x.object ∧ (q.count = 0 ∨ x.count = 0 ∨ q.count = x.count) := by
  simp only [compatible, decide_eq_true_eq] at h
  exact ⟨h.2.1,h.2.2.2.2.2.1,h.2.2.2.2.2.2.1,h.2.2.2.2.2.2.2.1,h.2.2.2.2.2.2.2.2.1⟩

theorem unknown_actor (y : String) : agrees "" y := Or.inl rfl

theorem transitive (a b c : Event) (ab : link a b) (bc : link b c) : link a c := by
  simp only [link, decide_eq_true_eq] at *
  exact ⟨ab.1,ab.2.1.trans bc.2.1,ab.2.2.1,Nat.lt_trans ab.2.2.2 bc.2.2.2⟩

theorem forward (a b : Event) (h : link a b) : a.turn < b.turn := by
  simp only [link, decide_eq_true_eq] at h
  exact h.2.2.2

theorem duplicate (a b : Event) (n : Nat) : witness a b n true = false := by
  simp [witness]

theorem distinct (a b : Event) (n : Nat) (c : Bool) (h : witness a b n c) :
    a.turn ≠ b.turn ∧ n ≥ 2 := by
  simp only [witness, decide_eq_true_eq] at h
  refine ⟨?_, h.2.2.2.1⟩
  rcases h.1 with d | d
  · exact Nat.ne_of_lt (forward a b d)
  · exact (Nat.ne_of_lt (forward b a d)).symm

theorem unique (p : Decision) (n : Nat) (h : resolve p = some n) :
    p.alternatives = 1 ∧ p.left ≠ 0 ∧ p.right ≠ 0 ∧ p.left ≠ p.right ∧
    p.left ≠ p.a.turn ∧ p.left ≠ p.b.turn ∧ p.right ≠ p.a.turn ∧ p.right ≠ p.b.turn := by
  unfold resolve gap at h
  split at h
  · rename_i ok
    simpa using ok.1
  · contradiction

theorem observed (p : Decision) (n : Nat) (h : resolve p = some n) :
    exactDay p.a ∧ exactDay p.b ∧ p.a.ordinal + n = p.b.ordinal := by
  unfold resolve at h
  exact elapsed _ _ _ _ h
-- Compatibility with an unspecified actor cannot connect two distinct known actors.
theorem no_bridge (a b : Event) (k : Nat) (c : Bool)
    (ha : a.actor ≠ "") (hb : b.actor ≠ "") (ne : a.actor ≠ b.actor) :
    agrees "" a.actor ∧ agrees "" b.actor ∧ witness a b k c = false := by
  refine ⟨unknown_actor _, unknown_actor _, ?_⟩
  cases h : witness a b k c with
  | false => rfl
  | true =>
    simp only [witness, decide_eq_true_eq] at h
    have d := (no_conflict a b h.2.1).2.1
    exact False.elim (ne ((d.resolve_left ha).resolve_left hb))

theorem corroboration_identity (q a b : Event) (ok : Bool) (h : confirms q a b ok) :
    a.scope = b.scope ∧ a.actor = b.actor ∧ a.action = b.action ∧ a.object = b.object := by
  simp only [confirms, Bool.and_eq_true] at h
  exact Fields.identity a b h.1.1.2

theorem ambiguous (p : Decision) (h : 1 < p.alternatives) : resolve p = none := by
  have ne : p.alternatives ≠ 1 := Nat.ne_of_gt h
  simp [resolve, ne, Fields.abstain]

end Partial

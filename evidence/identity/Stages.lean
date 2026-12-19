import Bindings
namespace Stages

-- A possible shared event, never an assertion that two events are identical.
structure Edge where
  scope : String
  otherScope : String
  left : Nat
  right : Nat
  first : String
  second : String
  object : String
  otherObject : String
  actor : String
  otherActor : String
  detail : Bool
  conflict : Bool
  deriving Lean.FromJson

def related (e : Edge) : Bool := decide (
  e.scope ≠ "" ∧ e.scope = e.otherScope ∧ e.left > 0 ∧ e.right > 0 ∧ e.left ≠ e.right ∧
  e.first ≠ "" ∧ e.second ≠ "" ∧ e.first ≠ e.second ∧
  e.object ≠ "" ∧ e.object = e.otherObject ∧ ¬e.conflict ∧
  (e.detail ∨ (e.actor ≠ "" ∧ e.actor = e.otherActor)))

theorem separate (e : Edge) (h : related e) :
    e.scope = e.otherScope ∧ e.left ≠ e.right ∧ e.first ≠ e.second := by
  simp only [related,decide_eq_true_eq] at h
  obtain ⟨_,a,_,_,b,_,_,c,_⟩ := h
  exact ⟨a,b,c⟩

theorem shared (e : Edge) (h : related e) :
    e.object ≠ "" ∧ e.object = e.otherObject ∧ ¬e.conflict ∧
    (e.detail ∨ (e.actor ≠ "" ∧ e.actor = e.otherActor)) := by
  simp only [related,decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2.2

theorem veto (e : Edge) (h : e.conflict) : related e = false := by
  simp [related,h]

-- Day zero means unavailable. Each selected date must belong to its own slot.
def ownDay (p : Bindings.Pick) : Nat := if Bindings.usable p then p.day else 0

theorem owned (p : Bindings.Pick) (h : 0 < ownDay p) :
    p.slot = p.owner ∧ ownDay p = p.day ∧ p.count = 1 := by
  unfold ownDay at *
  split at h
  · rename_i ok
    have t := Bindings.uniqueOwner p ok
    exact ⟨t.2.2.2.2, if_pos ok, t.2.2.1⟩
  · contradiction

theorem noPlan (p : Bindings.Pick) (h : 2 < p.test.timeRole) :
    ownDay p = 0 := by simp [ownDay,Bindings.constraints p h]

theorem bothDates (p : Bindings.Pair) (h : 0 < Bindings.elapsed p) :
    ownDay p.a = p.a.day ∧ ownDay p.b = p.b.day := by
  have g := Bindings.grounded p h
  exact ⟨if_pos g.1, if_pos g.2.1⟩

structure Report where
  observed : Nat
  received : Nat
  cut : Nat
  deriving Lean.FromJson

-- Encode minutes as minute+1. Zero is missing, including when receipt is known.
def sighting (r : Report) : Nat :=
  if r.observed ≤ r.received ∧ r.received ≤ r.cut then r.observed else 0

theorem asOf (r : Report) (h : 0 < sighting r) :
    sighting r = r.observed ∧ r.observed ≤ r.received ∧ r.received ≤ r.cut := by
  unfold sighting at *
  split at h
  · rename_i ok
    exact ⟨if_pos ok,ok⟩
  · contradiction

theorem noSubstitution (r : Report) (h : r.observed = 0) : sighting r = 0 := by
  simp [sighting,h]
end Stages

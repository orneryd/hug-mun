import Lean
namespace Bindings

-- One comparison concerns one source slot and one requested endpoint.
structure Test where
  who : String
  actor : String
  wanted : String
  role : String
  verb : String
  action : String
  objects : List String
  head : String
  kind : Nat
  timeRole : Nat
  ordinal : String
  position : String
  deriving Lean.FromJson

def matchesAll (x : Test) : Bool := decide (
  x.who ≠ "" ∧ x.who = x.actor ∧ x.wanted ≠ "" ∧ x.wanted = x.role ∧
  x.verb ≠ "" ∧ x.verb = x.action ∧ x.head ≠ "" ∧ x.head ∈ x.objects ∧
  x.kind > 0 ∧ x.kind = x.timeRole ∧ (x.ordinal = "" ∨ x.ordinal = x.position))

theorem participant (x : Test) (h : matchesAll x) :
    x.who ≠ "" ∧ x.who = x.actor ∧ x.wanted ≠ "" ∧ x.wanted = x.role := by
  simp only [matchesAll,decide_eq_true_eq] at h
  obtain ⟨a,b,c,d,_⟩ := h
  exact ⟨a,b,c,d⟩

theorem activity (x : Test) (h : matchesAll x) :
    x.verb ≠ "" ∧ x.verb = x.action ∧ x.head ≠ "" ∧ x.head ∈ x.objects := by
  simp only [matchesAll,decide_eq_true_eq] at h
  obtain ⟨_,_,_,_,a,b,c,d,_⟩ := h
  exact ⟨a,b,c,d⟩

theorem timing (x : Test) (h : matchesAll x) :
    x.kind > 0 ∧ x.kind = x.timeRole ∧ (x.ordinal = "" ∨ x.ordinal = x.position) := by
  simp only [matchesAll,decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2.2

structure Pick where
  test : Test
  scope : String
  slot : Nat
  owner : Nat
  count : Nat
  safe : Bool
  day : Nat
  deriving Lean.FromJson

-- 1 is occurrence, 2 decision, 3 schedule, 4 deadline. Day 0 is incomplete.
def usable (p : Pick) : Bool := decide (
  matchesAll p.test ∧ p.safe ∧ p.count = 1 ∧ p.slot > 0 ∧ p.slot = p.owner ∧
  p.day > 0 ∧ (p.test.timeRole = 1 ∨ p.test.timeRole = 2))

theorem uniqueOwner (p : Pick) (h : usable p) :
    matchesAll p.test ∧ p.safe ∧ p.count = 1 ∧ p.slot > 0 ∧ p.slot = p.owner := by
  simp only [usable,decide_eq_true_eq] at h
  obtain ⟨a,b,c,d,e,_⟩ := h
  exact ⟨a,b,c,d,e⟩

theorem incomplete (p : Pick) (h : p.day = 0) : usable p = false := by
  simp [usable,h]

theorem constraints (p : Pick) (h : 2 < p.test.timeRole) : usable p = false := by
  have a : p.test.timeRole ≠ 1 := by omega
  have b : p.test.timeRole ≠ 2 := by omega
  simp [usable,a,b]

structure Pair where
  a : Pick
  b : Pick
  path : Bool
  deriving Lean.FromJson

def elapsed (p : Pair) : Nat :=
  if usable p.a ∧ usable p.b ∧ p.a.scope = p.b.scope ∧ p.a.slot ≠ p.b.slot ∧
     p.path ∧ p.a.day < p.b.day then p.b.day - p.a.day else 0

theorem grounded (p : Pair) (h : 0 < elapsed p) :
    usable p.a ∧ usable p.b ∧ p.a.scope = p.b.scope ∧ p.a.slot ≠ p.b.slot ∧
    p.path ∧ p.a.day < p.b.day := by
  unfold elapsed at h
  split at h
  · assumption
  · contradiction

theorem arithmetic (p : Pair) (h : 0 < elapsed p) :
    p.a.day + elapsed p = p.b.day := by
  have g := grounded p h
  have s := g.2.2.2.2.2
  rw [elapsed, if_pos g]
  omega

end Bindings

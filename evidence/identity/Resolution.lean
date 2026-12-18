import Lean
namespace Resolution
open Lean

structure Observation where
  scope : String
  topic : String
  id : String
  turn : Nat
  offset : Nat
  deriving FromJson

structure Choice where
  incoming : Observation
  history : List Observation
  label : String
  index : String
  witness : Bool
  guarded : Bool
  deriving FromJson

def prior (x y : Observation) : Bool :=
  x.scope == y.scope && x.topic == y.topic && x.id != y.id &&
  (y.turn < x.turn || (x.turn == y.turn && y.offset < x.offset))

def attach (c : Choice) : Bool :=
  c.incoming.scope != "" && c.incoming.topic != "" && c.incoming.id != "" &&
  (c.label == "A" || c.label == "B" || c.label == "C") &&
  c.label == c.index && (!c.guarded || c.witness) &&
  0 < c.history.length && c.history.length ≤ 2 && c.history.all (prior c.incoming)

theorem earlier {c : Choice} (h : attach c) {y : Observation} (m : y ∈ c.history) :
    prior c.incoming y := by
  simp only [attach,Bool.and_eq_true,List.all_eq_true] at h
  exact h.2 y m

theorem isolated {c : Choice} (h : attach c) {y : Observation} (m : y ∈ c.history) :
    c.incoming.scope = y.scope ∧ c.incoming.topic = y.topic ∧ c.incoming.id ≠ y.id := by
  have k := earlier h m
  simp [prior] at k
  grind

theorem pastOnly {c : Choice} (h : attach c) {y : Observation} (m : y ∈ c.history) :
    y.turn < c.incoming.turn ∨ (c.incoming.turn = y.turn ∧ y.offset < c.incoming.offset) := by
  have k := earlier h m
  simp [prior] at k
  exact k.2

theorem choiceBound {c : Choice} (h : attach c) :
    c.label = c.index ∧ (c.label = "A" ∨ c.label = "B" ∨ c.label = "C") := by
  simp [attach] at h
  grind

theorem noMerge {c : Choice} (h : c.label = "D" ∨ c.label = "R" ∨ c.label = "U") :
    attach c = false := by
  rcases h with h|h|h <;> simp [attach,h]

theorem historyBound {c : Choice} (h : attach c) :
    0 < c.history.length ∧ c.history.length ≤ 2 := by
  simp only [attach,Bool.and_eq_true,decide_eq_true_eq] at h
  grind

theorem extraEvidence {c : Choice} (h : attach c) (k : c.guarded) : c.witness := by
  simp [attach,k] at h
  grind

theorem stricter {c : Choice} (h : attach {c with guarded := true}) :
    attach {c with guarded := false} := by
  simp [attach] at *
  grind

-- Each decision adds an assignment, with no mutation of earlier observations.
def assign (c : Choice) (selected : String) :=
  if attach c then selected else c.incoming.id

theorem keepSeparate {c : Choice} (h : attach c = false) (s : String) :
    assign c s = c.incoming.id := by simp [assign,h]

theorem noRewrite (xs : List (String × String)) (c : Choice) (s : String) :
    ((c.incoming.id,assign c s) :: xs).tail = xs := by rfl

def resolve (c : Choice) := attach c
end Resolution

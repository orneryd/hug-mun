import Lean

namespace Semantics
open Lean

-- Source anchoring, the qualifier scan and separation witnesses are supplied
-- by the host. A selected history remains an advisory link.
structure Point where
  scope : String
  source : String
  turn : Nat
  anchored : Bool
  deriving FromJson

structure Request where
  current : Point
  history : List Point
  role : String
  choice : String
  index : String
  numeric : Bool
  veto : Bool
  witness : Bool
  separate : Bool
  deriving FromJson

def supported (r : Request) : Bool :=
  r.numeric && r.current.anchored && r.current.scope != "" &&
    r.current.source != "" && 0 < r.current.turn

def meaning (r : Request) : String :=
  if supported r then
    match r.role with
    | "E" => if r.veto then "X" else "E"
    | "U" => "U"
    | "L" => "L"
    | "T" => "T"
    | "D" => "D"
    | "A" => "A"
    | _ => "X"
  else "X"

def prior (x y : Point) : Bool :=
  y.anchored && y.scope == x.scope && y.source != "" &&
  y.source != x.source && 0 < y.turn && y.turn < x.turn

def attach (r : Request) : Bool :=
  supported r && (r.choice == "A" || r.choice == "B" || r.choice == "C") &&
  r.choice == r.index && r.witness && !r.separate &&
  0 < r.history.length && r.history.length ≤ 2 && r.history.all (prior r.current)

def decideClaim (r : Request) : String × Bool := (meaning r, attach r)

theorem exactSupported {r : Request} (h : meaning r = "E") :
    supported r ∧ r.role = "E" ∧ r.veto = false := by
  unfold meaning at h
  split at h
  · split at h <;> simp_all
  · contradiction

theorem qualifiedCannotBecomeExact {r : Request} (h : r.role ≠ "E") :
    meaning r ≠ "E" := fun ok => h (exactSupported ok).2.1

theorem vetoWins {r : Request} (h : r.veto) : meaning r ≠ "E" := by
  intro ok
  have s := (exactSupported ok).2.2
  simp_all

theorem exactAnchored {r : Request} (h : meaning r = "E") :
    r.current.anchored ∧ r.numeric := by
  have s := (exactSupported h).1
  simp [supported] at s
  grind

theorem earlierOnly {r : Request} {p : Point} (h : attach r) (m : p ∈ r.history) :
    p.scope = r.current.scope ∧ p.source ≠ r.current.source ∧
    p.turn < r.current.turn ∧ p.anchored := by
  simp only [attach,Bool.and_eq_true,List.all_eq_true] at h
  have t := h.2 p m
  simp [prior] at t
  grind

theorem menuBound {r : Request} (h : attach r) :
    r.index = r.choice ∧ (r.choice = "A" ∨ r.choice = "B" ∨ r.choice = "C") ∧
    0 < r.history.length ∧ r.history.length ≤ 2 := by
  simp [attach] at h
  grind

theorem independentWitness {r : Request} (h : attach r) :
    r.witness ∧ r.separate = false := by
  simp [attach] at h
  grind

theorem separationWins {r : Request} (h : r.separate) : attach r = false := by
  simp [attach,h]

theorem noHistory (r : Request) : attach {r with history := []} = false := by
  simp [attach]

theorem meaningCannotLink (r : Request) (code : String) :
    attach {r with role := code} = attach r := rfl

theorem linkCannotChangeMeaning (r : Request) (code : String) :
    meaning {r with choice := code} = meaning r := rfl

end Semantics

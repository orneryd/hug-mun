import Lean

namespace Shared
open Lean

structure Request where
  scope : String
  other : String
  source : String
  target : String
  turn : Nat
  reported : Nat
  subject : String
  participant : String
  kind : String
  happened : Bool
  denied : Bool
  apart : Bool
  uniqueOwner : Bool
  deriving FromJson

-- A facet is a reference, never a rewrite of either source.
def eligible (r : Request) : Prop :=
  r.scope ≠ "" ∧ r.scope = r.other ∧ r.source ≠ r.target ∧
  r.source ≠ "" ∧ r.target ≠ "" ∧
  0 < r.turn ∧ r.turn = r.reported ∧
  (r.subject = "" ∨ r.participant = "" ∨ r.subject = r.participant) ∧
  (r.kind = "CAUSED" ∨ r.kind = "RESULTED_IN") ∧
  r.happened = true ∧ r.denied = false ∧ r.apart = false ∧ r.uniqueOwner = true

instance (r : Request) : Decidable (eligible r) := by unfold eligible; infer_instance

def verdict (r : Request) : Bool := decide (eligible r)

theorem accepted (r : Request) : verdict r = true ↔ eligible r := by
  simp [verdict]

theorem sameReport (r : Request) (h : verdict r = true) :
    r.scope = r.other ∧ r.turn = r.reported ∧ r.source ≠ r.target := by
  have := (accepted r).mp h
  unfold eligible at this
  exact ⟨this.2.1, this.2.2.2.2.2.2.1, this.2.2.1⟩

theorem conflict (r : Request) (a : r.subject ≠ "") (b : r.participant ≠ "")
    (c : r.subject ≠ r.participant) : verdict r = false := by
  simp [verdict, eligible, a, b, c]

theorem separate (r : Request) (h : r.apart = true ∨ r.uniqueOwner = false) :
    verdict r = false := by
  rcases h with h | h <;> simp [verdict, eligible, h]

theorem explicitKind (r : Request) (h : verdict r = true) :
    r.kind = "CAUSED" ∨ r.kind = "RESULTED_IN" := by
  exact ((accepted r).mp h).2.2.2.2.2.2.2.2.1

theorem noPlan (r : Request) (h : r.happened = false ∨ r.denied = true) :
    verdict r = false := by
  rcases h with h | h <;> simp [verdict, eligible, h]

-- Model an append-only packet. The caller measures the rendered candidate.
def extend (old extra : List String) (size cap : Nat) :=
  if size ≤ cap then old ++ extra else old

theorem preserves (old extra : List String) (size cap : Nat)
    (x : String) (h : x ∈ old) : x ∈ extend old extra size cap := by
  unfold extend
  split <;> simp [h]

theorem oversized (old extra : List String) (size cap : Nat) (h : cap < size) :
    extend old extra size cap = old := by
  simp [extend, Nat.not_le.mpr h]

end Shared

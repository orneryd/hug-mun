import Recheck
open Lean Recheck
structure Trial where
  edges : List Edge
  seeds : List Nat
  nodes : List Nat
  cap : Nat
  deriving FromJson

def classify (t : Trial) : Option (List Nat) := do
  let allHits ← certify t.edges t.seeds t.nodes t.cap
  let hardHits ← certify (t.edges.filter Edge.hard) t.seeds t.nodes t.cap
  return t.nodes.map fun x => if x ∈ hardHits then 2 else if x ∈ allHits then 1 else 0

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map classify)).compress

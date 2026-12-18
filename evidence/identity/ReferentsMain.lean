import Referents
open Lean Referents

structure Case where
  choice : Choice
  tick : Nat
  edits : List Edit
  reads : List Nat
  deriving FromJson

def run (c : Case) : Json :=
  let init : History := match choose c.choice with
    | none => []
    | some x => [⟨c.tick,x⟩]
  let log := c.edits.foldl revise init
  toJson (c.reads.map (asOf log))

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map run)).compress

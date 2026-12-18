import Provenance
open Lean Provenance

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Input)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun i =>
    [toJson (creates i.item), toJson (parent i), toJson (retract i), toJson (corroborates i)])).compress

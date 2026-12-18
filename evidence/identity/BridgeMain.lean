import Bridge
open Lean Bridge
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Edge)) with
  | .error err => throw (IO.userError err)
  | .ok edges => IO.println (toJson (edges.map fun e => (successor e, projection e))).compress

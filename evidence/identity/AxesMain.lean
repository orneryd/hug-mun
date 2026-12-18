import Axes
open Lean Axes
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Input)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun r => (observed r, projected r))).compress

import Neighbor
open Lean Neighbor
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array (List Input))) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun rs =>
      (rs.map accept, extend 0 (rs.filterMap accept), guarded rs))).compress

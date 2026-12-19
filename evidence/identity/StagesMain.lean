import Stages
open Lean Stages
structure Batch where
  edges : Array Edge
  picks : Array Bindings.Pick
  reports : Array Report
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok xs => IO.println (Json.arr #[toJson (xs.edges.map related), toJson (xs.picks.map ownDay), toJson (xs.reports.map sighting)]).compress
  | .error err => throw (IO.userError err)

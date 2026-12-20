import EventPrecision
open Lean EventPrecision

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List (Evidence × List (List Bool)))) with
  | .ok xs => IO.println (toJson (xs.map fun (e,ws) =>
      #[event e, day e, site e, possible e ws])).compress
  | .error err => throw (IO.userError err)

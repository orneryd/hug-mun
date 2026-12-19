import FactTimes
open Lean FactTimes

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Request)) with
  | .ok xs => IO.println (toJson (xs.map fun r => #[toJson (ready r.a r.cut),toJson (ready r.b r.cut),toJson (gap r)])).compress
  | .error err => throw (IO.userError err)

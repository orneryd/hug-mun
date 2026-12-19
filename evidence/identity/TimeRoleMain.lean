import TimeRole
open Lean TimeRole
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Evidence)) with
  | .error err => throw (IO.userError err)
  | .ok ts => IO.println (toJson (ts.map accept)).compress

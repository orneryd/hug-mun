import FieldHistory
open Lean FieldHistory
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .error err => throw (IO.userError err)
  | .ok ts => IO.println (toJson (ts.map fun t => readAt t.slot t.cut t.log)).compress

import AssertionWalk
open Lean AssertionWalk

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map answer)).compress

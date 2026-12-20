import Retention
open Lean Retention

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Check)) with
  | .ok xs => IO.println (toJson (xs.map retain)).compress
  | .error err => throw (IO.userError err)

import Conditional
open Lean Milestone Conditional

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array (Link × Link))) with
  | .error err => throw (IO.userError err)
  | .ok pairs => IO.println (toJson (pairs.map fun p => scenarios p.1 p.2)).compress

import Clarification
open Lean Clarification

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List Patch)) with
  | .ok ps => IO.println (toJson (ps.map fun p =>
      #[toJson (status p), toJson (value p), toJson (logAfter p [(p.owner,p.old)])])).compress
  | .error err => throw (IO.userError err)

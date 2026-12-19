import EventOrigin
open Lean EventOrigin

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Link)) with
  | .ok ts => IO.println (toJson (ts.map origin)).compress
  | .error err => throw (IO.userError err)

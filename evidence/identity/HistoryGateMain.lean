import HistoryGate
open Lean HistoryGate
structure Trial where
  request : Request
  records : List Row
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun t => target t.request t.records)).compress

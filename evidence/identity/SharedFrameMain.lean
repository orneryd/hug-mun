import SharedFrame
open Lean SharedFrame
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .error err => throw (IO.userError err)
  | .ok ts => IO.println (toJson (ts.map fun t => (SharedFrame.select t, order t))).compress

import Semantic
open Lean Premise Semantic

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .error err => throw (IO.userError err)
  | .ok data => IO.println (toJson (data.map fun c =>
      #[toJson (admits c.p c.r),toJson (blocked c.p c.xs),
        toJson (c.xs.filter (admits c.p)).length,toJson (rule c),toJson (promote c)])).compress

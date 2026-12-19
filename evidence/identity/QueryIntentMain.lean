import QueryIntent
open Lean QueryIntent

structure Case where
  ask : Nat
  qualified : Bool
  stored : Nat
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .ok ts => IO.println (toJson (ts.map fun c => project c.ask c.qualified c.stored)).compress
  | .error err => throw (IO.userError err)

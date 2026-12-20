import Clarification
open Lean Clarification

structure Group where
  mode : Nat
  count : Nat
  pairs : List Clarification.Pair
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List Group)) with
  | .ok gs => IO.println (toJson (gs.map fun g => merge g.mode g.count g.pairs)).compress
  | .error err => throw (IO.userError err)

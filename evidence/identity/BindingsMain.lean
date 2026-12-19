import Bindings
open Lean Bindings
structure Batch where
  tests : Array Test
  pairs : Array Pair
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok xs => IO.println (toJson (xs.tests.map matchesAll, xs.pairs.map elapsed)).compress
  | .error err => throw (IO.userError err)

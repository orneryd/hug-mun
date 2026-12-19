import LinkedAction
open Lean LinkedAction
structure Pick where
  keys : List Nat
  existing : Nat
  deriving FromJson

structure Batch where
  checks : Array Check
  picks : Array Pick
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b => IO.println (toJson (b.checks.map eligible,b.picks.map fun p => select p.keys p.existing)).compress
  | .error err => throw (IO.userError err)

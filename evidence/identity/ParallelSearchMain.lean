import ParallelSearch
open Lean ParallelSearch

structure Case where
  left : List Nat
  right : List Nat
  sizes : List (Nat × Nat)
  slots : Nat
  budget : Nat
  feasible : List Nat
  conflict : Bool
  deriving FromJson

def check (c : Case) : Json :=
  let cost := fun id => (c.sizes.lookup id).getD (c.budget+1)
  let xs := merge cost c.left c.right c.slots c.budget
  toJson (xs,issue xs c.feasible c.conflict)

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .ok cases => IO.println (toJson (cases.map check)).compress
  | .error err => throw (IO.userError err)

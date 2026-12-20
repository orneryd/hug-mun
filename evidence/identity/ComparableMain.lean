import Comparable
open Lean ComparableIdentity

structure Batch where
  pairs : List (Request × Request)
  leads : List Evidence
  symbols : List (Nat × Nat)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok x => IO.println (toJson #[
      toJson (x.pairs.map fun p => #[joint p.1 p.2,joint p.2 p.1]),
      toJson (x.leads.map fun e => #[support e,veto e]),
      toJson (x.symbols.map fun p => corroborate p.1 p.2)
    ]).compress
  | .error err => throw (IO.userError err)

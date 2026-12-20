import SourceWitness
open Lean SourceWitness

structure Batch where
  pairs : List (Bound × Bound)
  reports : List (Nat × Nat × Bool)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok data =>
    let results := data.pairs.map fun (a,b) => (pointer a b, verified a b)
    let controls := data.reports.map fun (w,l,u) => movement w l u
    IO.println (toJson (results,controls)).compress
  | .error e => throw (IO.userError e)

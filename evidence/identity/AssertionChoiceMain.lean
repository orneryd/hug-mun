import AssertionChoice
open Lean AssertionChoice

structure Batch where
  pairs : List (Candidate × Candidate)
  reports : List (Nat × Nat)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok data =>
    let results := data.pairs.map fun (a,b) => (elapsed a b, checked a b)
    let controls := data.reports.map fun (a,b) => movement a b
    IO.println (toJson (results,controls)).compress
  | .error e => throw (IO.userError e)

import Requery
open Lean Requery
structure Batch where
  packs : List Pack
  reports : List Report
  choices : List (List Nat × List Nat)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b => IO.println (toJson #[toJson (b.packs.map safe), toJson (b.reports.map permit),
    toJson (b.choices.map fun c => assign c.1 c.2)]).compress
  | .error err => throw (IO.userError err)

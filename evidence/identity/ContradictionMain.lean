import Contradiction
open Lean Contradiction
structure Batch where
  pairs : List (Request × Request)
  options : List (List Candidate)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b => IO.println (toJson #[
      toJson (b.pairs.map fun p => #[joint p.1 p.2, joint p.2 p.1]),
      toJson (b.options.map fun group => (group.filter fun c => !blocked c).map Candidate.uid)
    ]).compress
  | .error err => throw (IO.userError err)

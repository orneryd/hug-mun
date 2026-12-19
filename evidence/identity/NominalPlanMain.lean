import NominalPlan
open Lean NominalPlan

structure Batch where
  phrases : Array Phrase
  requests : Array Request
  deriving FromJson

def result (x : Request) : Nat :=
  match usePlan x with
  | .omit => 0
  | .related => 1
  | .schedule => 2
  | .exact _ => 3

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b => IO.println (toJson (b.phrases.map proposed, b.requests.map result)).compress
  | .error err => throw (IO.userError err)

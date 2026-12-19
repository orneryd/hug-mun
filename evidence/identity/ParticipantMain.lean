import Participant
open Lean Participant

structure Batch where
  edges : Array Edge
  pairs : Array Pair
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b => IO.println (toJson (b.edges.map supports, b.pairs.map relation)).compress
  | .error err => throw (IO.userError err)

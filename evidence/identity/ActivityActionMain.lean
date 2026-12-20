import ActivityAction
open Lean ActivityAction

structure Batch where
  pairs : List Pair
  choices : List (Nat × List Nat)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b =>
    let scores := b.pairs.map fun p =>
      [(false,false),(true,false),(true,true)].map fun (f,s) =>
        (matchesAction f s p, evidence f s p)
    IO.println (toJson (scores,b.choices.map fun (k,l) => releaseChoice k l)).compress
  | .error err => throw (IO.userError err)

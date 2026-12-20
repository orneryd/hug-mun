import ClaimLinks
open Lean ClaimLinks

structure Batch where
  gates : List Gate
  fields : List (Nat × Nat)
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b => IO.println (toJson #[
      toJson (b.gates.map fun g => #[toJson (wanted g), toJson (supplement g), toJson (accepted g), toJson (g.links.map admissible)]),
      toJson (b.fields.map fun p => keep p.1 p.2)
    ]).compress
  | .error err => throw (IO.userError err)

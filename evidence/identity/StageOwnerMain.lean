import StageOwner
open Lean StageOwner

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List Query)) with
  | .ok gs => IO.println (toJson (gs.map fun q =>
      ((candidates q).map (·.uid), selectOne q))).compress
  | .error err => throw (IO.userError err)

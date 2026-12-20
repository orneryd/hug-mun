import QualifierScope
open Lean QualifierScope
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List (Reading × Reading))) with
  | .ok xs => IO.println (toJson (xs.map fun x =>
      #[free 1 x.1,free 2 x.1,free 1 x.2,free 2 x.2,admit x.1,admit x.2,together x.1 x.2])).compress
  | .error err => throw (IO.userError err)

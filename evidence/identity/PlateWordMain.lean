import PlateWord
open Lean PlateWord
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List Test)) with
  | .ok xs => IO.println (toJson (xs.map admit)).compress
  | .error err => throw (IO.userError err)

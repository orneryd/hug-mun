import SpeechRole
open Lean SpeechRole

structure Case where
  x : Fields
  vote : Bool
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .ok ts => IO.println (toJson (ts.map fun c => output c.x ++ [agree c.x c.vote])).compress
  | .error err => throw (IO.userError err)

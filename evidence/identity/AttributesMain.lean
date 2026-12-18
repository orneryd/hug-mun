import Attributes
open Lean Attributes

structure Check where
  e : Evidence
  vote : String
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Check)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun c =>
      #[toJson (c.e.fields.map clash),toJson (c.e.fields.map gap),
        toJson (status c.e),toJson (joint c.e c.vote)])).compress

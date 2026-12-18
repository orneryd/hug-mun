import Endpoints
open Lean Endpoints

structure Trial where
  a : End
  b : End
  path : List Edge
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun t =>
      #[toJson (accepts t.a),toJson (accepts t.b),toJson (joinOK t.a t.b t.path),
        toJson (elapsed t.a t.b t.path)])).compress

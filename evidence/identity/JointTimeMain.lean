import JointTime
open Lean JointTime
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .ok ts => IO.println (toJson (ts.map assign)).compress
  | .error _ =>
    match (Json.parse line).bind (fromJson? (α := Array Clock)) with
    | .ok ts => IO.println (toJson (ts.map observation)).compress
    | .error err => throw (IO.userError err)

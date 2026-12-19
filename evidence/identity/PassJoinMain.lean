import PassJoin
open Lean PassJoin
structure Row where
  trial : Trial
  clock : JointTime.Clock
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .ok ts => IO.println (toJson (ts.map joinable)).compress
  | .error _ =>
    match (Json.parse line).bind (fromJson? (α := Array Row)) with
    | .ok ts => IO.println (toJson (ts.map fun x => checkedClock x.trial x.clock)).compress
    | .error _ =>
      match (Json.parse line).bind (fromJson? (α := Array Citation)) with
      | .ok xs => IO.println (toJson (xs.map supportedLink)).compress
      | .error err => throw (IO.userError err)

import Premise
open Lean Premise

structure Input where
  p : Claim
  xs : List Claim
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Input)) with
  | .error err => throw (IO.userError err)
  | .ok data => IO.println (toJson (data.map fun t =>
      (t.xs.map (admits t.p),blocked t.p t.xs,grade t.p t.xs))).compress

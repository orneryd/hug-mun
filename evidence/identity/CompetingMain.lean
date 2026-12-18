import Competing
open Lean Competing

structure Replay where
  rows : List Pair
  gap : Option Nat
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Replay)) with
  | .error err => throw (IO.userError err)
  | .ok cases => IO.println (toJson (cases.map fun r =>
      (r.rows.map competing, withhold r.rows r.gap))).compress

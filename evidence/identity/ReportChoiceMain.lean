import ReportChoice
open Lean ReportChoice

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List (Bool × List Nat))) with
  | .ok xs => IO.println (toJson (xs.map fun x => assign x.1 x.2)).compress
  | .error err => throw (IO.userError err)

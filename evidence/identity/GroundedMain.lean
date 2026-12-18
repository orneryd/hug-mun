import Grounded
open Lean Grounded
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Claim)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map fun r => (decide (exact r.dateQuote ∧ exact r.durationQuote), admit r))).compress

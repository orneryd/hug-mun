import Reconstruct
open Lean Reconstruct
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Claim)) with
  | .ok xs => IO.println (toJson (xs.map fun x => #[allowed x,happened x,dated x])).compress
  | .error err => throw (IO.userError err)

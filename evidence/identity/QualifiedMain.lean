import Qualified
open Lean Qualified

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Check)) with
  | .ok xs => IO.println (toJson (xs.map fun c =>
      #[toJson (resolve c), toJson (retain c), toJson (assertible c), toJson (donors c).length])).compress
  | .error err => throw (IO.userError err)

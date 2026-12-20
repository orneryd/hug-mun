import Reconsider
open Lean Reconsider
structure Row where
  a : Bid
  b : Bid
  checked : Nat
  verified : Bool
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Row)) with
  | .ok xs => IO.println (toJson (xs.map fun r =>
    #[choose r.a r.b, issue (choose r.a r.b) r.checked r.verified])).compress
  | .error err => throw (IO.userError err)

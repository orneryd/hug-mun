import ClaimAgreement
open Lean ClaimAgreement
structure Case where
  view : View
  claims : List (Claim String)
  epsilon : Nat
  measurements : List Measurement
  deriving FromJson
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .error err => throw (IO.userError err)
  | .ok ts => IO.println (toJson (ts.map fun t =>
      (unique (candidates t.view t.claims),permit t.epsilon t.measurements))).compress

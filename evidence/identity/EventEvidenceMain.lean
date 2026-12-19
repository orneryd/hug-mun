import EventEvidence
open Lean EventEvidence

structure Case where
  xs : List Report
  group : Bool
  focus : Bool
  lead : Nat
  deriving FromJson

def check (c : Case) : List Nat :=
  (resolves c.xs c.group c.focus c.lead).toNat ::
    (retained c.xs c.focus).map (·.uid)

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .ok ts => IO.println (toJson (ts.map check)).compress
  | .error err => throw (IO.userError err)

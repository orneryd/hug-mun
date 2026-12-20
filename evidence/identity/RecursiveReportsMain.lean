import RecursiveReports
open Lean RecursiveReports

structure Check where
  pool : List Nat
  hits : List Nat
  hard : Bool
  conflict : Bool
  expected : List Nat
  deriving Lean.FromJson

def main : IO Unit := do
  let input ← IO.getStdin
  let raw ← input.getLine
  let pairs ← input.getLine
  match (Json.parse raw).bind (fromJson? (α := List Check)),
        (Json.parse pairs).bind (fromJson? (α := List (Option Nat × Option Nat))) with
  | .ok checks, .ok choices =>
    unless checks.length == 40 && choices.length == 200 do
      throw (IO.userError "wrong input size")
    for c in checks do
      unless narrow c.pool c.hits c.hard c.conflict == c.expected do
        throw (IO.userError "fragment policy mismatch")
    IO.println (toJson (choices.map fun (a,b) => reconcile a b)).compress
  | _,_ => throw (IO.userError "invalid input")

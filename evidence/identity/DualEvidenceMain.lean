import DualEvidence
open Lean DualEvidence

structure Ranking where
  original : List Nat
  support : List Nat
  expected : List Nat
  deriving Lean.FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List Ranking)) with
  | .ok items =>
    unless items.length == 400 do throw (IO.userError "missing rankings")
    for item in items do
      unless rank item.support.contains item.original == item.expected do
        throw (IO.userError "different ranking")
    IO.println "400 rankings agree"
  | .error e => throw (IO.userError e)

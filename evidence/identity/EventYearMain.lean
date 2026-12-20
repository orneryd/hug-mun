import Lean
import EventYear
open Lean EventYear

structure Check where
  values : List Nat
  blocked : Bool
  expected : Option Nat
  deriving Lean.FromJson

def main : IO Unit := do
  let input ← IO.getStdin
  let raw ← input.getLine
  match (Json.parse raw).bind (fromJson? (α := List Check)) with
  | .ok checks =>
    unless checks.length == 3200 do throw (IO.userError "expected 3200 decisions")
    for c in checks do
      unless agreed c.values c.blocked == c.expected do
        throw (IO.userError "consensus mismatch")
    IO.println s!"{checks.length} consensus decisions checked"
  | .error e => throw (IO.userError e)

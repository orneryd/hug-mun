import Lean
import RoleMatch
open Lean RoleMatch

def main : IO Unit := do
  let input ← IO.getStdin
  let decisions : List (List Nat) ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
  let pairs : List (List Nat) ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
  let diff : List (List Nat) ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
  let hits : List (List Nat) ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
  let tests : List Nat ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
  unless diff.length == 66 && certificate diff hits tests do throw (IO.userError "invalid observation certificate")
  IO.println s!"{diff.length} assignment pairs, {tests.length} necessary observations"
  unless (← input.getLine).isEmpty do throw (IO.userError "unexpected records")
  for row in decisions do
    let [n,v] := row | throw (IO.userError "bad selection")
    unless choose n == v do throw (IO.userError "selection mismatch")
  for row in pairs do
    let [n,k,v] := row | throw (IO.userError "bad comparison")
    unless k ≤ n && unanimous n k == v do throw (IO.userError "history mismatch")
  unless decisions.length > 4000 && pairs.length ≥ 153 do throw (IO.userError "missing cases")
  IO.println s!"{decisions.length} selections and {pairs.length} history comparisons checked"

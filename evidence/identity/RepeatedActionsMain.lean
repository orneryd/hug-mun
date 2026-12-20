import Lean
import RepeatedActions
open Lean RepeatedActions

def main : IO Unit := do
  let input ← IO.getStdin
  let mut count := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let rows : List (List Nat) ← IO.ofExcept (Json.parse line >>= fromJson?)
    for row in rows do
      let [s,v,b,c,n,r] := row | throw (IO.userError "missing fields")
      unless [s,v,b,c].all (· ≤ 1) do throw (IO.userError "nonbinary flag")
      unless weight (s == 1) (v == 1) (b == 1) (c == 1) n == r do
        throw (IO.userError "field gate mismatch")
      count := count + 1
  unless count > 0 do throw (IO.userError "empty audit")
  IO.println s!"{count} field comparisons checked"

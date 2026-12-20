import Lean
import ActorContext
open Lean ActorContext

def main : IO Unit := do
  let input ← IO.getStdin
  let mut count := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let rows : List (List Nat) ← IO.ofExcept (Json.parse line >>= fromJson?)
    for row in rows do
      let [k,s,e,a,n,r] := row | throw (IO.userError "missing actor fields")
      unless [k,s,e,a,r].all (· ≤ 1) do throw (IO.userError "nonbinary flag")
      unless propose (k == 1) (s == 1) (e == 1) (a == 1) n == (r == 1) do
        throw (IO.userError "actor gate mismatch")
      count := count + 1
  unless count > 4000 do throw (IO.userError "missing cases")
  IO.println s!"{count} decisions checked"

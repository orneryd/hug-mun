import Lean
import IsolatedPick
open Lean IsolatedPick

def main : IO Unit := do
  let stream ← IO.getStdin
  let mut counts := 0
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    let checks : List (List Nat) ← IO.ofExcept (Json.parse line >>= fromJson?)
    for row in checks do
      let [kind,a,b,c,expected] := row | throw (IO.userError "missing field")
      let result ← match kind with
        | 1 => pure (vote a b c)
        | 0 => do
          unless c ≤ 1 do throw (IO.userError "invalid gate")
          pure (accept a b (c == 1))
        | _ => throw (IO.userError "unrecognized operation")
      unless result == expected do throw (IO.userError "mismatch")
      counts := counts + 1
  unless counts > 0 do throw (IO.userError "empty run")
  IO.println s!"{counts} decisions checked"

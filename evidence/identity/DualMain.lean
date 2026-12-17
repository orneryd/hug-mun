import Dual
open Lean Dual

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match (Json.parse line).bind (fromJson? (α := Array Pair)) with
    | .error err => throw (IO.userError err)
    | .ok pairs => output.putStrLn (toJson (pairs.map admit)).compress
    output.flush

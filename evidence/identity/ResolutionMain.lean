import Resolution
open Lean Resolution

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match (Json.parse line).bind (fromJson? (α := Array Choice)) with
    | .error err => throw (IO.userError err)
    | .ok rows => output.putStrLn (toJson (rows.map resolve)).compress
    output.flush

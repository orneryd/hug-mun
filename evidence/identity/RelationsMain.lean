import Relations
open Lean Relations

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match (Json.parse line).bind (fromJson? (α := Array Candidate)) with
    | .error err => throw (IO.userError err)
    | .ok rows => output.putStrLn (toJson (rows.map (fun c => (edges c).map name))).compress
    output.flush

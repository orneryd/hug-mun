import Frames
open Lean Frames

def respond (line : String) : Except String String := do
  let ps : Array Proposal ← fromJson? (← Json.parse line)
  return (toJson (ps.map classify)).compress

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match respond line with
    | .error err => throw (IO.userError err)
    | .ok reply => output.putStrLn reply
    output.flush

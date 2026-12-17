import Provisional
open Lean Provisional

structure TrackInput where
  registry : Registry
  revisions : List Revision
  windows : List (Nat × Nat)
  deriving FromJson

def snapshot (r : Registry) (log : Log) (window : Nat × Nat) : Json :=
  toJson (r.sources.map fun s => read log s.id window.1 window.2)

def evaluate (s : TrackInput) : Json :=
  let log := ingest s.registry [] s.revisions
  Json.mkObj [("count",toJson log.length), ("clock",toJson (clock log)),
    ("retained",toJson (log.reverse.map Revision.recorded)),
    ("views",toJson (s.windows.map (snapshot s.registry log)))]

def respond (line : String) : Except String String := do
  let streams : Array TrackInput ← fromJson? (← Json.parse line)
  return (toJson (streams.map evaluate)).compress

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

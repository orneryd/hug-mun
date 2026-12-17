import Occurrence
open Lean Occurrence

structure Query where
  known : Nat
  subject : String
  field : String
  deriving FromJson
structure Batch where
  events : Array Event
  auth : List Permit
  reads : Array Query
  deriving FromJson

def respond (line : String) : Except String String := do
  let b : Batch ← fromJson? (← Json.parse line)
  let log := b.events.foldl (post b.auth) []
  let rows := log.reverse.map fun x =>
    (x.event.recorded, classify x.event.cues, x.writes)
  let answers := b.reads.map fun q => Occurrence.read log q.known q.subject q.field
  return (Json.mkObj [("rows",toJson rows),("answers",toJson answers)]).compress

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

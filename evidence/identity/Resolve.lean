import Minimum
open Lean Minimum

structure Trial where
  a : Mention
  b : Mention
  vote : String
  auth : Admission.History
  prior : Admission.History
  change : Option Admission.Change
  deriving FromJson

structure Work where
  mentions : Array Mention
  trials : Array Trial
  relations : Array (List (Nat × Nat))
  deriving FromJson

def report (m : Mention) : Json :=
  Json.mkObj [("key",toJson (identify m)), ("minimum",toJson (minimum m.context m.facts))]

def inspectTrial (t : Trial) : Json :=
  let decision := match Admission.decidePair (link t.a t.b t.vote) with
    | .verified => "verified"
    | .candidate => "candidate"
    | .review => "review"
    | .reject => "reject"
  let history := match t.change with
    | none => t.prior
    | some c => write t.a t.b t.vote t.auth t.prior c
  Json.mkObj [("verdict",toJson decision),("history",toJson history)]

def respond (line : String) : Except String String := do
  let w : Work ← fromJson? (← Json.parse line)
  -- This exhaustive instrument is for small controlled evidence sets only.
  if w.mentions.any (fun m => m.facts.length > 10) then throw "exhaustive limit exceeded"
  return (Json.mkObj [("mentions", toJson (w.mentions.map report)),
    ("trials",toJson (w.trials.map inspectTrial)),
    ("relations",toJson (w.relations.map together))]).compress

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

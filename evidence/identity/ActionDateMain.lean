import ActionDate
open Lean ActionDate

def label (x : Evidence) : String :=
  match route x with
  | .skip => "skip"
  | .separate => "separate"
  | .clarify => "clarify"
  | .retain => "retain"

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Evidence)) with
  | .ok xs => IO.println (toJson (xs.map label)).compress
  | .error err => throw (IO.userError err)

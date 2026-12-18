import Lead
open Lean Lead

def runRow (r : Json) : Except String Json := do
  let x : Joint.Input ← fromJson? r
  let s : Support ← fromJson? r
  return toJson (Joint.ready x, (verified s x).map parts)

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fun r => r.getArr?.bind (fun rows => rows.mapM runRow)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson rows).compress

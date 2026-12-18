import SourceVoice
open Lean SourceVoice

structure Query where
  mode : String
  origin : String
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Query)) with
  | .error err => throw (IO.userError err)
  | .ok rows => IO.println (toJson (rows.map (fun r => voice r.mode r.origin))).compress

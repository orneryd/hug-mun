import AnswerGate
open Lean AnswerGate

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Trial)) with
  | .ok ts => IO.println (toJson (ts.map result)).compress
  | .error err => throw (IO.userError err)

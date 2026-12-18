import Request
open Lean Request
structure Trial where
  flags : Array Flags
  options : Array (List Nat × List Nat)
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Trial)) with
  | .error err => throw (IO.userError err)
  | .ok b => IO.println (toJson (b.flags.map classify, b.options.map fun o => choose o.1 o.2)).compress

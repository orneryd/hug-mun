import EpochGate
open Lean EpochGate
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Span × Array Pair)) with
  | .error err => throw (IO.userError err)
  | .ok (s,p) => IO.println (toJson (s.map finish, p.map elapsed)).compress

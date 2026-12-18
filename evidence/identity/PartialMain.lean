import Partial
open Lean Fields Partial

structure Check where
  q : Event
  a : Event
  b : Event
  overlap : Nat
  copy : Bool
  deriving FromJson

structure Batch where
  checks : Array Check
  decisions : Array Decision
  deriving FromJson

def runCheck (t : Check) : Json :=
  let w := witness t.a t.b t.overlap t.copy
  toJson [compatible t.q t.a, link t.a t.b, w, confirms t.q t.a t.b w]

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .error err => throw (IO.userError err)
  | .ok b => IO.println (toJson (b.checks.map runCheck, b.decisions.map resolve)).compress

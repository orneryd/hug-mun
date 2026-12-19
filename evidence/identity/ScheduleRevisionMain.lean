import ScheduleRevision
open Lean ScheduleRevision

structure Batch where
  links : Array Link
  offers : Array Offer
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .ok b =>
    IO.println (toJson (b.links.map linked, b.offers.map fun x => [role x, exactDay x])).compress
  | .error err => throw (IO.userError err)

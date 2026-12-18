import Lifecycle
open Lean Lifecycle
structure Proposal where
  context : Bool
  disputed : Bool
  names : List String
  deriving FromJson
structure Trial where
  edits : Array Case
  links : Array Link
  proposals : Array Proposal
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Trial)) with
  | .error err => throw (IO.userError err)
  | .ok t => IO.println (toJson [toJson (t.edits.map result), toJson (t.links.map verify), toJson (t.proposals.map fun p => propose p.context p.disputed p.names)]).compress

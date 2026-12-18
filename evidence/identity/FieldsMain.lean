import Fields
open Lean Fields

structure Trial where
  q : Event
  reports : Array Event
  deriving FromJson

structure Window where
  first : Event
  last : Event
  blocked : Bool
  deriving FromJson

structure Batch where
  trials : Array Trial
  windows : Array Window
  deriving FromJson

def runTrial (t : Trial) : Json :=
  let selected := t.reports.filter (fits t.q)
  toJson (t.reports.map (fits t.q), selected.any fun a => selected.any (rival t.q a))

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Batch)) with
  | .error err => throw (IO.userError err)
  | .ok b => IO.println (toJson (b.trials.map runTrial,
      b.windows.map fun w => gap w.first w.last w.blocked)).compress

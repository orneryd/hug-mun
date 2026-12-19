import OptionalHints
open Lean OptionalHints
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .error err => throw (IO.userError err)
  | .ok ts => IO.println (toJson (ts.map fun t =>
      (size t.base t.proposed,t.pools.map fun xs =>
        (view t.proposed xs).map fun x => (x.uid,x.passage,x.hint)))).compress

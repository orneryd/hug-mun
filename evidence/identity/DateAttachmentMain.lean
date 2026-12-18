import DateAttachment
open Lean DateAttachment
def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Array Case)) with
  | .error err => throw (IO.userError err)
  | .ok ts => IO.println (toJson (ts.map fun t =>
      (keep t.q t.m t.rival,role t.q t.m t.rival,dateAt t.q t.m t.rival))).compress

import ReportSpans
open Lean ReportSpans

def main : IO Unit := do
  let stdin ← IO.getStdin
  let mut count := 0
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    match (Json.parse line).bind (fromJson? (α := Nat × Nat × List Nat)) with
    | .ok (bound, size, ids) =>
      unless size ≤ 16000 && valid bound 0 ids do
        throw (IO.userError "invalid window")
      count := count + 1
    | .error e => throw (IO.userError e)
  unless count == 12000 do throw (IO.userError "missing views")
  IO.println s!"{count} windows checked"

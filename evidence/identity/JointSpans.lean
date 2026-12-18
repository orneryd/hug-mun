import Joint
open Lean Joint

def main : IO Unit := do
  let input ← IO.getStdin
  let mut reports := 0
  let mut pieces := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match (Json.parse line).bind (fromJson? (α := Nat × List Piece)) with
    | .error err => throw (IO.userError err)
    | .ok (n, ps) =>
      unless checkPieces n 0 ps do throw (IO.userError s!"bad offsets at report {reports}")
      reports := reports + 1
      pieces := pieces + ps.length
  IO.println (toJson [reports,pieces]).compress

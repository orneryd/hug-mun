import Lean
import ActionWindows
open Lean ActionWindows

def main : IO Unit := do
  let input ← IO.getStdin
  let mut total := 0
  for _ in [:101] do
    let row : Nat × Array (Array Nat) ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let (n,ws) := row
    unless n > 0 && ws.size == (n+3)/4 do throw (IO.userError "window count")
    for j in [:ws.size] do
      let expected := (List.range' (4*j) (min 8 (n-4*j))).toArray
      unless ws[j]! == expected do throw (IO.userError "wrong membership")
      total := total + expected.size
  unless total == 326754 do throw (IO.userError "missing reports")
  for _ in [:108] do
    let row : List Nat × Nat ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let (xs,v) := row
    unless (consensus xs).getD 0 == v && xs.all (· > 0) do throw (IO.userError "bad selection")
  unless (← input.getLine).isEmpty do throw (IO.userError "trailing input")
  IO.println s!"{total} window memberships and 108 vehicle decisions checked"

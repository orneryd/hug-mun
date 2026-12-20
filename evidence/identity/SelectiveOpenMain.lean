import Lean
import SelectiveOpen
open Lean SelectiveOpen

def decodeEdit (row : List Nat) : Except String Edit :=
  match row with
  | [i,a,b,w] => pure ⟨i,a,b,w⟩
  | _ => throw "bad edit"

def main : IO Unit := do
  let input ← IO.getStdin
  let mut total := 0
  for i in [:16160] do
    let data : List Json ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let [n,c,s,raw] := data | throw (IO.userError "bad packet")
    let rows : List (List Nat) ← IO.ofExcept (fromJson? raw)
    let edits ← IO.ofExcept (rows.mapM decodeEdit)
    unless accept (← IO.ofExcept n.getNat?) (← IO.ofExcept c.getNat?)
        (← IO.ofExcept s.getNat?) edits do throw (IO.userError s!"invalid packet {i}")
    total := total + edits.length
  unless (← input.getLine).isEmpty do throw (IO.userError "unexpected packet")
  IO.println s!"16160 packets checked, {total} complete expansions"

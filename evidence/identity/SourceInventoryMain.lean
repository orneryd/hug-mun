import Lean
import SourceInventory
open Lean SourceInventory

def main (args : List String) : IO Unit := do
  let stream ← IO.getStdin
  let mut count := 0
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    let record : Nat × List (List Nat) ← IO.ofExcept (Json.parse line >>= fromJson?)
    let (n,rows) := record
    if args == ["links"] then
      let mut options := #[]
      for row in rows do
        let [i,b] := row | throw (IO.userError "bad witness")
        unless b ≤ 1 && i > 0 do throw (IO.userError "bad eligibility")
        options := options.push (i,b == 1)
      unless (pick options.toList).getD 0 == n do throw (IO.userError "witness mismatch")
    else
      let mut spans : Array Span := #[]
      for row in rows do
        let [t,a,b] := row | throw (IO.userError "bad span")
        spans := spans.push ⟨t,a,b⟩
      let xs := spans.toList
      unless !xs.isEmpty && xs.length ≤ 1296 && n ≤ 16000 && valid ⟨0,0,0⟩ xs &&
          bill 0 xs == n do throw (IO.userError "bad evidence page")
    count := count + 1
  unless count > 0 do throw (IO.userError "empty audit")
  IO.println s!"{count} checked"

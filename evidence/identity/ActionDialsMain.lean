import Lean
import ActionDials
open Lean ActionDials

def main : IO Unit := do
  let stream ← IO.getStdin
  let mut count := 0
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    let rows : List (List Nat) ← IO.ofExcept (Json.parse line >>= fromJson?)
    let [prior,offers,chosen] := rows | throw (IO.userError "bad ledger")
    unless prior.length ≤ 192 && chosen.length == prior.length &&
           prior.take 96 == chosen.take 96 && collect [] prior.length offers == chosen do
      throw (IO.userError "bad selection")
    count := count + 1
  unless count == 4000 do throw (IO.userError "missing outputs")
  IO.println s!"{count} selections checked"

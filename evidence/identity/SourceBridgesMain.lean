import Lean
import SourceBridges
open Lean SourceBridges

def main : IO Unit := do
  let stream ← IO.getStdin
  let mut count := 0
  let mut strict := 0
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    let row : List Nat ← IO.ofExcept (Json.parse line >>= fromJson?)
    let [a,b,firstSeen,secondSeen,cut,old,fresh,used] := row |
      throw (IO.userError "malformed offer")
    let x := Offer.mk a b firstSeen secondSeen old fresh
    unless used ≤ 1 && allowed x cut false && allowed x cut true == (used == 1) do
      throw (IO.userError "offer mismatch")
    strict := strict + used
    count := count + 1
  unless count > 0 do throw (IO.userError "no links")
  IO.println s!"{count} links, {strict} strict"

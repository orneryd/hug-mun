import Lean
import IdentitySlots
open Lean IdentitySlots

def checkVote : List Nat → Bool
  | [a,b,c,v,r,k] => vote a b c == v && retain a b c == r && backed a b c == k
  | _ => false

def main : IO Unit := do
  let input ← IO.getStdin
  for i in [:25394] do
    let raw ← input.getLine
    match (Json.parse raw).bind (fromJson? (α := List Bool)) with
    | .ok [a,b,c,d,e,f,g] =>
      unless supports a b c d e false == f && supports a b c d e true == g do
        throw (IO.userError s!"support mismatch at {i}")
    | _ => throw (IO.userError s!"invalid link at {i}")
  let raw ← input.getLine
  match (Json.parse raw).bind (fromJson? (α := List (List Nat))) with
  | .ok rows =>
    unless rows.length == 880 && rows.all checkVote do throw (IO.userError "vote mismatch")
  | _ => throw (IO.userError "invalid vote data")
  unless (← input.getLine).isEmpty do throw (IO.userError "extra data")
  IO.println "25394 support checks and 880 votes passed"

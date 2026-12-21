import Lean
import ScopeEnd
open Lean ScopeEnd

def verify (raw : String) : Except String Bool := do
  let items ← (← Json.parse raw).getArr?
  match items.toList with
  | [a,b,c,d,e] =>
    let cut : Nat ← fromJson? a
    let seen : List Nat ← fromJson? b
    let marker : Bool ← fromJson? c
    let stream : List (Nat × Nat) ← fromJson? d
    let expected : Option (List Nat) ← fromJson? e
    return scan cut seen marker stream == expected &&
      guarded cut seen marker stream stream == expected
  | [a,b,c,d,e,f] =>
    let cut : Nat ← fromJson? a
    let seen : List Nat ← fromJson? b
    let marker : Bool ← fromJson? c
    let index : List (Nat × Nat) ← fromJson? d
    let source : List (Nat × Nat) ← fromJson? e
    let expected : Option (List Nat) ← fromJson? f
    return guarded cut seen marker index source == expected
  | _ => throw "bad trace"

def main : IO Unit := do
  let input ← IO.getStdin
  let mut n := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match verify line with
    | .ok true => n := n + 1
    | _ => throw (IO.userError s!"scope trace mismatch at {n}")
  unless n == 1694 do throw (IO.userError s!"wrong trace count {n}")
  IO.println s!"{n} checked scan projections"

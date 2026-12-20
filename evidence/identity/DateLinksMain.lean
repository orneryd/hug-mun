import Lean
import DateLinks
open Lean DateLinks

def replay (raw : Json) : Except String Bool := do
  match (← raw.getArr?).toList with
  | [weights,choice,k,r,ok] =>
    let scores : List Nat ← fromJson? weights
    let winner := pick scores.zipIdx
    let id := (winner.map fun x => x.2 + 1).getD 0
    return id == (← fromJson? choice) &&
      checked winner.isSome (← fromJson? k) (← fromJson? r) == (← fromJson? ok)
  | _ => throw "bad score input"

def endpoints (raw : Json) : Except String Bool := do
  match (← raw.getArr?).toList with
  | [a,b,i,j,s,ok] =>
    return pair (← fromJson? a) (← fromJson? b) (← fromJson? i) (← fromJson? j)
      (← fromJson? s) == (← fromJson? ok)
  | _ => throw "bad pair input"

def validate (line : String) (n : Nat) (f : Json → Except String Bool) : Except String Unit := do
  let rows ← (← Json.parse line).getArr?
  unless rows.size == n do throw "unexpected count"
  for row in rows do
    unless ← f row do throw "decision mismatch"

def joint (raw : Json) : Except String Bool := do
  match (← raw.getArr?).toList with
  | [p,k,c,xs,a,answer] =>
    return resolve (← fromJson? p) (← fromJson? k) (← fromJson? c) (← fromJson? xs)
      (← fromJson? a) == (← fromJson? answer)
  | _ => throw "bad joint input"

def alternatives (raw : Json) : Except String Bool := do
  match (← raw.getArr?).toList with
  | [xs,output] => return retained (← fromJson? xs) == (← fromJson? output)
  | _ => throw "bad alternative input"

def main : IO Unit := do
  let input ← IO.getStdin
  IO.ofExcept (validate (← input.getLine) 139 replay)
  IO.ofExcept (validate (← input.getLine) 3200 endpoints)
  IO.ofExcept (validate (← input.getLine) 1600 joint)
  IO.ofExcept (validate (← input.getLine) 1200 alternatives)
  unless (← input.getLine).isEmpty do throw (IO.userError "extra input")
  IO.println "139 date choices, 3200 pairs, 1600 joint decisions and 1200 alternative sets verified"

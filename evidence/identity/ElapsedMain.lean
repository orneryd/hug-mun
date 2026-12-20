import Lean
import Elapsed
open Lean Elapsed EventYear

def check (line : String) : Except String Bool := do
  match (← (← Json.parse line).getArr?).toList with
  | [choices,s,e,proposal,verified] =>
    let xs : List Nat ← fromJson? choices
    let expected : Option Nat ← fromJson? proposal
    let admitted : Option Nat ← fromJson? verified
    return agreed xs false == expected && accept xs (← fromJson? s) (← fromJson? e) == admitted
  | _ => throw "bad row"

def crossed (val : Json) : Except String Bool := do
  match (← val.getArr?).toList with
  | [inputs,outputs] =>
    let arms : List (Side × Side) ← fromJson? inputs
    let expected : List (Handle × Handle) ← fromJson? outputs
    match arms with
    | [(l,r),(u,v)] => return pairs l r u v == expected
    | _ => throw "bad readers"
  | _ => throw "bad decisions"

def main : IO Unit := do
  let input ← IO.getStdin
  for i in [:9760] do
    match check (← input.getLine) with
    | .ok true => pure ()
    | _ => throw (IO.userError s!"mismatch at {i}")
  let rows ← IO.ofExcept (Json.parse (← input.getLine) >>= Json.getArr?)
  unless rows.size == 400 do throw (IO.userError "wrong set count")
  for row in rows do
    unless ← IO.ofExcept (crossed row) do throw (IO.userError "pair mismatch")
  unless (← input.getLine).isEmpty do throw (IO.userError "extra inputs")
  IO.println "9760 consensus decisions and 400 pair sets verified"

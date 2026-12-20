import Lean
import ClaimScope
open Lean ClaimScope

def verify (raw : String) : Except String Bool := do
  let parts ← (← Json.parse raw).getArr?
  match parts.toList with
  | [a,b,c,d] =>
    let wanted : String ← fromJson? a
    let fields : List (String × Bool) ← fromJson? b
    let multi : Bool ← fromJson? c
    let expected : Option Nat ← fromJson? d
    let result := choose wanted fields.zipIdx multi
    return result.map Prod.snd == expected
  | _ => throw "malformed input"

def main : IO Unit := do
  let input ← IO.getStdin
  let mut n := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match verify line with
    | .ok true => n := n + 1
    | _ => throw (IO.userError s!"scope decision mismatch at {n}")
  unless n == 20435 do throw (IO.userError s!"wrong number of checks {n}")
  IO.println s!"{n} scope checks passed"

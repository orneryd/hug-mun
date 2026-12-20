import Lean
import OperationRouter
open Lean OperationRouter

def check (json : Json) : Except String String := do
  let [values,clocks] := (← json.getArr?).toList | throw "bad batch"
  let xs : Array (List Bool) ← fromJson? values
  let ys : Array (List Bool) ← fromJson? clocks
  unless xs.size == 400 && ys.size == 1520 do throw "bad sizes"
  for row in xs do
    let [k,m,u,r,v] := row | throw "bad quantity"
    unless admit k m u r == v do throw "quantity mismatch"
  for row in ys do
    let [r,b,v] := row | throw "bad clock"
    unless compareTime r b == v do throw "clock mismatch"
  return s!"{xs.size} quantities and {ys.size} report decisions checked"

def main : IO Unit := do
  let stream ← IO.getStdin
  let input ← stream.getLine
  IO.println (← IO.ofExcept (Json.parse input >>= check))
  let clocks ← stream.getLine
  let rows : Array (List Int) ← IO.ofExcept (Json.parse clocks >>= fromJson?)
  unless rows.size > 0 do throw (IO.userError "missing interval decisions")
  for row in rows do
    let [a,b,c,d,k] := row | throw (IO.userError "bad interval")
    unless a ≤ b ∧ c ≤ d ∧ bounds a b c d = k do throw (IO.userError "interval mismatch")
  unless (← stream.getLine).isEmpty do throw (IO.userError "extra input")
  IO.println s!"{rows.size} intervals checked"

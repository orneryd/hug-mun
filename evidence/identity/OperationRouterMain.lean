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
  let input ← (← IO.getStdin).readToEnd
  IO.println (← IO.ofExcept (Json.parse input >>= check))

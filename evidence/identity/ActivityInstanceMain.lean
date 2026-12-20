import Lean
import ActivityInstance
open Lean ActivityInstance

def replay (json : Json) : Except String String := do
  let [links,answers] := (← json.getArr?).toList | throw "bad batch"
  let xs : Array (List Bool) ← fromJson? links
  let ys : Array (List Bool) ← fromJson? answers
  unless xs.size > 380 && ys.size == 4000 do throw "incomplete batch"
  for row in xs do
    let [a,c,u,h,s,t,y] := row | throw "bad pair"
    unless allow a c u h s t == y do throw "link mismatch"
  for row in ys do
    let [e,f,h,u,t,y] := row | throw "bad answer"
    unless admit e f h u t == y do throw "gate mismatch"
  return s!"Checked {xs.size} link gates and {ys.size} answer gates"

def main : IO Unit := do
  let input ← (← IO.getStdin).readToEnd
  IO.println (← IO.ofExcept (Json.parse input >>= replay))

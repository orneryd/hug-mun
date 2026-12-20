import Lean
import ReopenSource
open Lean ReopenSource

def main : IO Unit := do
  let stream ← IO.getStdin
  for size in [11232,20] do
    let line ← stream.getLine
    let xs : Array (List Nat) ← IO.ofExcept (Json.parse line >>= fromJson?)
    unless xs.size == size do throw (IO.userError "bad source count")
    for x in xs do
      let [lo,hi,a,b,body,clip] := x | throw (IO.userError "bad address")
      unless address lo hi a b body clip do throw (IO.userError "outside source")
    IO.println s!"{xs.size} addresses checked"
  let rows : Array (List Int) ← IO.ofExcept (Json.parse (← stream.getLine) >>= fromJson?)
  unless rows.size > 0 do throw (IO.userError "empty intervals")
  for row in rows do
    let [a,b,c,d,r] := row | throw (IO.userError "bad interval")
    unless a ≤ b ∧ c ≤ d ∧ OperationRouter.bounds a b c d = r do throw (IO.userError "bad order")
  IO.println s!"{rows.size} intervals checked"
  let choices : Array (Nat × List Nat × List Nat) ← IO.ofExcept (Json.parse (← stream.getLine) >>= fromJson?)
  unless choices.size == 468 do throw (IO.userError "missing choices")
  for (k,letters,out) in choices do
    unless selection k letters == out do throw (IO.userError "selection mismatch")
  IO.println s!"{choices.size} selections checked"
  unless (← stream.getLine).isEmpty do throw (IO.userError "extra data")

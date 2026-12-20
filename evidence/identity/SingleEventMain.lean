import Lean
import SingleEvent
open Lean SingleEvent

def decode (xs : List Nat) : IO Span := do
  let [t,a,b,s] := xs | throw (IO.userError "bad address")
  return ⟨t,a,b,s⟩

def checkSelections : IO Unit := do
  let input ← IO.getStdin
  let mut count := 0
  let mut acceptedCount := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let row : List (List Nat) × Nat × Nat × List Nat ← IO.ofExcept (Json.parse line >>= fromJson?)
    let (raw,cut,index,actual) := row
    let xs ← raw.mapM decode
    unless xs.length ≤ 3 && xs.all (fun x => decide (usable x cut)) do
      throw (IO.userError "ineligible menu")
    let expected := choose xs cut index
    let addresses := expected.toList.flatMap fun x => [x.turn,x.lo,x.hi]
    unless addresses == actual do throw (IO.userError "choice mismatch")
    count := count + 1
    if expected.isSome then acceptedCount := acceptedCount + 1
  unless count > 0 do throw (IO.userError "empty input")
  IO.println s!"{count} menus, {acceptedCount} choices checked"


def checkOrders : IO Unit := do
  let input ← IO.getStdin
  let mut count := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let row : Array (Nat × Nat) × List Nat ← IO.ofExcept (Json.parse line >>= fromJson?)
    let (keys,order) := row
    unless order.mergeSort == List.range keys.size do throw (IO.userError "lost or repeated line")
    let mut prev : Option (Nat × Nat × Nat) := none
    for i in [:keys.size] do
      let j := order[i]!
      if keys[i]!.1 == 0 then
        unless j == i do throw (IO.userError "moved abstention")
      else
        let key := (keys[j]!.1, keys[j]!.2, j)
        if let some last := prev then
          unless last.1 < key.1 || (last.1 == key.1 && (last.2.1 < key.2.1 || (last.2.1 == key.2.1 && last.2.2 < key.2.2))) do throw (IO.userError "nonmonotone")
        prev := some key
    count := count + 1
  unless count > 0 do throw (IO.userError "no permutations")
  IO.println s!"{count} permutations verified"

def main (args : List String) : IO Unit :=
  if args == ["order"] then checkOrders else checkSelections

import Lean
import TimelineAxes
open Lean TimelineAxes

def main : IO Unit := do
  let input ← IO.getStdin
  for _ in [:936] do
    let row : Array (Nat × Nat) × List Nat ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let (keys,order) := row
    let ids := List.range keys.size
    unless order.mergeSort == ids do throw (IO.userError "permutation")
    let known := ids.filter (fun i => keys[i]!.1 != 0)
    let ranked := known.mergeSort (fun i j => decide ((keys[i]!.1 < keys[j]!.1) ∨
      (keys[i]!.1 = keys[j]!.1 ∧ (keys[i]!.2 < keys[j]!.2 ∨
      (keys[i]!.2 = keys[j]!.2 ∧ i ≤ j)))))
    let expected := (known.zip ranked).foldl (fun xs p => xs.set p.1 p.2) ids
    unless order == expected do throw (IO.userError "incorrect order")
  let mut count := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let row : List Nat × List Nat × Nat × List Nat ← IO.ofExcept (Json.parse line >>= fromJson?)
    let (ids,labels,a,group) := row
    let table := ids.zip labels
    unless ids.length == labels.length && !group.isEmpty &&
      narrow ids (fun i => (table.lookup i).getD 999) a == group do
      throw (IO.userError "wrong branch")
    count := count + 1
  unless count > 0 do throw (IO.userError "missing branches")
  IO.println s!"936 permutations and {count} clarification branches checked"

import Lean
import JointAssignment
open Lean JointAssignment

def main (args : List String) : IO Unit := do
  let input ← IO.getStdin
  let some n := args.head?.bind String.toNat? | throw (IO.userError "count required")
  let mut total := 0
  for i in [:n] do
    let data : Graph × Graph × List Nat × List Nat ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let (edges,picks,l,r) := data
    unless check edges picks l r do throw (IO.userError s!"bad certificate {i}")
    total := total + picks.length
  unless (← input.getLine).isEmpty do throw (IO.userError "unexpected record")
  IO.println s!"{n} maximum matching certificates, {total} selected pairs"

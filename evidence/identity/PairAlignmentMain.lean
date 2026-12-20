import Lean
import PairAlignment
open Lean PairAlignment

def main : IO Unit := do
  let input ← IO.getStdin
  for _ in [:1224] do
    let rel : List Nat × Nat ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let (xs,k) := rel
    unless decideRelation xs == k do throw (IO.userError "consensus mismatch")
  for _ in [:1200] do
    let trace : Nat × List Bool × List Nat ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let (n,bits,picks) := trace
    let pool := (List.range n).map (· + 1)
    unless valid pool picks && follows pool bits picks do throw (IO.userError "pairing mismatch")
  unless (← input.getLine).isEmpty do throw (IO.userError "unexpected record")
  IO.println "1224 fictional relations and 1200 greedy assignments checked"

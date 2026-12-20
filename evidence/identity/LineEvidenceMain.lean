import Lean
import LineEvidence
open Lean LineEvidence

def main : IO Unit := do
  let input ← IO.getStdin
  let mut parts := 0
  let mut contexts := 0
  for _ in [:1741] do
    let data : (Nat × List Span) × (Nat × Span) ← IO.ofExcept (Json.parse (← input.getLine) >>= fromJson?)
    let ((n,xs),(m,lo,len)) := data
    unless !xs.isEmpty && chain n 0 xs && lo + len ≤ m do throw (IO.userError "invalid partition or quote")
    parts := parts + xs.length
    if len > 0 then contexts := contexts + 1
  unless (← input.getLine).isEmpty do throw (IO.userError "unexpected record")
  IO.println s!"1741 partitions, {parts} clauses, {contexts} bounded quotations"

import Lean
import Prewrite
import SourceInventory
open Lean

def checkWindow (cut : Nat) (rows : List (List Nat)) : IO Unit := do
  let mut prev := 0
  let mut first := 0
  let mut stop := 0
  let mut width := 0
  for row in rows do
    let [t,a,b] := row | throw (IO.userError "bad window")
    unless prev < t && a ≤ t && t < b && t ≤ cut do throw (IO.userError "outside")
    if t ≥ stop then
      unless t == a && (prev == 0 || stop == a) do throw (IO.userError "missing opening")
      first := a
      stop := b
      width := 0
    width := width + 1
    unless width ≤ 8 && first == a && stop == b do throw (IO.userError "episode overlap")
    prev := t
  unless prev == cut && stop == cut+1 do throw (IO.userError "incomplete chain")

def bill (i : Nat) (x : List Nat) : IO Nat := do
  let [_,_,a,b] := x | throw (IO.userError "bad row")
  unless a < b && i < 46656 do throw (IO.userError "unprintable handle")
  return b-a + (if i < 36 then 3 else if i < 1296 then 4 else 5)

def checkPage (rows : List (List Nat)) (n : Nat) :
    IO (Std.HashMap (Nat × Nat) (Nat × Nat)) := do
  let mut seen : Std.HashMap (Nat × Nat) (Nat × Nat) := ∅
  let mut total := 0
  for row in rows do
    let [t,j,a,b] := row | throw (IO.userError "bad address")
    unless !seen.contains (t,j) do throw (IO.userError "repeated assertion")
    total := total + (← bill seen.size row)
    seen := seen.insert (t,j) (a,b)
  unless total == n do throw (IO.userError "incorrect page cost")
  return seen

def checkPreservation (costs : List Nat) (groups : List (List (List Nat))) : IO Unit := do
  let [a,b,c] := costs | throw (IO.userError "bad cost")
  let [old,rank,opening] := groups | throw (IO.userError "bad count")
  unless a ≤ 16000 && b ≤ 16000 && c ≤ 16000 do throw (IO.userError "over budget")
  let prior ← checkPage old a
  for (current,n) in [(rank,b),(opening,c)] do
    let lookup ← checkPage current (a+n)
    for (k,(u,v)) in prior do
      let some (lo,hi) := lookup[k]? | throw (IO.userError "dropped source")
      unless lo ≤ u && v ≤ hi do throw (IO.userError "clipped source")

def main (args : List String) : IO Unit := do
  let stream ← IO.getStdin
  let mut count := 0
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    let data ← IO.ofExcept (Json.parse line)
    if args == ["pages"] then
      let (ns,pages) ← IO.ofExcept (fromJson? data)
      checkPreservation ns pages
    else
      let row : Nat × List (List Nat) ← IO.ofExcept (fromJson? data)
      if args == ["windows"] then checkWindow row.1 row.2
      else
        let mut spans := #[]
        for s in row.2 do
          let [t,a,b] := s | throw (IO.userError "bad decoded span")
          spans := spans.push (SourceInventory.Span.mk t a b)
        unless !spans.isEmpty && row.1 ≤ 32000 && SourceInventory.valid ⟨0,0,0⟩ spans.toList do
          throw (IO.userError "invalid spans")
    count := count + 1
  let expected := if args == ["windows"] then 100 else if args == ["pages"] then 2000 else if args == ["gap"] then 10000 else if args == ["extra"] then 8000 else 6000
  unless count == expected do throw (IO.userError "incomplete checks")
  IO.println s!"{count} {args} checked"

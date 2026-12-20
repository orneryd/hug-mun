import Lean
open Lean

namespace DialGate

structure Input where
  old : Nat
  candidate : Nat
  sameAction : Bool
  participant : Bool
  compatible : Bool
  direct : Bool
  fullDate : Bool
  deriving FromJson

def eligible (x : Input) : Bool :=
  x.candidate != 0 && x.sameAction && x.participant && x.compatible

def pick (x : Input) : Nat :=
  if x.old != 0 then x.old else if eligible x then x.candidate else 0

def review (x : Input) : Bool :=
  x.old == 0 && eligible x && x.direct && x.fullDate

theorem preserves (x : Input) (h : x.old ≠ 0) : pick x = x.old := by
  simp [pick, h]

theorem newChoice (x : Input) (h : pick x ≠ x.old) :
    x.old = 0 ∧ pick x = x.candidate ∧ x.sameAction ∧ x.participant ∧ x.compatible := by
  by_cases old : x.old = 0
  · by_cases ok : eligible x = true
    · have same : pick x = x.candidate := by simp [pick,old,ok]
      simp [eligible] at ok
      exact ⟨old,same,ok.1.1.2,ok.1.2,ok.2⟩
    · simp [pick,old,ok] at h
  · exact False.elim (h (preserves x old))

theorem needsTime (x : Input) (h : review x = true) :
    x.direct ∧ x.fullDate ∧ x.candidate ≠ 0 ∧ x.old = 0 := by
  simp [review,eligible] at h
  exact ⟨h.1.2,h.2,h.1.1.2.1.1.1,h.1.1.1⟩

end DialGate

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := List DialGate.Input)) with
  | .ok rows =>
    IO.println (toJson (rows.map fun x => (DialGate.pick x, DialGate.review x))).compress
  | .error err => throw (IO.userError err)

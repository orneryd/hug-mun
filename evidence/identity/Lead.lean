import Joint
namespace Lead
open Lean

structure Support where
  cleanA : Bool
  cleanB : Bool
  planA : Bool
  planB : Bool
  deriving FromJson

def verified (s : Support) (x : Joint.Input) : Option Nat :=
  if s.cleanA ∧ s.cleanB ∧ s.planA = s.planB then Joint.gap x else none

def parts (d : Nat) := [d, d / 7, d % 7]

theorem unconfirmed (s : Support) (x : Joint.Input)
    (h : s.cleanA = false ∨ s.cleanB = false) : verified s x = none := by
  rcases h with a | b
  · simp [verified,a]
  · simp [verified,b]

theorem mixed (s : Support) (x : Joint.Input) (h : s.planA ≠ s.planB) :
    verified s x = none := by simp [verified,h]

theorem exact (s : Support) (x : Joint.Input) (d : Nat) (h : verified s x = some d) :
    Joint.ready x = true ∧ 0 < x.dayA ∧ x.dayB ≤ 3652059 ∧
    x.dayA + 7 * (d / 7) + d % 7 = x.dayB ∧ d % 7 < 7 := by
  unfold verified at h
  split at h
  · obtain ⟨ok,a,b,eq⟩ := Joint.elapsed x d h
    exact ⟨ok,a,b,by omega,by omega⟩
  · contradiction

theorem unique (d w r : Nat) (h : d = 7*w+r) (hr : r < 7) :
    parts d = [d,w,r] := by
  have hw : d / 7 = w := by omega
  have rem : d % 7 = r := by omega
  simp [parts,hw,rem]

end Lead

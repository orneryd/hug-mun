import Lean
namespace PairGate
open Lean

-- Zero means abstain. A deterministic match always occupies the first slot.
def ask (enabled : Bool) (size : Nat) (locked : Bool) : Bool :=
  enabled && !locked && decide (0 < size)

def pick (enabled : Bool) (size : Nat) (locked : Bool) (vote : Nat) : Nat :=
  if locked && size > 0 then 1
  else if ask enabled size locked && vote <= size then vote else 0

theorem unresolvedOnly (e l : Bool) (s : Nat) :
    ask e s l = true ↔ e = true ∧ l = false ∧ 0 < s := by
  simp [ask, and_assoc]

theorem immutable (e : Bool) (s v : Nat) (h : 0 < s) :
    pick e s true v = 1 := by simp [pick,h]

theorem inBounds (e l : Bool) (s v : Nat) : pick e s l v ≤ s := by
  simp [pick]
  split
  · rename_i h
    exact h.2
  · split
    · rename_i h
      exact h.2
    · omega

theorem abstain (e : Bool) (s : Nat) : pick e s false 0 = 0 := by
  simp [pick]

theorem disabled (s v : Nat) : pick false s false v = 0 := by
  simp [pick,ask]

structure Input where
  enabled : Bool
  sizeA : Nat
  sizeB : Nat
  lockA : Bool
  lockB : Bool
  voteA : Nat
  voteB : Nat
  slotA : Nat
  slotB : Nat
  turnA : Nat
  turnB : Nat
  scope : String
  scopeA : String
  scopeB : String
  dayA : Nat
  dayB : Nat
  deriving FromJson

def a (x : Input) := pick x.enabled x.sizeA x.lockA x.voteA
def b (x : Input) := pick x.enabled x.sizeB x.lockB x.voteB

def ready (x : Input) : Bool := decide (
  0 < a x ∧ 0 < b x ∧ x.slotA = a x ∧ x.slotB = b x ∧
  0 < x.turnA ∧ 0 < x.turnB ∧ x.turnA ≠ x.turnB ∧
  x.scope ≠ "" ∧ x.scopeA = x.scope ∧ x.scopeB = x.scope)

def gap (x : Input) : Option Nat :=
  if ready x ∧ 0 < x.dayA ∧ x.dayA ≤ x.dayB ∧ x.dayB ≤ 3652059
  then some (x.dayB - x.dayA) else none

theorem valueBlind (x : Input) (i j : Nat) :
    ready {x with dayA := i, dayB := j} = ready x := rfl

theorem selected (x : Input) (h : ready x = true) :
    0 < a x ∧ 0 < b x ∧ x.slotA = a x ∧ x.slotB = b x ∧
    0 < x.turnA ∧ 0 < x.turnB ∧ x.turnA ≠ x.turnB ∧
    x.scope ≠ "" ∧ x.scopeA = x.scope ∧ x.scopeB = x.scope := by
  simpa [ready] using h

theorem missing (x : Input) (h : a x = 0 ∨ b x = 0) : gap x = none := by
  have no : ready x ≠ true := by
    intro ok
    have z := selected x ok
    omega
  simp [gap,no]

theorem validGap (x : Input) (n : Nat) (h : gap x = some n) :
    ready x = true ∧ 0 < x.dayA ∧ x.dayA ≤ x.dayB ∧ x.dayB ≤ 3652059 ∧
    n + x.dayA = x.dayB := by
  unfold gap at h
  split at h
  · rename_i g
    injection h with hn
    exact ⟨g.1,g.2.1,g.2.2.1,g.2.2.2,by omega⟩
  · contradiction

theorem reversed (x : Input) (h : x.dayB < x.dayA) : gap x = none := by
  simp [gap,Nat.not_le.mpr h]

end PairGate

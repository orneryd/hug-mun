import Lean
namespace Milestone
open Lean

-- One local binding and at most one proposed dependent, in civil days.
structure Link where
  scope : String
  turn : Nat
  label : String
  literal : Nat
  mode : String
  disputed : Bool
  target : String
  relation : String
  offset : Int
  deriving FromJson

def valid (n : Int) : Bool := 1 ≤ n && n ≤ 3652059

def accepted (x : Link) : Bool :=
  x.scope != "" && x.turn > 0 && x.label != "" && valid x.literal &&
  ["on", "by", "anchor"].contains x.mode && !x.disputed

def stated (x : Link) : Option Nat :=
  if accepted x then some x.literal else none

-- Even an accepted "by" is an upper bound on a plan, never an exact anchor.
def permitted (x : Link) : Bool :=
  accepted x && x.mode != "by" && x.target != "" && x.target != x.label &&
    x.relation == "offset" && valid (x.literal + x.offset)

def inferred (x : Link) : Option Int :=
  if permitted x then some (x.literal + x.offset) else none

def verdict (x : Link) := (stated x, inferred x)

theorem originalOnly (x : Link) (d : Nat) (h : stated x = some d) :
    accepted x = true ∧ x.literal = d := by
  unfold stated at h
  split at h <;> simp_all

theorem cannotDeriveWithoutSource (x : Link) (d : Int) (h : inferred x = some d) :
    stated x = some x.literal := by
  simp [inferred, permitted] at h
  simp [stated, h.1.1.1.1.1.1]

theorem arithmetic (x : Link) (d : Int) (h : inferred x = some d) :
    d = (x.literal : Int) + x.offset ∧ 1 ≤ d ∧ d ≤ 3652059 := by
  simp [inferred, permitted, valid] at h
  omega

theorem noDeadlineShift (x : Link) (h : x.mode = "by") :
    inferred x = none := by simp [inferred, permitted, h]

theorem noDurationOrPurposeShift (x : Link) (h : x.relation ≠ "offset") :
    inferred x = none := by simp [inferred, permitted, h]

theorem noSelfTransfer (x : Link) (h : x.target = x.label) :
    inferred x = none := by simp [inferred, permitted, h]

theorem rejectDispute (x : Link) (h : x.disputed = true) :
    verdict x = (none, none) := by
  simp [verdict, stated, inferred, permitted, accepted, h]

theorem separateProvenance (x : Link) (delta : Int) :
    stated {x with offset := delta} = stated x := by rfl

theorem durationUnderdetermined (lower duration : Nat) :
    ∃ a b : Nat, lower ≤ a ∧ lower ≤ b ∧ a ≠ b ∧
      (a + duration) - a = duration ∧ (b + duration) - b = duration := by
  exact ⟨lower, lower + 1, by omega, by omega, by omega, by omega, by omega⟩

end Milestone

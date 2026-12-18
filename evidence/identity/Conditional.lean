import Milestone
namespace Conditional
open Milestone Lean

-- Hypotheses only. Completion on target, successor follows with lag in civil days.
def elapsed (origin target lag : Nat) : Int :=
  (target : Int) + lag - origin

theorem immediate (origin target : Nat) :
    elapsed origin target 0 = (target : Int) - origin := by
  simp [elapsed]

theorem delayed (origin target lag : Nat) :
    elapsed origin target lag = elapsed origin target 0 + lag := by
  unfold elapsed
  omega

theorem differentSchedules (origin target duration : Nat) :
    elapsed origin target 0 ≠ elapsed origin target 1 ∧
    (target + duration) - target = (target + 1 + duration) - (target + 1) := by
  unfold elapsed
  omega

def scenarios (origin goal : Link) : Option (Int × Int) :=
  if origin.scope == goal.scope && origin.mode == "on" && goal.mode == "by" &&
      goal.target != "" && goal.relation == "purpose" && goal.literal < 3652059 &&
      accepted origin && accepted goal then
    some (elapsed origin.literal goal.literal 0, elapsed origin.literal goal.literal 1)
  else none

theorem sameConversation (origin goal : Link) (p : Int × Int)
    (h : scenarios origin goal = some p) : origin.scope = goal.scope := by
  by_cases same : origin.scope = goal.scope
  · exact same
  · simp [scenarios, same] at h

theorem noPromotion (origin goal : Link) (p : Int × Int)
    (h : scenarios origin goal = some p) : inferred goal = none := by
  by_cases e : goal.mode = "by"
  · exact noDeadlineShift goal e
  · simp [scenarios, e] at h

end Conditional

import Lean
namespace QueryIntent

-- Request codes 0-5 are unknown, actual, completion, decision, plan, deadline.
-- Code 6 is a bare event reference. A zero result withholds the endpoint.
def project (ask : Nat) (qualified : Bool) (stored : Nat) : Nat :=
  match ask with
  | 1 => if stored = 1 ∨ stored = 2 then 1 else 0
  | 2 => if stored = 2 then 2 else 0
  | 3 => if stored = 3 then 3 else 0
  | 4 => if stored = 4 then 4 else 0
  | 5 => if stored = 5 then 5 else 0
  | 6 => if qualified && stored == 4 then 4 else 0
  | _ => 0

theorem actualRequiresEvidence (a s : Nat) (q : Bool)
    (h : project a q s = 1) : a = 1 ∧ (s = 1 ∨ s = 2) := by
  unfold project at h
  split at h <;> (try split at h) <;> simp_all

theorem completionRequiresEvidence (a s : Nat) (q : Bool)
    (h : project a q s = 2) : a = 2 ∧ s = 2 := by
  unfold project at h
  split at h <;> (try split at h) <;> simp_all

theorem planStaysPlan (a : Nat) (q : Bool) :
    project a q 4 = 0 ∨ project a q 4 = 4 := by
  unfold project
  split <;> cases q <;> decide

theorem nominalOnlyQualified (s : Nat) (q : Bool)
    (h : project 6 q s ≠ 0) : q = true ∧ s = 4 ∧ project 6 q s = 4 := by
  simp [project] at h
  simp [project, h]

theorem unknownAbstains (q : Bool) (s : Nat) : project 0 q s = 0 := rfl

end QueryIntent

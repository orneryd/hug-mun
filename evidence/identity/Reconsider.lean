import Lean
namespace Reconsider

-- Zero denotes no candidate. Protection includes a locked control.
structure Bid where
  scope : String
  source : String
  old : Nat
  challenger : Nat
  protectedChoice : Bool
  visible : Bool
  compatible : Bool
  support : Nat
  previous : Nat
  points : Nat
  runner : Nat
  deriving Lean.FromJson

def admissible (x : Bid) (other : Nat) : Bool := decide (
  x.protectedChoice = false ∧ x.scope ≠ "" ∧ x.source = x.scope ∧
  x.visible ∧ x.compatible ∧ 0 < x.support ∧ 0 < x.challenger ∧
  x.challenger ≠ x.old ∧ x.challenger ≠ other ∧
  x.previous + 2 ≤ x.points ∧ x.runner < x.points)

def propose (x : Bid) (other : Nat) : Nat :=
  if admissible x other then x.challenger else x.old

-- Both sides read the same original pair. A collision rolls back both edits.
def choose (x y : Bid) : Nat :=
  if propose x y.old = propose y x.old then x.old else propose x y.old

def issue (chosen checked : Nat) (verified : Bool) : Nat :=
  if verified && chosen == checked then chosen else 0

theorem change (x y : Bid) (h : choose x y ≠ x.old) :
    admissible x y.old ∧ choose x y = x.challenger := by
  unfold choose at *
  split <;> simp_all [propose]

theorem preserves (x y : Bid) (h : x.protectedChoice = true) : choose x y = x.old := by
  simp [choose,propose,admissible,h]

theorem evidence (x y : Bid) (h : choose x y ≠ x.old) :
    x.source = x.scope ∧ x.visible ∧ x.compatible ∧ 0 < x.support ∧
    x.previous + 2 ≤ x.points ∧ x.runner < x.points := by
  have ok := (change x y h).1
  simp only [admissible,decide_eq_true_eq] at ok
  grind

theorem tie (x y : Bid) (h : x.points ≤ x.runner) : choose x y = x.old := by
  by_cases hx : choose x y = x.old
  · exact hx
  · have w := evidence x y hx
    omega

theorem collision (x y : Bid) (h : propose x y.old = propose y x.old) :
    choose x y = x.old ∧ choose y x = y.old := by
  simp [choose,h]

theorem distinct (x y : Bid) (h : x.old ≠ y.old ∨ x.old = 0)
    (pos : choose x y ≠ 0) : choose x y ≠ choose y x := by
  by_cases eq : propose x y.old = propose y x.old
  · have k := collision x y eq
    grind
  · simp [choose,eq,Ne.symm eq]

theorem noTransfer (chosen checked : Nat) (ok : Bool)
    (h : issue chosen checked ok ≠ 0) : ok = true ∧ checked = chosen ∧ chosen ≠ 0 := by
  unfold issue at h
  split at h <;> simp_all

end Reconsider

import Lean
namespace ClaimLinks

-- Independent claim about an event. A role alone cannot bind a date.
structure Link where
  claim : Nat
  stated : Bool
  anchored : Bool
  cue : Bool
  aligned : Bool
  deriving Lean.FromJson

def admissible (e : Link) : Bool := decide (
  1 ≤ e.claim ∧ e.claim ≤ 5 ∧ e.stated ∧ e.anchored ∧ e.cue ∧ e.aligned)

structure Gate where
  prior : Bool
  safe : Bool
  identity : Bool
  unique : Bool
  full : Bool
  oldRole : Nat
  asked : Nat
  proposed : Nat
  sourcePass : Bool
  questionPass : Bool
  links : List Link
  deriving Lean.FromJson

def wanted (r : Gate) : Nat :=
  if r.asked = 0 ∧ r.questionPass then r.proposed else r.asked

def candidates (r : Gate) := r.links.filter fun e =>
  admissible e && decide (e.claim = wanted r)

def supplement (r : Gate) : Bool := decide (
  r.prior = false ∧ r.safe ∧ r.identity ∧ r.unique ∧ r.full ∧
  (r.oldRole = 0 ∨ r.oldRole = wanted r) ∧
  ((r.sourcePass ∧ (candidates r).length = 1) ∨
   (r.questionPass ∧ r.asked = 0 ∧ r.oldRole = wanted r ∧
    1 ≤ r.oldRole ∧ r.oldRole ≤ 5)))

def accepted (r : Gate) := r.prior || supplement r

theorem grounded (e : Link) (h : admissible e) :
    e.stated ∧ e.anchored ∧ e.cue ∧ e.aligned := by
  simp [admissible] at h
  exact h.2.2

theorem preserved (r : Gate) (h : r.prior) : accepted r ∧ supplement r = false := by
  simp [accepted,supplement,h]

theorem knownRequest (r : Gate) (h : r.asked ≠ 0) : wanted r = r.asked := by
  simp [wanted,h]

theorem existingClaim (r : Gate) (s : supplement r) (h : r.oldRole ≠ 0) :
    r.oldRole = wanted r := by
  simp [supplement] at s
  exact s.2.2.2.2.2.1.resolve_left h

theorem supported (r : Gate) (s : supplement r) :
    r.safe ∧ r.identity ∧ r.unique ∧ r.full := by
  simp [supplement] at s
  exact ⟨s.2.1,s.2.2.1,s.2.2.2.1,s.2.2.2.2.1⟩

theorem freshClaim (r : Gate) (s : supplement r) (h : r.oldRole = 0) :
    r.sourcePass ∧ ∃ e, candidates r = [e] ∧ admissible e ∧ e.claim = wanted r := by
  simp [supplement,h] at s
  have aux : r.sourcePass ∧ (candidates r).length = 1 := s.2.2.2.2.2
  obtain ⟨e,eq⟩ := List.length_eq_one_iff.mp aux.2
  have m : e ∈ candidates r := by simp [eq]
  simp [candidates] at m
  exact ⟨aux.1,e,eq,m.2⟩

theorem dueOnly (r : Gate) (h : wanted r = 1) (e : Link) (d : e.claim = 4) :
    e ∉ candidates r := by
  simp [candidates,h,d]

-- Zero means missing. Checked symbols and sites take precedence.
def keep (old fresh : Nat) := if old = 0 then fresh else old

theorem stable (old fresh : Nat) (h : old ≠ 0) : keep old fresh = old := by
  simp [keep,h]

theorem absent (fresh : Nat) : keep 0 fresh = fresh := by
  simp [keep]

end ClaimLinks

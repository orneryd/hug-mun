import Lean

namespace Intersection
open Lean

-- A search hit is distinct from the evidence that could certify it.
structure Path where
  scope : String
  event : String
  subject : String
  claim : String
  source : String
  origin : String
  reported : Nat
  replaced : Option Nat
  attested : Bool
  deriving FromJson

structure Request where
  temporal : Path
  causal : Path
  known : Nat
  causeAt : Option Nat
  effectAt : Option Nat
  attributed : Bool
  independent : Bool
  surveyed : Bool
  conflicts : List Path
  rounds : Nat
  accesses : Nat
  deriving FromJson

def live (p : Path) (atTurn : Nat) : Bool :=
  decide (0 < p.reported ∧ p.reported ≤ atTurn) &&
  match p.replaced with
  | none => true
  | some stop => decide (atTurn < stop)

def meet (r : Request) : Bool :=
  r.temporal.scope != "" && r.temporal.scope == r.causal.scope &&
  r.temporal.event != "" && r.temporal.event == r.causal.event

def bound (r : Request) : Bool :=
  r.temporal.subject != "" && r.temporal.subject == r.causal.subject &&
  r.temporal.claim != "" && r.temporal.claim == r.causal.claim

def timing (r : Request) : Bool :=
  match r.causeAt, r.effectAt with
  | some x, some y => decide (x < y)
  | _, _ => false

def provenance (r : Request) : Bool :=
  r.temporal.source != "" && r.causal.source != "" &&
  r.temporal.source != r.causal.source &&
  r.temporal.origin != "" && r.causal.origin != "" &&
  r.temporal.origin != r.causal.origin && r.independent

-- The host provides every relevant opposing assertion as of the query.
def clear (r : Request) : Bool :=
  r.surveyed && r.conflicts.all (fun p => !(live p r.known))

def verify (r : Request) : Bool :=
  meet r && bound r && timing r && r.attributed &&
  r.temporal.attested && r.causal.attested &&
  live r.temporal r.known && live r.causal r.known &&
  provenance r && clear r

def verdict (r : Request) := (meet r, verify r)

theorem needsIntersection {r : Request} (h : verify r) : meet r := by
  simp only [verify, Bool.and_eq_true] at h
  exact h.1.1.1.1.1.1.1.1.1

theorem oneEvent {r : Request} (h : meet r) :
    r.temporal.scope = r.causal.scope ∧ r.temporal.event = r.causal.event := by
  simp [meet] at h
  exact ⟨h.1.1.2, h.2⟩

theorem sameClaim {r : Request} (h : verify r) :
    r.temporal.subject = r.causal.subject ∧ r.temporal.claim = r.causal.claim := by
  simp [verify, bound] at h
  grind

theorem earlierCause {r : Request} (h : verify r) :
    ∃ a b, r.causeAt = some a ∧ r.effectAt = some b ∧ a < b := by
  have t : timing r := by
    simp only [verify, Bool.and_eq_true] at h
    grind
  cases hx : r.causeAt <;> cases hy : r.effectAt <;> simp_all [timing]

theorem orderAloneInsufficient (r : Request) :
    verify { r with attributed := false } = false := by simp [verify]

theorem bothAttested {r : Request} (h : verify r) :
    r.temporal.attested ∧ r.causal.attested := by
  simp only [verify, Bool.and_eq_true] at h
  grind

theorem bothCurrent {r : Request} (h : verify r) :
    live r.temporal r.known ∧ live r.causal r.known := by
  simp only [verify, Bool.and_eq_true] at h
  grind

theorem notYetKnown {p : Path} {n : Nat} (h : n < p.reported) :
    live p n = false := by simp [live, Nat.not_le.mpr h]

theorem superseded {p : Path} {n k : Nat} (h : p.replaced = some k) (hk : k ≤ n) :
    live p n = false := by simp [live, h, Nat.not_lt.mpr hk]

theorem distinctOrigins {r : Request} (h : verify r) :
    r.temporal.source ≠ r.causal.source ∧ r.temporal.origin ≠ r.causal.origin ∧
    r.independent := by
  simp [verify, provenance] at h
  grind

theorem incompleteReview (r : Request) :
    verify { r with surveyed := false } = false := by simp [verify, clear]

theorem conflictBlocks {r : Request} {p : Path} (mem : p ∈ r.conflicts)
    (active : live p r.known) : verify r = false := by
  have bad : clear r = false := by
    cases e : clear r with
    | false => rfl
    | true =>
      simp [clear] at e
      have contrad := e.2 p mem
      simp [active] at contrad
  simp [verify, bad]

theorem repetitionCannotCertify (r : Request) (rounds accesses : Nat) :
    verdict {r with rounds := rounds, accesses := accesses} = verdict r := rfl

end Intersection

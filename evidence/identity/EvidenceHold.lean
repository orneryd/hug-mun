namespace EvidenceHold

-- One exclusive slot with an existing pointer. IDs denote immutable claims.
-- The writer supplies the actual constraint result and independent checks.
inductive Result where
  | temporal | cardinality | committed | unavailable

structure Proposal where
  source : Nat
  target : Option Nat
  authorized : Bool
  verified : Bool
  advice : Bool

structure Slot where
  history : List Proposal
  current : Nat
  held : Bool

-- None stops intake. The durable receipt awaits retry outside this model.
def admit (s : Slot) (p : Proposal) (r : Result) : Option Slot :=
  let kept := { s with history := p :: s.history }
  match r with
  | .unavailable => none
  | .temporal | .cardinality => some { kept with held := true }
  | .committed =>
    if p.target = some s.current ∧ p.authorized ∧ p.verified then
      some { kept with current := p.source, held := false }
    else some kept

-- A ranked shortlist may omit the active claim. It cannot settle a dispute.
def answer (s : Slot) (ranked : List Nat) : Option Nat :=
  if s.held then none else ranked.find? (· == s.current)

theorem keepHistory (s t : Slot) (p : Proposal) (r : Result)
    (done : admit s p r = some t) : t.history = p :: s.history := by
  cases r <;> simp [admit] at done
  all_goals try split at done <;> simp at done
  all_goals subst t; rfl

theorem conflict (s : Slot) (p : Proposal) (r : Result)
    (typed : r = .temporal ∨ r = .cardinality) :
    admit s p r = some ⟨p :: s.history, s.current, true⟩ := by
  rcases typed with h | h <;> rw [h] <;> rfl

theorem noTieBreak (s : Slot) (held : s.held = true) (a b : List Nat) :
    answer s a = none ∧ answer s b = none := by
  simp [answer, held]

theorem liftRequires (s t : Slot) (p : Proposal) (r : Result)
    (held : s.held = true) (done : admit s p r = some t) (lifted : t.held = false) :
    r = .committed ∧ p.target = some s.current ∧ p.authorized = true ∧
      p.verified = true ∧ t.current = p.source := by
  cases r <;> simp [admit] at done
  all_goals try split at done <;> simp at done
  all_goals subst t; simp_all

theorem adviceAlone (s t : Slot) (p : Proposal) (r : Result)
    (held : s.held = true) (unverified : p.verified = false)
    (done : admit s { p with advice := true } r = some t) :
    t.current = s.current ∧ t.held = true := by
  cases r <;> simp [admit, unverified] at done
  all_goals subst t; simp [held]

theorem stopOnFailure (s : Slot) (p : Proposal) :
    admit s p .unavailable = none := rfl

end EvidenceHold

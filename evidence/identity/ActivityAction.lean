import Lean

namespace ActivityAction

-- Identifiers are local to a comparison. Zero means missing.
structure Reading where
  primary : Nat
  secondary : Nat
  deriving Lean.FromJson

def resolve (fill : Bool) (r : Reading) : Nat :=
  if r.primary = 0 ∧ fill then r.secondary else r.primary

structure Pair where
  activity : Bool
  veto : Bool
  request : Reading
  observed : Reading
  actor : Bool
  objectOK : Bool
  direct : Bool
  claim : Nat
  deriving Lean.FromJson

def matchesAction (fill strict : Bool) (p : Pair) : Bool :=
  p.activity && !p.veto &&
  resolve fill p.request != 0 &&
  resolve fill p.request == resolve fill p.observed &&
  (!strict || (p.actor && p.objectOK))

def evidence (fill strict : Bool) (p : Pair) : Bool :=
  matchesAction fill strict p && p.direct && p.claim == resolve fill p.observed

def releaseChoice (fixedId : Nat) (ids : List Nat) : Bool :=
  fixedId != 0 && ids == [fixedId]

theorem preserve (f : Bool) (r : Reading) (h : r.primary ≠ 0) :
    resolve f r = r.primary := by simp [resolve, h]

theorem noFill (r : Reading) : resolve false r = r.primary := by simp [resolve]

theorem sameVerb (f s : Bool) (p : Pair) (h : evidence f s p = true) :
    resolve f p.request = resolve f p.observed := by
  simp [evidence, matchesAction] at h
  exact h.1.1.1.2

theorem known (f s : Bool) (p : Pair) (h : evidence f s p = true) :
    resolve f p.request ≠ 0 := by
  simp [evidence, matchesAction] at h
  exact h.1.1.1.1.2

theorem grounded (f s : Bool) (p : Pair) (h : evidence f s p = true) :
    p.direct = true ∧ p.claim = resolve f p.observed := by
  simp [evidence] at h
  exact ⟨h.1.2, h.2⟩

theorem participants (f : Bool) (p : Pair) (h : evidence f true p = true) :
    p.actor = true ∧ p.objectOK = true := by
  simp [evidence, matchesAction] at h
  exact h.1.1.2

theorem rejected (f s : Bool) (p : Pair) (h : p.veto = true) :
    evidence f s p = false := by simp [evidence, matchesAction, h]

theorem noTopic (f s : Bool) (p : Pair) (h : p.activity = false) :
    evidence f s p = false := by simp [evidence, matchesAction, h]

theorem unique (k : Nat) (ids : List Nat) (h : releaseChoice k ids = true) :
    k ≠ 0 ∧ ids = [k] := by simpa [releaseChoice] using h

end ActivityAction

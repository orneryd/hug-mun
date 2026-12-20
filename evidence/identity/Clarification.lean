import Lean

namespace Clarification

-- 0 denotes an unknown field or author. The key identifies an event and field.
structure Patch where
  owner : Nat
  author : Nat
  key : Nat
  target : Nat
  version : Nat
  parent : Nat
  prior : Nat
  received : Nat
  cutoff : Nat
  direct : Bool
  unique : Bool
  correction : Bool
  old : Nat
  detail : Nat
  deriving Lean.FromJson

def allowed (p : Patch) : Bool :=
  p.owner != 0 && p.owner == p.author && p.key != 0 && p.key == p.target &&
  p.version != 0 && p.version == p.parent && p.prior < p.received &&
  p.received <= p.cutoff && p.direct && p.unique && p.detail != 0

-- rejected, filled, repeated, disputed, corrected
def status (p : Patch) : Nat :=
  if !allowed p then 0
  else if p.old == 0 then 1
  else if p.old == p.detail then 2
  else if p.correction then 4 else 3

def value (p : Patch) : Nat :=
  match status p with
  | 1 | 4 => p.detail
  | 3 => 0
  | _ => p.old

def logAfter (p : Patch) (log : List (Nat × Nat)) :=
  if allowed p then log ++ [(p.owner,p.detail)] else log

theorem stranger (p : Patch) (h : p.owner ≠ p.author) :
    status p = 0 := by simp [status,allowed,h]

theorem anonymous (p : Patch) (h : p.owner = 0) :
    status p = 0 := by simp [status,allowed,h]

theorem otherEvent (p : Patch) (h : p.key ≠ p.target) :
    status p = 0 := by simp [status,allowed,h]

theorem stale (p : Patch) (h : p.version ≠ p.parent) :
    status p = 0 := by simp [status,allowed,h]

theorem future (p : Patch) (h : p.cutoff < p.received) :
    status p = 0 := by simp [status,allowed,Nat.not_le.mpr h]

theorem ambiguous (p : Patch) (h : p.unique = false) :
    status p = 0 := by simp [status,allowed,h]

theorem rejected (p : Patch) (h : status p = 0) :
    value p = p.old := by simp [value,h]

theorem enrich (p : Patch) (ok : allowed p) (h : p.old = 0) :
    value p = p.detail := by simp [value,status,ok,h]

theorem disputed (p : Patch) (ok : allowed p) (h : p.old ≠ 0)
    (ne : p.old ≠ p.detail) (c : p.correction = false) :
    value p = 0 := by simp [value,status,ok,h,ne,c]

theorem corrected (p : Patch) (ok : allowed p) (h : p.old ≠ 0)
    (ne : p.old ≠ p.detail) (c : p.correction) :
    value p = p.detail := by simp [value,status,ok,h,ne,c]

theorem preserved (p : Patch) (log : List (Nat × Nat)) :
    (logAfter p log).take log.length = log := by
  unfold logAfter
  split <;> simp

theorem oneWitness (p : Patch) (log : List (Nat × Nat)) (v : Nat)
    (h : (p.owner,v) ∈ log) (a b : Nat) (m : (a,b) ∈ logAfter p log) :
    ∃ x, (a,x) ∈ log := by
  unfold logAfter at m
  split at m
  · simp at m
    rcases m with hb | ⟨rfl, _⟩
    · exact ⟨b,hb⟩
    · exact ⟨v,h⟩
  · exact ⟨b,m⟩

structure Pair where
  compatible : Bool
  grounded : Bool
  same : Bool
  anchor : Bool
  deriving Lean.FromJson

def merge (mode count : Nat) (ps : List Pair) : Bool :=
  (1 ≤ mode && mode ≤ 3 && count > 1 && ps.length == count * (count-1) / 2) &&
    ps.all fun p => p.compatible && p.grounded && (mode == 1 || p.same) &&
      (mode != 3 || p.anchor)

theorem strictEvidence (count : Nat) (ps : List Pair) (ok : merge 3 count ps)
    (p : Pair) (m : p ∈ ps) :
    p.compatible ∧ p.grounded ∧ p.same ∧ p.anchor := by
  have h := List.all_eq_true.mp (Bool.and_eq_true_iff.mp ok).2 p m
  simp [and_assoc] at h
  exact h

theorem covers (mode count : Nat) (ps : List Pair) (ok : merge mode count ps) :
    ps.length = count * (count-1) / 2 := by
  exact of_decide_eq_true (by
    simpa using (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp ok).1).2)

end Clarification

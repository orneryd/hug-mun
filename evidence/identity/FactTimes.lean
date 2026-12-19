import Lean
namespace FactTimes

-- Role 1 occurrence, 2 decision, 3 schedule, 4 deadline, 5 report.
-- A positive value is an ordinal day or a minute plus one within one scope.
structure Fact where
  scope : String
  slot : Nat
  role : Nat
  requested : Nat
  value : Nat
  since : Nat
  supported : Bool
  unique : Bool
  deriving Lean.FromJson

def ready (f : Fact) (cut : Nat) : Bool := decide (
  f.scope ≠ "" ∧ 0 < f.slot ∧ 0 < f.role ∧ f.role ≤ 5 ∧ f.requested = f.role ∧
  0 < f.value ∧ f.since ≤ cut ∧ f.supported ∧ f.unique)

structure Request where
  a : Fact
  b : Fact
  cut : Nat
  revision : Bool
  parent : Nat
  child : Nat
  sameSubject : Bool
  duration : Bool
  deriving Lean.FromJson

def successor (r : Request) : Bool := decide (
  r.a.slot = r.parent ∧ r.b.slot = r.child ∧ r.a.since < r.b.since ∧
  r.a.role = r.b.role ∧ (r.b.role = 3 ∨ r.b.role = 4) ∧ r.sameSubject)

def allowed (r : Request) : Bool := decide (
  ready r.a r.cut ∧ ready r.b r.cut ∧ r.a.scope = r.b.scope ∧
  r.a.slot ≠ r.b.slot ∧ r.duration ∧ (r.revision → successor r))

def gap (r : Request) : Option Nat :=
  if allowed r then some (r.a.value - r.b.value + (r.b.value - r.a.value)) else none

theorem exactRole (f : Fact) (cut : Nat) (h : ready f cut) :
    f.requested = f.role ∧ 0 < f.value ∧ f.since ≤ cut ∧ f.supported ∧ f.unique := by
  simp only [ready,decide_eq_true_eq] at h
  exact h.2.2.2.2

theorem noPromotion (f : Fact) (cut : Nat) (plan : 3 ≤ f.role) (actual : f.requested = 1) :
    ready f cut = false := by
  have ne : f.requested ≠ f.role := by omega
  simp [ready,ne]

theorem unavailable (f : Fact) (cut : Nat) (h : f.value = 0 ∨ cut < f.since) :
    ready f cut = false := by
  rcases h with z|later
  · simp [ready,z]
  · simp [ready,Nat.not_le.mpr later]

theorem ambiguous (f : Fact) (cut : Nat) (h : ¬f.unique) : ready f cut = false := by
  simp [ready,h]

theorem endpoints (r : Request) (h : allowed r) :
    ready r.a r.cut ∧ ready r.b r.cut ∧ r.a.scope = r.b.scope ∧ r.a.slot ≠ r.b.slot := by
  simp only [allowed,decide_eq_true_eq] at h
  obtain ⟨a,b,c,d,_⟩ := h
  exact ⟨a,b,c,d⟩

theorem historical (r : Request) (h : allowed r) (rev : r.revision) :
    r.a.slot = r.parent ∧ r.b.slot = r.child ∧ r.a.since < r.b.since ∧
    r.a.role = r.b.role ∧ (r.b.role = 3 ∨ r.b.role = 4) ∧ r.sameSubject := by
  simp only [allowed,decide_eq_true_eq] at h
  have e := h.2.2.2.2.2 rev
  simpa [successor] using e

theorem abstain (r : Request) (h : ¬allowed r) : gap r = none := by
  simp [gap,h]

theorem distance (r : Request) (v : Nat) (h : gap r = some v) :
    allowed r ∧ min r.a.value r.b.value + v = max r.a.value r.b.value := by
  unfold gap at h
  split at h
  · rename_i ok
    have eq := Option.some.inj h
    exact ⟨ok, by omega⟩
  · contradiction
end FactTimes

import Lean

namespace Endpoints
structure End where
  scope : String
  turn : Nat
  ordinal : Nat
  hits : Nat
  wanted : Nat
  grounded : Bool
  identity : Bool
  compatible : Bool
  ambiguous : Bool
  occurred : Bool
  deriving Lean.FromJson

def accepts (a : End) : Bool := decide (
  a.scope ≠ "" ∧ a.turn > 0 ∧ a.hits ≥ 2 ∧ a.hits * 2 ≥ a.wanted ∧
  a.grounded ∧ a.identity ∧ a.compatible ∧ ¬a.ambiguous)

-- Edges between consecutive days of a scope-specific ledger.
structure Edge where
  scope : String
  src : Nat
  dst : Nat
  deriving Lean.FromJson

def follows (s : String) (first last : Nat) : List Edge → Bool
  | [] => decide (first = last)
  | e :: es => decide (e.scope = s ∧ e.src = first ∧ first < e.dst ∧ follows s e.dst last es)

def joinOK (a b : End) (path : List Edge) : Bool := decide (
  accepts a ∧ accepts b ∧ a.scope = b.scope ∧ a.turn ≠ b.turn ∧
  a.occurred ∧ b.occurred ∧ a.ordinal > 0 ∧ a.ordinal < b.ordinal ∧
  follows a.scope a.ordinal b.ordinal path)

def elapsed (a b : End) (path : List Edge) : Option Nat :=
  if joinOK a b path then some (b.ordinal - a.ordinal) else none

theorem single (a : End) (ok : accepts a) :
    a.grounded ∧ a.identity ∧ a.compatible ∧ ¬a.ambiguous := by
  simp only [accepts, decide_eq_true_eq] at ok
  exact ok.2.2.2.2

theorem both (a b : End) (xs : List Edge) (h : joinOK a b xs) :
    accepts a ∧ accepts b := by
  simp only [joinOK, decide_eq_true_eq] at h
  exact ⟨h.1,h.2.1⟩

theorem veto (a b : End) (xs : List Edge) (h : ¬accepts a ∨ ¬accepts b) :
    elapsed a b xs = none := by
  have z : ¬joinOK a b xs := by
    intro yes
    have y := both a b xs yes
    rcases h with n|n
    · exact n y.1
    · exact n y.2
  simp [elapsed,z]

theorem distinct (a b : End) (xs : List Edge) (h : joinOK a b xs) :
    a.scope = b.scope ∧ a.turn ≠ b.turn ∧ a.occurred ∧ b.occurred := by
  simp only [joinOK, decide_eq_true_eq] at h
  obtain ⟨_,_,s,t,x,y,_⟩ := h
  exact ⟨s,t,x,y⟩

theorem dated (a b : End) (xs : List Edge) (h : joinOK a b xs) :
    a.ordinal > 0 ∧ a.ordinal < b.ordinal ∧ follows a.scope a.ordinal b.ordinal xs := by
  simp only [joinOK, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2

theorem nonempty (a b : End) (xs : List Edge) (h : joinOK a b xs) : xs ≠ [] := by
  intro empty
  obtain ⟨_,lt,p⟩ := dated a b xs h
  subst xs
  simp only [follows, decide_eq_true_eq] at p
  exact (Nat.ne_of_lt lt) p

theorem step (s : String) (x y : Nat) (e : Edge) (es : List Edge)
    (h : follows s x y (e::es)) :
    e.scope = s ∧ e.src = x ∧ x < e.dst ∧ follows s e.dst y es := by
  simp only [follows, decide_eq_true_eq] at h
  exact h

def distance (es : List Edge) := (es.map fun e => e.dst - e.src).sum

theorem pathSum (s : String) (x y : Nat) (es : List Edge) (h : follows s x y es) :
    x + distance es = y := by
  induction es generalizing x with
  | nil =>
    simp only [follows, decide_eq_true_eq] at h
    simpa [distance] using h
  | cons e es ih =>
    obtain ⟨_,same,lt,tail⟩ := step s x y e es h
    have d := ih e.dst tail
    change x + ((e.dst - e.src) + distance es) = y
    omega

theorem exactElapsed (a b : End) (es : List Edge) (n : Nat)
    (h : elapsed a b es = some n) : n > 0 ∧ n = distance es := by
  by_cases ok : joinOK a b es
  · obtain ⟨_,lt,p⟩ := dated a b es ok
    have sum := pathSum a.scope a.ordinal b.ordinal es p
    simp [elapsed,ok] at h
    omega
  · simp [elapsed,ok] at h
end Endpoints

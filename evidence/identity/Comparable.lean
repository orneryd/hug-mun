import Lean

namespace ComparableIdentity

-- The parser supplies typed comparisons. Overlap is positive evidence.
-- Only mutually exclusive values in an eligible role can contradict.
structure Comparison where
  role : Nat
  present : Bool
  overlap : Bool
  exclusive : Bool
  deriving Lean.FromJson

def agreement (c : Comparison) : Bool :=
  decide (1 ≤ c.role ∧ c.role ≤ 4 ∧ c.present ∧ c.overlap)

def incompatible (c : Comparison) : Bool :=
  decide (3 ≤ c.role ∧ c.role ≤ 5 ∧ c.present ∧ c.overlap = false ∧ c.exclusive)

structure Evidence where
  action : Bool
  fields : List Comparison
  deriving Lean.FromJson

def veto (e : Evidence) := e.action && e.fields.any incompatible

def support (e : Evidence) := e.action && e.fields.any agreement && !veto e

theorem unknown (c : Comparison) (h : c.present = false) :
    agreement c = false ∧ incompatible c = false := by
  simp [agreement,incompatible,h]

theorem soft (c : Comparison) (h : c.role < 3 ∨ 5 < c.role ∨ c.exclusive = false) :
    incompatible c = false := by
  simp only [incompatible,decide_eq_false_iff_not]
  intro ⟨a,b,_,_,d⟩
  rcases h with l | r | e
  · omega
  · omega
  · simp [e] at d

theorem positive (e : Evidence) (h : support e) :
    e.action ∧ (∃ c ∈ e.fields, agreement c) ∧ veto e = false := by
  simpa [support,and_assoc] using h

theorem explicitConflict (e : Evidence) (h : veto e) :
    e.action ∧ ∃ c ∈ e.fields, incompatible c := by
  simpa [veto] using h

structure Request where
  old : Nat
  other : Nat
  locked : Bool
  fill : Bool
  current : Evidence
  options : List (Nat × Evidence)
  deriving Lean.FromJson

def movable (r : Request) :=
  !r.locked && (if r.old = 0 then r.fill else veto r.current)

def pool (r : Request) := r.options.filter fun p =>
  decide (p.1 ≠ 0 ∧ p.1 ≠ r.old ∧ p.1 ≠ r.other ∧ support p.2)

def only (xs : List (Nat × Evidence)) :=
  match xs with
  | [p] => p.1
  | _ => 0

def choose (r : Request) := if movable r then only (pool r) else r.old

def joint (r t : Request) :=
  if choose r = choose t ∧ choose r ≠ r.old then 0 else choose r

theorem change (r t : Request) (h : joint r t ≠ r.old) :
    r.locked = false ∧ ((r.old = 0 ∧ r.fill) ∨ (r.old ≠ 0 ∧ veto r.current)) := by
  have m : movable r := by
    cases e : movable r
    · simp [joint,choose,e] at h
    · rfl
  by_cases z : r.old = 0 <;> simpa [movable,z] using m

theorem unique (r t : Request) (h : joint r t ≠ r.old) (p : joint r t ≠ 0) :
    ∃ e, pool r = [(joint r t,e)] ∧ joint r t ≠ r.other ∧ support e := by
  have eq : joint r t = only (pool r) := by
    unfold joint at *
    split <;> simp_all
    unfold choose at *
    split <;> simp_all
  rw [eq] at p ⊢
  cases e : pool r with
  | nil => simp [e,only] at p
  | cons x xs =>
    cases xs with
    | nil =>
      have hm : x ∈ pool r := by simp [e]
      simp only [pool,List.mem_filter,decide_eq_true_eq] at hm
      exact ⟨x.2,rfl,hm.2.2.2.1,hm.2.2.2.2⟩
    | cons => simp [e,only] at p

theorem collision (r t : Request) (h : choose r = choose t)
    (a : choose r ≠ r.old) (b : choose t ≠ t.old) :
    joint r t = 0 ∧ joint t r = 0 := by
  simp [joint,h,b,h ▸ a]

-- A checked plate symbol is retained only when both readings agree.
def corroborate (x y : Nat) := if x = y then x else 0

theorem checked (x y : Nat) (h : corroborate x y ≠ 0) :
    x = y ∧ x ≠ 0 := by
  unfold corroborate at h
  split at h <;> simp_all

end ComparableIdentity

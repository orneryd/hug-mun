import Lean
namespace Contradiction

-- Each comparison is within one field, one role and one scope.
-- Zero is absent or not comparable. Equal positive codes are compatible.
structure Field where
  left : Nat
  right : Nat
  deriving Lean.FromJson

def clash (f : Field) : Bool :=
  decide (0 < f.left ∧ 0 < f.right ∧ f.left ≠ f.right)

structure Candidate where
  uid : Nat
  supported : Bool
  fields : List Field
  deriving Lean.FromJson

def blocked (c : Candidate) := c.fields.any clash

structure Request where
  old : Candidate
  other : Nat
  locked : Bool
  candidates : List Candidate
  deriving Lean.FromJson

def eligible (r : Request) (c : Candidate) : Bool := decide (
  c.uid ≠ 0 ∧ c.uid ≠ r.old.uid ∧ c.uid ≠ r.other ∧
  c.supported ∧ blocked c = false)

def pool (r : Request) := r.candidates.filter (eligible r)

def singleton (xs : List Candidate) : Nat :=
  match xs with
  | [v] => v.uid
  | _ => 0

def pick (r : Request) : Nat :=
  if r.locked ∨ r.old.uid = 0 ∨ blocked r.old = false then r.old.uid
  else singleton (pool r)

-- If both sides try to move onto one candidate, issue neither.
def joint (a b : Request) : Nat :=
  if pick a = pick b ∧ pick a ≠ a.old.uid then 0 else pick a

theorem missing (f : Field) (h : f.left = 0 ∨ f.right = 0) : clash f = false := by
  simp only [clash,decide_eq_false_iff_not]
  omega

theorem agreement (f : Field) (h : f.left = f.right) : clash f = false := by
  simp [clash,h]

theorem conflict (c : Candidate) (h : blocked c) :
    ∃ f ∈ c.fields, 0 < f.left ∧ 0 < f.right ∧ f.left ≠ f.right := by
  simpa [blocked,clash] using h

theorem protectedChoice (a b : Request)
    (h : a.locked ∨ a.old.uid = 0 ∨ blocked a.old = false) :
    joint a b = a.old.uid := by
  simp [joint,pick,h]

theorem removal (a b : Request) (h : joint a b ≠ a.old.uid) :
    ∃ f ∈ a.old.fields, 0 < f.left ∧ 0 < f.right ∧ f.left ≠ f.right := by
  apply conflict
  cases e : blocked a.old
  · exact False.elim (h (protectedChoice a b (Or.inr (Or.inr e))))
  · rfl

theorem replacement (a b : Request) (h : joint a b ≠ a.old.uid) (p : joint a b ≠ 0) :
    ∃ c ∈ a.candidates, pool a = [c] ∧ c.uid = joint a b ∧ c.uid ≠ a.other ∧
      c.supported ∧ blocked c = false := by
  have he : joint a b = singleton (pool a) := by
    unfold joint at *
    split <;> simp_all
    unfold pick at *
    split <;> simp_all
  rw [he] at p ⊢
  cases e : pool a with
  | nil => simp [e,singleton] at p
  | cons c cs =>
    cases cs with
    | nil =>
      have hm : c ∈ pool a := by simp [e]
      simp only [pool,List.mem_filter,eligible,decide_eq_true_eq] at hm
      exact ⟨c,hm.1,rfl,rfl,hm.2.2.2.1,hm.2.2.2.2⟩
    | cons d ds => simp [e,singleton] at p

theorem ambiguity (r : Request) (h : 1 < (pool r).length)
    (change : pick r ≠ r.old.uid) : pick r = 0 := by
  unfold pick at *
  split <;> simp_all
  cases e : pool r with
  | nil => rfl
  | cons c cs =>
    cases cs with
    | nil => simp [e] at h
    | cons d ds => rfl

theorem sharedProposal (a b : Request) (h : pick a = pick b)
    (x : pick a ≠ a.old.uid) (y : pick b ≠ b.old.uid) :
    joint a b = 0 ∧ joint b a = 0 := by
  simp [joint,h,y,h ▸ x]

end Contradiction

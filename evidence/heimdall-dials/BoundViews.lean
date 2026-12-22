-- Report-local readback. Byte offsets are half-open. The grammar is an input.
namespace BoundViews

structure Source where
  key : Nat
  bytes : List UInt8
  deriving DecidableEq

structure Mention where
  owner : Nat
  lo : Nat
  hi : Nat
  value : List UInt8
  deriving DecidableEq

def anchored (s : Source) (m : Mention) : Prop :=
  m.owner = s.key ∧ m.lo < m.hi ∧ m.hi ≤ s.bytes.length ∧
    m.value = (s.bytes.drop m.lo).take (m.hi - m.lo)

instance (s : Source) (m : Mention) : Decidable (anchored s m) := by
  unfold anchored
  infer_instance

def ingest (s : Source) (fields : List Mention) (accept : Mention → Bool) :=
  (s, fields.filter (fun m => decide (anchored s m) && accept m))

theorem preserve (s : Source) (fields : List Mention) (accept : Mention → Bool) :
    (ingest s fields accept).1 = s := rfl

theorem noInventedField (s : Source) (fields : List Mention) (accept : Mention → Bool)
    (m : Mention) (h : m ∈ (ingest s fields accept).2) :
    m ∈ fields ∧ anchored s m := by
  obtain ⟨original, passed⟩ := List.mem_filter.mp h
  have both := Bool.and_eq_true_iff.mp passed
  exact ⟨original, of_decide_eq_true both.1⟩

theorem ownerBound (s : Source) (fields : List Mention) (accept : Mention → Bool)
    (m : Mention) (h : m ∈ (ingest s fields accept).2) : m.owner = s.key :=
  (noInventedField s fields accept m h).2.1

def bind (eligible : List Mention) (typed : Mention → Bool) : Option Mention :=
  match eligible with
  | [m] => if typed m then some m else none
  | _ => none

theorem noTieBreak (a b : Mention) (rest : List Mention) (typed : Mention → Bool) :
    bind (a :: b :: rest) typed = none := rfl

theorem uniqueBound (ms : List Mention) (typed : Mention → Bool) (m : Mention)
    (h : bind ms typed = some m) : ms = [m] ∧ typed m = true := by
  cases ms with
  | nil => contradiction
  | cons a rest =>
    cases rest with
    | cons b tail => contradiction
    | nil =>
      by_cases yes : typed a = true
      · simp [bind, yes] at h
        subst m
        exact ⟨rfl, yes⟩
      · simp [bind, yes] at h

def emit (m : Mention) (a b : Option Mention) :=
  if a = some m ∧ b = some m then some m else none

theorem sameAtChecks (m : Mention) (a b : Option Mention)
    (h : emit m a b = some m) : a = some m ∧ b = some m := by
  by_cases ok : a = some m ∧ b = some m
  · exact ok
  · simp [emit, ok] at h

-- A classifier cannot distinguish two worlds from identical observations.
-- Does not say that only third parties can add information.
theorem indistinguishable {World Obs Answer : Type} (view : World → Obs)
    (actual : World → Answer) (decide : Obs → Answer) (u v : World)
    (same : view u = view v) (differ : actual u ≠ actual v) :
    ¬ (decide (view u) = actual u ∧ decide (view v) = actual v) := by
  intro both
  exact differ (both.1.symm.trans ((congrArg decide same).trans both.2))

#print axioms preserve
#print axioms noInventedField
#print axioms ownerBound
#print axioms noTieBreak
#print axioms uniqueBound
#print axioms sameAtChecks
#print axioms indistinguishable
end BoundViews

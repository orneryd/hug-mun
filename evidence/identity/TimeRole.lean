import Lean
open Lean
namespace TimeRole

-- 0 unknown, 1 asserted, 2 completed, 3 decision, 4 schedule, 5 deadline,
-- 6 denied/withdrawn, 7 occurred by a bound (exact day unspecified).
structure Evidence where
  kind : Nat
  anchored : Bool
  localAction : Bool
  support : Bool
  veto : Bool
  deriving FromJson

def exact (k : Nat) : Bool := decide (1 ≤ k ∧ k ≤ 3)
def accept (e : Evidence) : Nat :=
  if e.anchored && e.support && decide (1 ≤ e.kind ∧ e.kind ≤ 7) &&
      (!exact e.kind || (e.localAction && !e.veto))
  then e.kind else 0

theorem provenance (e : Evidence) (h : accept e ≠ 0) :
    accept e = e.kind ∧ e.anchored = true ∧ e.support = true ∧ 1 ≤ e.kind ∧ e.kind ≤ 7 := by
  unfold accept at *
  split
  · rename_i g
    simp at g
    exact ⟨rfl,g.1.1.1,g.1.1.2,g.1.2⟩
  · rename_i g
    rw [if_neg g] at h
    contradiction

theorem actual (e : Evidence) (h : exact (accept e) = true) :
    exact e.kind = true ∧ e.localAction = true ∧ e.veto = false := by
  unfold accept at h
  split at h
  · rename_i g
    simp [h] at g
    exact ⟨h,g.2⟩
  · contradiction

theorem nonOccurrence (e : Evidence) (h : 4 ≤ e.kind) :
    exact (accept e) = false := by
  cases p : exact (accept e) with
  | false => rfl
  | true =>
    have a := of_decide_eq_true (actual e p).1
    omega

theorem decisionSeparate (e : Evidence) (h : e.kind = 3) : accept e ≠ 2 := by
  unfold accept
  split <;> simp [h]

structure Row where
  event : Nat
  role : Nat
  origin : Nat
  since : Nat
  stop : Nat
  day : Nat
  deriving FromJson

def active (atTime : Nat) (r : Row) := r.since ≤ atTime ∧ atTime < r.stop
def overlap (a b : Row) : Prop :=
  a.event = b.event ∧ a.role = b.role ∧ a.origin = b.origin ∧
  a.since < b.stop ∧ b.since < a.stop

theorem coexist (a b : Row) (h : a.role ≠ b.role) : ¬ overlap a b := fun p => h p.2.1
theorem origins (a b : Row) (h : a.origin ≠ b.origin) : ¬ overlap a b :=
  fun p => h p.2.2.1
theorem boundary (a b : Row) (h : a.stop = b.since) : ¬ overlap a b := by
  unfold overlap
  omega
theorem exclusive (a b : Row) (t : Nat)
    (ha : active t a) (hb : active t b) (he : a.event = b.event)
    (hr : a.role = b.role) (ho : a.origin = b.origin) : overlap a b := by
  unfold active at *
  exact ⟨he,hr,ho,by omega,by omega⟩

def completed (id t : Nat) (rs : List Row) :=
  (rs.filter fun r => decide (r.event = id ∧ r.role = 2 ∧ r.since ≤ t ∧ t < r.stop)).map Row.day

theorem deadlineInert (id t : Nat) (rs : List Row) (r : Row) (h : r.role = 5) :
    completed id t (rs ++ [r]) = completed id t rs := by
  simp [completed,List.filter_append,h]

theorem witness (id t d : Nat) (rs : List Row) (h : d ∈ completed id t rs) :
    ∃ r ∈ rs, r.event = id ∧ r.role = 2 ∧ active t r ∧ r.day = d := by
  simpa [completed,active,List.mem_map,and_assoc] using h

end TimeRole

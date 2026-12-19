import TimeRole
open Lean
namespace JointTime

structure Binding where
  date : Nat
  event : Nat
  action : Nat
  cue : Nat
  link : Nat
  kind : Nat
  deriving FromJson

def signature (x : Binding) := (x.event,x.action,x.cue,x.link)
def clash (x y : Binding) : Bool :=
  TimeRole.exact x.kind && TimeRole.exact y.kind &&
  decide (x.date ≠ y.date ∧ signature x = signature y)

structure Trial where
  x : Binding
  pool : List Binding
  evidence : TimeRole.Evidence
  deriving FromJson

def assign (r : Trial) : Nat :=
  if r.x.kind = r.evidence.kind ∧ r.pool.any (clash r.x) = false
  then TimeRole.accept r.evidence else 0

theorem retained (r : Trial) (h : assign r ≠ 0) :
    assign r = TimeRole.accept r.evidence ∧ r.x.kind = r.evidence.kind ∧
    r.pool.any (clash r.x) = false := by
  unfold assign at *
  split
  · rename_i g
    exact ⟨rfl,g⟩
  · rename_i g
    rw [if_neg g] at h
    contradiction

theorem exclusive (r : Trial) (h : assign r ≠ 0)
    (y : Binding) (hy : y ∈ r.pool)
    (hx : TimeRole.exact r.x.kind = true) (hother : TimeRole.exact y.kind = true)
    (same : signature r.x = signature y) : r.x.date = y.date := by
  apply Classical.byContradiction
  intro ne
  have witness : r.pool.any (clash r.x) = true :=
    List.any_eq_true.mpr ⟨y,hy,by simp [clash,hx,hother,same,ne]⟩
  rw [(retained r h).2.2] at witness
  contradiction

theorem grounded (r : Trial) (h : assign r ≠ 0) :
    assign r = r.x.kind ∧ r.evidence.anchored = true ∧ r.evidence.support = true := by
  obtain ⟨same,k,_⟩ := retained r h
  rw [same] at h
  have p := TimeRole.provenance _ h
  exact ⟨same.trans (p.1.trans k.symm),p.2.1,p.2.2.1⟩

theorem deadline (r : Trial) (h : 4 ≤ r.x.kind) :
    TimeRole.exact (assign r) = false := by
  by_cases z : assign r = 0
  · rw [z]; rfl
  · rw [(grounded r z).1]
    simp [TimeRole.exact]
    omega

theorem otherRole (r : Trial) (y : Binding) (h : 4 ≤ y.kind) :
    assign {r with pool := r.pool ++ [y]} = assign r := by
  have p : TimeRole.exact y.kind = false := by
    simp [TimeRole.exact]
    omega
  have k : clash r.x y = false := by simp [clash,p]
  simp [assign,List.any_append,k]

-- Minute plus one, with zero reserved for missing values.
structure Clock where
  estimate : Nat
  supported : Nat
  receipt : Nat
  cited : Bool
  deriving FromJson

def observation (c : Clock) : Nat :=
  if c.cited = true ∧ c.estimate = c.supported ∧ c.estimate ≤ c.receipt
  then c.estimate else 0

theorem clockSupport (c : Clock) (h : observation c ≠ 0) :
    c.cited = true ∧ observation c = c.supported ∧ observation c ≤ c.receipt := by
  unfold observation at *
  split
  · assumption
  · rename_i g
    rw [if_neg g] at h
    contradiction

theorem noReceiptFallback (c : Clock) (h : c.supported = 0) : observation c = 0 := by
  by_cases z : observation c = 0
  · exact z
  · exact (clockSupport c z).2.1.trans h

end JointTime

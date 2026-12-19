import JointTime
open Lean
namespace PassJoin

-- Within this run a positive source index denotes precisely one report or turn.
-- mark is its time mention. anchor is an action word position or report-level key.
structure Key where
  source : Nat
  mark : Nat
  anchor : Nat
  deriving DecidableEq, FromJson

structure Trial where
  key : Key
  identities : List Key
  activities : List Key
  times : List Key
  deriving FromJson

def one (key : Key) (xs : List Key) : Bool :=
  decide (xs.count key = 1)

def joinable (t : Trial) : Bool :=
  decide (0 < t.key.source ∧ 0 < t.key.mark ∧ 0 < t.key.anchor) &&
    one t.key t.identities && one t.key t.activities && one t.key t.times

theorem uniqueInputs (t : Trial) (h : joinable t = true) :
    t.identities.count t.key = 1 ∧ t.activities.count t.key = 1 ∧
    t.times.count t.key = 1 := by
  simp [joinable,one] at h
  exact ⟨h.1.1.2,h.1.2,h.2⟩

theorem nonempty (t : Trial) (h : joinable t = true) :
    0 < t.key.source ∧ 0 < t.key.mark ∧ 0 < t.key.anchor := by
  simp [joinable] at h
  exact h.1.1.1

theorem grounded (t : Trial) (h : joinable t = true) :
    t.key ∈ t.identities ∧ t.key ∈ t.activities ∧ t.key ∈ t.times := by
  obtain ⟨a,b,c⟩ := uniqueInputs t h
  exact ⟨List.count_pos_iff.mp (by rw [a]; decide),
         List.count_pos_iff.mp (by rw [b]; decide),
         List.count_pos_iff.mp (by rw [c]; decide)⟩

theorem reorder (t : Trial) (i a c : List Key) (hi : i.Perm t.identities)
    (ha : a.Perm t.activities) (hc : c.Perm t.times) :
    joinable {t with identities := i, activities := a, times := c} = joinable t := by
  simp only [joinable, one, hi.count_eq, ha.count_eq, hc.count_eq]

theorem unrelated (t : Trial) (k : Key) (h : k ≠ t.key) :
    joinable {t with identities := k :: t.identities, activities := k :: t.activities, times := k :: t.times} = joinable t := by
  simp [joinable, one, h]

theorem duplicate (t : Trial) (h : joinable t = true) :
    joinable {t with identities := t.key :: t.identities} = false := by
  have a := (uniqueInputs t h).1
  simp [joinable, one, a]

theorem foreignSource (t : Trial) (k : Key) (h : k.source ≠ t.key.source) :
    joinable {t with activities := [k]} = false := by
  have ne : k ≠ t.key := fun e => h (congrArg Key.source e)
  simp [joinable, one, ne]

def checkedClock (t : Trial) (c : JointTime.Clock) :=
  if joinable t then JointTime.observation c else 0

theorem clockProvenance (t : Trial) (c : JointTime.Clock) (h : checkedClock t c ≠ 0) :
    joinable t = true ∧ c.cited = true ∧ checkedClock t c = c.supported ∧
    checkedClock t c ≤ c.receipt := by
  cases e : joinable t with
  | false => simp [checkedClock,e] at h
  | true =>
    simp only [checkedClock,e,if_true] at h ⊢
    exact ⟨True.intro,JointTime.clockSupport c h⟩

-- Exploratory audit of explicit cross-report links only.
structure Citation where
  source : String
  proposed : String
  mentioned : List String
  earlier : List String
  deriving FromJson

def supportedLink (x : Citation) : Bool :=
  decide (x.source ≠ x.proposed ∧ x.proposed ∈ x.mentioned ∧ x.proposed ∈ x.earlier)

theorem noUncitedLink (x : Citation) (h : supportedLink x = true) :
    x.proposed ∈ x.mentioned := (of_decide_eq_true h).2.1

theorem earlierOther (x : Citation) (h : supportedLink x = true) :
    x.source ≠ x.proposed ∧ x.proposed ∈ x.earlier := by
  obtain ⟨a,_,b⟩ := of_decide_eq_true h
  exact ⟨a,b⟩

end PassJoin

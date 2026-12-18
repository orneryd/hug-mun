import Lean
namespace Fields
open Lean

-- An empty query field is unspecified. Zero components never supply a missing year.
structure Event where
  scope : String
  turn : Nat
  actor : String
  action : String
  object : String
  count : Nat
  plan : Bool
  occurred : Bool
  safe : Bool
  relation : String
  precision : String
  year : Nat
  month : Nat
  day : Nat
  ordinal : Nat
  deriving FromJson

def fits (q x : Event) : Bool := decide (
  q.scope ≠ "" ∧ q.scope = x.scope ∧ x.turn > 0 ∧ q.safe ∧ x.safe ∧
  q.actor ≠ "" ∧ q.actor = x.actor ∧ q.action ≠ "" ∧ q.action = x.action ∧
  q.object ≠ "" ∧ q.object = x.object ∧
  (q.count = 0 ∨ q.count = x.count) ∧
  (q.plan → x.plan) ∧ (q.occurred → x.occurred) ∧
  (q.relation = "" ∨ q.relation = "in" ∨ q.relation = x.relation) ∧
  (q.month = 0 ∨ q.month = x.month) ∧ (q.day = 0 ∨ q.day = x.day) ∧
  (q.year = 0 ∨ q.year = x.year))

def bound (x : Event) : Bool := decide (
  x.plan ∧ (x.relation = "before" ∨ x.relation = "by") ∧
  x.month > 0 ∧ x.day > 0 ∧ x.count > 0)

def rival (q a b : Event) : Bool := decide (
  fits q a ∧ fits q b ∧ bound a ∧ bound b ∧ a.turn ≠ b.turn ∧ a.count ≠ b.count ∧
  (a.month ≠ b.month ∨ a.day ≠ b.day ∨ (a.year > 0 ∧ b.year > 0 ∧ a.year ≠ b.year)))

def exactDay (x : Event) : Bool := decide (
  x.precision = "full" ∧ x.year > 0 ∧ x.month > 0 ∧ x.day > 0 ∧
  x.occurred ∧ ¬x.plan ∧ x.relation = "on" ∧ 0 < x.ordinal ∧ x.ordinal ≤ 3652059)

def gap (a b : Event) (blocked : Bool) : Option Nat :=
  if ¬blocked ∧ a.scope ≠ "" ∧ a.scope = b.scope ∧ a.turn ≠ b.turn ∧
      exactDay a ∧ exactDay b ∧ a.ordinal ≤ b.ordinal then
    some (b.ordinal - a.ordinal)
  else none

theorem identity (q x : Event) (h : fits q x) :
    q.scope = x.scope ∧ q.actor = x.actor ∧ q.action = x.action ∧ q.object = x.object := by
  simp only [fits, decide_eq_true_eq] at h
  obtain ⟨_,scope,_,_,_,_,actor,_,action,_,obj,_⟩ := h
  exact ⟨scope,actor,action,obj⟩

theorem counted (q x : Event) (h : fits q x) (c : q.count ≠ 0) : q.count = x.count := by
  simp only [fits, decide_eq_true_eq] at h
  obtain ⟨_,_,_,_,_,_,_,_,_,_,_,count,_⟩ := h
  exact count.resolve_left c

theorem requested_month (q x : Event) (h : fits q x) (m : q.month ≠ 0) : q.month = x.month := by
  simp only [fits, decide_eq_true_eq] at h
  obtain ⟨_,_,_,_,_,_,_,_,_,_,_,_,_,_,_,month,_⟩ := h
  exact month.resolve_left m

theorem strict_bound (q x : Event) (h : fits q x) (r : q.relation = "before") :
    x.relation = "before" := by
  simp [fits,r] at h
  obtain ⟨_,_,_,_,_,_,_,_,_,_,_,_,_,_,rel,_⟩ := h
  exact rel.symm

theorem unqualified (q a b : Event) (h : rival q a b) : q.count = 0 := by
  simp only [rival, decide_eq_true_eq] at h
  by_cases c : q.count = 0
  · exact c
  · exact False.elim (h.2.2.2.2.2.1 ((counted q a h.1 c).symm.trans (counted q b h.2.1 c)))

theorem unknown_year (q a b : Event) (m : a.month = b.month) (d : a.day = b.day)
    (y : a.year = 0 ∨ b.year = 0) : rival q a b = false := by
  rcases y with ya | yb
  · simp [rival,m,d,ya]
  · simp [rival,m,d,yb]

theorem cannot_project (x : Event) (h : exactDay x) :
    x.precision = "full" ∧ x.year > 0 ∧ x.occurred ∧ ¬x.plan ∧ x.relation = "on" := by
  simp only [exactDay, decide_eq_true_eq] at h
  exact ⟨h.1,h.2.1,h.2.2.2.2.1,h.2.2.2.2.2.1,h.2.2.2.2.2.2.1⟩

theorem abstain (a b : Event) : gap a b true = none := by simp [gap]

theorem elapsed (a b : Event) (blocked : Bool) (n : Nat) (h : gap a b blocked = some n) :
    exactDay a ∧ exactDay b ∧ a.ordinal + n = b.ordinal := by
  unfold gap at h
  split at h
  · rename_i ok
    obtain ⟨_,_,_,_,ha,hb,le⟩ := ok
    have eq := Option.some.inj h
    exact ⟨ha,hb,by omega⟩
  · contradiction

end Fields

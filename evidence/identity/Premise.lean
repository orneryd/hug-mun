import Lean
namespace Premise

structure Claim where
  scope : String
  turn : Nat
  kind : String
  actor : String
  action : String
  object : String
  count : Nat
  year : Nat
  month : Nat
  day : Nat
  relation : String
  safe : Bool
  wording : String
  core : String
  tail : String
  guarded : Bool
  deriving Lean.FromJson

def same (p r : Claim) : Bool := decide (
  p.scope = r.scope ∧ p.actor = r.actor ∧ p.action = r.action ∧ p.object = r.object)

def clash (p r : Claim) : Bool := decide (
  p.tail ≠ r.tail ∨ p.count ≠ r.count ∨
  (p.year ≠ 0 ∧ r.year ≠ 0 ∧ p.year ≠ r.year) ∨
  (p.month ≠ 0 ∧ r.month ≠ 0 ∧ p.month ≠ r.month) ∨
  (p.day ≠ 0 ∧ r.day ≠ 0 ∧ p.day ≠ r.day) ∨
  (p.relation ≠ "" ∧ r.relation ≠ "" ∧ p.relation ≠ r.relation))

def admits (p r : Claim) : Bool := decide (
  p.kind = "premise" ∧ r.kind = "report" ∧ p.safe ∧ r.safe ∧ p.scope ≠ "" ∧
  p.turn > 0 ∧ r.turn > 0 ∧ p.turn ≠ r.turn ∧ p.wording ≠ r.wording ∧
  p.actor ≠ "" ∧ p.action ≠ "" ∧ p.object ≠ "" ∧ same p r ∧ ¬clash p r ∧ (p.guarded → p.core ≠ r.core))

def separate (a b : Claim) : Bool :=
  decide (a.turn ≠ b.turn ∧ a.core ≠ b.core ∧ a.wording ≠ b.wording)

def blocked (p : Claim) (xs : List Claim) : Bool :=
  let all := p :: xs.filter (fun r => same p r && r.kind == "report")
  xs.any (fun r => same p r && r.kind == "denial") ||
  all.any (fun a => all.any (clash a))

def grade (p : Claim) (xs : List Claim) : Nat :=
  let support := xs.filter (admits p)
  if blocked p xs then 0
  else if support.any (fun a => support.any (separate a)) then 2
  else if support.isEmpty then 0 else 1

theorem report_only (p r : Claim) (h : admits p r) :
    p.kind = "premise" ∧ r.kind = "report" ∧ p.safe ∧ r.safe := by
  simp only [admits, decide_eq_true_eq] at h
  exact ⟨h.1,h.2.1,h.2.2.1,h.2.2.2.1⟩

theorem identity (p r : Claim) (h : admits p r) :
    p.scope = r.scope ∧ p.actor = r.actor ∧ p.action = r.action ∧ p.object = r.object := by
  simp only [admits, same, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2.2.2.2.2.2.1

theorem independent_turn (p r : Claim) (h : admits p r) :
    p.turn ≠ r.turn ∧ p.wording ≠ r.wording := by
  simp only [admits, decide_eq_true_eq] at h
  exact ⟨h.2.2.2.2.2.2.2.1,h.2.2.2.2.2.2.2.2.1⟩

theorem consistent (p r : Claim) (h : admits p r) : ¬clash p r := by
  simp only [admits, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2.2.2.2.2.2.2.1

theorem veto (p : Claim) (xs : List Claim) (h : blocked p xs) :
    grade p xs = 0 := by simp [grade,h]

theorem denial (p r : Claim) (xs : List Claim) (inList : r ∈ xs)
    (eq : same p r) (neg : r.kind = "denial") : grade p xs = 0 := by
  apply veto
  unfold blocked
  have a : xs.any (fun x => same p x && x.kind == "denial") := List.any_eq_true.mpr ⟨r,inList,by simp [eq,neg]⟩
  simp [a]

theorem supported (p : Claim) (xs : List Claim) (h : grade p xs > 0) :
    ∃ r ∈ xs, admits p r := by
  apply Classical.byContradiction
  intro missing
  have no : xs.filter (admits p) = [] := by
    apply List.eq_nil_iff_forall_not_mem.mpr
    intro r mem
    have m := List.mem_filter.mp mem
    exact missing ⟨r,m.1,m.2⟩
  simp [grade,no] at h

theorem strict (p : Claim) (xs : List Claim) (h : grade p xs = 2) :
    ∃ a ∈ xs, ∃ b ∈ xs, admits p a ∧ admits p b ∧ a.turn ≠ b.turn ∧ a.core ≠ b.core ∧ a.wording ≠ b.wording := by
  simp only [grade] at h
  split at h
  · contradiction
  split at h
  · rename_i both
    obtain ⟨a,ma,others⟩ := List.any_eq_true.mp both
    obtain ⟨b,mb,d⟩ := List.any_eq_true.mp others
    have x := List.mem_filter.mp ma
    have y := List.mem_filter.mp mb
    exact ⟨a,x.1,b,y.1,x.2,y.2,of_decide_eq_true d⟩
  · split at h <;> contradiction
theorem complement_match (p r : Claim) (h : admits p r) : p.tail = r.tail := by
  have good := consistent p r h
  simp only [clash, decide_eq_true_eq, not_or] at good
  exact Classical.byContradiction good.1
theorem no_echo (p r : Claim) (h : admits p r) (g : p.guarded) : p.core ≠ r.core := by
  simp only [admits, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2.2.2.2.2.2.2.2 g
end Premise

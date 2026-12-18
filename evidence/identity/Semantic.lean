import Premise
open Premise
namespace Semantic

deriving instance DecidableEq for Premise.Claim

structure Case where
  p : Claim
  r : Claim
  xs : List Claim
  left : Bool
  right : Bool
  vote : String
  deriving Lean.FromJson

def rule (c : Case) : Bool := decide (
  c.left ∧ c.right ∧ c.p.guarded ∧ c.r ∈ c.xs ∧ admits c.p c.r ∧
  ¬ blocked c.p c.xs ∧ (c.xs.filter (admits c.p)).length = 1)

def promote (c : Case) : Bool := rule c && c.vote == "S"

theorem subset (c : Case) (h : promote c) : rule c := by
  simp only [promote, Bool.and_eq_true] at h
  exact h.1

theorem vote_required (c : Case) (h : promote c) : c.vote = "S" := by
  simp only [promote, Bool.and_eq_true, beq_iff_eq] at h
  exact h.2

theorem cannot_override (c : Case) (v : String) (h : ¬rule c) :
    ¬promote {c with vote := v} := by
  intro yes
  exact h (subset {c with vote := v} yes)

theorem grounded (c : Case) (h : promote c) :
    c.left ∧ c.right ∧ c.r ∈ c.xs ∧ admits c.p c.r := by
  have a := subset c h
  simp only [rule, decide_eq_true_eq] at a
  exact ⟨a.1,a.2.1,a.2.2.2.1,a.2.2.2.2.1⟩

theorem no_copy (c : Case) (h : promote c) : c.p.core ≠ c.r.core := by
  have a := subset c h
  simp only [rule, decide_eq_true_eq] at a
  exact no_echo c.p c.r (grounded c h).2.2.2 a.2.2.1

theorem unambiguous (c : Case) (h : promote c) :
    ¬blocked c.p c.xs ∧ (c.xs.filter (admits c.p)).length = 1 := by
  have a := subset c h
  simp only [rule, decide_eq_true_eq] at a
  exact a.2.2.2.2.2

theorem aligned (c : Case) (h : promote c) :
    c.p.scope = c.r.scope ∧ c.p.actor = c.r.actor ∧ c.p.action = c.r.action ∧
    c.p.object = c.r.object ∧ c.p.tail = c.r.tail ∧ ¬clash c.p c.r := by
  have e := (grounded c h).2.2.2
  obtain ⟨s,a,v,o⟩ := Premise.identity c.p c.r e
  exact ⟨s,a,v,o,complement_match c.p c.r e,consistent c.p c.r e⟩

theorem independent_report (c : Case) (h : promote c) :
    c.p.kind = "premise" ∧ c.r.kind = "report" ∧ c.p.safe ∧ c.r.safe ∧
    c.p.turn ≠ c.r.turn ∧ c.p.wording ≠ c.r.wording := by
  have e := (grounded c h).2.2.2
  obtain ⟨p,r,s,t⟩ := report_only c.p c.r e
  exact ⟨p,r,s,t,independent_turn c.p c.r e⟩
end Semantic

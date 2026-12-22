-- The parser supplies typed events and a source-unique, ordered history.
-- Accounts.target supplies the same-speaker, slot, old-value and time checks.
import Accounts
namespace Plans
open Accounts

inductive Kind where
  | stated | corrected | moved | available | attended
  deriving DecidableEq

structure Entry where
  kind : Kind
  report : Report

def action (e : Entry) (prior : List Report) : Option Nat × Option Nat :=
  match e.kind with
  | .corrected => (target e.report prior, none)
  | .moved => (none, target e.report prior)
  | _ => (none, none)

def withdrawn (e : Entry) (xs : List Report) (i : Nat) :=
  (action e xs).1 = some i
def previous (e : Entry) (xs : List Report) (i : Nat) :=
  (action e xs).2 = some i

theorem disjoint (e : Entry) (xs : List Report) (i j : Nat)
    (old : previous e xs i) : ¬ withdrawn e xs j := by
  cases e with
  | mk k r => cases k <;> simp [previous,withdrawn,action] at *

theorem correctionOnly (e : Entry) (xs : List Report) (i : Nat)
    (h : withdrawn e xs i) : e.kind = .corrected := by
  cases e with
  | mk k r => cases k <;> simp [withdrawn,action] at *

theorem boundPrior (e : Entry) (xs : List Report) (i : Nat)
    (h : previous e xs i) :
    ∃ b ∈ xs, b.id = i ∧ b.tick < e.report.tick ∧ b.speaker = e.report.speaker ∧
      b.slot = e.report.slot ∧ e.report.explicitOld = some b.value := by
  have hit : target e.report xs = some i := by
    cases e with
    | mk k r => cases k <;> simp [previous,action] at * <;> assumption
  obtain ⟨b,hb,_,id,lt,_,_,speaker,slot,old,_⟩ := justified _ _ _ hit
  exact ⟨b,hb,id,lt,speaker.symm,slot.symm,old⟩

def original (xs : List Report) (e : Entry) : List Report :=
  xs.filter (keep (action e xs).1)
def live (xs : List Report) (e : Entry) : List Report :=
  (original xs e).filter (keep (action e xs).2)

theorem movePreservesPrior (xs : List Report) (e : Entry) (i : Nat)
    (h : previous e xs i) (b : Report) (m : b ∈ xs) :
    b ∈ original xs e := by
  exact List.mem_filter.mpr ⟨m, by simpa [keep] using disjoint e xs i b.id h⟩

theorem moveEndsCurrent (xs : List Report) (e : Entry) (b : Report)
    (h : previous e xs b.id) : b ∉ live xs e := by
  intro m
  have hk := (List.mem_filter.mp m).2
  unfold previous at h
  simp [keep,h] at hk

theorem correctionRemoves (xs : List Report) (e : Entry) (b : Report)
    (h : withdrawn e xs b.id) : b ∉ original xs e := by
  intro m
  have hk := (List.mem_filter.mp m).2
  unfold withdrawn at h
  simp [keep,h] at hk

def visits (xs : List Entry) := xs.filter (fun e => decide (e.kind = .attended))

theorem noVisitFromAvailability (xs : List Entry) (r : Report) :
    visits (xs ++ [⟨.available,r⟩]) = visits xs := by simp [visits]

theorem availabilityLeavesPlan (xs : List Report) (r b : Report) (h : b ∈ xs) :
    b ∈ live xs ⟨.available,r⟩ := by
  simp [live,original,action,keep,h]

def promoted (rows wanted : List Nat) :=
  rows.filter (fun i => wanted.contains i) ++ rows.filter (fun i => !(wanted.contains i))

theorem evidencePreserved (rows wanted : List Nat) (i : Nat) :
    i ∈ promoted rows wanted ↔ i ∈ rows := by
  by_cases h : i ∈ wanted <;> simp [promoted,h]

-- The language reranker can supply arbitrary extra addresses. The reader
-- appends only new, unchanged rows. It has no authority to retire evidence.
def expanded (first extra : List Nat) :=
  first ++ (extra.filter (fun i => !(first.contains i))).eraseDups

theorem intactPrefix (first extra : List Nat) :
    (expanded first extra).take first.length = first := by
  simp [expanded]

theorem preservesComplete (need first extra : List Nat)
    (h : ∀ i ∈ need, i ∈ first) : ∀ i ∈ need, i ∈ expanded first extra := by
  intro i m
  exact List.mem_append_left _ (h i m)

end Plans
#print axioms Plans.disjoint
#print axioms Plans.correctionOnly
#print axioms Plans.boundPrior
#print axioms Plans.movePreservesPrior
#print axioms Plans.moveEndsCurrent
#print axioms Plans.correctionRemoves
#print axioms Plans.noVisitFromAvailability
#print axioms Plans.availabilityLeavesPlan
#print axioms Plans.evidencePreserved
#print axioms Plans.intactPrefix
#print axioms Plans.preservesComplete

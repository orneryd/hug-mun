import Occurrence

namespace Dual
open Lean

/-- Immutable positions are provided by the source reader. -/
structure Ref where
  scope : String
  turn : Nat
  seq : Nat
  id : String
  intent : String
  happened : Bool
  tried : Bool
  text : String
  start : Nat
  stop : Nat
  deriving FromJson

structure Pair where
  a : Ref
  b : Ref
  apart : Bool
  support : List String
  vote : String
  deriving FromJson

def grounded (x : Ref) : Prop :=
  x.id ≠ "" ∧ x.text.trim ≠ "" ∧ x.stop = x.start + x.text.length

instance (x : Ref) : Decidable (grounded x) := by unfold grounded; infer_instance

def localPair (p : Pair) : Prop :=
  p.a.scope ≠ "" ∧ p.a.scope = p.b.scope ∧ p.a.turn = p.b.turn ∧
  p.a.id ≠ p.b.id ∧ p.b.seq = p.a.seq + 1 ∧ p.a.stop ≤ p.b.start ∧
  grounded p.a ∧ grounded p.b ∧ p.apart = false

instance (p : Pair) : Decidable (localPair p) := by unfold localPair; infer_instance

def outcomeCodes := ["S","F","P"]
def effectCodes := ["Z","C"]

def meaning (p : Pair) : Prop :=
  (p.vote = "G" ∧ p.b.intent ∈ ["report","plan","uncertain"]) ∨
  (p.b.intent = "report" ∧
    ((p.vote ∈ outcomeCodes ∧ p.support.filter (outcomeCodes.contains ·) = [p.vote]) ∨
     (p.vote ∈ effectCodes ∧ p.support.filter (effectCodes.contains ·) = [p.vote])))

instance (p : Pair) : Decidable (meaning p) := by unfold meaning; infer_instance

def admits (p : Pair) : Prop :=
  localPair p ∧ p.a.intent = "report" ∧ p.a.happened = true ∧
  p.vote ∈ p.support ∧ meaning p

instance (p : Pair) : Decidable (admits p) := by unfold admits; infer_instance

structure Link where
  scope : String
  src : String
  dst : String
  recorded : Nat
  code : String
  deriving ToJson, DecidableEq

def project (p : Pair) : Link :=
  ⟨p.a.scope,p.a.id,p.b.id,p.b.seq,p.vote⟩

def admit (p : Pair) : Option Link := if admits p then some (project p) else none

def visible (links : List Link) (known : Nat) :=
  links.filter (fun x => decide (x.recorded ≤ known))

/-- Suggestions live beside the immutable occurrence log. -/
structure View where
  log : Occurrence.Log
  links : List Link

def suggest (view : View) (p : Pair) : View :=
  match admit p with
  | none => view
  | some x => if x ∈ view.links then view else {view with links := x :: view.links}

variable {p : Pair} {x : Link}
theorem accepted (h : admit p = some x) : admits p ∧ x = project p := by
  unfold admit at h
  split at h <;> simp_all

theorem sameSource (h : admit p = some x) :
    p.a.scope = p.b.scope ∧ p.a.turn = p.b.turn ∧ p.apart = false := by
  have q := (accepted h).1
  unfold admits localPair at q
  grind

theorem spans (h : admit p = some x) :
    grounded p.a ∧ grounded p.b ∧ p.a.stop ≤ p.b.start := by
  have q := (accepted h).1
  unfold admits localPair at q
  grind

theorem forward (h : admit p = some x) :
    x.src ≠ x.dst ∧ x.recorded = p.a.seq + 1 ∧ p.a.seq < p.b.seq := by
  obtain ⟨q,rfl⟩ := accepted h
  unfold admits localPair at q
  simp only [project]
  grind

theorem requiresOccurrence (h : admit p = some x) :
    p.a.intent = "report" ∧ p.a.happened = true ∧ x.code ∈ p.support := by
  obtain ⟨q,rfl⟩ := accepted h
  unfold admits at q
  simp only [project]
  grind

theorem nonGoal (h : admit p = some x) (n : x.code ≠ "G") :
    p.b.intent = "report" ∧ (x.code ∈ outcomeCodes ∨ x.code ∈ effectCodes) := by
  obtain ⟨q,rfl⟩ := accepted h
  unfold admits meaning at q
  simp only [project] at *
  grind

theorem noVote (h : p.vote = "N") : admit p = none := by
  simp [admit,admits,meaning,h,outcomeCodes,effectCodes]

theorem conflict (h : p.apart = true) : admit p = none := by
  simp [admit,admits,localPair,h]

theorem exclusiveOutcome (h : admit p = some x) (o : x.code ∈ outcomeCodes) :
    p.support.filter (outcomeCodes.contains ·) = [x.code] := by
  obtain ⟨q,rfl⟩ := accepted h
  have m := q.2.2.2.2
  simp [meaning,project,outcomeCodes,effectCodes] at m o ⊢
  grind

theorem exclusiveImpact (h : admit p = some x) (o : x.code ∈ effectCodes) :
    p.support.filter (effectCodes.contains ·) = [x.code] := by
  obtain ⟨q,rfl⟩ := accepted h
  have m := q.2.2.2.2
  simp [meaning,project,outcomeCodes,effectCodes] at m o ⊢
  grind

variable (v : View) (proposal : Pair)
theorem preservesLog : (suggest v proposal).log = v.log := by
  unfold suggest
  split <;> try rfl
  split <;> rfl

theorem noStateChange (known : Nat) (obj field : String) :
    Occurrence.read (suggest v proposal).log known obj field =
    Occurrence.read v.log known obj field := by rw [preservesLog]

theorem retry : suggest (suggest v proposal) proposal = suggest v proposal := by
  unfold suggest
  cases admit proposal <;> simp
  split <;> simp_all

theorem earlier (known : Nat) (t : known < proposal.b.seq) :
    visible (suggest v proposal).links known = visible v.links known := by
  unfold suggest admit
  by_cases ok : admits proposal
  · simp only [ok, if_true]
    split <;> simp [visible,project,Nat.not_le.mpr t]
  · simp [ok]

end Dual

namespace Dual
/-- One occurrence per recorded position, newest first. A repeated phrase is
    a search key only. Hosts enforce the conversation boundary. -/
structure Mention where
  scope : String
  topic : String
  turn : Nat
  happened : Bool

def eligible (now old : Mention) : Prop :=
  now.scope ≠ "" ∧ old.scope = now.scope ∧ now.topic ≠ "" ∧ old.topic = now.topic ∧
  old.happened = true ∧ old.turn < now.turn

instance (now old : Mention) : Decidable (eligible now old) := by
  unfold eligible
  infer_instance

def prior (now : Mention) : List Mention → Option Mention
  | [] => none
  | x :: xs => if eligible now x then some x else prior now xs

variable {now old : Mention} {xs : List Mention}

theorem pastOnly (h : prior now xs = some old) : old ∈ xs ∧ eligible now old := by
  induction xs with
  | nil => simp [prior] at h
  | cons x xs ih =>
    simp only [prior] at h
    split at h
    · cases h
      exact ⟨List.mem_cons_self, by assumption⟩
    · exact ⟨List.mem_cons_of_mem x (ih h).1, (ih h).2⟩

theorem ignoreLater (future : List Mention) (h : ∀ x ∈ future, now.turn ≤ x.turn) :
    prior now (future ++ xs) = prior now xs := by
  induction future with
  | nil => rfl
  | cons x rest ih =>
    have no : ¬ eligible now x := fun e =>
      Nat.not_lt.mpr (h x List.mem_cons_self) e.2.2.2.2.2
    simp only [List.cons_append, prior, no, if_false]
    exact ih (fun y hy => h y (List.mem_cons_of_mem _ hy))

theorem mostRecent (h : prior now xs = some old)
    (order : xs.Pairwise (fun a b => b.turn ≤ a.turn)) :
    ∀ y ∈ xs, eligible now y → y.turn ≤ old.turn := by
  induction xs with
  | nil => simp [prior] at h
  | cons x rest ih =>
    obtain ⟨first,tail⟩ := List.pairwise_cons.mp order
    intro y hy ok
    simp only [prior] at h
    split at h
    · cases h
      rcases List.mem_cons.mp hy with rfl | m
      · exact Nat.le_refl _
      · exact first y m
    · rcases List.mem_cons.mp hy with rfl | m
      · contradiction
      · exact ih h tail y m ok
end Dual

import Lean

namespace Occurrence
open Lean

inductive Intent where
  | report | request | plan | question | conditional | example | uncertain
  deriving DecidableEq, FromJson, ToJson, Repr
inductive Occurs where
  | unknown | denied | happened
  deriving DecidableEq, FromJson, ToJson, Repr
inductive Outcome where
  | unknown | success | failure | mixed
  deriving DecidableEq, FromJson, ToJson, Repr
inductive Impact where
  | unknown | unchanged | changed
  deriving DecidableEq, FromJson, ToJson, Repr

/-- Untrusted linguistic cues. Explicit negation of occurrence refers to the
    action itself. Failure to achieve a goal is a separate cue. -/
structure Cues where
  intent : Intent
  asserted : Bool
  attempted : Bool
  denied : Bool
  success : Bool
  failure : Bool
  mixed : Bool
  unchanged : Bool
  changed : Bool
  deriving FromJson

structure Decision where
  occurrence : Occurs
  outcome : Outcome
  impact : Impact
  deriving DecidableEq, ToJson

def occurrence (p : Cues) : Occurs :=
  if p.intent != .report then .unknown
  else if p.denied then
    if p.attempted || p.asserted then .unknown else .denied
  else if p.asserted || p.attempted then .happened else .unknown

def outcome (p : Cues) : Outcome :=
  match p.success, p.failure, p.mixed with
  | true, false, false => .success
  | false, true, false => .failure
  | false, false, true => .mixed
  | _, _, _ => .unknown

def impact (p : Cues) : Impact :=
  match p.unchanged, p.changed with
  | true, false => .unchanged
  | false, true => .changed
  | _, _ => .unknown

def classify (p : Cues) : Decision :=
  if occurrence p = .happened then ⟨.happened, outcome p, impact p⟩
  else ⟨occurrence p, .unknown, .unknown⟩

structure Change where
  subject : String
  field : String
  value : String
  evidence : String
  deriving FromJson, ToJson, DecidableEq

structure Event where
  source : String
  recorded : Nat
  cues : Cues
  proposed : List Change
  deriving FromJson

/-- Supplied by a trusted host in one isolated registry. -/
structure Permit where
  source : String
  recorded : Nat
  exact : List Change
  deriving FromJson, DecidableEq

def valid (changes : List Change) : Bool :=
  !changes.isEmpty &&
  changes.all (fun x => x.subject != "" && x.field != "" &&
    x.value != "" && x.evidence != "") &&
  decide (changes.map (fun x => (x.subject,x.field))).Nodup

def effects (auth : List Permit) (e : Event) : List Change :=
  if (classify e.cues).impact = .changed ∧ valid e.proposed = true ∧
      (⟨e.source,e.recorded,e.proposed⟩ : Permit) ∈ auth then e.proposed else []

/-- One recording clock per isolated conversation. All accepted source records,
    including non-events, remain available. Only authorized effects project. -/
structure Entry where
  event : Event
  writes : List Change

abbrev Log := List Entry
def clock (log : Log) := (log.head?.map (fun x => x.event.recorded)).getD 0
def post (auth : List Permit) (log : Log) (e : Event) : Log :=
  if clock log < e.recorded ∧ e.source ≠ "" then
    ⟨e,effects auth e⟩ :: log else log

def read : Log → Nat → String → String → Option String
  | [], _, _, _ => none
  | a :: rest, known, obj, field =>
    if a.event.recorded ≤ known then
      ((a.writes.find? (fun x => x.subject == obj && x.field == field)).map Change.value).orElse
        (fun _ => read rest known obj field)
    else read rest known obj field

variable (p : Cues) (auth : List Permit) (log : Log) (e : Event)
theorem nonReport (h : p.intent ≠ .report) :
    classify p = ⟨.unknown,.unknown,.unknown⟩ := by simp [classify,occurrence,h]

theorem happenedIff :
    (classify p).occurrence = .happened ↔
    p.intent = .report ∧ p.denied = false ∧ (p.asserted = true ∨ p.attempted = true) := by
  simp [classify,occurrence]
  grind

theorem noOccurrence (h : (classify p).occurrence ≠ .happened) :
    (classify p).outcome = .unknown ∧ (classify p).impact = .unknown := by
  unfold classify at *
  split <;> simp_all

theorem failedAttempt (h : p.intent = .report) (a : p.attempted = true)
    (d : p.denied = false) (f : p.failure = true) (s : p.success = false)
    (r : p.mixed = false) :
    (classify p).occurrence = .happened ∧ (classify p).outcome = .failure := by
  simp [classify,occurrence,outcome,h,a,d,f,s,r]

theorem conflictingOutcomes (s : p.success = true) (f : p.failure = true) :
    (classify p).outcome = .unknown := by
  unfold classify
  split <;> simp [outcome,s,f]

theorem impactIndependent (s f r : Bool) :
    (classify {p with success := s, failure := f, mixed := r}).impact =
    (classify p).impact := by
  have same : occurrence {p with success := s, failure := f, mixed := r} = occurrence p := rfl
  unfold classify
  rw [same]
  split <;> rfl

theorem unchangedDistinct (h : occurrence p = .happened) (c : p.changed = false) :
    (classify {p with unchanged := true}).impact = .unchanged ∧
    (classify {p with unchanged := false}).impact = .unknown := by
  simp [classify,occurrence,impact,c] at *
  grind

theorem conflictingEffects (h : p.changed = true) (u : p.unchanged = true) :
    (classify p).impact = .unknown := by
  unfold classify
  split <;> simp [impact,h,u]

theorem exactApproval (h : effects auth e ≠ []) :
    (classify e.cues).occurrence = .happened ∧ (classify e.cues).impact = .changed ∧
    valid e.proposed = true ∧ (⟨e.source,e.recorded,e.proposed⟩ : Permit) ∈ auth ∧
    effects auth e = e.proposed := by
  unfold effects at *
  split <;> simp_all
  have hn := noOccurrence e.cues
  grind

theorem unauthorized : effects [] e = [] := by simp [effects]

theorem explicitOnly (h : (classify e.cues).impact ≠ .changed) :
    effects auth e = [] := by simp [effects,h]

theorem atomic (bad : valid e.proposed = false) :
    effects auth e = [] := by simp [effects,bad]

theorem sideEffects (h : (classify e.cues).impact = .changed)
    (ok : valid e.proposed = true)
    (yes : (⟨e.source,e.recorded,e.proposed⟩ : Permit) ∈ auth) :
    effects auth e = e.proposed := by simp [effects,h,ok,yes]

theorem history (fresh : clock log < e.recorded) (source : e.source ≠ "") :
    post auth log e = ⟨e,effects auth e⟩ :: log := by simp [post,fresh,source]

theorem replay : post auth (post auth log e) e = post auth log e := by
  unfold post
  split <;> simp_all [clock]

theorem past (t : Nat) (obj field : String) (h : t ≤ clock log) :
    read (post auth log e) t obj field = read log t obj field := by
  unfold post
  split
  · rename_i fresh
    simp [read,Nat.not_le.mpr (Nat.lt_of_le_of_lt h fresh.1)]
  · rfl

theorem noWrite (t : Nat) (obj field : String) (zero : effects auth e = []) :
    read (post auth log e) t obj field = read log t obj field := by
  unfold post
  split <;> simp [read,zero]

theorem historyOnly (t : Nat) (obj field : String)
    (no : (classify e.cues).occurrence ≠ .happened) :
    read (post auth log e) t obj field = read log t obj field := by
  apply noWrite
  apply explicitOnly
  simp [(noOccurrence e.cues no).2]

end Occurrence

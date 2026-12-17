import Dual

namespace Relations
open Lean Dual

/-- Host evidence, supplied without benchmark questions or answers. -/
structure Candidate where
  pair : Pair
  thenCue : Bool
  reverseCue : Bool
  results : List String
  directCause : Bool
  uncertain : Bool
  deriving FromJson

inductive Kind where
  | co | before | result | cause
  deriving DecidableEq

def name : Kind → String
  | .co => "CO_MORBID"
  | .before => "PRECEDES"
  | .result => "RESULTED_IN"
  | .cause => "CAUSED"

def assertion (c : Candidate) : Prop :=
  c.pair.a.intent = "report" ∧ c.pair.a.happened = true ∧
  c.pair.b.intent = "report" ∧ c.uncertain = false

def requires (c : Candidate) : Kind → Prop
  | .co => True
  | .before => assertion c ∧ c.pair.b.happened = true ∧ c.thenCue = true ∧ c.reverseCue = false
  | .result => assertion c ∧ c.results.length = 1 ∧
      c.results.all (fun x => ["S","F","P","Z"].contains x) = true
  | .cause => assertion c ∧ c.directCause = true ∧ c.reverseCue = false

def allows (c : Candidate) (k : Kind) : Prop :=
  localPair c.pair ∧ requires c k

instance (c : Candidate) (k : Kind) : Decidable (allows c k) := by
  unfold allows
  cases k <;> simp only [requires,assertion] <;> infer_instance

def edges (c : Candidate) : List Kind :=
  [Kind.cause, .co, .before, .result].filter (fun k => decide (allows c k))

variable (c : Candidate) (k : Kind)

theorem exactGate : k ∈ edges c ↔ allows c k := by
  cases k <;> simp [edges]

theorem coIff : .co ∈ edges c ↔ localPair c.pair := by
  simp [exactGate,allows,requires]

theorem grounded (h : k ∈ edges c) : localPair c.pair ∧ .co ∈ edges c := by
  have key := ((exactGate c k).mp h).1
  exact ⟨key,(coIff c).mpr key⟩

theorem noConflict (h : c.pair.apart = true) : edges c = [] := by
  apply List.eq_nil_iff_forall_not_mem.mpr
  intro t mem
  have closed := (grounded c t mem).1
  simp [localPair,h] at closed

theorem sequence (h : .before ∈ edges c) :
    c.pair.a.happened = true ∧ c.pair.b.happened = true ∧
    c.thenCue = true ∧ c.reverseCue = false := by
  simp only [exactGate,allows,requires,assertion] at h
  grind

theorem exclusiveResult (h : .result ∈ edges c) :
    c.results.length = 1 ∧ c.pair.a.happened = true := by
  simp only [exactGate,allows,requires,assertion] at h
  grind

theorem noCausalPromotion (h : c.directCause = false) : .cause ∉ edges c := by
  simp [exactGate,allows,requires,h]

theorem noTemporalPromotion (h : c.thenCue = false) : .before ∉ edges c := by
  simp [exactGate,allows,requires,h]

theorem noOutcomePromotion (h : c.results = []) : .result ∉ edges c := by
  simp [exactGate,allows,requires,h]

theorem causeRequiresAssertion (h : .cause ∈ edges c) :
    assertion c ∧ c.directCause = true ∧ c.reverseCue = false :=
  ((exactGate c .cause).mp h).2

theorem ambiguity (h : c.uncertain = true) (m : k ∈ edges c) : k = .co := by
  cases k <;> simp_all [exactGate,allows,requires,assertion]

theorem noDuplicates : (edges c).Nodup := by
  exact List.Nodup.sublist List.filter_sublist (by decide : [Kind.cause, .co, .before, .result].Nodup)

def publish (v : View) (candidate : Candidate) : View :=
  {v with links := ((edges candidate).map (fun t =>
    {project candidate.pair with code := name t})) ++ v.links}

theorem earlier (v : View) (time : Nat) (h : time < c.pair.b.seq) :
    visible (publish v c).links time = visible v.links time := by
  simp [visible,publish,project,List.filter_map,Nat.not_le.mpr h]

theorem noState (v : View) (cs : List Candidate) (t : Nat) (obj field : String) :
    Occurrence.read (cs.foldl publish v).log t obj field = Occurrence.read v.log t obj field := by
  induction cs generalizing v with
  | nil => rfl
  | cons x xs ih =>
    rw [List.foldl_cons, ih]
    rfl
end Relations

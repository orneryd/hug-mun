import Lean

namespace Lifecycle
open Lean
structure State where
  uid : String
  scope : String
  actor : String
  subject : String
  decision : Nat
  latest : Nat
  slot : String
  actual : String
  cancelled : Bool
  tick : Nat
  deriving FromJson, ToJson, DecidableEq

structure Edit where
  scope : String
  actor : String
  subject : String
  kind : String
  atDay : Nat
  old : String
  value : String
  tick : Nat
  deriving FromJson

structure Case where
  rows : List State
  edit : Edit
  deriving FromJson

def matchesEvent (e : Edit) (s : State) : Bool :=
  e.scope == s.scope && e.actor == s.actor && e.subject == s.subject &&
  (e.old == "" || e.old == s.slot)

def permitted (e : Edit) (s : State) : Bool :=
  !s.cancelled && s.actual == "" && s.tick < e.tick &&
  (e.atDay == 0 || s.latest ≤ e.atDay)

def change (e : Edit) (s : State) : Option State :=
  if permitted e s then
    if e.kind = "cancel" then
      some {s with slot := "", cancelled := true, latest := max s.latest e.atDay, tick := e.tick}
    else if e.kind = "move" ∧ e.value ≠ "" ∧ e.value ≠ s.slot then
      some {s with slot := e.value, latest := max s.latest e.atDay, tick := e.tick}
    else if e.kind = "occur" ∧ e.value ≠ "" then
      some {s with actual := e.value, tick := e.tick}
    else none
  else none

def result (c : Case) : Option State :=
  match c.rows.filter (matchesEvent c.edit) with
  | [s] => change c.edit s
  | _ => none

theorem unique (c : Case) (out : State) (h : result c = some out) :
    ∃ s, c.rows.filter (matchesEvent c.edit) = [s] ∧ s ∈ c.rows ∧
    matchesEvent c.edit s = true ∧ change c.edit s = some out := by
  unfold result at h
  split at h
  · rename_i s eq
    have m : s ∈ c.rows.filter (matchesEvent c.edit) := by simp [eq]
    exact ⟨s,eq,(List.mem_filter.mp m).1,(List.mem_filter.mp m).2,h⟩
  · contradiction

theorem identity (e : Edit) (s : State) (m : matchesEvent e s = true) :
    e.scope = s.scope ∧ e.actor = s.actor ∧ e.subject = s.subject ∧
    (e.old = "" ∨ e.old = s.slot) := by
  simp [matchesEvent] at m
  exact ⟨m.1.1.1,m.1.1.2,m.1.2,m.2⟩

theorem chronological (e : Edit) (s out : State) (h : change e s = some out) :
    s.cancelled = false ∧ s.actual = "" ∧ s.tick < e.tick ∧
    (e.atDay = 0 ∨ s.latest ≤ e.atDay) := by
  unfold change at h
  split at h
  · rename_i ok
    simp [permitted] at ok
    exact ⟨ok.1.1.1,ok.1.1.2,ok.1.2,ok.2⟩
  · contradiction

theorem immutable (e : Edit) (s out : State) (h : change e s = some out) :
    out.uid = s.uid ∧ out.decision = s.decision ∧ out.subject = s.subject ∧
    out.actor = s.actor ∧ out.scope = s.scope ∧ out.tick = e.tick := by
  unfold change at h
  split at h <;> try contradiction
  split at h
  · cases h; simp
  split at h
  · cases h; simp
  split at h
  · cases h; simp
  contradiction

theorem cancel (e : Edit) (s out : State) (k : e.kind = "cancel")
    (h : change e s = some out) :
    out.cancelled = true ∧ out.slot = "" ∧ out.actual = s.actual := by
  unfold change at h
  split at h
  · cases h
    simp
  · contradiction

theorem reschedule (e : Edit) (s out : State) (k : e.kind = "move")
    (h : change e s = some out) :
    out.slot = e.value ∧ out.slot ≠ s.slot ∧ out.actual = s.actual := by
  simp [change,k] at h
  obtain ⟨_,⟨_,ne⟩,rfl⟩ := h
  simp [ne]

theorem actual (e : Edit) (s out : State) (k : e.kind = "occur")
    (h : change e s = some out) :
    out.actual = e.value ∧ out.slot = s.slot ∧ out.latest = s.latest := by
  simp [change,k] at h
  obtain ⟨_,_,rfl⟩ := h
  simp

def visible (cut : Nat) (log : List State) := log.filter fun s => s.tick ≤ cut

theorem history (cut : Nat) (log : List State) (s : State) (h : cut < s.tick) :
    visible cut (log ++ [s]) = visible cut log := by
  simp [visible,List.filter_append,Nat.not_le.mpr h]

structure Link where
  candidates : List String
  target : String
  scopeOK : Bool
  roleOK : Bool
  explicit : Bool
  deriving FromJson

def verify (l : Link) : Option String :=
  if l.scopeOK && l.roleOK && l.explicit && l.target != "" &&
      (l.candidates.filter (· == l.target)).length == 1 then some l.target else none

theorem evidence (l : Link) (id : String) (h : verify l = some id) :
    id = l.target ∧ l.scopeOK = true ∧ l.roleOK = true ∧ l.explicit = true ∧
    id ≠ "" ∧ (l.candidates.filter (· == id)).length = 1 := by
  simp [verify] at h
  obtain ⟨⟨⟨⟨⟨s,r⟩,e⟩,nonempty⟩,one⟩,rfl⟩ := h
  exact ⟨rfl,s,r,e,nonempty,one⟩

theorem candidateOnly (l : Link) (h : l.explicit = false) : verify l = none := by
  simp [verify,h]

def assign (p : Option String × Option String) (person : Bool) (l : Link) :=
  match verify l with
  | none => p
  | some x => if person then (some x,p.2) else (p.1,some x)

theorem separate (p : Option String × Option String) (l : Link) :
    (assign p true l).2 = p.2 ∧ (assign p false l).1 = p.1 := by
  unfold assign
  cases verify l <;> simp

def propose (localEvidence disputed : Bool) : List String → Option String
  | [x] => if localEvidence && !disputed && x != "" then some x else none
  | _ => none

theorem provisional (localEvidence disputed : Bool) (xs : List String) (x : String)
    (h : propose localEvidence disputed xs = some x) :
    localEvidence = true ∧ disputed = false ∧ xs = [x] ∧ x ≠ "" := by
  match xs with
  | [] => contradiction
  | [y] =>
    simp [propose] at h
    obtain ⟨⟨⟨ok,no⟩,valid⟩,rfl⟩ := h
    exact ⟨ok,no,rfl,valid⟩
  | _ :: _ :: _ => contradiction

theorem noNewWitness (roots : List String) (x : String) (h : x ∈ roots) (y : String) :
    y ∈ (x :: roots) ↔ y ∈ roots := by
  simp only [List.mem_cons]
  exact ⟨fun h' => h'.elim (fun e => e.symm ▸ h) id,Or.inr⟩

end Lifecycle

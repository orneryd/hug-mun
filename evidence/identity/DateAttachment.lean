import Lean
open Lean
namespace DateAttachment

structure Mention where
  uid : Nat
  scope : String
  turn : Nat
  visible : Bool
  kind : String
  action : String
  year : Nat
  month : Nat
  day : Nat
  deriving FromJson

structure Request where
  scope : String
  ranked : List Nat
  offered : List Nat
  structured : Bool
  deriving FromJson

structure Case where
  q : Request
  m : Mention
  rival : Nat
  deriving FromJson

def eligible (m : Mention) : Prop :=
  m.action ≠ "" ∧ (m.kind = "O" ∨ m.kind = "P" ∨ m.kind = "D")

instance (m : Mention) : Decidable (eligible m) := by
  unfold eligible
  infer_instance

def valid (q : Request) (m : Mention) : Prop :=
  m.uid ≠ 0 ∧ m.scope = q.scope ∧ m.visible = true ∧ m.turn ∈ q.ranked ∧
  m.uid ∈ q.offered ∧ (q.structured = true → eligible m)

instance (q : Request) (m : Mention) : Decidable (valid q m) := by
  unfold valid
  infer_instance

def candidate (q : Request) (m : Mention) := if valid q m then m.uid else 0

def keep (q : Request) (m : Mention) (rival : Nat) :=
  if candidate q m = rival then 0 else candidate q m

def role (q : Request) (m : Mention) (rival : Nat) :=
  if keep q m rival = 0 then "" else if q.structured then m.kind else "lead"

def dateAt (q : Request) (m : Mention) (rival : Nat) :=
  if keep q m rival = 0 then [] else [m.year, m.month, m.day]

theorem grounded (q : Request) (m : Mention) (r : Nat) (h : keep q m r ≠ 0) :
    valid q m ∧ keep q m r = m.uid ∧ m.uid ≠ r := by
  by_cases ok : valid q m
  · by_cases eq : m.uid = r
    · simp [keep,candidate,ok,eq] at h
    · exact ⟨ok,by simp [keep,candidate,ok,eq],eq⟩
  · simp [keep,candidate,ok] at h

theorem inPool (q : Request) (m : Mention) (r : Nat) (h : keep q m r ≠ 0) :
    m.scope = q.scope ∧ m.visible = true ∧ m.turn ∈ q.ranked ∧ m.uid ∈ q.offered := by
  have p := (grounded q m r h).1.2
  exact ⟨p.1,p.2.1,p.2.2.1,p.2.2.2.1⟩

theorem distinct (a b : Request) (x y : Mention)
    (h : keep a x (candidate b y) ≠ 0) (k : keep b y (candidate a x) ≠ 0) :
    x.uid ≠ y.uid := by
  have t := (grounded a x _ h).2.2
  simpa [candidate,(grounded b y _ k).1] using t

theorem duplicate (q : Request) (m : Mention) : keep q m (candidate q m) = 0 := by
  simp [keep]

theorem supported (q : Request) (m : Mention) (r : Nat) (s : q.structured = true)
    (h : keep q m r ≠ 0) : eligible m := by
  exact (grounded q m r h).1.2.2.2.2.2 s

theorem occurrence (q : Request) (m : Mention) (r : Nat) (h : role q m r = "O") :
    q.structured = true ∧ m.kind = "O" ∧ m.action ≠ "" := by
  by_cases z : keep q m r = 0
  · simp [role,z] at h
  · by_cases s : q.structured = true
    · exact ⟨s, by simpa [role,z,s] using h, (supported q m r s z).1⟩
    · simp [role,z,s] at h

theorem expected (q : Request) (m : Mention) (r : Nat)
    (s : m.kind = "P" ∨ m.kind = "D") : role q m r ≠ "O" := by
  intro h
  rw [(occurrence q m r h).2.1] at s
  simp at s

theorem literal (q : Request) (m : Mention) (r : Nat) (h : keep q m r ≠ 0) :
    dateAt q m r = [m.year,m.month,m.day] := by
  simp [dateAt,h]

theorem unknownYear (q : Request) (m : Mention) (r : Nat) (y : m.year = 0) :
    dateAt q m r = [] ∨ dateAt q m r = [0,m.month,m.day] := by
  by_cases z : keep q m r = 0 <;> simp [dateAt,z,y]

end DateAttachment

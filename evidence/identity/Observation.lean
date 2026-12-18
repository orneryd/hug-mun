import Grounded
namespace Observation
open Lean Grounded

structure Input where
  scope : String
  entity : String
  turn : Nat
  day : Nat
  days : Nat
  role : String
  convention : String
  supported : Bool
  history : List Fact
  deriving FromJson

def stop (a : Input) := a.day + if a.convention = "inclusive" then 1 else 0
def start (a : Input) := stop a - a.days

def conflict (a : Input) (f : Fact) : Prop :=
  f.scope = a.scope ∧ f.entity = a.entity ∧ 0 < f.turn ∧ f.turn < a.turn ∧
  ((0 < f.stop ∧ start a < f.stop ∧ f.day < stop a) ∨
   (f.stop = 0 ∧ ((f.boundary = "start" ∧ start a ≠ f.day) ∨
    (f.boundary = "stop" ∧ stop a ≠ f.day))))

instance (a : Input) (f : Fact) : Decidable (conflict a f) := by
  unfold conflict
  infer_instance

def allowed (a : Input) : Prop :=
  a.role = "E" ∧ a.supported = true ∧
  (a.convention = "inclusive" ∨ a.convention = "exclusive") ∧
  a.scope ≠ "" ∧ a.entity ≠ "" ∧ 0 < a.turn ∧ 0 < a.day ∧
  0 < a.days ∧ a.days < stop a ∧ stop a ≤ 3652059 ∧
  ∀ f ∈ a.history, ¬ conflict a f

instance (a : Input) : Decidable (allowed a) := by unfold allowed; infer_instance

def inferRange (a : Input) : Option (Nat × Nat) :=
  if allowed a then some (start a, stop a) else none

theorem gate (a : Input) (x y : Nat) : inferRange a = some (x,y) ↔
    allowed a ∧ start a = x ∧ stop a = y := by
  unfold inferRange
  split <;> simp_all

theorem observationAlone (a : Input) (h : a.role ≠ "E") : inferRange a = none := by
  simp [inferRange, allowed, h]

theorem noSource (a : Input) (h : a.supported = false) : inferRange a = none := by
  simp [inferRange, allowed, h]

theorem ambiguousCounting (a : Input) (i : a.convention ≠ "inclusive")
    (e : a.convention ≠ "exclusive") : inferRange a = none := by
  simp [inferRange, allowed, i, e]

theorem arithmetic (a : Input) (x y : Nat) (h : inferRange a = some (x,y)) :
    0 < x ∧ x < y ∧ y ≤ 3652059 ∧ x + a.days = y := by
  obtain ⟨⟨_,_,_,_,_,_,_,p,q,r,_⟩,sx,sy⟩ := (gate a x y).mp h
  unfold start at sx
  omega

theorem includesFinal (a : Input) (x y : Nat) (h : inferRange a = some (x,y))
    (c : a.convention = "inclusive") : x ≤ a.day ∧ y = a.day + 1 := by
  have e := ((gate a x y).mp h).2.2
  have b := arithmetic a x y h
  simp [stop,c] at e
  omega

theorem excludesFinal (a : Input) (x y : Nat) (h : inferRange a = some (x,y))
    (c : a.convention = "exclusive") : y = a.day := by
  simpa [stop,c] using ((gate a x y).mp h).2.2.symm

theorem consistent (a : Input) (x y : Nat) (h : inferRange a = some (x,y)) :
    ∀ f ∈ a.history, ¬ conflict a f := by
  obtain ⟨⟨_,_,_,_,_,_,_,_,_,_,ok⟩,_⟩ := (gate a x y).mp h
  exact ok

theorem disjoint (a : Input) (x y : Nat) (h : inferRange a = some (x,y))
    (f : Fact) (m : f ∈ a.history) (s : f.scope = a.scope) (e : f.entity = a.entity)
    (k : 0 < f.turn) (t : f.turn < a.turn) (p : 0 < f.stop) : f.stop ≤ x ∨ y ≤ f.day := by
  obtain ⟨_,sx,sy⟩ := (gate a x y).mp h
  apply Classical.byContradiction
  intro bad
  exact consistent a x y h f m ⟨s,e,k,t,Or.inl ⟨p,by omega,by omega⟩⟩

end Observation

import Clocks

namespace Roles
open Lean Clocks

structure Evidence where
  label : String
  bound : Bool
  near : Bool
  foreign : Bool
  onset : Bool
  correction : Bool
  deriving FromJson

inductive Route where
  | reject | occurrence | start | revision
  deriving DecidableEq

def route (e : Evidence) (starts guarded : Bool) : Route :=
  if !e.bound || (guarded && (!e.near || e.foreign)) then .reject
  else if e.correction then
    if e.label == "C" then .revision else .reject
  else if e.label == "O" && (!guarded || !e.onset) then .occurrence
  else if e.label == "S" && starts && (!guarded || e.onset) then .start
  else .reject

def field : Route → String
  | .reject => ""
  | .start => "start"
  | _ => "occurrence"

def accepts (r : Route) (a : Claim) (xs : List Claim) : Bool :=
  r != .reject && a.field == field r &&
  a.correction == decide (r = .revision) && admit a xs

theorem sourceRequired {e : Evidence} {s g : Bool}
    (h : route e s g ≠ .reject) : e.bound := by
  unfold route at h
  split at h <;> simp_all

theorem guardedEvidence {e : Evidence} {s : Bool}
    (h : route e s true ≠ .reject) : e.near ∧ e.foreign = false := by
  unfold route at h
  split at h <;> simp_all

theorem excludesOtherDates {e : Evidence} (s g : Bool)
    (o : e.label ≠ "O") (b : e.label ≠ "S") (c : e.label ≠ "C") :
    route e s g = .reject := by
  simp [route,o,b,c]

theorem occurrenceOnly {e : Evidence} {s g : Bool}
    (h : route e s g = .occurrence) :
    e.label = "O" ∧ e.correction = false ∧ (g = true → e.onset = false) := by
  unfold route at h
  split at h <;> simp_all <;> grind

theorem startOnly {e : Evidence} {s g : Bool} (h : route e s g = .start) :
    e.label = "S" ∧ s ∧ e.correction = false ∧ (g = true → e.onset = true) := by
  unfold route at h
  split at h <;> simp_all <;> grind

theorem revisionOnly {e : Evidence} {s g : Bool}
    (h : route e s g = .revision) : e.correction ∧ e.label = "C" := by
  unfold route at h
  split at h <;> simp_all <;> grind

theorem roleSeparation {a b : Claim} {xs ys : List Claim}
    (h : accepts .start a xs) (k : accepts .occurrence b ys) :
    track a b = false := by
  simp [accepts,field] at h k
  simp [track,h.1.1,k.1.1]

theorem gateRequired {a : Claim} {xs : List Claim} {r : Route}
    (h : accepts r a xs) : admit a xs := by
  simp only [accepts,Bool.and_eq_true] at h
  exact h.2

theorem noUnbackedRevision {a : Claim} {xs : List Claim}
    (h : accepts .revision a xs) :
    ∃ b ∈ xs, replaces a b ∧ ∀ c ∈ xs, slot a c → c.turn ≤ b.turn := by
  have ad := gateRequired h
  cases ex : xs.any (slot a) with
  | false =>
    have no := (noOrphan ad ex).1
    simp [accepts,no] at h
  | true =>
    obtain ⟨b,m,s⟩ := List.any_eq_true.mp ex
    exact currentOnly ad m s

theorem noAccidentalRevision {r : Route} {a : Claim} {xs : List Claim}
    (h : accepts r a xs) (k : r ≠ .revision) : a.revises = "" := by
  have ad := gateRequired h
  have no : a.correction = false := by
    simp [accepts,k] at h
    exact h.1.2
  cases ex : xs.any (slot a) with
  | false => exact (noOrphan ad ex).2
  | true =>
    obtain ⟨b,m,s⟩ := List.any_eq_true.mp ex
    obtain ⟨c,_,v,_⟩ := currentOnly ad m s
    simp [replaces,no] at v

structure Request where
  evidence : Evidence
  starts : Bool
  guarded : Bool
  item : Claim
  history : List Claim
  deriving FromJson

def decideRole (q : Request) :=
  let r := route q.evidence q.starts q.guarded
  (field r, accepts r q.item q.history)
end Roles

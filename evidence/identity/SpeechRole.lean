import Lean
open Lean
namespace SpeechRole

structure Fields where
  kind : Nat
  question : Bool
  uncertain : Bool
  denied : Bool
  intent : Bool
  deadline : Bool
  qualified : Bool
  «local» : Bool
  year : Nat
  actor : Nat
  action : Nat
  deriving FromJson

def safe (x : Fields) := x.local && !x.question && !x.uncertain && !x.denied
def actual (x : Fields) :=
  decide (1 ≤ x.kind ∧ x.kind ≤ 3 ∧ 0 < x.action) &&
  !x.intent && !x.deadline && !x.qualified
def promote (x : Fields) : Nat :=
  if !safe x then 0
  else if x.kind = 5 ∧ x.deadline then 5
  else if x.kind = 4 ∧ x.intent ∧ !x.qualified ∧ !x.deadline then 4
  else if actual x then x.kind else 0

-- Zero means unknown, including when the role itself survived.
def complete (x : Fields) := decide (0 < x.year ∧ 0 < promote x)
def output (x : Fields) := [promote x, x.year, x.actor, x.action, (complete x).toNat]

theorem grounded (x : Fields) (h : promote x ≠ 0) :
    x.local = true ∧ x.question = false ∧ x.uncertain = false ∧ x.denied = false := by
  cases e : safe x with
  | false => simp [promote,e] at h
  | true => simpa [safe,and_assoc] using e

theorem observed (x : Fields) (a : 1 ≤ promote x) (b : promote x ≤ 3) :
    x.intent = false ∧ x.deadline = false ∧ x.qualified = false ∧ 0 < x.action := by
  have h : actual x = true := by
    unfold promote at a b
    split at a <;> split at b <;> grind
  simp [actual] at h
  exact ⟨h.1.1.2,h.1.2,h.2,h.1.1.1.2.2⟩

theorem noQuestion (x : Fields) (h : x.question = true) : promote x = 0 := by
  simp [promote, safe,h]

theorem noInventedYear (x : Fields) (h : x.year = 0) : complete x = false := by
  simp [complete,h]

theorem yearIndependent (x : Fields) (n : Nat) :
    promote {x with year := n} = promote x := rfl

theorem actorIndependent (x : Fields) (n : Nat) :
    promote {x with actor := n} = promote x := rfl

theorem uncertaintyPreservesFields (x : Fields) :
    output {x with uncertain := true} = [0,x.year,x.actor,x.action,0] := by
  simp [output,complete,promote,safe]

-- Exploratory second policy. Both tests operate on the same underlying report.
def agree (x : Fields) (vote : Bool) :=
  if promote x ≤ 3 ∧ !vote then 0 else promote x

theorem requiresAgreement (x : Fields) (v : Bool) (lo : 0 < agree x v)
    (hi : agree x v ≤ 3) : v = true ∧ agree x v = promote x := by
  unfold agree at *
  split at lo <;> grind

theorem cannotAdd (x : Fields) (v : Bool) (h : agree x v ≠ 0) :
    agree x v = promote x := by
  unfold agree at *
  split <;> simp_all

end SpeechRole

import Lean
namespace EpochGate
open Lean

structure Span where
  scope : String
  turn : Nat
  day : Nat
  amount : Nat
  factor : Nat
  role : String
  clean : Bool
  same : Bool
  direct : Bool
  ended : Bool
  immediate : Bool
  deriving FromJson

def length (s : Span) := s.amount * s.factor

def anchored (s : Span) : Prop :=
  (s.role = "S" ∧ s.direct = true) ∨
  (s.role = "H" ∧ s.ended = true ∧ s.immediate = true)

def allowed (s : Span) : Prop :=
  s.scope ≠ "" ∧ 0 < s.turn ∧ 0 < s.day ∧ s.clean = true ∧ s.same = true ∧
  0 < s.amount ∧ s.amount ≤ 999 ∧ (s.factor = 1 ∨ s.factor = 7) ∧
  s.day + length s ≤ 3652059 ∧ anchored s

instance (s : Span) : Decidable (allowed s) := by unfold allowed anchored; infer_instance

def finish (s : Span) : Option Nat :=
  if allowed s then some (s.day + length s) else none

theorem admission (s : Span) (e : Nat) (h : finish s = some e) :
    allowed s ∧ s.day + length s = e := by
  unfold finish at h
  split at h <;> simp_all

theorem handoff (s : Span) (e : Nat) (h : finish s = some e) (r : s.role = "H") :
    s.same = true ∧ s.ended = true ∧ s.immediate = true := by
  obtain ⟨_,_,_,_,same,_,_,_,_,a⟩ := (admission s e h).1
  simp [anchored, r] at a
  exact ⟨same,a⟩

theorem noPlan (s : Span) (r : s.role = "P") : finish s = none := by
  simp [finish, allowed, anchored, r]

theorem noImplicitTransfer (s : Span) (r : s.role = "H") (gap : s.immediate = false) :
    finish s = none := by simp [finish, allowed, anchored, r, gap]

theorem noWrongSubject (s : Span) (bad : s.same = false) :
    finish s = none := by simp [finish, allowed, bad]

theorem nonEmpty (s : Span) (e : Nat) (h : finish s = some e) :
    s.day < e ∧ e ≤ 3652059 := by
  obtain ⟨⟨_,_,_,_,_,pos,_,units,bound,_⟩,eq⟩ := admission s e h
  unfold length at bound eq
  rcases units with u | u <;> rw [u] at bound eq <;> omega

theorem twoWeeks (s : Span) (e : Nat) (h : finish s = some e)
    (amt : s.amount = 2) (week : s.factor = 7) : e = s.day + 14 := by
  simpa [length, amt, week] using (admission s e h).2.symm

theorem halfOpen (prior first stop t : Nat) (a : prior ≤ t ∧ t < first)
    (b : first ≤ t ∧ t < stop) : False := by omega

theorem durationAlone (d : Nat) (positive : 0 < d) :
    ∃ a b : Nat, a ≠ b ∧ a < a+d ∧ b < b+d ∧ (a+d)-a = (b+d)-b := by
  exact ⟨1, 2, by omega, by omega, by omega, by omega⟩

structure Point where
  scope : String
  turn : Nat
  day : Nat
  score : Nat
  runner : Nat
  eligible : Bool
  deriving FromJson

structure Pair where
  lhs : Point
  rhs : Point
  deriving FromJson

def supported (a : Point) : Prop :=
  a.scope ≠ "" ∧ a.turn > 0 ∧ a.day > 0 ∧ a.day ≤ 3652059 ∧
  a.score ≥ 2 ∧ a.runner < a.score ∧ a.eligible = true

def ready (p : Pair) : Prop :=
  supported p.lhs ∧ supported p.rhs ∧ p.lhs.scope = p.rhs.scope ∧
  p.lhs.turn ≠ p.rhs.turn ∧ p.lhs.day ≤ p.rhs.day

instance (p : Pair) : Decidable (ready p) := by unfold ready supported; infer_instance

def elapsed (p : Pair) : Option Nat :=
  if ready p then some (p.rhs.day - p.lhs.day) else none

theorem backed (p : Pair) (n : Nat) (h : elapsed p = some n) :
    ready p ∧ p.rhs.day - p.lhs.day = n := by
  unfold elapsed at h
  split at h <;> simp_all

theorem reconstruct (p : Pair) (n : Nat) (h : elapsed p = some n) :
    p.lhs.day + n = p.rhs.day := by
  obtain ⟨⟨_,_,_,_,order⟩,eq⟩ := backed p n h
  omega

theorem noTiedEnd (p : Pair) (tie : p.rhs.score = p.rhs.runner) :
    elapsed p = none := by simp [elapsed, ready, supported, tie]

theorem noCrossScope (p : Pair) (diff : p.lhs.scope ≠ p.rhs.scope) :
    elapsed p = none := by simp [elapsed, ready, diff]

theorem noReversal (p : Pair) (rev : p.rhs.day < p.lhs.day) :
    elapsed p = none := by simp [elapsed, ready, Nat.not_le.mpr rev]

end EpochGate

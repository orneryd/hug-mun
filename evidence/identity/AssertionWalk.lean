import Endpoints

namespace AssertionWalk
open Endpoints

structure Point where
  key : String
  pos : Nat
  deriving Lean.FromJson, DecidableEq

structure Link where
  scope : String
  src : Point
  dst : Point
  days : Nat
  supported : Bool
  deriving Lean.FromJson

structure Trial where
  a : End
  b : End
  loA : Nat
  hiA : Nat
  loB : Nat
  hiB : Nat
  start : Point
  stop : Point
  across : Bool
  path : List Link
  deriving Lean.FromJson

def disjoint (t : Trial) : Bool := decide (
  t.loA < t.hiA ∧ t.loB < t.hiB ∧
  (t.a.turn ≠ t.b.turn ∨ (¬t.across ∧ (t.hiA ≤ t.loB ∨ t.hiB ≤ t.loA))))

def walk (s : String) (p q : Point) : List Link → Bool
  | [] => decide (p = q)
  | x :: xs => decide (x.supported ∧ x.scope = s ∧ x.src = p ∧
      0 < x.days ∧ p.pos + x.days = x.dst.pos ∧ walk s x.dst q xs)

def valid (t : Trial) : Bool := decide (
  accepts t.a ∧ accepts t.b ∧ t.a.occurred ∧ t.b.occurred ∧
  t.a.scope = t.b.scope ∧ disjoint t ∧ t.start.key ≠ t.stop.key ∧
  t.start.pos < t.stop.pos ∧
  ((t.a.ordinal = 0 ∧ t.b.ordinal = 0) ∨
   (0 < t.a.ordinal ∧ t.a.ordinal = t.start.pos ∧ t.b.ordinal = t.stop.pos)) ∧
  walk t.a.scope t.start t.stop t.path)

def answer (t : Trial) : Option Nat :=
  if valid t then some (t.stop.pos - t.start.pos) else none

theorem acceptedOccurrences (t : Trial) (ok : valid t) :
    accepts t.a ∧ accepts t.b ∧ t.a.occurred ∧ t.b.occurred ∧ t.a.scope = t.b.scope := by
  simp only [valid, decide_eq_true_eq] at ok
  exact ⟨ok.1, ok.2.1, ok.2.2.1, ok.2.2.2.1, ok.2.2.2.2.1⟩

theorem planVeto (t : Trial) (h : ¬t.a.occurred ∨ ¬t.b.occurred) : answer t = none := by
  have no : ¬valid t := by
    intro yes
    have p := acceptedOccurrences t yes
    exact h.elim (fun x => x p.2.2.1) (fun x => x p.2.2.2.1)
  simp [answer, no]

theorem sameTurn (t : Trial) (ok : valid t) (same : t.a.turn = t.b.turn) :
    ¬t.across ∧ (t.hiA ≤ t.loB ∨ t.hiB ≤ t.loA) := by
  simp only [valid, disjoint, decide_eq_true_eq] at ok
  exact ok.2.2.2.2.2.1.2.2.resolve_left (fun no => no same)

theorem separate (t : Trial) (ok : valid t) : t.start.key ≠ t.stop.key := by
  simp only [valid, decide_eq_true_eq] at ok
  exact ok.2.2.2.2.2.2.1

theorem noInventedYear (t : Trial) (ok : valid t) (h : t.a.ordinal = 0) :
    t.b.ordinal = 0 := by
  simp only [valid, decide_eq_true_eq] at ok
  rcases ok.2.2.2.2.2.2.2.2.1 with pair | full
  · exact pair.2
  · have := full.1
    omega

theorem step (s : String) (p q : Point) (x : Link) (xs : List Link)
    (h : walk s p q (x :: xs)) :
    x.supported ∧ x.scope = s ∧ x.src = p ∧ 0 < x.days ∧
    p.pos + x.days = x.dst.pos ∧ walk s x.dst q xs := by
  simpa only [walk, decide_eq_true_eq] using h

def distance (xs : List Link) := (xs.map fun x => x.days).sum

theorem sum (s : String) (p q : Point) (xs : List Link) (h : walk s p q xs) :
    p.pos + distance xs = q.pos := by
  induction xs generalizing p with
  | nil =>
    simp only [walk, decide_eq_true_eq] at h
    simp [h, distance]
  | cons x xs ih =>
    obtain ⟨_, _, _, _, add, rest⟩ := step s p q x xs h
    have next := ih x.dst rest
    have e : distance (x :: xs) = x.days + distance xs := by simp [distance]
    omega

theorem correct (t : Trial) (n : Nat) (h : answer t = some n) :
    n = distance t.path ∧ 0 < n := by
  unfold answer at h
  split at h
  · rename_i ok
    simp only [valid, decide_eq_true_eq] at ok
    have inc := ok.2.2.2.2.2.2.2.1
    have eq := sum _ _ _ _ ok.2.2.2.2.2.2.2.2.2
    injection h
    omega
  · contradiction

-- Only candidate counts after source, adjacency and role filtering enter this rule.
def attach (events dates : Nat) : Bool := decide (events = 1 ∧ dates = 1)

theorem uniqueAttachment (a b : Nat) (h : attach a b) : a = 1 ∧ b = 1 := by
  simpa only [attach, decide_eq_true_eq] using h

def shift (clock : Option Nat) (offset amount : Nat) (weeks : Bool) :=
  let d := if weeks then amount * 7 else amount
  (clock.map (· + d), offset + d)

theorem relativeOnly (n offset : Nat) (weeks : Bool) :
    (shift none offset n weeks).1 = none := by rfl

theorem fortnightThenDay (clock : Option Nat) :
    let y := shift clock 0 2 true
    shift y.1 y.2 1 false = (clock.map (· + 15), 15) := by
  cases clock <;> rfl

-- A secondary challenge needs at least one individually eligible assertion.
def challenged : List End → Bool
  | [] => false
  | e :: more => accepts e || challenged more

theorem weakTie (a b : End) (ha : a.hits * 2 < a.wanted)
    (hb : b.hits * 2 < b.wanted) : challenged [a,b] = false := by
  have fail (x : End) (h : x.hits * 2 < x.wanted) : accepts x = false := by
    apply Bool.eq_false_iff.mpr
    intro ok
    simp only [accepts, decide_eq_true_eq] at ok
    exact Nat.not_le_of_lt h ok.2.2.2.1
  simp [challenged, fail a ha, fail b hb]

end AssertionWalk

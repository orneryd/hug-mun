import Lean

namespace Referents
open Lean

structure Choice where
  targets : List String
  blocked : Bool
  deriving FromJson

def choose (c : Choice) : Option String :=
  match c.targets with
  | [x] => if c.blocked || x == "" then none else some x
  | _ => none

theorem missing (b : Bool) : choose ⟨[], b⟩ = none := rfl

theorem competing (b : Bool) (x y : String) (xs : List String) :
    choose ⟨x :: y :: xs,b⟩ = none := rfl

theorem blocked (xs : List String) : choose ⟨xs,true⟩ = none := by
  cases xs with
  | nil => rfl
  | cons x xs => cases xs <;> rfl

theorem singleton (x : String) (h : x ≠ "") :
    choose ⟨[x],false⟩ = some x := by simp [choose, h]

structure Version where
  tick : Nat
  value : String
  deriving FromJson, DecidableEq

abbrev History := List Version

def asOf (log : History) (n : Nat) : Option String :=
  match log with
  | [] => none
  | v :: rest => if v.tick ≤ n then some v.value else asOf rest n

structure Edit where
  tick : Nat
  old : String
  fresh : String
  nTargets : Nat
  sameScope : Bool
  typed : Bool
  deriving FromJson

def allowed (log : History) (e : Edit) : Bool :=
  match log with
  | [] => false
  | v :: _ => decide (e.sameScope ∧ e.typed ∧ e.nTargets = 1 ∧
     v.tick < e.tick ∧ v.value = e.old ∧ e.fresh ≠ "" ∧ e.old ≠ e.fresh)

def revise (log : History) (e : Edit) : History :=
  if allowed log e then ⟨e.tick,e.fresh⟩ :: log else log

theorem noGuesses (e : Edit) : revise [] e = [] := rfl

theorem requiresWitness (v : Version) (rest : History) (e : Edit)
    (ok : allowed (v :: rest) e) :
    e.sameScope ∧ e.typed ∧ e.nTargets = 1 ∧ v.tick < e.tick ∧ v.value = e.old := by
  simp only [allowed, decide_eq_true_eq] at ok
  exact ⟨ok.1,ok.2.1,ok.2.2.1,ok.2.2.2.1,ok.2.2.2.2.1⟩

theorem refused (log : History) (e : Edit) (h : ¬allowed log e) :
    revise log e = log := by simp [revise,h]

theorem retained (log : History) (e : Edit) (ok : allowed log e) :
    (revise log e).tail = log := by simp [revise,ok]

theorem prior (log : History) (e : Edit) (n : Nat) (h : n < e.tick) :
    asOf (revise log e) n = asOf log n := by
  unfold revise
  split
  · simp [asOf, Nat.not_le_of_lt h]
  · rfl

theorem current (log : History) (e : Edit) (n : Nat) (h : e.tick ≤ n)
    (ok : allowed log e) : asOf (revise log e) n = some e.fresh := by
  simp [revise, ok, asOf,h]

theorem afterMany (log : History) (es : List Edit) (n : Nat)
    (later : ∀ e ∈ es, n < e.tick) :
    asOf (es.foldl revise log) n = asOf log n := by
  induction es generalizing log with
  | nil => rfl
  | cons e es ih =>
    change asOf (es.foldl revise (revise log e)) n = _
    rw [ih _ (fun x h => later x (List.mem_cons_of_mem e h)), prior log e n (later e (by simp))]

-- Source identifiers are local to a conversation. A rejected event has no effect edge.
structure Effect where
  record : String
  previous : Nat
  recorded : Nat
  deriving DecidableEq

def effect (key : String) (log : History) (e : Edit) : Option Effect :=
  match log with
  | [] => none
  | v :: vs => if allowed (v :: vs) e then some ⟨key, v.tick, e.tick⟩ else none

theorem noFalseLink (key : String) (log : History) (e : Edit)
    (h : ¬allowed log e) : effect key log e = none := by
  cases log with
  | nil => rfl
  | cons v vs => simp [effect,h]

theorem linked (key : String) (v : Version) (vs : History) (e : Edit)
    (h : allowed (v :: vs) e) :
    effect key (v :: vs) e = some ⟨key, v.tick, e.tick⟩ ∧ v.tick < e.tick ∧
    asOf (revise (v :: vs) e) v.tick = some e.old ∧
    asOf (revise (v :: vs) e) e.tick = some e.fresh := by
  obtain ⟨_,_,_,lt,eq⟩ := requiresWitness v vs e h
  refine ⟨by simp [effect,h],lt,?_,current _ _ _ (Nat.le_refl _) h⟩
  rw [prior _ _ _ lt]
  simp [asOf,eq]

end Referents

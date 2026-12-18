import Lean
namespace Compound
open Lean

structure Subject where
  names : List String
  lo : Nat
  hi : Nat
  deriving FromJson, ToJson, DecidableEq

structure Clause where
  source : String
  seq : Nat
  lo : Nat
  hi : Nat
  actor : Option Subject
  verb : String
  day : Nat
  allowed : Bool
  deriving FromJson, DecidableEq

structure Input where
  item : Clause
  prev : Option Clause
  inheritActor : Bool
  sequence : Bool
  deriving FromJson

def adjacent (a b : Clause) : Bool :=
  a.source == b.source && a.seq + 1 == b.seq && decide (a.hi ≤ b.lo)

def subject (i : Input) : Option Subject :=
  match i.item.actor with
  | some a => some a
  | none => do
    let p ← i.prev
    if i.inheritActor && adjacent p i.item then p.actor else none

def emit (i : Input) : Option Clause := do
  let a ← subject i
  let x := i.item
  if x.allowed && x.verb != "" && !a.names.isEmpty &&
      decide (a.lo < a.hi ∧ a.hi ≤ x.lo ∧ x.lo < x.hi) then
    some {x with actor := some a}
  else none

def direction (i : Input) : String :=
  match i.prev, emit i with
  | some p, some x =>
    if adjacent p x then
      if 0 < p.day ∧ 0 < x.day ∧ x.day < p.day then
        if i.sequence then "" else "reverse"
      else if i.sequence || (0 < p.day && p.day < x.day) then "forward"
      else ""
    else ""
  | _, _ => ""

theorem grounded (i : Input) (x : Clause) (h : emit i = some x) :
    ∃ a, subject i = some a ∧ x = {i.item with actor := some a} ∧
      i.item.allowed = true ∧ a.names ≠ [] ∧
      a.lo < a.hi ∧ a.hi ≤ i.item.lo ∧ i.item.lo < i.item.hi := by
  unfold emit at h
  cases s : subject i with
  | none => simp [s] at h
  | some a =>
    simp [s] at h
    obtain ⟨⟨⟨⟨ok,_⟩,ne⟩,bounds⟩,eq⟩ := h
    exact ⟨a,rfl,eq.symm,ok,ne,bounds⟩

theorem preserve (i : Input) (x : Clause) (h : emit i = some x) :
    x.source = i.item.source ∧ x.lo = i.item.lo ∧ x.hi = i.item.hi ∧
    x.verb = i.item.verb ∧ x.day = i.item.day := by
  obtain ⟨_,_,rfl,_⟩ := grounded i x h
  simp

theorem explicitWins (i : Input) (a : Subject) (x : Clause) (h : emit i = some x)
    (e : i.item.actor = some a) : x.actor = some a := by
  obtain ⟨b,s,rfl,_⟩ := grounded i x h
  simp [subject,e] at s
  simp [s]

theorem inherited (i : Input) (x : Clause) (h : emit i = some x)
    (e : i.item.actor = none) :
    ∃ p, i.prev = some p ∧ i.inheritActor = true ∧ p.source = x.source ∧
      p.seq + 1 = x.seq ∧ p.hi ≤ x.lo ∧ x.actor = p.actor := by
  obtain ⟨a,s,rfl,_⟩ := grounded i x h
  cases prev : i.prev with
  | none => simp [subject,e,prev] at s
  | some p =>
    simp [subject,e,prev,adjacent] at s
    obtain ⟨⟨ok,⟨⟨source,seq⟩,bounds⟩⟩,same⟩ := s
    exact ⟨p,rfl,ok,source,seq,bounds,same.symm⟩

theorem blocked (i : Input) (bad : i.item.allowed = false) : emit i = none := by
  cases s : subject i <;> simp [emit,s,bad]

theorem noInventedOrder (i : Input) (p : Clause) (prev : i.prev = some p)
    (seq : i.sequence = false) (nodate : p.day = 0 ∨ i.item.day = 0 ∨ p.day = i.item.day) :
    direction i = "" := by
  unfold direction
  cases h : emit i with
  | none => simp [prev]
  | some x =>
    have d := (preserve i x h).2.2.2.2
    rcases nodate with e|e|e <;> simp [prev,seq,d,e]

theorem conflict (i : Input) (p : Clause) (prev : i.prev = some p)
    (seq : i.sequence = true) (back : 0 < i.item.day ∧ i.item.day < p.day) :
    direction i = "" := by
  unfold direction
  cases h : emit i with
  | none => simp [prev]
  | some x =>
    have d := (preserve i x h).2.2.2.2
    have pos := Nat.lt_trans back.1 back.2
    simp [prev,seq,d,pos,back.1,back.2]

end Compound

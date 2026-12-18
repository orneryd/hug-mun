import Lean
namespace Provenance
open Lean

structure Record where
  uid : String
  scope : String
  origin : String
  claim : String
  tick : Nat
  mode : String
  safe : Bool
  deriving FromJson

structure Input where
  item : Record
  roots : List Record
  deriving FromJson

def known (x : Record) : Bool :=
  x.safe && x.uid != "" && x.scope != "" && x.origin != "" && x.claim != ""

def creates (x : Record) : Bool := x.mode == "observation" && known x

def compatible (x y : Record) : Bool :=
  creates y && y.scope == x.scope && y.claim == x.claim && decide (y.tick < x.tick)

def matchesRoot (x y : Record) : Bool :=
  compatible x y && y.origin == x.origin

def candidates (i : Input) := i.roots.filter (matchesRoot i.item)

def single : List Record → String
  | [y] => y.uid
  | _ => ""

def inherits (x : Record) : Bool :=
  x.mode == "quotation" || x.mode == "summary" || x.mode == "report"

def parent (i : Input) : String :=
  if known i.item && inherits i.item then single (candidates i) else ""

def retract (i : Input) : String :=
  if known i.item && i.item.mode == "correction" then single (candidates i) else ""

def corroborates (i : Input) : Bool :=
  creates i.item && i.roots.any (fun y => compatible i.item y && y.origin != i.item.origin)

theorem explicitOnly (x : Record) (h : creates x = true) :
    x.mode = "observation" ∧ x.safe = true ∧ x.origin ≠ "" ∧ x.claim ≠ "" := by
  simp [creates,known] at h
  exact ⟨h.1,h.2.1.1.1.1,h.2.1.2,h.2.2⟩

theorem distinct (i : Input) (h : corroborates i = true) :
    creates i.item = true ∧ ∃ y ∈ i.roots, creates y = true ∧ y.scope = i.item.scope ∧
      y.claim = i.item.claim ∧ y.tick < i.item.tick ∧ y.origin ≠ i.item.origin := by
  simp [corroborates,compatible] at h
  obtain ⟨a,y,m,⟨⟨⟨c,s⟩,q⟩,t⟩,d⟩ := h
  exact ⟨a,y,m,c,s,q,t,d⟩

theorem repeated (i : Input) (h : ∀ y ∈ i.roots, y.origin = i.item.origin) :
    corroborates i ≠ true := by
  intro yes
  obtain ⟨_,y,m,_,_,_,_,diff⟩ := distinct i yes
  exact diff (h y m)

theorem unique (xs : List Record) (h : single xs ≠ "") :
    ∃ y, xs = [y] ∧ single xs = y.uid := by
  match xs with
  | [] => contradiction
  | [y] => exact ⟨y,rfl,rfl⟩
  | _ :: _ :: _ => contradiction

theorem inherited (i : Input) (h : parent i ≠ "") :
    ∃ y, candidates i = [y] ∧ parent i = y.uid := by
  unfold parent at *
  split at h
  · rename_i yes
    rw [if_pos yes]
    exact unique _ h
  · contradiction

theorem onlyCorrection (i : Input) (h : retract i ≠ "") :
    i.item.mode = "correction" ∧ known i.item = true ∧
      ∃ y, candidates i = [y] ∧ retract i = y.uid ∧ y ∈ i.roots ∧
      y.origin = i.item.origin ∧ y.tick < i.item.tick ∧ y.scope = i.item.scope ∧
      y.claim = i.item.claim ∧ creates y = true := by
  unfold retract at *
  split at h
  · rename_i yes
    rw [if_pos yes]
    obtain ⟨y,one,id⟩ := unique _ h
    have m : y ∈ candidates i := by simp [one]
    simp [candidates,matchesRoot,compatible] at m
    simp at yes
    exact ⟨yes.2,yes.1,y,one,id,m.1,m.2.2,m.2.1.2,m.2.1.1.1.2,m.2.1.1.2,m.2.1.1.1.1⟩
  · contradiction

theorem noDerivativeWrite (i : Input) (h : inherits i.item = true) :
    creates i.item = false ∧ retract i = "" ∧ corroborates i = false := by
  simp [inherits] at h
  rcases h with (a|a)|a <;> simp [creates,retract,corroborates,a]

theorem tie (i : Input) (x y : Record) (ys : List Record)
    (h : candidates i = x :: y :: ys) : retract i = "" ∧ parent i = "" := by
  simp [retract,parent,h,single]

end Provenance

import Admission

/- The host supplies authenticated facts bound to this exact observation.
   Parsed descriptions and votes have no place in that list. -/
namespace Minimum
open Lean

structure Field where
  name : String
  value : String
  deriving FromJson, ToJson, DecidableEq

structure Item where
  id : String
  scope : String
  owner : String
  kind : String
  since : Nat
  untilDay : Option Nat
  attributes : List Field
  deriving FromJson, ToJson

structure Snapshot where
  scope : String
  owner : String
  kind : String
  source : String
  day : Nat
  complete : Bool
  items : List Item
  deriving FromJson, ToJson

def active (s : Snapshot) (i : Item) : Bool :=
  i.scope == s.scope && i.owner == s.owner && i.kind == s.kind &&
  decide (i.since ≤ s.day) && i.untilDay.all (s.day < ·)

/-- "id" is reserved for a checked, stable registry key, never free text.
    Absence of an ordinary attribute leaves an alternative possible. -/
def fits (i : Item) (f : Field) : Bool :=
  if f.name = "id" then i.id == f.value
  else i.attributes.all fun a => a.name != f.name || a.value == f.value

def consistent (fs : List Field) : Bool :=
  fs.all fun f => f.name != "" && f.value != "" &&
    fs.all (fun g => g.name != f.name || g.value == f.value)

def ready (s : Snapshot) : Bool :=
  let rows := s.items.filter (active s)
  s.scope != "" && s.owner != "" && s.kind != "" && s.source != "" &&
  rows.all (fun r => r.id != "" && consistent r.attributes) &&
  decide (rows.map Item.id).Nodup

def closed (s : Snapshot) (fs : List Field) : Bool :=
  s.complete || fs.any fun f => f.name == "id"

/-- IDs compatible with the supplied facts. The empty string is a distinct
    outside possibility whenever the host cannot rule out unseen objects. -/
def possible (s : Snapshot) (fs : List Field) : List String :=
  let ids := (s.items.filter fun i => active s i && fs.all (fits i)).map Item.id
  if closed s fs then ids else "" :: ids

def sole : List String → Option String
  | [] => none
  | x :: xs => if x ≠ "" ∧ xs.all (· == x) then some x else none

def resolve (s : Snapshot) (fs : List Field) : Option String :=
  if ready s && consistent fs then sole (possible s fs) else none

def Forced (ids : List String) (k : String) : Prop :=
  k ≠ "" ∧ k ∈ ids ∧ ∀ j ∈ ids, j = k

theorem sole_iff (ids : List String) (k : String) :
    sole ids = some k ↔ Forced ids k := by
  cases ids with
  | nil => simp [sole, Forced]
  | cons x xs =>
    simp [sole, Forced, List.all_eq_true]
    grind

theorem exact_criterion (s : Snapshot) (fs : List Field) (k : String) :
    resolve s fs = some k ↔ ready s = true ∧ consistent fs = true ∧
      Forced (possible s fs) k := by
  simp [resolve, sole_iff]
  exact and_assoc

theorem truth_if_included (s : Snapshot) (fs : List Field) (actual k : String)
    (covered : actual ∈ possible s fs) (ok : resolve s fs = some k) :
    actual = k :=
  ((exact_criterion s fs k).mp ok).2.2.2.2 actual covered

theorem open_without_key (s : Snapshot) (fs : List Field)
    (openSet : s.complete = false) (noKey : ∀ f ∈ fs, f.name ≠ "id") :
    resolve s fs = none := by
  have h : closed s fs = false := by simpa [closed, openSet] using noKey
  simp [resolve,possible,h,sole]

theorem two_possible (s : Snapshot) (fs : List Field) (x y : String)
    (a : x ∈ possible s fs) (b : y ∈ possible s fs) (diff : x ≠ y) :
    resolve s fs = none := by
  cases h : resolve s fs with
  | none => rfl
  | some k =>
    exact False.elim (diff ((truth_if_included s fs x k a h).trans
      (truth_if_included s fs y k b h).symm))

/-- Universal agreement of two independent, nonempty sets of possibilities
    requires each set to determine the same single real ID. -/
theorem independent_pair (xs ys : List String) (hx : xs ≠ []) (hy : ys ≠ []) :
    (∀ x ∈ xs, ∀ y ∈ ys, x ≠ "" ∧ x = y) ↔
      ∃ k, sole xs = some k ∧ sole ys = some k := by
  simp only [sole_iff, Forced]
  constructor
  · intro h
    obtain ⟨x,hx'⟩ := List.exists_mem_of_ne_nil xs hx
    obtain ⟨y,hy'⟩ := List.exists_mem_of_ne_nil ys hy
    obtain ⟨real,equal⟩ := h x hx' y hy'
    subst y
    exact ⟨x, ⟨real,hx',fun z hz => (h z hz x hy').2⟩,
       ⟨real,hy',fun z hz => (h x hx' z hz).2.symm⟩⟩
  · rintro ⟨k,⟨real,_,ha⟩,⟨_,_,hb⟩⟩ x a y b
    rw [ha x a, hb y b]
    exact ⟨real,rfl⟩

def subsets {α : Type} : List α → List (List α)
  | [] => [[]]
  | x :: xs =>
    let ss := subsets xs
    ss ++ ss.map (x :: ·)

theorem enumeration {α : Type} (a b : List α) :
    a ∈ subsets b ↔ a.Sublist b := by
  constructor
  · induction b generalizing a with
    | nil => simp [subsets]
    | cons x xs ih =>
      simp only [subsets,List.mem_append,List.mem_map]
      rintro (h | ⟨ys,h,rfl⟩)
      · exact (ih a h).cons x
      · exact (ih ys h).cons₂ x
  · intro h
    induction h with
    | slnil => simp [subsets]
    | cons _ _ ih => exact List.mem_append_left _ ih
    | cons₂ x _ ih =>
      simp only [subsets,List.mem_append,List.mem_map]
      exact Or.inr ⟨_,ih,rfl⟩

def lengths (s : Snapshot) (fs : List Field) (k : String) : List Nat :=
  ((subsets fs).filter (fun ss => resolve s ss == some k)).map List.length

def minimum (s : Snapshot) (fs : List Field) : Option Nat := do
  let k ← resolve s fs
  (lengths s fs k).min?

theorem counted (s : Snapshot) (fs : List Field) (k : String) (n : Nat) :
    n ∈ lengths s fs k ↔
    ∃ ss, ss.Sublist fs ∧ resolve s ss = some k ∧ ss.length = n := by
  simp [lengths, List.mem_map, enumeration,and_assoc]

theorem minimum_exact (s : Snapshot) (fs : List Field) (k : String) (n : Nat)
    (ok : resolve s fs = some k) :
    minimum s fs = some n ↔
    (∃ ss, ss.Sublist fs ∧ resolve s ss = some k ∧ ss.length = n) ∧
    ∀ ss, ss.Sublist fs → resolve s ss = some k → n ≤ ss.length := by
  unfold minimum
  rw [ok]
  change (lengths s fs k).min? = some n ↔ _
  rw [List.min?_eq_some_iff, counted]
  apply and_congr_right
  intro _
  constructor
  · intro h ss sub eq
    exact h _ ((counted s fs k _).mpr ⟨ss,sub,eq,rfl⟩)
  · intro h m mem
    obtain ⟨ss,sub,eq,rfl⟩ := (counted s fs k m).mp mem
    exact h ss sub eq

theorem minimum_exists (s : Snapshot) (fs : List Field) (k : String)
    (ok : resolve s fs = some k) : ∃ n, minimum s fs = some n := by
  have mem : fs.length ∈ lengths s fs k :=
    (counted s fs k _).mpr ⟨fs,List.Sublist.refl _,ok,rfl⟩
  unfold minimum
  rw [ok]
  change ∃ n, (lengths s fs k).min? = some n
  cases h : (lengths s fs k).min? with
  | some n => exact ⟨n,rfl⟩
  | none =>
    rw [List.min?_eq_none_iff] at h
    simp [h] at mem

theorem scoped_witness (s : Snapshot) (fs : List Field) (k : String)
    (ok : resolve s fs = some k) :
    ∃ i ∈ s.items, i.id = k ∧ active s i = true ∧ ∀ f ∈ fs, fits i f = true := by
  obtain ⟨_,_,real,mem,_⟩ := (exact_criterion s fs k).mp ok
  unfold possible at mem
  split at mem <;> simp [List.mem_map,List.all_eq_true,real] at mem <;> grind

theorem checked_key (s : Snapshot) (k : String) (real : k ≠ "")
    (valid : ready s = true) (i : Item) (present : i ∈ s.items)
    (current : active s i = true) (key : i.id = k) :
    resolve s [⟨"id", k⟩] = some k := by
  rw [exact_criterion]
  refine ⟨valid, by simp [consistent,real], real, ?_, ?_⟩
  · simp [possible,closed,fits]
    exact ⟨i,⟨present,current,key⟩,key⟩
  · simp [possible,closed,fits]
    grind

structure Mention where
  context : Snapshot
  facts : List Field
  deriving FromJson

def identify (m : Mention) := resolve m.context m.facts

def reference (m : Mention) : Admission.Ref :=
  ⟨m.context.scope,m.context.owner,m.context.source,m.context.kind,(identify m).getD ""⟩

def link (a b : Mention) (vote : String) : Admission.Pair :=
  ⟨reference a, reference b, false, vote⟩

theorem both_bound (a b : Mention) (vote : String)
    (h : Admission.decidePair (link a b vote) = .verified) :
    ∃ k, identify a = some k ∧ identify b = some k := by
  have g := Admission.bindingGuard _ h
  simp only [link,reference] at g
  cases x : identify a <;> cases y : identify b <;> simp_all

theorem verified_truth (a b : Mention) (vote x y : String)
    (ha : x ∈ possible a.context a.facts) (hb : y ∈ possible b.context b.facts)
    (h : Admission.decidePair (link a b vote) = .verified) : x = y := by
  obtain ⟨k,ak,bk⟩ := both_bound a b vote h
  exact (truth_if_included _ _ _ k ha ak).trans (truth_if_included _ _ _ k hb bk).symm

/-- A statement about an object must be bound at the event's effective day. -/
def write (a b : Mention) (vote : String) (auth prior : Admission.History)
    (c : Admission.Change) : Admission.History :=
  if c.since = b.context.day then Admission.commit auth (link a b vote) c prior else prior

theorem write_bound (a b : Mention) (vote : String) (auth prior : Admission.History)
    (c : Admission.Change) (changed : write a b vote auth prior c ≠ prior) :
    c.since = b.context.day ∧ c ∈ auth ∧ identify a = some c.subject ∧
    identify b = some c.subject ∧ c.source = b.context.source := by
  unfold write at changed
  split at changed
  · rename_i day
    obtain ⟨_,verified,approved,_,_,source,key,_⟩ := Admission.commitGuard _ _ _ _ changed
    obtain ⟨k,ak,bk⟩ := both_bound a b vote verified
    simp [link,reference,bk] at key
    exact ⟨day,approved,key.symm ▸ ak,key.symm ▸ bk,source⟩
  · contradiction

/-- A read-only result for joint possibilities. Numbers denote alternatives,
    not authorized registry bindings. An empty list indicates inconsistent evidence. -/
def together (worlds : List (Nat × Nat)) : Option Bool :=
  match worlds with
  | [] => none
  | p :: ps =>
    let vote := p.1 == p.2
    if ps.all (fun q => (q.1 == q.2) == vote) then some vote else none

theorem relative_exact (worlds : List (Nat × Nat)) (v : Bool) :
    together worlds = some v ↔
    worlds ≠ [] ∧ ∀ p ∈ worlds, (p.1 == p.2) = v := by
  cases worlds with
  | nil => simp [together]
  | cons p ps =>
    simp [together,List.all_eq_true]
    grind

theorem relative_truth (worlds : List (Nat × Nat)) (actual : Nat × Nat) (v : Bool)
    (covered : actual ∈ worlds) (ok : together worlds = some v) :
    (actual.1 == actual.2) = v :=
  ((relative_exact worlds v).mp ok).2 actual covered

theorem same_without_name :
    together [(1,1),(2,2)] = some true ∧
    ¬∃ k, ∀ p ∈ ([(1,1),(2,2)] : List (Nat × Nat)), p.1 = k := by
  simp [together]

theorem same_evidence (s : Snapshot) (fs gs : List Field)
    (same : ∀ f, f ∈ fs ↔ f ∈ gs) : resolve s fs = resolve s gs := by
  have consistent_eq : consistent fs = consistent gs := by
    rw [Bool.eq_iff_iff]
    simp only [consistent, List.all_eq_true, Bool.and_eq_true, same]
  have closed_eq : closed s fs = closed s gs := by
    rw [Bool.eq_iff_iff]
    simp only [closed, Bool.or_eq_true,List.any_eq_true,same]
  have fit_eq : ∀ i, fs.all (fits i) = gs.all (fits i) := by
    intro i
    rw [Bool.eq_iff_iff]
    simp only [List.all_eq_true,same]
  simp only [resolve,consistent_eq,possible,closed_eq,fit_eq]

theorem eligible_at_time (s : Snapshot) (fs : List Field) (k : String)
    (ok : resolve s fs = some k) :
    ∃ i ∈ s.items, i.id = k ∧ i.scope = s.scope ∧ i.owner = s.owner ∧
      i.kind = s.kind ∧ i.since ≤ s.day ∧ ∀ stop, i.untilDay = some stop → s.day < stop := by
  obtain ⟨i,mem,key,hi,_⟩ := scoped_witness s fs k ok
  refine ⟨i,mem,key,?_⟩
  cases endDay : i.untilDay <;> simp [active,endDay] at * <;> grind

theorem write_replay (a b : Mention) (vote : String) (auth prior : Admission.History)
    (c : Admission.Change) :
    write a b vote auth (write a b vote auth prior c) c = write a b vote auth prior c := by
  simp only [write]
  split
  · exact Admission.replay _ _ _ _
  · rfl

end Minimum

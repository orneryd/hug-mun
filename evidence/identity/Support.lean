import Lean

namespace Support
open Lean

structure Leaf where
  version : String
  origin : String
  deriving FromJson

structure Path where
  value : String
  ready : Bool
  leaves : List Leaf
  deriving FromJson

structure Case where
  cached : String
  changed : List Leaf
  paths : List Path
  deriving FromJson

def live (c : Case) (p : Path) : Bool :=
  p.ready && !p.leaves.isEmpty && p.leaves.all fun l =>
    l.version != "" && c.changed.all fun s => s.version != l.version

def separate (c : Case) (p : Path) : Bool :=
  p.leaves.all fun l =>
    l.origin != "" && c.changed.all fun s => s.origin != "" && s.origin != l.origin

def supports (c : Case) (p : Path) : Bool :=
  live c p && p.value == c.cached && separate c p

def contrary (c : Case) : Bool :=
  c.paths.any fun p => live c p && p.value != c.cached

def decision (c : Case) : String :=
  if contrary c then
    if c.paths.any (fun p => live c p && p.value == c.cached) then "conflict"
    else "recompute"
  else if c.paths.any (supports c) then "keep" else "review"

theorem criterion (c : Case) :
    decision c = "keep" ↔ contrary c = false ∧ ∃ p ∈ c.paths, supports c p = true := by
  unfold decision
  cases h : contrary c <;> simp
  · split <;> simp_all

theorem preserve (c : Case) (p : Path) (m : p ∈ c.paths) (ok : supports c p = true)
    (clean : contrary c = false) : decision c = "keep" :=
  (criterion c).mpr ⟨clean,p,m,ok⟩

theorem veto (c : Case) (p : Path) (m : p ∈ c.paths) (ok : live c p = true)
    (diff : p.value ≠ c.cached) : decision c ≠ "keep" := by
  have h : contrary c = true := List.any_eq_true.mpr ⟨p,m,by simp [ok,diff]⟩
  intro kept
  exact Bool.false_ne_true (((criterion c).mp kept).1.symm.trans h)

theorem completePath (c : Case) (p : Path) (h : supports c p = true) :
    p.ready = true ∧ p.leaves ≠ [] ∧ p.value = c.cached := by
  simp [supports,live] at h
  exact ⟨h.1.1.1.1,h.1.1.1.2,h.1.2⟩

theorem cleanLeaf (c : Case) (p : Path) (h : supports c p = true)
    (l : Leaf) (inPath : l ∈ p.leaves) :
    l.origin ≠ "" ∧ ∀ s ∈ c.changed, s.origin ≠ "" ∧ s.origin ≠ l.origin := by
  simp [supports,separate] at h
  exact h.2 l inPath

theorem stale (c : Case) (p : Path) (l s : Leaf) (m : l ∈ p.leaves)
    (n : s ∈ c.changed) (eq : s.version = l.version) : live c p ≠ true := by
  intro h
  simp [live] at h
  exact (h.2 l m).2 s n eq

theorem sharedOrigin (c : Case) (p : Path) (l s : Leaf) (m : l ∈ p.leaves)
    (n : s ∈ c.changed) (eq : s.origin = l.origin) : supports c p ≠ true := by
  intro h
  exact ((cleanLeaf c p h l m).2 s n).2 eq

theorem copyInvariant (c : Case) (p : Path) (m : p ∈ c.paths) :
    decision {c with paths := p :: c.paths} = decision c := by
  have duplicate (f : Path → Bool) : (p :: c.paths).any f = c.paths.any f := by
    cases h : f p
    · simp [h]
    · have present : c.paths.any f = true := List.any_eq_true.mpr ⟨p,m,h⟩
      simp [h,present]
  unfold decision contrary supports separate live
  dsimp only
  rw [duplicate,duplicate,duplicate]

end Support

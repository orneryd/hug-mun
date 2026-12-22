import Std

/- A small interface for alternative analyses of ONE scoped mention.
   The host must preserve the original readings, including unresolved ones.
   Agreement is relative to the supplied list. It never certifies world truth. -/
namespace ReadingAgreement

inductive Mode where
  | asserted | negated | planned | asked | conditional | attributed | unresolved
  deriving DecidableEq, Repr

inductive Voice where
  | active | passive
  deriving DecidableEq

structure Reading where
  actor : Option Nat
  action : Nat
  patient : Option Nat
  mode : Mode
  occurredAt : Option Nat
  dueBy : Option Nat
  deriving DecidableEq

-- For a transitive predicate with already identified semantic arguments,
-- 'other' is its direct object or the agent of the passive.
def normalize (v : Voice) (subject other : Option Nat) (action : Nat) (m : Mode)
    (atTime deadline : Option Nat) : Reading :=
  match v with
  | .active => ⟨subject, action, other, m, atTime, deadline⟩
  | .passive => ⟨other, action, subject, m, atTime, deadline⟩

theorem voiceInvariant (a o p m t d) :
    normalize .active a o p m t d = normalize .passive o a p m t d := rfl

def statedTime (r : Reading) : Option Nat :=
  if r.mode = .asserted then r.occurredAt else none

theorem noPlanAsOccurrence (r : Reading) (h : r.mode ≠ .asserted) :
    statedTime r = none := by simp [statedTime, h]

theorem noDeadlineAsOccurrence (r : Reading) (h : r.occurredAt = none) :
    statedTime r = none := by simp [statedTime, h]

def agree (field : Reading → Option Nat) : List Reading → Option Nat
  | [] => none
  | r :: rs => if rs.all (fun x => field x == field r) then field r else none

theorem consensus (field : Reading → Option Nat) (rs : List Reading) (v : Nat) :
    agree field rs = some v ↔ rs ≠ [] ∧ ∀ r ∈ rs, field r = some v := by
  cases rs with
  | nil => simp [agree]
  | cons r rest =>
    simp only [agree, List.all_eq_true, beq_iff_eq]
    split <;> rename_i h
    · constructor
      · intro hv
        exact ⟨by simp, fun t ht => (List.mem_cons.mp ht).elim
          (fun e => e.symm ▸ hv) (fun m => (h t m).trans hv)⟩
      · exact fun p => p.2 r (by simp)
    · constructor
      · intro e; contradiction
      · intro p
        exact False.elim (h (fun t ht =>
          (p.2 t (List.mem_cons_of_mem r ht)).trans (p.2 r (by simp)).symm))

theorem orderIndependent (field : Reading → Option Nat) (rs ss : List Reading)
    (h : rs.Perm ss) (v : Nat) : agree field rs = some v ↔ agree field ss = some v := by
  rw [consensus, consensus]
  have eq : rs = [] ↔ ss = [] := by
    simp only [← List.length_eq_zero_iff, h.length_eq]
  simp only [ne_eq, eq, h.mem_iff]

theorem disagreement (f : Reading → Option Nat) (rs : List Reading)
    (a b : Reading) (ha : a ∈ rs) (hb : b ∈ rs) (diff : f a ≠ f b) :
    agree f rs = none := by
  cases h : agree f rs with
  | none => rfl
  | some n =>
    have p := ((consensus f rs n).mp h).2
    exact False.elim (diff ((p a ha).trans (p b hb).symm))

theorem dissentBlocksTime (rs : List Reading) (r : Reading) (hr : r ∈ rs)
    (h : r.mode ≠ .asserted) : agree statedTime rs = none := by
  cases e : agree statedTime rs with
  | none => rfl
  | some n =>
    have p := ((consensus statedTime rs n).mp e).2 r hr
    rw [noPlanAsOccurrence r h] at p
    contradiction

-- Two possible actors. Both readings preserve the same action and patient.
def repair (a : Nat) := normalize .active (some a) (some 3) 4 .asserted (some 5) none
theorem ambiguousActor :
    agree Reading.actor [repair 1, repair 2] = none ∧
    agree Reading.patient [repair 1, repair 2] = some 3 ∧
    agree (fun r => some r.action) [repair 1, repair 2] = some 4 ∧
    agree statedTime [repair 1, repair 2] = some 5 := by decide

-- A unique wrong reading can produce an apparently settled answer.
theorem omittedAlternative : agree Reading.actor [repair 1] = some 1 ∧
    agree Reading.actor [repair 1, repair 2] = none := by decide

end ReadingAgreement

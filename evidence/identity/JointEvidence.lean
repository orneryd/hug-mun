namespace JointEvidence

-- A residual assignment r covers all other observations. One local option a
-- supplies the amended time and vehicle. Any shared constraints must be in fits.
variable {R A : Type} (rest : R → Prop) (allowed : A → Prop) (fits : R → A → Prop)

def rebuild (r : R) (a : A) := rest r ∧ allowed a ∧ fits r a

def rejoin (cache : R → Prop) (r : R) (a : A) := cache r ∧ allowed a ∧ fits r a

theorem exact (cache : R → Prop) (complete : ∀ r, cache r ↔ rest r) (r : R) (a : A) :
    rejoin allowed fits cache r a ↔ rebuild rest allowed fits r a := by
  unfold rejoin rebuild
  rw [complete r]

-- Restricting the cache to previously extendable assignments is complete
-- precisely when every newly extendable one used to be extendable.
theorem filterCriterion (prior : R → Prop) :
    (∀ r a, rebuild rest allowed fits r a →
      rejoin allowed fits (fun s => rest s ∧ prior s) r a) ↔
    (∀ r, rest r → (∃ a, allowed a ∧ fits r a) → prior r) := by
  constructor
  · rintro h r hr ⟨a, ha⟩
    exact (h r a ⟨hr, ha⟩).1.2
  · intro h r a ok
    exact ⟨⟨ok.1, h r ok.1 ⟨a, ok.2⟩⟩, ok.2⟩

theorem falseConflict :
    (∃ r : Bool, rebuild (fun _ => True) (fun _ : Unit => True)
        (fun s _ => s = true) r ()) ∧
    ¬ (∃ r : Bool, rejoin (fun _ : Unit => True) (fun s _ => s = true)
        (fun s => s = false) r ()) := by
  refine ⟨⟨true, trivial, trivial, rfl⟩, ?_⟩
  rintro ⟨r, h, _, h'⟩
  cases h.symm.trans h'

def agrees (valid claim : R → Prop) := (∃ r, valid r) ∧ ∀ r, valid r → claim r

theorem emptyBlocks (valid claim : R → Prop) (no : ¬ ∃ r, valid r) :
    ¬ agrees valid claim := fun h => no h.1

theorem dissentBlocks (valid claim : R → Prop) (r : R) (ok : valid r) (no : ¬ claim r) :
    ¬ agrees valid claim := fun h => no (h.2 r ok)

def admit (valid claim : R → Prop) (review authorized current committed : Prop) :=
  agrees valid claim ∧ review ∧ authorized ∧ current ∧ committed

theorem adviceCannotOverride (valid claim : R → Prop)
    (review authorized current committed : Prop) (bad : ¬ agrees valid claim) :
    ¬ admit valid claim review authorized current committed := fun h => bad h.1

-- Atomic evidence expansion leaves all old excerpts and stays inside budget.
def expand (old candidate : List Nat) (limit : Nat) (size : List Nat → Nat) :=
  if old ⊆ candidate ∧ size candidate ≤ limit then candidate else old

theorem retained (old candidate : List Nat) (limit : Nat) (size : List Nat → Nat)
    (ok : size old ≤ limit) :
    old ⊆ expand old candidate limit size ∧ size (expand old candidate limit size) ≤ limit := by
  unfold expand
  split
  · assumption
  · exact ⟨fun _ h => h, ok⟩

-- Removing evidence can only add histories when the map and anchors are fixed.
def possible (fitsReport : R → A → Prop) (reports : A → Prop) :=
  ∃ r, ∀ a, reports a → fitsReport r a

theorem restrictEvidence (reports smaller : A → Prop) (sub : ∀ a, smaller a → reports a)
    (ok : possible fits reports) : possible fits smaller := by
  obtain ⟨r, hr⟩ := ok
  exact ⟨r, fun a ha => hr a (sub a ha)⟩

-- A feasible witness for each single deletion covers every proper subset.
theorem minimalConflict (core : A → Prop) (blocked : ¬ possible fits core)
    (each : ∀ a, core a → possible fits (fun b => core b ∧ b ≠ a))
    (smaller : A → Prop) (sub : ∀ a, smaller a → core a) :
    ¬ possible fits smaller ↔ ∀ a, core a → smaller a := by
  constructor
  · intro h a ha
    apply Classical.byContradiction
    intro miss
    apply h
    apply restrictEvidence fits _ smaller _ (each a ha)
    intro b hb
    exact ⟨sub b hb, fun eq => miss (eq ▸ hb)⟩
  · exact fun covers feasible => blocked (restrictEvidence fits smaller core covers feasible)

-- A second conflict remaining without a member of the first cannot depend
-- on that member. No single correction to it can restore consistency.
theorem independentConflict (a : A) (reports updated : A → Prop)
    (same : ∀ b, reports b → b ≠ a → updated b)
    (other : ¬ possible fits (fun b => reports b ∧ b ≠ a)) :
    ¬ possible fits updated := by
  intro ok
  exact other (restrictEvidence fits updated _ (fun b hb => same b hb.1 hb.2) ok)

end JointEvidence

-- Abstract policy after extraction. Assumes a faithful slot, clock, order,
-- speaker and unique source ID for each visible report.
namespace Accounts

structure Report where
  id : Nat
  speaker : Nat
  slot : Nat
  tick : Nat
  value : Nat
  fixedPlan : Bool
  explicitOld : Option Nat
  deriving DecidableEq

def matchesOld (a b : Report) : Bool :=
  a.fixedPlan && b.fixedPlan && a.speaker == b.speaker && a.slot == b.slot &&
  a.explicitOld == some b.value && a.value != b.value

-- Candidates include ties. Even an earlier candidate cannot win if there is a tie.
def target (a : Report) (visible : List Report) : Option Nat :=
  match visible.filter (matchesOld a) with
  | [b] => if b.tick < a.tick then some b.id else none
  | _ => none

theorem justified (a : Report) (xs : List Report) (i : Nat)
    (h : target a xs = some i) :
    ∃ b ∈ xs, xs.filter (matchesOld a) = [b] ∧ b.id = i ∧ b.tick < a.tick ∧
      a.fixedPlan = true ∧ b.fixedPlan = true ∧ a.speaker = b.speaker ∧
      a.slot = b.slot ∧ a.explicitOld = some b.value ∧ a.value ≠ b.value := by
  unfold target at h
  split at h
  · rename_i b eq
    split at h
    · rename_i lt
      have mem : b ∈ xs.filter (matchesOld a) := by simp [eq]
      obtain ⟨inside, m⟩ := List.mem_filter.mp mem
      simp [matchesOld] at m
      exact ⟨b, inside, eq, Option.some.inj h, lt, m.1.1.1.1.1, m.1.1.1.1.2,
        m.1.1.1.2, m.1.1.2, m.1.2, m.2⟩
    · contradiction
  · contradiction

theorem ambiguous (a : Report) (xs : List Report)
    (h : 2 ≤ (xs.filter (matchesOld a)).length) : target a xs = none := by
  unfold target
  split
  · rename_i b eq
    simp [eq] at h
  · rfl

theorem noEarlierMatch (a : Report) (xs : List Report)
    (h : ∀ b ∈ xs, a.tick ≤ b.tick) : target a xs = none := by
  cases e : target a xs with
  | none => rfl
  | some i =>
    obtain ⟨b, hb, _, _, lt, _⟩ := justified _ _ _ e
    exact False.elim ((Nat.not_lt_of_le (h b hb)) lt)

def keep (victim : Option Nat) (x : Report) : Bool := victim != some x.id
def update (xs : List Report) (a : Report) :=
  xs.filter (keep (target a xs)) ++ [a]

theorem unaffected (xs : List Report) (a x : Report) (m : x ∈ xs)
    (h : target a xs ≠ some x.id) : x ∈ update xs a := by
  exact List.mem_append.mpr (.inl (List.mem_filter.mpr ⟨m, by simp [keep,h]⟩))

theorem noSilentOverwrite (xs : List Report) (a x : Report) (m : x ∈ xs)
    (h : a.explicitOld = none) : x ∈ update xs a := by
  apply unaffected xs a x m
  intro bad
  obtain ⟨b, _, _, _, _, _, _, _, _, old, _⟩ := justified _ _ _ bad
  simp [h] at old

theorem otherSpeaker (xs : List Report) (a x : Report) (m : x ∈ xs)
    (unique : ∀ b ∈ xs, b.id = x.id → b = x)
    (h : a.speaker ≠ x.speaker) : x ∈ update xs a := by
  apply unaffected xs a x m
  intro bad
  obtain ⟨b, hb, _, id, _, _, _, sp, _⟩ := justified _ _ _ bad
  rw [unique b hb id] at sp
  exact h sp

-- The history is append-only even when the visible projection drops a source.
def ingest (ledger visible : List Report) (a : Report) :=
  (ledger ++ [a], update visible a)
theorem history (ledger visible : List Report) (a x : Report) (m : x ∈ ledger) :
    x ∈ (ingest ledger visible a).1 := List.mem_append.mpr (.inl m)

-- Applies to a single exposed slot. A citation witnesses an address and a
-- quoted literal, without proving the semantics of the surrounding prose.
def diverse (xs : List Report) : Prop :=
  ∃ a ∈ xs, ∃ b ∈ xs, a.value ≠ b.value
def release (xs : List Report) (conflict : Bool) (refs : List (Nat × Nat)) : Prop :=
  (conflict = true ↔ diverse xs) ∧ ∀ a ∈ xs, (a.id,a.value) ∈ refs

theorem cannotPickOne (xs : List Report) (refs : List (Nat × Nat))
    (h : diverse xs) : ¬ release xs false refs := by
  intro ok
  have bad := ok.1.mpr h
  contradiction

theorem requiredPair (xs : List Report) (refs : List (Nat × Nat))
    (ok : release xs true refs) :
    ∃ a ∈ xs, ∃ b ∈ xs, a.value ≠ b.value ∧
    (a.id,a.value) ∈ refs ∧ (b.id,b.value) ∈ refs := by
  obtain ⟨a, ha, b, hb, diff⟩ := ok.1.mp rfl
  exact ⟨a,ha,b,hb,diff,ok.2 a ha,ok.2 b hb⟩
end Accounts

#print axioms Accounts.justified
#print axioms Accounts.unaffected
#print axioms Accounts.noSilentOverwrite
#print axioms Accounts.otherSpeaker
#print axioms Accounts.history
#print axioms Accounts.cannotPickOne
#print axioms Accounts.requiredPair
#print axioms Accounts.ambiguous
#print axioms Accounts.noEarlierMatch

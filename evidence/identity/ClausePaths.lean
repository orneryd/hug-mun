namespace ClausePaths

abbrev Region := Nat → Prop

def within (f g : Region) : Prop := ∀ i, f i → g i

def add (old proposal : Region) (fits : Prop) [Decidable fits] : Region :=
  if fits then fun i => old i ∨ proposal i else old

def contextMissing (shown clause : Region) : Prop := ¬ within clause shown

def readValue (shown literal : Region) (value : Nat) [Decidable (within literal shown)] :
    Option Nat := if within literal shown then some value else none

variable {old proposal literal clause : Region} {fits : Prop} [Decidable fits]

theorem retained : within old (add old proposal fits) := by
  intro i h
  unfold add
  split
  · exact Or.inl h
  · exact h

theorem admitted (ok : fits) : within proposal (add old proposal fits) := by
  intro i h
  simp only [add, if_pos ok]
  exact Or.inr h

theorem noNewText (i : Nat) (p : add old proposal fits i) : old i ∨ proposal i := by
  unfold add at p
  split at p
  · exact p
  · exact Or.inl p

theorem reserved (h : within literal old) : within literal (add old proposal fits) :=
  fun i x => retained i (h i x)

theorem omission (h : within literal clause) (miss : ¬ within literal old) :
    contextMissing old clause :=
  fun covered => miss (fun i x => covered i (h i x))

theorem displayed [Decidable (within literal old)] {v w : Nat}
    (p : readValue old literal v = some w) : within literal old ∧ v = w := by
  unfold readValue at p
  split at p
  · exact ⟨by assumption, Option.some.inj p⟩
  · contradiction

end ClausePaths

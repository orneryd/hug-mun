namespace GapQuestions

variable {H Q A Y : Type}

def Agrees (fields : Q → Prop) (observe : H → Q → A) (x y : H) : Prop :=
  ∀ q, fields q → observe x q = observe y q

def Determines (fields : Q → Prop) (observe : H → Q → A)
    (result : H → Y) : Prop :=
  ∀ x y, Agrees fields observe x y → result x = result y

theorem additionalFields {small large : Q → Prop} {obs : H → Q → A} {read : H → Y}
    (enough : Determines small obs read) (kept : ∀ q, small q → large q) :
    Determines large obs read := by
  intro x y equal
  exact enough x y (fun q h => equal q (kept q h))

theorem indispensable {asked : Q → Prop} {obs : H → Q → A} {read : H → Y}
    (q : Q) (x y : H) (other : ∀ r, r ≠ q → obs x r = obs y r)
    (distinct : read x ≠ read y) (sufficient : Determines asked obs read) :
    asked q := by
  apply Classical.byContradiction
  intro skipped
  apply distinct
  exact sufficient x y (fun r hr => other r (fun eq => skipped (eq ▸ hr)))

theorem repeatedObservation {asked : Q → Prop} {obs : H → Q → A}
    (q : Q) (known : asked q) (x y : H) :
    Agrees (fun r => asked r ∨ r = q) obs x y ↔ Agrees asked obs x y := by
  constructor
  · exact fun h r hr => h r (Or.inl hr)
  · intro h r hr
    cases hr with
    | inl yes => exact h r yes
    | inr eq => exact h r (eq.symm ▸ known)

theorem preserveSource {S : Type} (before after : S → Prop)
    (retained : ∀ s, before s → after s) (needed : S → Prop)
    (covered : ∀ s, needed s → before s) :
    ∀ s, needed s → after s :=
  fun s h => retained s (covered s h)

theorem sourceIsNotPassage :
    ∃ (a b : Nat × Nat), a.1 = b.1 ∧ a.2 ≠ b.2 :=
  ⟨(0,0), (0,1), rfl, Nat.zero_ne_one⟩

end GapQuestions

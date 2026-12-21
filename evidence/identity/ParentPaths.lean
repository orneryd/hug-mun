namespace ParentPaths

abbrev Reading := Nat × Nat
abbrev History := Nat → Reading

def possible (admitted : History → Prop) (i j : Nat) (x y : Reading) : Prop :=
  ∃ h, admitted h ∧ h i = x ∧ h j = y

def separate (admitted : History → Prop) (i j : Nat) (x y : Reading) : Prop :=
  (∃ h, admitted h ∧ h i = x) ∧ (∃ h, admitted h ∧ h j = y)

def fixed (admitted : History → Prop) (i j : Nat) (relation : Reading → Reading → Prop) : Prop :=
  (∃ h, admitted h) ∧ ∀ h, admitted h → relation (h i) (h j)

variable {A B : History → Prop} {i j : Nat} {x y : Reading} {R : Reading → Reading → Prop}

theorem projection (p : possible A i j x y) : separate A i j x y := by
  obtain ⟨h, a, l, r⟩ := p
  exact ⟨⟨h,a,l⟩,⟨h,a,r⟩⟩

theorem preserveWitness {h : History} (a : A h) : possible A i j (h i) (h j) :=
  ⟨h,a,rfl,rfl⟩

theorem incompatible (p : ∀ h, A h → h i = x → h j ≠ y) : ¬ possible A i j x y := by
  rintro ⟨h,a,l,r⟩
  exact p h a l r

theorem noEmpty (empty : ∀ h, ¬ A h) : ¬ fixed A i j R := by
  rintro ⟨⟨h,a⟩,_⟩
  exact empty h a

theorem dissent (p : possible A i j x y) (d : ¬ R x y) : ¬ fixed A i j R := by
  obtain ⟨h,a,rfl,rfl⟩ := p
  exact fun f => d (f.2 h a)

theorem refine (sub : ∀ h, B h → A h) (nonempty : ∃ h, B h) (p : fixed A i j R) :
    fixed B i j R :=
  ⟨nonempty, fun h b => p.2 h (sub h b)⟩

end ParentPaths

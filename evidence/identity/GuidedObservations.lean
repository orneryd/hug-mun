namespace GuidedObservations

-- A field is usable only if exactly one currently feasible entity has that reading.
def unique {E V : Type} (possible : E → Prop) (field : E → V) (v : V) (e : E) : Prop :=
  possible e ∧ field e = v ∧ ∀ other, possible other → field other = v → other = e

variable {E V : Type} {possible : E → Prop} {f g : E → V}
variable {x y : V} {a b truth : E}

def accept (possible : E → Prop) (f g : E → V) (x y : Option V) (a : E) : Prop :=
  ∃ l r, x = some l ∧ y = some r ∧ unique possible f l a ∧ unique possible g r a

theorem missing {p q : Option V} (h : p = none ∨ q = none) :
    ¬ accept possible f g p q a := by
  rintro ⟨l, r, hl, hr, _, _⟩
  rcases h with h | h <;> simp_all

theorem agreement (u : unique possible f x a) (v : unique possible g y a) :
    accept possible f g (some x) (some y) a :=
  ⟨x, y, rfl, rfl, u, v⟩

theorem safe (h : accept possible f g (some x) (some y) a)
    (inSet : possible truth) (reliable : f truth = x ∨ g truth = y) :
    a = truth := by
  obtain ⟨l, r, hl, hr, u, v⟩ := h
  cases hl
  cases hr
  rcases reliable with hf | hg
  · exact (u.2.2 truth inSet hf).symm
  · exact (v.2.2 truth inSet hg).symm

theorem mismatch (u : unique possible f x a) (v : unique possible g y b)
    (different : a ≠ b) : ¬ ∃ e, accept possible f g (some x) (some y) e := by
  rintro ⟨e, h⟩
  exact different ((safe h u.1 (.inl u.2.1)).symm.trans (safe h v.1 (.inr v.2.1)))

-- If both readings describe another feasible entity the guarantee is lost.
theorem sharedError (u : unique possible f x b) (v : unique possible g y b)
    (wrong : b ≠ truth) : ∃ e, accept possible f g (some x) (some y) e ∧ e ≠ truth :=
  ⟨b, agreement u v, wrong⟩

end GuidedObservations

namespace SourceBalance

-- Source identifiers refer to independent observations. The same observation
-- can be displayed many times without changing which source could be wrong.
variable {S V H A : Type}

def Fits (seen prediction : S → V) : Prop :=
  ∃ bad : Option S, ∀ i, some i ≠ bad → seen i = prediction i

theorem redisplay (seen prediction : S → V) (display : Nat → S)
    (ok : Fits seen prediction) :
    ∃ bad : Option S, ∀ n, some (display n) ≠ bad →
      seen (display n) = prediction (display n) := by
  obtain ⟨b, proof⟩ := ok
  exact ⟨b, fun n => proof (display n)⟩

theorem oneOriginCannotSettle (seen prediction : Unit → V) : Fits seen prediction :=
  ⟨some (), by intro i h; cases i; exact (h rfl).elim⟩

def Separated (p q : S → V) : Prop :=
  ∃ i j k, i ≠ j ∧ i ≠ k ∧ j ≠ k ∧ p i ≠ q i ∧ p j ≠ q j ∧ p k ≠ q k

theorem twoExceptions (seen p q : S → V) (hp : Fits seen p) (hq : Fits seen q) :
    ∃ a b : Option S, ∀ i, p i ≠ q i → some i = a ∨ some i = b := by
  obtain ⟨a, x⟩ := hp
  obtain ⟨b, y⟩ := hq
  refine ⟨a, b, ?_⟩
  intro i h
  by_cases e : some i = a
  · exact .inl e
  · by_cases f : some i = b
    · exact .inr f
    · exact (h ((x i e).symm.trans (y i f))).elim

theorem threeSeparate (seen p q : S → V) (s : Separated p q)
    (hp : Fits seen p) : ¬ Fits seen q := by
  intro hq
  obtain ⟨a,b,h⟩ := twoExceptions seen p q hp hq
  obtain ⟨i,j,k,ij,ik,jk,d,e,f⟩ := s
  rcases h i d with ha|ha <;> rcases h j e with hb|hb <;>
    rcases h k f with hc|hc <;> subst_vars <;> simp_all

theorem uniqueAnswer (seen : S → V) (read : H → S → V) (answer : H → A)
    (apart : ∀ x y, answer x ≠ answer y → Separated (read x) (read y))
    (x y : H) (hx : Fits seen (read x)) (hy : Fits seen (read y)) :
    answer x = answer y := by
  apply Classical.byContradiction
  intro ne
  exact threeSeparate seen _ _ (apart x y ne) hx hy

-- With fewer observations use agreement across all still feasible histories.
theorem agreedAnswer (seen : S → V) (read : H → S → V) (answer : H → A)
    (actual : H) (inside : Fits seen (read actual)) (value : A)
    (agree : ∀ h, Fits seen (read h) → answer h = value) :
    answer actual = value := agree actual inside

end SourceBalance

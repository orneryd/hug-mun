namespace SessionGap

def visible (lo hi cut n : Nat) : Prop := lo ≤ n ∧ n < hi ∧ n ≤ cut

theorem distinctBlocks {a b c d cutoff n : Nat} (apart : b ≤ c)
    (left : visible a b cutoff n) : ¬ visible c d cutoff n :=
  fun right => Nat.not_lt_of_ge (Nat.le_trans apart right.1) left.2.1

theorem noFuture {a b cutoff n : Nat} (late : cutoff < n) :
    ¬ visible a b cutoff n := fun h => Nat.not_lt_of_ge h.2.2 late

-- W ranges over feasible histories. F contains the possible follow-up fields.
variable {W F V I R : Type} {identity : W → I} {read : W → F → V}
  {selected : F → Prop} {x y : W}

def determines (id : W → I) (obs : W → F → V) (ask : F → Prop) : Prop :=
  ∀ w v, (∀ f, ask f → obs w f = obs v f) → id w = id v

theorem indistinguishable (different : identity x ≠ identity y)
    (same : ∀ f, selected f → read x f = read y f) :
    ¬ determines identity read selected := fun h => different (h x y same)

theorem indispensable {owner : F → R} {report : R}
    (different : identity x ≠ identity y)
    (same : ∀ f, owner f ≠ report → read x f = read y f)
    (enough : determines identity read selected) :
    ∃ f, selected f ∧ owner f = report := by
  apply Classical.byContradiction
  intro absent
  exact different (enough x y fun f asked =>
    same f (fun atReport => absent ⟨f, asked, atReport⟩))

theorem refine {more : F → Prop} (subset : ∀ f, selected f → more f)
    (enough : determines identity read selected) :
    determines identity read more :=
  fun a b same => enough a b fun f h => same f (subset f h)

end SessionGap

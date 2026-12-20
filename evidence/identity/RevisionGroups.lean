namespace RevisionGroups

-- One fixed route model, evidence version and pair of observations.
-- Each alternative history that separates the pair contributes the set
-- of observations whose plate readings disagree with it.
abbrev Cause := List Nat
def fires (rules : List Cause) (withdrawn : Cause) : Prop :=
  ∃ r ∈ rules, r ⊆ withdrawn

def contained (a b : Cause) : Bool := a.all (fun x => b.contains x)

theorem testCorrect (a b : Cause) : contained a b = true ↔ a ⊆ b := by
  simp [contained]
  exact ⟨fun h _ hx => h _ hx, fun h _ hx => h hx⟩

-- Maintain inclusion-minimal causes. Drop a new superset, otherwise
-- discard previous supersets before inserting the new cause.
def add (a : Cause) (old : List Cause) : List Cause :=
  if old.any (fun b => contained b a) then old
  else a :: old.filter (fun b => !(contained a b))

theorem addCorrect (a q : Cause) (old : List Cause) :
    fires (add a old) q ↔ a ⊆ q ∨ fires old q := by
  unfold add
  split
  · rename_i h
    obtain ⟨b, hb, sub⟩ := List.any_eq_true.mp h
    refine ⟨Or.inr, ?_⟩
    rintro (aq | hit)
    · exact ⟨b,hb,fun _ hx => aq ((testCorrect _ _).mp sub hx)⟩
    · exact hit
  · constructor
    · rintro ⟨b,hb,bq⟩
      rcases List.mem_cons.mp hb with eq | kept
      · exact Or.inl (eq ▸ bq)
      · exact Or.inr ⟨b,(List.mem_filter.mp kept).1,bq⟩
    · rintro (aq | ⟨b,hb,bq⟩)
      · exact ⟨a,List.mem_cons_self,aq⟩
      · by_cases sub : a ⊆ b
        · exact ⟨a,List.mem_cons_self,fun _ hx => bq (sub hx)⟩
        · have miss : contained a b = false := by
            cases h : contained a b with
            | false => rfl
            | true => exact False.elim (sub ((testCorrect _ _).mp h))
          exact ⟨b,List.mem_cons_of_mem _ (List.mem_filter.mpr ⟨hb,by simp [miss]⟩),bq⟩

def compact (rules : List Cause) : List Cause := rules.foldr add []

theorem compactCorrect (rules : List Cause) (q : Cause) :
    fires (compact rules) q ↔ fires rules q := by
  induction rules with
  | nil => rfl
  | cons c tail ih =>
    change fires (add c (compact tail)) q ↔ _
    rw [addCorrect, ih]
    simp [fires]

theorem persists {rules : List Cause} {q more : Cause} (h : fires rules q)
    (sub : q ⊆ more) : fires rules more := by
  obtain ⟨r,hr,s⟩ := h
  exact ⟨r,hr,fun _ hx => sub (s hx)⟩

structure History where
  vehicle : Nat → Nat
  inconsistent : Cause

def retained (worlds : List History) (q : Cause) (h : History) : Prop :=
  h ∈ worlds ∧ h.inconsistent ⊆ q

def counterexamples (worlds : List History) (a b : Nat) : List Cause :=
  (worlds.filter (fun h => h.vehicle a != h.vehicle b)).map History.inconsistent

theorem separates (worlds : List History) (a b : Nat) (q : Cause) :
    fires (compact (counterexamples worlds a b)) q ↔
    ∃ h, retained worlds q h ∧ h.vehicle a ≠ h.vehicle b := by
  rw [compactCorrect]
  constructor
  · rintro ⟨r,hr,sub⟩
    obtain ⟨h,m,rfl⟩ := List.mem_map.mp hr
    obtain ⟨hw,ne⟩ := List.mem_filter.mp m
    exact ⟨h,⟨hw,sub⟩,by simpa using ne⟩
  · rintro ⟨h,⟨hw,sub⟩,ne⟩
    exact ⟨h.inconsistent,List.mem_map.mpr ⟨h,List.mem_filter.mpr ⟨hw,by simpa using ne⟩,rfl⟩,sub⟩

def allowed (worlds : List History) (q : Cause) (a b : Nat) : Prop :=
  (∃ h, retained worlds q h) ∧ ¬ fires (compact (counterexamples worlds a b)) q

theorem eligibility (worlds : List History) (a b : Nat) (q : Cause) :
    allowed worlds q a b ↔
    (∃ h, retained worlds q h) ∧ ∀ h, retained worlds q h → h.vehicle a = h.vehicle b := by
  simp [allowed, separates]

theorem noEmptyConsensus (q : Cause) (a b : Nat) : ¬ allowed [] q a b := by
  simp [allowed, retained]

-- All single and double removals can look safe even though three together fail.
theorem jointOnly :
    ¬ fires [[1,2,3]] [1,2] ∧ ¬ fires [[1,2,3]] [1,3] ∧
    ¬ fires [[1,2,3]] [2,3] ∧ fires [[1,2,3]] [1,2,3] := by
  simp [fires]

end RevisionGroups

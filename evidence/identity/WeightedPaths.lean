import Std

namespace WeightedPaths

-- r is the local inverse-frequency bin supplied by the host.
def score (r types : Nat) := 2*r + min 2 (types - 1)

theorem bonusBound (r types : Nat) :
    2*r ≤ score r types ∧ score r types ≤ 2*r + 2 := by
  unfold score
  omega

theorem extraTypeMonotone (r m n : Nat) (h : m ≤ n) :
    score r m ≤ score r n := by
  unfold score
  omega

theorem rareBeatsPair (a b : Nat) (h : b < a) :
    score b 2 < score a 1 := by
  unfold score
  omega

theorem rareBeatsAny (a b n : Nat) (h : b+1 < a) :
    score b n < score a 1 := by
  unfold score
  omega

-- The host supplies a complete old page, a valid proposed replacement,
-- stable query matches, and rank votes. Evidence truth is not an input.
structure Change where
  old : List Nat
  next : List Nat
  matched : Nat → Bool
  votes : Nat → Nat
  gain : Nat

def loss (c : Change) := c.old.filter fun x => !(c.next.contains x)

def allow (c : Change) (strict : Bool) : Bool :=
  (loss c).isEmpty || (!strict && !(loss c).any c.matched &&
    decide (((loss c).map c.votes).sum < c.gain))

def output (c : Change) (strict : Bool) :=
  if allow c strict then c.next else c.old

theorem lostIff (c : Change) (x : Nat) :
    x ∈ loss c ↔ x ∈ c.old ∧ x ∉ c.next := by
  simp [loss]

theorem deniedRestores (c : Change) (s : Bool) (h : allow c s = false) :
    output c s = c.old := by simp [output,h]

theorem displacement (c : Change) (s : Bool) (x : Nat) (prior : x ∈ c.old)
    (gone : x ∉ output c s) :
    s = false ∧ c.matched x = false ∧ ((loss c).map c.votes).sum < c.gain := by
  unfold output at gone
  split at gone
  next h =>
    have hx := (lostIff c x).mpr ⟨prior, gone⟩
    have ne : loss c ≠ [] := by
      intro e
      simp [e] at hx
    simp [allow,ne] at h
    exact ⟨h.1.1, h.1.2 x hx, h.2⟩
  next => exact False.elim (gone prior)

theorem matchingSurvives (c : Change) (s : Bool) (x : Nat) (prior : x ∈ c.old)
    (matched : c.matched x = true) : x ∈ output c s := by
  by_cases ok : x ∈ output c s
  · exact ok
  · have bad := (displacement c s x prior ok).2.1
    simp [matched] at bad

theorem strictSurvives (c : Change) (x : Nat) (prior : x ∈ c.old) :
    x ∈ output c true := by
  by_cases ok : x ∈ output c true
  · exact ok
  · have bad := (displacement c true x prior ok).1
    contradiction

theorem tieSurvives (c : Change) (s : Bool) (x : Nat) (prior : x ∈ c.old)
    (weak : c.gain ≤ ((loss c).map c.votes).sum) : x ∈ output c s := by
  by_cases ok : x ∈ output c s
  · exact ok
  · have h := (displacement c s x prior ok).2.2
    omega

-- Rank and vocabulary do not identify every answer-bearing source.
theorem unmatchedCanDisappear :
    ∃ c : Change, 0 ∈ c.old ∧ 0 ∉ output c false := by
  refine ⟨⟨[0], [1], fun _ => false, fun _ => 1, 2⟩, ?_⟩
  decide

end WeightedPaths

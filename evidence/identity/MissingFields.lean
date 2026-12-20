import AssertionLinks
namespace MissingFields
open AssertionLinks

-- The read direction can reverse the order stored in a source.
def eligible (a b : Span) (asked shown hidden : Nat → Prop) : Prop :=
  (link a b ∨ link b a) ∧ ∃ f, asked f ∧ ¬ shown f ∧ hidden f

theorem sameReport {a b : Span} {q x y : Nat → Prop}
    (h : eligible a b q x y) : a.owner = b.owner ∧ a.idx ≠ b.idx := by
  rcases h.1 with l | l
  · exact ⟨l.1, Ne.symm (Nat.ne_of_lt l.2.1)⟩
  · exact ⟨l.1.symm, Nat.ne_of_lt l.2.1⟩

theorem satisfied {a b : Span} {q x y : Nat → Prop}
    (all : ∀ f, q f → x f) : ¬ eligible a b q x y := by
  rintro ⟨_, f, wanted, absent, _⟩
  exact absent (all f wanted)

theorem unseen {a b : Span} {q x y : Nat → Prop}
    (h : eligible a b q x y) : ∃ f, y f ∧ ¬ x f := by
  obtain ⟨f, _, absent, found⟩ := h.2
  exact ⟨f, found, absent⟩

-- Evidence in the final packet must come from retained original statements
-- or from the actual offered endpoint pairs, including any unclipped anchor.
theorem ceiling {initial offered final : Nat → Prop}
    (source : ∀ d, final d → initial d ∨ offered d)
    (d : Nat) (missing : ¬ initial d) (excluded : ¬ offered d) : ¬ final d := by
  intro found
  exact excluded ((source d found).resolve_left missing)

-- Two hypotheses with identical visible evidence cannot both be uniquely
-- resolved by any deterministic single-answer reader.
theorem indistinguishable {E : Type} (read : E → Option Nat)
    (one two : E) (same : one = two) (a b : Nat) (different : a ≠ b) :
    ¬ (read one = some a ∧ read two = some b) := by
  rintro ⟨first, second⟩
  rw [same, second] at first
  exact different (Option.some.inj first.symm)

-- A shared source permits reading even when the earlier local link fails.
-- No year or actor is inferred by reading these spans together.
def coSource (a b : Span) : Prop := a.owner = b.owner ∧ a.idx ≠ b.idx

theorem localImpliesCoSource {a b : Span} {q x y : Nat → Prop}
    (h : eligible a b q x y) : coSource a b := sameReport h

theorem notIdentity :
    ∃ a b : Span, coSource a b ∧ ¬ link a b ∧ ¬ link b a ∧
      a.actor ≠ b.actor ∧ a.year ≠ b.year := by
  refine ⟨⟨1, 1, some 1, some 2024, false⟩, ⟨1, 6, some 2, some 2025, true⟩, ?_⟩
  simp [coSource, link]

-- Retained statements preserve the same literal evidence under a monotone
-- read. A clipped digit extended to a longer numeral need not be monotone.
theorem retainedEvidence {old kept final : Nat → Prop} {shows : Nat → Nat → Prop}
    (guarded : ∀ s d, old s → shows s d → kept s)
    (survives : ∀ s, kept s → final s) (d : Nat)
    (visible : ∃ s, old s ∧ shows s d) : ∃ s, final s ∧ shows s d := by
  obtain ⟨s, prev, word⟩ := visible
  exact ⟨s, survives s (guarded s d prev word), word⟩

end MissingFields

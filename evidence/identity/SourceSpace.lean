import MeasurePaths

namespace SourceSpace
open MeasurePaths

-- Each base-36 digit occupies one character, with leading zeroes.
def key (n : Nat) := (n / 36, n % 36)
def readKey (p : Nat × Nat) := 36 * p.1 + p.2

theorem fits (n : Nat) (h : n < 36 * 36) :
    (key n).1 < 36 ∧ (key n).2 < 36 := by
  simp only [key]
  omega

theorem inverse (n : Nat) : readKey (key n) = n := by
  simp only [readKey, key]
  omega

theorem noAlias (i j : Nat) (h : key i = key j) : i = j :=
  (inverse i).symm.trans ((congrArg readKey h).trans (inverse j))

-- Add a pair only if its full extension and the extra line fit.
def appendPair (used add cap : Nat) :=
  if used + add + 3 ≤ cap then used + add + 3 else used

theorem budget (used add cap : Nat) (h : used ≤ cap) :
    used ≤ appendPair used add cap ∧ appendPair used add cap ≤ cap := by
  unfold appendPair
  split <;> omega

-- Full anchors in a new layout must contain their old source interval.
theorem evidencePreserved (old fresh : List Slice) (d : Detail) (u n : Nat)
    (e : ∃ s ∈ old, covers s d u n)
    (keep : ∀ s ∈ old, ∃ t ∈ fresh, t.source = s.source ∧ t.lo ≤ s.lo ∧ s.hi ≤ t.hi) :
    ∃ t ∈ fresh, covers t d u n := by
  obtain ⟨s,mem,found⟩ := e
  obtain ⟨t,present,same,left,right⟩ := keep s mem
  exact ⟨t,present,preservingSpan found same left right⟩

end SourceSpace

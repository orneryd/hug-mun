namespace SourceTraces

-- An observation is everything visible to a fixed attribution function.
variable {O : Type}
theorem indistinguishable (f : O → Option Nat) (x : O) (p : Nat) :
    ¬ (f x = some p ∧ f x = none) := by
  rintro ⟨a,b⟩
  rw [a] at b
  contradiction

-- The scope of a quote is a half-open interval in the report.
def parentAt (p start stop i : Nat) : Option Nat :=
  if start ≤ i ∧ i < stop then some p else none

theorem inside (p start stop i : Nat) (h : start ≤ i ∧ i < stop) :
    parentAt p start stop i = some p := by simp [parentAt,h]

theorem outside (p start stop i : Nat) (h : i < start ∨ stop ≤ i) :
    parentAt p start stop i = none := by
  have h' : ¬ (start ≤ i ∧ i < stop) := by omega
  simp [parentAt,h']

def compatible (incoming earlier : List String) : Prop :=
  ∀ t, t ∈ incoming → t ∈ earlier

theorem newNumberBlocks (incoming earlier : List String) (t : String)
    (reported : t ∈ incoming) (missing : t ∉ earlier) :
    ¬ compatible incoming earlier := by
  intro ok
  exact missing (ok t reported)

theorem ambiguous (candidates : List Nat) (p q : Nat)
    (a : p ∈ candidates) (b : q ∈ candidates) (diff : p ≠ q) :
    ¬ ∃ n, ∀ m ∈ candidates, m = n := by
  rintro ⟨n,unique⟩
  exact diff ((unique p a).trans (unique q b).symm)

end SourceTraces

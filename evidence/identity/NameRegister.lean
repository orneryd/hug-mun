namespace NameRegister

inductive Role where
  | site | origin | goal
  deriving DecidableEq

structure Mention where
  report : Nat
  place : Nat
  vehicle : Nat
  role : Role
  deriving DecidableEq

def sitePair (a b : Mention) : Prop :=
  a.report ≠ b.report ∧ a.place = b.place ∧ a.role = .site ∧ b.role = .site

theorem bothSites {a b : Mention} (p : sitePair a b) :
    a.role = .site ∧ b.role = .site := p.2.2

theorem directionExcluded {a b : Mention}
    (d : a.role = .goal ∨ b.role = .origin) : ¬ sitePair a b := by
  intro p
  obtain ⟨ha, hb⟩ := bothSites p
  rcases d with h | h
  · rw [ha] at h
    cases h
  · rw [hb] at h
    cases h

theorem symmetric {a b : Mention} (p : sitePair a b) : sitePair b a :=
  ⟨Ne.symm p.1, p.2.1.symm, p.2.2.2, p.2.2.1⟩

theorem locationInsufficient :
    ∃ a b, sitePair a b ∧ a.vehicle ≠ b.vehicle := by
  exact ⟨⟨1, 3, 7, .site⟩, ⟨2, 3, 8, .site⟩,
    ⟨by decide, rfl, rfl, rfl⟩, by decide⟩

-- Coverage of a preserved page is monotone under append. The policy itself
-- must still establish that its first page is preserved.
def covers (sources page : List Nat) : Prop := ∀ i ∈ sources, i ∈ page

theorem appendKeeps {sources page : List Nat} (extra : List Nat)
    (ok : covers sources page) : covers sources (page ++ extra) :=
  fun i hi => List.mem_append_left extra (ok i hi)

theorem unreachable {sources page : List Nat} {x : Nat}
    (required : x ∈ sources) (missing : x ∉ page) (extra : List Nat)
    (absent : x ∉ extra) : ¬ covers sources (page ++ extra) := by
  intro ok
  exact (List.mem_append.mp (ok x required)).elim missing absent

end NameRegister

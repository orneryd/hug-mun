namespace EntityHops

-- Surface agreement is scoped to a history and a role. Underlying identities
-- are external to this relation and may differ even for matching mentions.
structure Mention where
  scope : Nat
  role : Nat
  text : Nat
  entity : Nat

def linked (a b : Mention) : Prop :=
  a.scope = b.scope ∧ a.role = b.role ∧ a.text = b.text

theorem scopeAndRole {a b : Mention} (h : linked a b) :
    a.scope = b.scope ∧ a.role = b.role := ⟨h.1, h.2.1⟩

theorem noIdentityImplication :
    ∃ a b : Mention, linked a b ∧ a.entity ≠ b.entity :=
  ⟨⟨0,1,2,3⟩, ⟨0,1,2,4⟩, ⟨rfl,rfl,rfl⟩, by decide⟩

-- A world assigns a pair either no eligible relation or one direction.
inductive Relation
  | absent | earlier | later
  deriving DecidableEq

def candidate (ws : List Relation) (d : Relation) : Prop :=
  d ≠ .absent ∧ d ∈ ws

def unanimous (ws : List Relation) (d : Relation) : Prop :=
  candidate ws d ∧ ∀ x ∈ ws, x = d

def provisional (ws : List Relation) (d : Relation) : Prop :=
  candidate ws d ∧ ¬ unanimous ws d

theorem noEmpty {d : Relation} : ¬ unanimous [] d :=
  fun h => List.not_mem_nil h.1.2

theorem blocked {d : Relation} {ws : List Relation} (h : Relation.absent ∈ ws) :
    ¬ unanimous ws d :=
  fun u => u.1.1 (u.2 .absent h).symm

theorem partition {d : Relation} {ws : List Relation} (c : candidate ws d) :
    unanimous ws d ∨ provisional ws d := by
  by_cases h : ∀ x ∈ ws, x = d
  · exact .inl ⟨c,h⟩
  · exact .inr ⟨c, fun u => h u.2⟩

theorem disjoint {d : Relation} {ws : List Relation}
    (u : unanimous ws d) (p : provisional ws d) : False := p.2 u

-- Assumes all allowed alternatives include the actual one.
theorem conditionalSound {d actual : Relation} {ws : List Relation}
    (feasible : actual ∈ ws) (u : unanimous ws d) : actual = d := u.2 actual feasible

theorem recallIfFeasible {actual : Relation} {ws : List Relation}
    (feasible : actual ∈ ws) (eligible : actual ≠ .absent) :
    unanimous ws actual ∨ provisional ws actual :=
  partition ⟨eligible,feasible⟩

-- Set-level append only, assuming the caller can retain the entire union.
theorem appendRetains (base extra : Nat → Prop) {k : Nat} (old : base k) :
    base k ∨ extra k := .inl old

end EntityHops

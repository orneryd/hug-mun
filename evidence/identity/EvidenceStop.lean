namespace EvidenceStop

-- Requirements are history-local typed slots. Support may be provisional.
structure View where
  observed : Nat → Prop
  linked : Nat → Prop
  sound : ∀ k, linked k → observed k
  warning : Prop

def covers (r : List Nat) (available : Nat → Prop) :=
  r ≠ [] ∧ ∀ k ∈ r, available k

def candidate (r : List Nat) (v : View) :=
  covers r v.linked ∧ ¬ v.warning

theorem noEmpty (v : View) : ¬ candidate [] v :=
  fun h => h.1.1 rfl

theorem noFlagged {r : List Nat} {v : View} (w : v.warning) :
    ¬ candidate r v := fun h => h.2 w

theorem noMissing {r : List Nat} {v : View} {k : Nat}
    (asked : k ∈ r) (gap : ¬ v.linked k) : ¬ candidate r v :=
  fun h => gap (h.1.2 k asked)

theorem refines {r : List Nat} {v : View} (h : candidate r v) :
    covers r v.observed :=
  ⟨h.1.1, fun k hk => v.sound k (h.1.2 k hk)⟩

theorem warningRevokes {r : List Nat} {v : View}
    (h : candidate r v) : covers r v.linked ∧ ¬ candidate r {v with warning := True} :=
  ⟨h.1, noFlagged True.intro⟩

-- A successful slot test has no logical implication about unmodeled sources.
theorem counterexample :
    ∃ (v : View) (r required opened : List Nat), candidate r v ∧
       ∃ k ∈ required, k ∉ opened := by
  exact ⟨⟨fun _ => True,fun _ => True,fun _ x => x,False⟩,
      [0],[0,1],[0],⟨⟨by decide,fun _ _ => True.intro⟩,id⟩,
      1,by decide,by decide⟩

theorem kept {seen page : List Nat} {k : Nat} (h : k ∈ seen) :
    k ∈ seen ++ page := List.mem_append_left _ h

theorem allIncludesConditional {firm alt opened : List Nat}
    (h : ∀ k ∈ firm ++ alt, k ∈ opened) :
    ∀ k ∈ firm, k ∈ opened :=
  fun k hk => h k (List.mem_append_left _ hk)

end EvidenceStop

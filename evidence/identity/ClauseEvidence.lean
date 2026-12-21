/- The parser supplies labels. The graph has no authority to validate its own candidates. -/
namespace ClauseEvidence

inductive Mode where
  | statement | question | assumption | conditional | blocked | other
  deriving DecidableEq

structure Row where
  source : Nat
  recorded : Nat
  mode : Mode
  proposedRole : Option Nat
  day : Nat

def visible (known : Nat) (rows : List Row) :=
  rows.filter fun r => decide (r.recorded ≤ known)

def statements (rows : List Row) :=
  rows.filter fun r => decide (r.mode = Mode.statement)

def compatible (wanted : List Nat) (r : Row) : Bool :=
  r.proposedRole.any fun k => wanted.contains k

/-- The addressable result of reading a row has no validated value. -/
structure Lead where
  evidence : Row
  needsBinding : Bool

def read (known : Nat) (rows : List Row) : List Lead :=
  (visible known rows).map fun r => ⟨r, true⟩

theorem separate {r : Row} {rs : List Row} (h : r ∈ statements rs) :
    r ∈ rs ∧ r.mode = Mode.statement := by
  simpa [statements] using h

theorem retain {r : Row} {rs : List Row} {k : Nat} (h : r ∈ rs) (t : r.recorded ≤ k) :
    (⟨r,true⟩ : Lead) ∈ read k rs := by
  apply List.mem_map.mpr
  exact ⟨r, List.mem_filter.mpr ⟨h, decide_eq_true t⟩, rfl⟩

theorem needsEvidence {x : Lead} {rs : List Row} {k : Nat} (h : x ∈ read k rs) :
    x.needsBinding = true ∧ x.evidence.recorded ≤ k := by
  obtain ⟨r,hr,rfl⟩ := List.mem_map.mp h
  exact ⟨rfl, of_decide_eq_true (List.mem_filter.mp hr).2⟩

theorem absentRole (rs : List Nat) (r : Row) (missing : r.proposedRole = none) :
    compatible rs r = false := by
  simp [compatible, missing]

theorem questionExcluded (rs : List Row) (r : Row) (h : r.mode = Mode.question) :
    r ∉ statements rs := by
  simp [statements, h]

theorem roleIndependent (rs : List Nat) (r : Row) (m : Mode) :
    compatible rs {r with mode := m} = compatible rs r := rfl
end ClauseEvidence

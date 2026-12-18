import PairGate
namespace Joint
open Lean

structure Input where
  scope : String
  scopeA : String
  scopeB : String
  turnA : Nat
  turnB : Nat
  loA : Nat
  hiA : Nat
  lenA : Nat
  loB : Nat
  hiB : Nat
  lenB : Nat
  distinctText : Bool
  withinTurn : Bool
  size : Nat
  locked : Bool
  vote : Nat
  slotA : Nat
  slotB : Nat
  dayA : Nat
  dayB : Nat
  deriving FromJson

-- One ballot for an entire pair. No cross-combination of different slots.
def chosen (x : Input) := PairGate.pick true x.size x.locked x.vote

def bound (x : Input) : Bool := decide (
  0 < chosen x ∧ x.slotA = chosen x ∧ x.slotB = chosen x ∧
  x.scope ≠ "" ∧ x.scopeA = x.scope ∧ x.scopeB = x.scope ∧
  x.turnA > 0 ∧ x.turnB > 0 ∧ x.distinctText = true ∧
  x.loA < x.hiA ∧ x.hiA ≤ x.lenA ∧ x.loB < x.hiB ∧ x.hiB ≤ x.lenB)

def ready (x : Input) : Bool := decide (bound x = true ∧
  (x.turnA ≠ x.turnB ∨ (x.withinTurn = true ∧ x.lenA = x.lenB ∧
  (x.hiA ≤ x.loB ∨ x.hiB ≤ x.loA))))

def gap (x : Input) : Option Nat :=
  if ready x ∧ 0 < x.dayA ∧ x.dayA ≤ x.dayB ∧ x.dayB ≤ 3652059
  then some (x.dayB - x.dayA) else none

theorem jointChoice (x : Input) (h : ready x = true) :
    0 < chosen x ∧ chosen x ≤ x.size ∧ x.slotA = chosen x ∧ x.slotB = chosen x := by
  simp only [ready, bound, decide_eq_true_eq] at h
  exact ⟨h.1.1, PairGate.inBounds true x.locked x.size x.vote,h.1.2.1,h.1.2.2.1⟩

theorem noMix (x : Input) (h : x.slotA ≠ x.slotB) : ready x = false := by
  cases r : ready x with
  | false => rfl
  | true =>
    obtain ⟨_,_,a,b⟩ := jointChoice x r
    exact False.elim (h (a.trans b.symm))

theorem locality (x : Input) (h : ready x = true) :
    x.scopeA = x.scope ∧ x.scopeB = x.scope ∧ x.distinctText = true ∧
    x.loA < x.hiA ∧ x.hiA ≤ x.lenA ∧ x.loB < x.hiB ∧ x.hiB ≤ x.lenB := by
  simp only [ready,bound,decide_eq_true_eq] at h
  obtain ⟨⟨_,_,_,_,a,b,_,_,rest⟩,_⟩ := h
  exact ⟨a,b,rest⟩

theorem separate (x : Input) (h : ready x = true) (t : x.turnA = x.turnB) :
    x.withinTurn = true ∧ x.lenA = x.lenB ∧ (x.hiA ≤ x.loB ∨ x.hiB ≤ x.loA) := by
  simp [ready,t] at h
  exact h.2

theorem overlap (x : Input) (t : x.turnA = x.turnB) (a : x.loA < x.hiB)
    (b : x.loB < x.hiA) : ready x = false := by
  simp [ready,t,Nat.not_le.mpr b,Nat.not_le.mpr a]

theorem sameTurnAllowed (x : Input) (h : bound x = true) (w : x.withinTurn = true)
    (l : x.lenA = x.lenB) (d : x.hiA ≤ x.loB ∨ x.hiB ≤ x.loA) :
    ready x = true := by simp [ready,h,w,l,d]

theorem lockedChoice (x : Input) (l : x.locked = true) (h : x.size > 0) :
    chosen x = 1 := by simp [chosen,l,PairGate.immutable true _ _ h]

theorem abstain (x : Input) (l : x.locked = false) (v : x.vote = 0) :
    ready x = false := by simp [ready,bound,chosen,l,v,PairGate.abstain]

theorem independentOfDays (x : Input) (i j : Nat) :
    ready {x with dayA := i, dayB := j} = ready x := rfl

theorem elapsed (x : Input) (n : Nat) (h : gap x = some n) :
    ready x = true ∧ 0 < x.dayA ∧ x.dayB ≤ 3652059 ∧ n + x.dayA = x.dayB := by
  unfold gap at h
  split at h
  · rename_i g
    injection h with hn
    exact ⟨g.1,g.2.1,g.2.2.2,by omega⟩
  · contradiction


-- Certificate for the entire ordered set of pieces cut from a single report.
abbrev Piece := Nat × Nat

def checkPieces (limit : Nat) (cursor : Nat) : List Piece → Bool
  | [] => true
  | p :: ps => decide (cursor ≤ p.1 ∧ p.1 < p.2 ∧ p.2 ≤ limit) &&
    checkPieces limit p.2 ps

theorem boundedPieces (n i : Nat) (ps : List Piece) (h : checkPieces n i ps = true) :
    ∀ p ∈ ps, i ≤ p.1 ∧ p.1 < p.2 ∧ p.2 ≤ n := by
  induction ps generalizing i with
  | nil => simp
  | cons a rest ih =>
    simp only [checkPieces, Bool.and_eq_true, decide_eq_true_eq] at h
    intro p hp
    rcases List.mem_cons.mp hp with rfl | later
    · exact h.1
    · obtain ⟨lo, size, hi⟩ := ih a.2 h.2 p later
      obtain ⟨start,stop,_⟩ := h.1
      exact ⟨by omega,size,hi⟩

theorem disjointPieces (n i : Nat) (ps : List Piece) (h : checkPieces n i ps = true) :
    ps.Pairwise (fun p q => p.2 ≤ q.1) := by
  induction ps generalizing i with
  | nil => exact .nil
  | cons a rest ih =>
    simp only [checkPieces, Bool.and_eq_true] at h
    exact .cons (fun p hp => (boundedPieces n a.2 rest h.2 p hp).1) (ih a.2 h.2)

example : checkPieces 8 0 [(0,4),(4,8)] = true := by decide
example : checkPieces 8 0 [(0,5),(4,8)] = false := by decide
example : checkPieces 8 0 [(2,2)] = false := by decide
example : checkPieces 8 0 [(0,9)] = false := by decide

end Joint

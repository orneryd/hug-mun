import Std

namespace SelectiveOpen

-- A row is identified by its immutable position within a single packet.
-- Offsets are relative to that row's original assertion.
structure Edit where
  row : Nat
  lo : Nat
  hi : Nat
  width : Nat

def editOK (n : Nat) (e : Edit) : Bool :=
  decide (e.row < n ∧ e.lo < e.hi ∧ e.hi ≤ e.width ∧ e.hi - e.lo < e.width)

def cost (e : Edit) : Nat := e.width - (e.hi - e.lo)

def accept (n base shown : Nat) (xs : List Edit) : Bool :=
  xs.all (editOK n) &&
  decide ((xs.map Edit.row).Nodup ∧ base + (xs.map cost).sum = shown ∧ shown ≤ 16000)

theorem account {n base shown xs} (h : accept n base shown xs = true) :
    (xs.map Edit.row).Nodup ∧ base + (xs.map cost).sum = shown ∧ shown ≤ 16000 := by
  simpa using (Bool.and_eq_true_iff.mp h).2

theorem preserves {n base shown xs} (h : accept n base shown xs = true)
    {e : Edit} (he : e ∈ xs) {p : Nat} (lo : e.lo ≤ p) (hi : p < e.hi) :
    e.row < n ∧ p < e.width ∧ e.lo ≤ p ∧ 0 < cost e := by
  have ok := (List.all_eq_true.mp (Bool.and_eq_true_iff.mp h).1) e he
  simp only [editOK, decide_eq_true_eq] at ok
  unfold cost
  omega

-- Reopening only widens a slice. Both lookups share the same source table.
def atOffset (body : Nat → Nat → Char) (row lo hi offset : Nat) : Option Char :=
  if offset < hi - lo then some (body row (lo + offset)) else none

theorem sameSource (body : Nat → Nat → Char) {e : Edit} {n base shown xs}
    (h : accept n base shown xs = true) (he : e ∈ xs) {i : Nat}
    (visible : i < e.hi - e.lo) :
    atOffset body e.row e.lo e.hi i = atOffset body e.row 0 e.width (e.lo+i) := by
  have w := (preserves h he (p := e.lo+i) (by omega) (by omega)).2.1
  simp [atOffset, visible, w]

theorem noDoubleCharge {n base shown xs} (h : accept n base shown xs = true)
    {e f : Edit} (he : e ∈ xs) (hf : f ∈ xs) (eq : e.row = f.row) : e = f := by
  have nd := (account h).1
  clear h
  induction xs with
  | nil => simp at he
  | cons x tail ih =>
    simp only [List.map_cons, List.nodup_cons] at nd
    rcases List.mem_cons.mp he with rfl | ht
    · rcases List.mem_cons.mp hf with rfl | hf
      · rfl
      · exact False.elim (nd.1 (List.mem_map.mpr ⟨f, hf, eq.symm⟩))
    · rcases List.mem_cons.mp hf with rfl | hf
      · exact False.elim (nd.1 (List.mem_map.mpr ⟨e, ht, eq⟩))
      · exact ih ht hf nd.2

end SelectiveOpen

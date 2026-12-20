import Lean

namespace SourceInventory

structure Span where
  turn : Nat
  lo : Nat
  hi : Nat

def before (a b : Span) : Prop :=
  a.turn < b.turn ∨ (a.turn = b.turn ∧ a.hi ≤ b.lo)

instance (a b : Span) : Decidable (before a b) := by
  unfold before
  infer_instance

def valid (prev : Span) : List Span → Bool
  | [] => true
  | x :: xs => decide (before prev x ∧ x.lo < x.hi) && valid x xs

theorem follows {a b c : Span} (h : before a b) (k : before b c)
    (pos : b.lo < b.hi) : before a c := by
  unfold before at *
  omega

theorem forward {p : Span} {xs : List Span} (h : valid p xs = true) :
    ∀ x ∈ xs, before p x ∧ x.lo < x.hi := by
  induction xs generalizing p with
  | nil => simp
  | cons x xs ih =>
    simp only [valid, Bool.and_eq_true, decide_eq_true_eq] at h
    intro y hy
    rcases List.mem_cons.mp hy with rfl | rest
    · exact h.1
    · obtain ⟨k,l⟩ := ih h.2 y rest
      exact ⟨follows h.1.1 k h.1.2, l⟩

theorem disjoint {p : Span} {xs : List Span} (h : valid p xs = true) :
    xs.Pairwise before := by
  induction xs generalizing p with
  | nil => exact .nil
  | cons x xs ih =>
    simp only [valid, Bool.and_eq_true] at h
    exact .cons (fun y hy => (forward h.2 y hy).1) (ih h.2)

theorem unique {p : Span} {xs : List Span} (h : valid p xs = true) : xs.Nodup := by
  induction xs generalizing p with
  | nil => simp
  | cons x xs ih =>
    simp only [valid, Bool.and_eq_true, decide_eq_true_eq] at h
    refine List.nodup_cons.mpr ⟨?_,ih h.2⟩
    intro mem
    have b := (forward h.2 x mem).1
    unfold before at b
    omega

def bill (index : Nat) : List Span → Nat
  | [] => 0
  | x :: xs => x.hi - x.lo + (if index < 36 then 3 else 4) + bill (index + 1) xs

theorem bound (n : Nat) (xs : List Span) :
    3 * xs.length ≤ bill n xs := by
  induction xs generalizing n with
  | nil => simp [bill]
  | cons x xs ih =>
    have h := ih (n+1)
    simp only [bill,List.length_cons]
    split <;> omega

def pick : List (Nat × Bool) → Option Nat
  | [] => none
  | (i,ok) :: rest => if ok then some i else pick rest

theorem verified {xs : List (Nat × Bool)} {i : Nat} (h : pick xs = some i) :
    (i,true) ∈ xs := by
  induction xs with
  | nil => contradiction
  | cons x xs ih =>
    rcases x with ⟨k,b⟩
    cases b
    · exact List.mem_cons_of_mem _ (ih h)
    · simp [pick] at h
      simp [h]

theorem noAlternative {xs : List (Nat × Bool)} (h : pick xs = none) :
    ∀ i, (i,true) ∉ xs := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    rcases x with ⟨k,b⟩
    cases b
    · simp [ih h]
    · simp [pick] at h

-- Natural ranks stand for a fixed ordering of the statement scores.
def peak : List Nat → Nat
  | [] => 0
  | x :: xs => max x (peak xs)

theorem witnessed {xs : List Nat} {t : Nat} (ht : 0 < t) :
    t ≤ peak xs ↔ ∃ x ∈ xs, t ≤ x := by
  induction xs with
  | nil => simp [peak, Nat.not_le.mpr ht]
  | cons x xs ih =>
    have step : t ≤ max x (peak xs) ↔ t ≤ x ∨ t ≤ peak xs := by omega
    simp only [peak, step, ih, List.mem_cons]
    constructor
    · rintro (h | ⟨y,hy,h⟩)
      · exact ⟨x, Or.inl rfl, h⟩
      · exact ⟨y, Or.inr hy, h⟩
    · rintro ⟨y,rfl | hy,h⟩
      · exact Or.inl h
      · exact Or.inr ⟨y,hy,h⟩

end SourceInventory

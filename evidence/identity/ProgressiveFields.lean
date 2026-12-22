import Std

namespace ProgressiveFields
structure Read where
  ids : List Nat
  roles : List Nat
  cost : Nat

def pending (goal : List Nat) (xs : List Read) (f : Nat) :=
  f ∈ goal ∧ ∀ x ∈ xs, f ∉ x.roles

def shown (xs : List Read) (k : Nat) := ∃ x ∈ xs, k ∈ x.ids

def complete (need : List Nat) (xs : List Read) := ∀ k ∈ need, shown xs k

theorem nextRole (goal : List Nat) (xs : List Read) (x : Read) (f : Nat) :
    pending goal (xs ++ [x]) f ↔ pending goal xs f ∧ f ∉ x.roles := by
  constructor
  · intro h
    exact ⟨⟨h.1, fun y hy => h.2 y (List.mem_append_left _ hy)⟩, h.2 x (by simp)⟩
  · rintro ⟨h, missing⟩
    refine ⟨h.1, ?_⟩
    intro y hy
    simp at hy
    rcases hy with prior | rfl
    · exact h.2 y prior
    · exact missing

theorem decreasing (goal : List Nat) (xs ys : List Read) (f : Nat)
    (h : pending goal (xs ++ ys) f) : pending goal xs f :=
  ⟨h.1, fun x hx => h.2 x (List.mem_append_left ys hx)⟩

theorem retain (xs ys : List Read) (k : Nat) (h : shown xs k) : shown (xs ++ ys) k := by
  obtain ⟨x,hx,hk⟩ := h
  exact ⟨x,List.mem_append_left ys hx,hk⟩

theorem groupAtomic (xs : List Read) (x : Read) (h : x ∈ xs) :
    complete x.ids xs := fun _ hk => ⟨x,h,hk⟩

theorem coverage (xs ys : List Read) (h : xs.Perm ys) (need : List Nat) :
    complete need xs ↔ complete need ys := by
  simp only [complete,shown,h.mem_iff]

theorem sameRoles (xs ys : List Read) (h : xs.Perm ys) (goal : List Nat) (f : Nat) :
    pending goal xs f ↔ pending goal ys f := by
  simp only [pending,h.mem_iff]

theorem charge (xs ys : List Read) (h : xs.Perm ys) :
    (xs.map Read.cost).sum = (ys.map Read.cost).sum := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [ih]
  | swap => simp [Nat.add_left_comm]
  | trans _ _ h1 h2 => exact h1.trans h2

theorem finiteStep (xs ys : List Read) (x : Read) (h : xs.Perm (x :: ys)) :
    ys.length < xs.length := by
  rw [h.length_eq]
  simp

theorem upperBound (base fresh stale : Nat) (h : fresh ≤ stale) :
    base + 3 * fresh ≤ base + 3 * stale := by omega

theorem premature :
    ∃ (goal need : List Nat) (front rest : List Read),
      goal ≠ [] ∧ (∀ f, ¬ pending goal front f) ∧ ¬ complete need front ∧
      complete need (front ++ rest) := by
  refine ⟨[0], [0,1], [⟨[0],[0],1⟩], [⟨[1],[0],1⟩], ?_⟩
  simp [pending,complete,shown]

end ProgressiveFields

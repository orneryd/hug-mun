import Lean
namespace ParallelSearch

def weave : List Nat → List Nat → List Nat
  | [], ys => ys
  | x :: xs, [] => x :: xs
  | x :: xs, y :: ys => x :: y :: weave xs ys

theorem channels (z : Nat) (xs ys : List Nat) :
    z ∈ weave xs ys ↔ z ∈ xs ∨ z ∈ ys := by
  induction xs generalizing ys with
  | nil => simp [weave]
  | cons x xs ih =>
    cases ys with
    | nil => simp [weave]
    | cons y ys =>
      simp only [weave, List.mem_cons, ih]
      simp only [or_assoc, or_left_comm]

def pack (cost : Nat → Nat) : List Nat → List Nat → Nat → Nat → List Nat
  | [], _, _, _ => []
  | _ :: _, _, 0, _ => []
  | x :: xs, seen, n+1, b =>
    if x ∈ seen ∨ b < cost x then pack cost xs seen (n+1) b
    else x :: pack cost xs (x :: seen) n (b - cost x)

def merge (cost : Nat → Nat) (a b : List Nat) (n budget : Nat) :=
  pack cost (weave a b) [] n budget

variable (cost : Nat → Nat)

theorem bounds (xs seen : List Nat) (n b : Nat) :
    (pack cost xs seen n b).length ≤ n ∧ ((pack cost xs seen n b).map cost).sum ≤ b := by
  induction xs generalizing seen n b with
  | nil => simp [pack]
  | cons x xs ih =>
    cases n with
    | zero => simp [pack]
    | succ n =>
      simp only [pack]
      split
      · exact ih seen (n+1) b
      · have h := ih (x::seen) n (b - cost x)
        simp only [List.length_cons, List.map_cons, List.sum_cons]
        omega

theorem origin (xs seen : List Nat) (n b z : Nat)
    (h : z ∈ pack cost xs seen n b) : z ∈ xs ∧ z ∉ seen := by
  induction xs generalizing seen n b with
  | nil => simp [pack] at h
  | cons x xs ih =>
    cases n with
    | zero => simp [pack] at h
    | succ n =>
      simp only [pack] at h
      split at h
      · obtain ⟨a,c⟩ := ih _ _ _ h
        exact ⟨List.mem_cons_of_mem _ a,c⟩
      · rename_i good
        cases List.mem_cons.mp h with
        | inl eq => subst z; exact ⟨List.mem_cons_self,fun a => good (.inl a)⟩
        | inr tail =>
          obtain ⟨a,c⟩ := ih _ _ _ tail
          exact ⟨List.mem_cons_of_mem _ a,fun k => c (List.mem_cons_of_mem _ k)⟩

theorem unique (xs seen : List Nat) (n b : Nat) : (pack cost xs seen n b).Nodup := by
  induction xs generalizing seen n b with
  | nil => simp [pack]
  | cons x xs ih =>
    cases n with
    | zero => simp [pack]
    | succ n =>
      simp only [pack]
      split
      · apply ih
      · apply List.nodup_cons.mpr
        exact ⟨fun h => (origin cost xs _ _ _ x h).2 List.mem_cons_self, ih _ _ _⟩

theorem retrieved (a b : List Nat) (n budget z : Nat)
    (h : z ∈ merge cost a b n budget) : z ∈ a ∨ z ∈ b :=
  (channels z a b).mp (origin cost _ _ _ _ _ h).1

theorem priority (x : Nat) (a b : List Nat) (n budget : Nat) (h : cost x ≤ budget) :
    (merge cost (x::a) b (n+1) budget).head? = some x := by
  cases b <;> simp [merge, weave, pack, Nat.not_lt.mpr h]

-- A shortlist may never turn two feasible identities into a unique match.
def issue (pool feasible : List Nat) (conflict : Bool) : Option Nat :=
  match feasible with
  | [x] => if x ∈ pool ∧ ¬conflict then some x else none
  | _ => none

theorem verified (p f : List Nat) (c : Bool) (x : Nat)
    (h : issue p f c = some x) : f = [x] ∧ x ∈ p ∧ ¬c := by
  unfold issue at h
  split at h
  · split at h
    · cases h; exact ⟨rfl, by assumption⟩
    · contradiction
  · contradiction

theorem ambiguous (p : List Nat) (x y : Nat) (rest : List Nat) (c : Bool) :
    issue p (x::y::rest) c = none := rfl
end ParallelSearch

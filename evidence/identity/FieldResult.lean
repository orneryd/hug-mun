/- Rows come from a single bound field. Provenance, authorization and
   completeness of the candidate set are external assumptions. -/
namespace FieldResult

structure Row where
  received : Nat
  expires : Nat
  start : Nat
  stop : Nat
  retired : Bool

def current (known effective : Nat) (r : Row) : Bool :=
  decide (r.received ≤ known ∧ known < r.expires ∧ r.start ≤ effective ∧
    effective < r.stop ∧ r.retired = false)

theorem valid {k t : Nat} {r : Row} (h : current k t r = true) :
    r.received ≤ k ∧ k < r.expires ∧ r.start ≤ t ∧ t < r.stop ∧ r.retired = false := by
  simpa [current] using h

theorem noResurrection {k t : Nat} {r : Row} (gone : r.retired = true) :
    current k t r = false := by
  simp [current, gone]

theorem futureHidden (k t : Nat) (xs : List Row) (r : Row) (later : k < r.received) :
    (xs ++ [r]).filter (current k t) = xs.filter (current k t) := by
  simp [current, Nat.not_le.mpr later]

def project (xs : List Nat) : Option Nat :=
  match xs with
  | [] => none
  | x :: rest => if rest.all (· == x) then some x else none

theorem consensus {xs : List Nat} {x : Nat} (h : project xs = some x) :
    x ∈ xs ∧ ∀ y ∈ xs, y = x := by
  cases xs with
  | nil => simp [project] at h
  | cons a as' =>
    simp only [project] at h
    split at h
    · rename_i agree
      have eq := Option.some.inj h
      subst x
      refine ⟨by simp, fun y hy => ?_⟩
      rcases List.mem_cons.mp hy with hy | hy
      · exact hy
      · exact eq_of_beq (List.all_eq_true.mp agree y hy)
    · contradiction

theorem conflict {xs : List Nat} {a b : Nat} (ha : a ∈ xs) (hb : b ∈ xs) (ne : a ≠ b) :
    project xs = none := by
  cases eq : project xs with
  | none => rfl
  | some v =>
    have all := (consensus eq).2
    exact False.elim (ne ((all a ha).trans (all b hb).symm))

def direct (held : Bool) (roots values : List Nat) : Option Nat :=
  if held = false ∧ (∃ a ∈ roots, ∃ b ∈ roots, a ≠ b) then project values else none

theorem independent {held : Bool} {roots values : List Nat} {v : Nat}
    (h : direct held roots values = some v) :
    held = false ∧ (∃ a ∈ roots, ∃ b ∈ roots, a ≠ b) ∧ ∀ x ∈ values, x = v := by
  unfold direct at h
  split at h
  · rename_i ok
    exact ⟨ok.1, ok.2, (consensus h).2⟩
  · contradiction

end FieldResult

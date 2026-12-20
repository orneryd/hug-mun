import Std

namespace RoleMatch

structure Roles where
  actor : Nat
  action : Nat
  patient : Nat
  risk : Bool

-- Zero is unknown. Identifiers have already been resolved in their speaker scope.
def compatible (q e : Roles) (scope anchors : Bool) : Bool :=
  decide (q.actor ≠ 0 ∧ q.action ≠ 0 ∧ q.patient ≠ 0 ∧
    q.actor = e.actor ∧ q.action = e.action ∧ q.patient = e.patient) &&
    scope && anchors && !q.risk && !e.risk

def choose (eligible : Nat) : Nat := if eligible = 1 then 1 else 0
def unanimous (total same : Nat) : Nat := if total > 0 ∧ same = total then 1 else 0

theorem complete {q e s a} (ok : compatible q e s a = true) :
    q.actor ≠ 0 ∧ q.action ≠ 0 ∧ q.patient ≠ 0 ∧
    q.actor = e.actor ∧ q.action = e.action ∧ q.patient = e.patient := by
  simp only [compatible, Bool.and_eq_true, decide_eq_true_eq] at ok
  exact ok.1.1.1.1

theorem qualified {q e s a} (ok : compatible q e s a = true) :
    s = true ∧ a = true ∧ q.risk = false ∧ e.risk = false := by
  simp [compatible] at ok
  exact ⟨ok.1.1.1.2,ok.1.1.2,ok.1.2,ok.2⟩

theorem reversal {q e s a} (swapped : q.actor = e.patient) (different : q.actor ≠ q.patient) :
    compatible q e s a = false := by
  cases h : compatible q e s a with
  | false => rfl
  | true => exact False.elim (different (swapped.trans (complete h).2.2.2.2.2.symm))

theorem single {n : Nat} : choose n = 1 ↔ n = 1 := by
  simp [choose]

theorem supported {n k : Nat} : unanimous n k = 1 ↔ n > 0 ∧ k = n := by
  simp [unanimous]

theorem dissent {n k : Nat} (missing : k < n) : unanimous n k = 0 := by
  simp [unanimous,Nat.ne_of_lt missing]

-- Each row describes two distinct assignments and lists the reports on which they differ.
def distinguishes (diff : List (List Nat)) (tests : List Nat) : Prop :=
  ∀ row ∈ diff, ∃ i ∈ row, i ∈ tests

def certificate (diff hits : List (List Nat)) (tests : List Nat) : Bool :=
  decide tests.Nodup && tests.all (fun i => decide ([i] ∈ diff)) &&
  decide (diff.length = hits.length) &&
  hits.all (fun row => row.any (fun i => decide (i ∈ tests)))

theorem enough {diff hits tests} (ok : certificate diff hits tests = true) :
    distinguishes hits tests := by
  simp only [certificate, Bool.and_eq_true, List.all_eq_true, List.any_eq_true,
    decide_eq_true_eq] at ok
  exact ok.2

theorem lower (required available : List Nat) (nd : required.Nodup)
    (sub : required ⊆ available) : required.length ≤ available.length := by
  induction required generalizing available with
  | nil => simp
  | cons a xs ih =>
    have ha : a ∈ available := sub (by simp)
    have next : xs ⊆ available.erase a := by
      intro x hx
      have ne : x ≠ a := by
        intro eq
        exact (List.nodup_cons.mp nd).1 (eq ▸ hx)
      exact (List.mem_erase_of_ne ne).mpr (sub (by simp [hx]))
    have bound := ih _ (List.nodup_cons.mp nd).2 next
    have pos := List.length_pos_of_mem ha
    rw [List.length_erase_of_mem ha] at bound
    simp only [List.length_cons]
    omega

theorem minimum {diff hits tests} (ok : certificate diff hits tests = true)
    (other : List Nat) (works : distinguishes diff other) : tests.length ≤ other.length := by
  simp only [certificate, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at ok
  apply lower _ _ ok.1.1.1
  intro x hx
  obtain ⟨i,hi,h⟩ := works [x] (ok.1.1.2 x hx)
  simp only [List.mem_singleton] at hi
  exact hi ▸ h

end RoleMatch

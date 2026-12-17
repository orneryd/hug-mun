import Dual

namespace HistoryContext
open Lean Dual

structure Action where
  scope : String
  topic : String
  turn : Nat
  id : String
  happened : Bool
  deriving FromJson, ToJson, DecidableEq

def fits (now old : Action) : Prop :=
  now.topic ≠ "" ∧ now.scope ≠ "" ∧ old.scope = now.scope ∧
  old.topic = now.topic ∧ old.happened = true ∧ old.id ≠ "" ∧ old.turn < now.turn

instance (now old : Action) : Decidable (fits now old) := by
  unfold fits
  infer_instance

/-- Scan newest first. A selection advances the cutoff to the selected turn. -/
def pick : Nat → Action → List Action → List Action
  | 0, _, _ => []
  | _+1, _, [] => []
  | n+1, now, x :: xs =>
    if fits now x then x :: pick n x xs else pick (n+1) now xs

variable (n : Nat) (now : Action) (xs : List Action)

theorem bounded : (pick n now xs).length ≤ n := by
  induction xs generalizing now n with
  | nil => cases n <;> simp [pick]
  | cons x xs ih =>
    cases n with
    | zero => simp [pick]
    | succ n =>
      simp only [pick]
      split
      · simpa using ih n x
      · exact ih _ _

theorem sourced (a : Action) (h : a ∈ pick n now xs) :
    a ∈ xs ∧ fits now a := by
  induction xs generalizing n now with
  | nil => cases n <;> simp [pick] at h
  | cons x xs ih =>
    cases n with
    | zero => simp [pick] at h
    | succ n =>
      simp only [pick] at h
      split at h
      · rcases List.mem_cons.mp h with eq | rest
        · subst a
          exact ⟨List.mem_cons_self,by assumption⟩
        · obtain ⟨m,q⟩ := ih n x rest
          refine ⟨List.mem_cons_of_mem _ m,?_⟩
          unfold fits at *
          grind
      · obtain ⟨m,q⟩ := ih (n+1) now h
        exact ⟨List.mem_cons_of_mem _ m,q⟩

theorem strict : (pick n now xs).Pairwise (fun x y => y.turn < x.turn) := by
  induction xs generalizing n now with
  | nil => cases n <;> simp [pick]
  | cons x xs ih =>
    cases n with
    | zero => simp [pick]
    | succ n =>
      simp only [pick]
      split
      · apply List.pairwise_cons.mpr
        exact ⟨fun y hy => (sourced n x xs y hy).2.2.2.2.2.2.2,ih n x⟩
      · exact ih _ _

theorem noLookahead (future : List Action) (h : ∀ y ∈ future, now.turn ≤ y.turn) :
    pick n now (future ++ xs) = pick n now xs := by
  induction future with
  | nil => rfl
  | cons x rest ih =>
    have no : ¬ fits now x := fun e =>
      Nat.not_lt.mpr (h x List.mem_cons_self) e.2.2.2.2.2.2
    cases n with
    | zero => simp [pick]
    | succ n =>
      simp only [List.cons_append,pick,no,if_false]
      exact ih (fun y hy => h y (List.mem_cons_of_mem _ hy))

theorem skipOther (x : Action)
    (h : x.scope ≠ now.scope ∨ x.topic ≠ now.topic ∨ x.happened = false) :
    pick n now (x :: xs) = pick n now xs := by
  have no : ¬ fits now x := by unfold fits; grind
  cases n <;> simp [pick,no]

theorem latest (order : xs.Pairwise (fun x y => y.turn ≤ x.turn))
    (a : Action) (h : (pick (n+1) now xs).head? = some a) :
    ∀ y ∈ xs, fits now y → y.turn ≤ a.turn := by
  induction xs with
  | nil => simp [pick] at h
  | cons x xs ih =>
    obtain ⟨first,tail⟩ := List.pairwise_cons.mp order
    intro y hy good
    simp only [pick] at h
    split at h
    · cases h
      rcases List.mem_cons.mp hy with rfl | m
      · exact Nat.le_refl _
      · exact first y m
    · rcases List.mem_cons.mp hy with rfl | m
      · contradiction
      · exact ih tail h y m good

/-- A model can change only the proposed code. The host supplies both references
    and support from the current clauses. -/
def advise (view : View) (p : Pair) (vote : String) := suggest view {p with vote}

variable (v : View) (p : Pair) (vote : String)
theorem localSupport (link : Link) (h : admit {p with vote} = some link) :
    link.src = p.a.id ∧ link.dst = p.b.id ∧ link.code ∈ p.support := by
  obtain ⟨q,rfl⟩ := accepted h
  exact ⟨rfl,rfl,q.2.2.2.1⟩

theorem noBorrow (absent : vote ∉ p.support) : advise v p vote = v := by
  have no : ¬ admits {p with vote} := fun h => absent h.2.2.2.1
  simp [advise,suggest,admit,no]

theorem invariant (proposals : List (Pair × String)) :
    (proposals.foldl (fun z r => advise z r.1 r.2) v).log = v.log := by
  induction proposals generalizing v with
  | nil => rfl
  | cons x xs ih =>
    rw [List.foldl_cons, ih]
    exact preservesLog v _

theorem rememberOnly (e : Occurrence.Event) (fresh : Occurrence.clock v.log < e.recorded)
    (src : e.source ≠ "") (known : Nat) (obj field : String) :
    Occurrence.post [] (advise v p vote).log e = ⟨e,[]⟩ :: v.log ∧
    Occurrence.read (Occurrence.post [] (advise v p vote).log e) known obj field =
      Occurrence.read v.log known obj field := by
  rw [advise, preservesLog]
  exact ⟨by rw [Occurrence.history [] _ _ fresh src,Occurrence.unauthorized],
    Occurrence.noWrite [] _ _ _ _ _ (Occurrence.unauthorized e)⟩
end HistoryContext

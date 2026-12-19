import Lean
open Lean
namespace AnswerGate

-- The lead supplies only a locator. Evidence and values live in a separate ledger.
structure Fact where
  id : Nat
  scope : Nat
  role : Nat
  value : Nat
  grounded : Bool
  matched : Bool
  checked : Bool
  deriving FromJson, DecidableEq

structure Query where
  scope : Nat
  role : Nat
  lead : Nat
  facts : List Fact
  deriving FromJson

def valid (q : Query) (f : Fact) : Bool :=
  decide (0 < f.id ∧ 0 < q.scope ∧ f.scope = q.scope ∧ 0 < q.role ∧
    f.role = q.role ∧ f.grounded = true ∧ f.matched = true ∧ f.checked = true)

def pool (q : Query) := q.facts.filter (valid q)

def choose (q : Query) : Option Fact :=
  match pool q with
  | [f] => if f.id = q.lead then some f else none
  | _ => none

theorem leadCannotChangePool (q : Query) (k : Nat) :
    pool {q with lead := k} = pool q := rfl

theorem singleton (q : Query) (f : Fact) (h : choose q = some f) :
    pool q = [f] ∧ f.id = q.lead := by
  unfold choose at h
  split at h
  · rename_i x hx
    split at h
    · cases h
      exact ⟨hx,by assumption⟩
    · contradiction
  · contradiction

theorem evidence (q : Query) (f : Fact) (h : choose q = some f) :
    f ∈ q.facts ∧ valid q f = true := by
  have a : f ∈ pool q := by rw [(singleton q f h).1]; simp
  exact List.mem_filter.mp a

theorem supported (q : Query) (f : Fact) (h : choose q = some f) :
    f.scope = q.scope ∧ f.role = q.role ∧ f.grounded = true ∧
    f.matched = true ∧ f.checked = true := by
  have a := of_decide_eq_true (show decide _ = true from (evidence q f h).2)
  exact ⟨a.2.2.1,a.2.2.2.2⟩

theorem ambiguous (q : Query) (h : 1 < (pool q).length) : choose q = none := by
  cases e : choose q with
  | none => rfl
  | some f => simp [(singleton q f e).1] at h

theorem sameAnswer (q : Query) (k : Nat) (x y : Fact)
    (a : choose q = some x) (b : choose {q with lead := k} = some y) : x = y := by
  have p := (singleton _ _ b).1
  rw [leadCannotChangePool, (singleton _ _ a).1] at p
  simpa using p

theorem noDeadlineAsOccurrence (q : Query) (f : Fact) (h : choose q = some f)
    (r : q.role = 1) : f.role ≠ 5 := by
  rw [(supported q f h).2.1,r]
  decide

structure Trial where
  left : Query
  right : Query
  deriving FromJson

def elapsed (x y : Fact) : Option Nat :=
  if x.scope = y.scope ∧ x.id ≠ y.id ∧ 0 < x.value ∧ 0 < y.value ∧
    x.role ≤ 5 ∧ y.role ≤ 5 then
    some (x.value - y.value + (y.value - x.value))
  else none

def answer (t : Trial) : Option Nat :=
  match choose t.left, choose t.right with
  | some x, some y => elapsed x y
  | _, _ => none

theorem endpoints (t : Trial) (n : Nat) (h : answer t = some n) :
    ∃ x y, choose t.left = some x ∧ choose t.right = some y ∧
    x.scope = y.scope ∧ x.id ≠ y.id ∧ 0 < x.value ∧ 0 < y.value ∧
    n = x.value - y.value + (y.value - x.value) := by
  unfold answer at h
  split at h
  · rename_i x y a b
    unfold elapsed at h
    split at h
    · rename_i g
      cases h
      exact ⟨x,y,a,b,g.1,g.2.1,g.2.2.1,g.2.2.2.1,rfl⟩
    · contradiction
  · contradiction

theorem symmetric (x y : Fact) : elapsed x y = elapsed y x := by
  unfold elapsed
  split <;> split <;> simp_all [Nat.add_comm] <;> grind

def result (t : Trial) : List Nat :=
  [((choose t.left).map Fact.id).getD 0, ((choose t.right).map Fact.id).getD 0,
    ((answer t).map Nat.succ).getD 0]
end AnswerGate

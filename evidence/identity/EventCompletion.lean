import Std
namespace EventCompletion

structure Frame where
  id : Nat
  action : Nat
  actor : Option Nat
  object : Option Nat
  fields : List Nat
  certain : Bool
structure Request where
  action : Nat
  actor : Option Nat
  object : Option Nat
  fields : List Nat

def accepts (ask seen : Option Nat) : Prop := ask = none ∨ ask = seen
def binds (q : Request) (x : Frame) : Prop :=
  x.action = q.action ∧ accepts q.actor x.actor ∧ accepts q.object x.object ∧
  (q.actor ≠ none ∨ q.object ≠ none) ∧ x.certain = true ∧
  ∀ f ∈ q.fields, f ∈ x.fields

def covers (scope visible : List Nat) := ∀ k ∈ scope, k ∈ visible

theorem exactActor (q : Request) (x : Frame) (a : Nat)
    (h : binds q x) (ask : q.actor = some a) : x.actor = some a := by
  rcases h.2.1 with no | same
  · simp [ask] at no
  · exact same.symm.trans ask

theorem exactObject (q : Request) (x : Frame) (o : Nat)
    (h : binds q x) (ask : q.object = some o) : x.object = some o := by
  rcases h.2.2.1 with no | same
  · simp [ask] at no
  · exact same.symm.trans ask

theorem noBorrow (q : Request) (x : Frame) (k : Nat) (need : k ∈ q.fields)
    (absent : k ∉ x.fields) : ¬ binds q x :=
  fun h => absent (h.2.2.2.2.2 k need)

theorem uncertain (q : Request) (x : Frame) (h : x.certain = false) :
    ¬ binds q x := by
  intro b
  have t := b.2.2.2.2.1
  simp [h] at t

theorem scopedCoverage (need scope visible : List Nat)
    (a : covers need scope) (b : covers scope visible) : covers need visible :=
  fun k hk => b k (a k hk)

theorem missed (scope visible : List Nat) (k : Nat)
    (m : k ∈ scope) (u : k ∉ visible) : ¬ covers scope visible :=
  fun h => u (h k m)

theorem later (need : List Nat) (when : Nat → Nat) (a b : Nat)
    (ab : a ≤ b) (h : ∀ k ∈ need, 0 < when k ∧ when k ≤ a) :
    ∀ k ∈ need, 0 < when k ∧ when k ≤ b :=
  fun k hk => ⟨(h k hk).1, Nat.le_trans (h k hk).2 ab⟩

theorem recover (old extra : List Nat) : covers old (old ++ extra) :=
  fun _ hk => List.mem_append_left _ hk

theorem sharedOmission : ∃ scope visible need : List Nat,
    scope ≠ [] ∧ covers scope visible ∧ ¬ covers need visible := by
  refine ⟨[0],[0],[0,1], ?_⟩
  simp [covers]

theorem differentEvents : ∃ (q : Request) (x y : Frame),
    (∀ k ∈ q.fields, k ∈ x.fields ∨ k ∈ y.fields) ∧
    x.action = q.action ∧ y.action = q.action ∧ ¬ binds q x ∧ ¬ binds q y := by
  refine ⟨⟨0, some 1, some 2, [1,2]⟩, ⟨1,0,some 1,some 2,[1],true⟩,
    ⟨2,0,some 1,some 2,[2],true⟩, ?_⟩
  simp [binds,accepts]

end EventCompletion

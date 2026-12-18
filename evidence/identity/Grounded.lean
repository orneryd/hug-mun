import Axes
namespace Grounded
open Lean

structure Quote where
  source : String
  left : String
  text : String
  right : String
  marker : String
  deriving FromJson

def exact (q : Quote) : Prop :=
  q.marker ≠ "" ∧ 1 < (q.text.splitOn q.marker).length ∧
  q.source = q.left ++ q.text ++ q.right

instance (q : Quote) : Decidable (exact q) := by unfold exact; infer_instance

structure Fact where
  scope : String
  entity : String
  turn : Nat
  boundary : String
  day : Nat
  stop : Nat
  deriving FromJson

structure Claim where
  axis : Axes.Input
  dateQuote : Quote
  durationQuote : Quote
  named : String
  entity : String
  boundary : String
  history : List Fact
  deriving FromJson

def relevant (a : Claim) (f : Fact) : Prop :=
  f.scope = a.axis.span.scope ∧ f.entity = a.entity ∧
  0 < f.turn ∧ f.turn < a.axis.span.turn

-- stop = 0 encodes a point observation keyed by phase and endpoint.
def clash (a : Claim) (f : Fact) : Prop :=
  relevant a f ∧
  ((f.stop = 0 ∧ f.boundary = a.boundary ∧ f.day ≠ a.axis.span.day) ∨
   (0 < f.stop ∧ a.axis.span.day < f.stop ∧
    f.day < a.axis.span.day + EpochGate.length a.axis.span))

instance (a : Claim) (f : Fact) : Decidable (clash a f) := by
  unfold clash relevant
  infer_instance

def supported (a : Claim) : Prop :=
  exact a.dateQuote ∧ exact a.durationQuote ∧ a.entity ≠ "" ∧ a.named = a.entity ∧
  a.boundary ≠ "" ∧ ∀ f ∈ a.history, ¬ clash a f

instance (a : Claim) : Decidable (supported a) := by unfold supported; infer_instance

def admit (a : Claim) := if supported a then Axes.observed a.axis else none

theorem iffGate (a : Claim) (n : Nat) :
    admit a = some n ↔ supported a ∧ Axes.observed a.axis = some n := by
  unfold admit
  split <;> simp_all

theorem bothQuotes (a : Claim) (n : Nat) (h : admit a = some n) :
    exact a.dateQuote ∧ exact a.durationQuote := by
  obtain ⟨⟨d,t,_⟩,_⟩ := (iffGate a n).mp h
  exact ⟨d,t⟩

theorem matchingName (a : Claim) (n : Nat) (h : admit a = some n) :
    a.entity ≠ "" ∧ a.named = a.entity := by
  obtain ⟨⟨_,_,x,y,_⟩,_⟩ := (iffGate a n).mp h
  exact ⟨x,y⟩

theorem noConflict (a : Claim) (n : Nat) (h : admit a = some n) :
    ∀ f ∈ a.history, ¬ clash a f := ((iffGate a n).mp h).1.2.2.2.2.2

theorem consistentPoint (a : Claim) (n : Nat) (h : admit a = some n)
    (f : Fact) (m : f ∈ a.history) (r : relevant a f)
    (pt : f.stop = 0) (b : f.boundary = a.boundary) : f.day = a.axis.span.day := by
  apply Classical.byContradiction
  intro bad
  exact noConflict a n h f m ⟨r,Or.inl ⟨pt,b,bad⟩⟩

theorem disjoint (a : Claim) (n : Nat) (h : admit a = some n)
    (f : Fact) (m : f ∈ a.history) (r : relevant a f) (pos : 0 < f.stop) :
    f.stop ≤ a.axis.span.day ∨ n ≤ f.day := by
  have eq := ((Axes.completeGate a.axis n).mp ((iffGate a n).mp h).2).2.2
  apply Classical.byContradiction
  intro bad
  exact noConflict a n h f m ⟨r,Or.inr ⟨pos,by omega,by omega⟩⟩

theorem irrelevant (a : Claim) (f : Fact) (h : ¬ relevant a f) :
    admit {a with history := f :: a.history} = admit a := by
  have same : ∀ g, clash {a with history := f :: a.history} g ↔ clash a g :=
    fun _ => Iff.rfl
  have no : ¬ clash a f := fun c => h c.1
  simp [admit, supported, same, no]

theorem adjacent (a : Claim) (f : Fact) (p : 0 < f.stop) (e : f.stop = a.axis.span.day) :
    ¬ clash a f := by
  rintro ⟨_,z|w⟩
  · exact (Nat.ne_of_gt p) z.1
  · exact (Nat.ne_of_lt w.2.1) e.symm

theorem elapsed (a : Claim) (n : Nat) (h : admit a = some n) :
    n - a.axis.span.day = a.axis.span.amount * a.axis.span.factor :=
  Axes.exactLength a.axis n ((iffGate a n).mp h).2

end Grounded

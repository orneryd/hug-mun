import Lean

namespace Property
open Lean

-- Offsets count Unicode code points in a single source clause.
structure Request where
  scope : String
  event : String
  size : Nat
  start : Nat
  stop : Nat
  exact : Bool
  metric : String
  participant : String
  part : String
  explicitPart : Bool
  unique : Bool
  reported : Bool
  negative : Bool
  deriving FromJson

def evidence (r : Request) : Prop :=
  r.scope ≠ "" ∧ r.event ≠ "" ∧ r.exact = true ∧ r.start < r.stop ∧ r.stop ≤ r.size

instance (r : Request) : Decidable (evidence r) := by unfold evidence; infer_instance

def component (r : Request) : Prop :=
  r.explicitPart = true ∧ r.participant ≠ "" ∧ r.part ≠ "" ∧ r.participant ≠ r.part

instance (r : Request) : Decidable (component r) := by unfold component; infer_instance

def candidate (r : Request) : Prop :=
  evidence r ∧ r.metric ≠ "" ∧ r.participant ≠ "" ∧ r.unique = true ∧
  r.reported = true ∧ r.negative = false ∧ (r.part = "" ∨ component r)

instance (r : Request) : Decidable (candidate r) := by unfold candidate; infer_instance

def verdict (r : Request) : Bool × Bool × Bool :=
  (decide (evidence r), decide (component r), decide (candidate r))

theorem selected (r : Request) : (verdict r).2.2 = true ↔ candidate r := by
  simp [verdict]

theorem bounded (r : Request) (h : candidate r) : r.start < r.stop ∧ r.stop ≤ r.size :=
  h.1.2.2.2

theorem traceable (r : Request) (h : candidate r) :
    r.scope ≠ "" ∧ r.event ≠ "" ∧ r.exact = true :=
  ⟨h.1.1, h.1.2.1, h.1.2.2.1⟩

theorem roles (r : Request) (h : candidate r) (p : r.part ≠ "") :
    r.explicitPart = true ∧ r.participant ≠ r.part := by
  have c := h.2.2.2.2.2.2.resolve_left p
  exact ⟨c.1, c.2.2.2⟩

theorem noGuess (r : Request) (h : r.unique = false ∨ r.participant = "" ∨ r.metric = "") :
    ¬ candidate r := by
  rcases h with h | h | h <;> simp [candidate, h]

theorem noPositive (r : Request) (h : r.negative = true ∨ r.reported = false) :
    ¬ candidate r := by
  rcases h with h | h <;> simp [candidate, h]

-- Admission of a proposed packet. Speakers and numeric content are host inputs.
structure Clause where
  turn : Nat
  id : String
  numeric : Bool

def preserves (old next : List Clause) (size cap : Nat) : Prop :=
  size ≤ cap ∧ ∀ x ∈ old, (x.numeric = true → x ∈ next) ∧ ∃ y ∈ next, y.turn = x.turn

theorem noLostValue (a b : List Clause) (n cap : Nat) (h : preserves a b n cap)
    (x : Clause) (hx : x ∈ a) (v : x.numeric = true) : x ∈ b :=
  (h.2 x hx).1 v

theorem sameTurn (a b : List Clause) (n cap : Nat) (h : preserves a b n cap)
    (x : Clause) (hx : x ∈ a) : ∃ y ∈ b, y.turn = x.turn :=
  (h.2 x hx).2

theorem successive (a b c : List Clause) (m n cap : Nat) (h : preserves a b m cap)
    (k : preserves b c n cap) : preserves a c n cap := by
  refine ⟨k.1, ?_⟩
  intro x hx
  obtain ⟨y, hy, eq⟩ := (h.2 x hx).2
  obtain ⟨z, hz, eq'⟩ := (k.2 y hy).2
  exact ⟨fun v => (k.2 x ((h.2 x hx).1 v)).1 v, z, hz, eq'.trans eq⟩

end Property

import Lean
namespace Binding
open Lean

-- Day bounds are half open. Zero means unknown start or open end.
structure Fact where
  scope : String
  source : String
  subject : String
  metric : String
  unit : String
  value : String
  relation : String
  direct : Bool
  asserted : Bool
  exact : Bool
  report : Nat
  first : Nat
  stop : Nat
  revises : String
  deriving FromJson

structure Request where
  fact : Fact
  known : Nat
  day : Nat
  previous : Option Fact
  deriving FromJson

def compatible (f : Fact) : Bool :=
  match f.unit with
  | "USD" | "EUR" | "GBP" | "dollar" => ["cost","price","budget","balance","revenue","income","profit","savings","expenses"].contains f.metric
  | "s" => ["latency","duration","time"].contains f.metric
  | "ratio" => ["coverage","accuracy","precision","recall","rate","progress","completion","efficiency","uptime","growth","percentage"].contains f.metric
  | "m" => ["distance","length","height"].contains f.metric
  | "kg" => f.metric == "weight"
  | "bytes" => ["size","capacity","usage"].contains f.metric
  | "count" => f.metric.startsWith "count/" && f.metric != "count/"
  | other => match other.splitOn "/" with
    | [what, per] => f.metric == "throughput" && what.endsWith "s" &&
        what.length > 1 && ["s", "min", "h", "day"].contains per
    | _ => false

def eligible (f : Fact) : Prop :=
  f.scope ≠ "" ∧ f.source ≠ "" ∧ f.value ≠ "" ∧ 0 < f.report ∧
  f.direct = true ∧ f.asserted = true ∧ f.exact = true ∧ compatible f = true ∧
  ((f.relation = "level" ∧ f.unit ≠ "count") ∨ (f.relation = "count" ∧ f.unit = "count"))

instance (f : Fact) : Decidable (eligible f) := by unfold eligible; infer_instance

def period (f : Fact) : Prop := f.stop = 0 ∨ (0 < f.first ∧ f.first < f.stop)
instance (f : Fact) : Decidable (period f) := by unfold period; infer_instance

def visible (f : Fact) (known day : Nat) : Prop :=
  eligible f ∧ period f ∧ f.report ≤ known ∧
  (day = 0 ∨ (0 < f.first ∧ f.first ≤ day ∧ (f.stop = 0 ∨ day < f.stop)))

instance (f : Fact) (k d : Nat) : Decidable (visible f k d) := by unfold visible; infer_instance

def sameSlot (a b : Fact) : Prop :=
  a.scope = b.scope ∧ a.subject ≠ "" ∧ a.subject = b.subject ∧
  a.metric = b.metric ∧ a.unit = b.unit ∧ a.source ≠ b.source

instance (a b : Fact) : Decidable (sameSlot a b) := by unfold sameSlot; infer_instance

def conflict (a b : Fact) (k d : Nat) : Prop :=
  sameSlot a b ∧ a.value ≠ b.value ∧ 0 < d ∧ visible a k d ∧ visible b k d

instance (a b : Fact) (k d : Nat) : Decidable (conflict a b k d) := by unfold conflict; infer_instance

-- Require an explicit revision and a closed predecessor. Never close it by recency.
def replaces (a b : Fact) (k : Nat) : Prop :=
  sameSlot a b ∧ b.revises = a.source ∧ a.report < b.report ∧ b.report ≤ k ∧
  eligible a ∧ eligible b ∧ period a ∧ period b ∧ 0 < a.stop ∧ a.stop = b.first

instance (a b : Fact) (k : Nat) : Decidable (replaces a b k) := by unfold replaces; infer_instance

def verdict (r : Request) : Bool × Bool × Bool × Bool :=
  let f := r.fact
  let a := r.previous.getD f
  (decide (eligible f), decide (visible f r.known r.day),
   decide (conflict a f r.known r.day), decide (replaces a f r.known))

theorem supported (f : Fact) (h : eligible f) :
    f.direct = true ∧ f.asserted = true ∧ f.exact = true ∧ compatible f = true :=
  ⟨h.2.2.2.2.1,h.2.2.2.2.2.1,h.2.2.2.2.2.2.1,h.2.2.2.2.2.2.2.1⟩

theorem noMismatch (f : Fact) (h : compatible f = false) : ¬ eligible f := by
  simp [eligible,h]

theorem noDelta (f : Fact) (h : f.relation = "delta" ∨ f.relation = "prior") : ¬ eligible f := by
  rcases h with h | h <;> simp [eligible,h]

theorem noFutureReport (f : Fact) (k d : Nat) (h : k < f.report) : ¬ visible f k d :=
  fun v => Nat.not_le.mpr h v.2.2.1

theorem bounded (f : Fact) (k d : Nat) (nz : d ≠ 0) (h : visible f k d) :
    0 < f.first ∧ f.first ≤ d ∧ (f.stop = 0 ∨ d < f.stop) :=
  h.2.2.2.resolve_left nz

theorem closedEnd (f : Fact) (k : Nat) (h : f.stop ≠ 0) : ¬ visible f k f.stop := by
  intro v
  exact Nat.lt_irrefl _ ((bounded f k f.stop h v).2.2.resolve_left h)

theorem noUnknownStart (f : Fact) (k d : Nat) (nz : d ≠ 0) (h : f.first = 0) :
    ¬ visible f k d := by
  intro v
  have := (bounded f k d nz v).1
  omega

theorem conflictBound (a b : Fact) (k d : Nat) (h : conflict a b k d) :
    sameSlot a b ∧ a.value ≠ b.value ∧ 0 < d := ⟨h.1,h.2.1,h.2.2.1⟩

theorem explicitRevision (a b : Fact) (k : Nat) (h : replaces a b k) :
    b.revises = a.source ∧ a.report < b.report ∧ b.report ≤ k :=
  ⟨h.2.1,h.2.2.1,h.2.2.2.1⟩

theorem noConflictAfterReplacement (a b : Fact) (k d : Nat) (h : replaces a b k) :
    ¬ conflict a b k d := by
  intro c
  have nz := Nat.ne_of_gt c.2.2.1
  have ha := (bounded a k d nz c.2.2.2.1).2.2
  have hb := (bounded b k d nz c.2.2.2.2).2.1
  have ends := h.2.2.2.2.2.2.2.2
  omega

end Binding

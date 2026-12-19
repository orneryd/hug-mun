import Lean
namespace Requery

structure Lead where
  uid : Nat
  seed : Nat
  scope : String
  side : Nat
  shared : Nat
  deriving Lean.FromJson

structure Pack where
  scope : String
  before : List Nat
  locked : List Nat
  after : List Nat
  sizes : List Nat
  budget : Nat
  leads : List Lead
  deriving Lean.FromJson

def valid (p : Pack) (x : Lead) : Bool := decide (
  x.scope = p.scope ∧ x.side < 2 ∧ x.seed ∈ p.locked ∧ x.shared > 0 ∧
  x.uid ∉ p.before ∧ x.uid ∈ p.after)

def safe (p : Pack) : Bool := decide (
  p.scope ≠ "" ∧ p.after.Nodup ∧ p.after.length ≤ p.before.length ∧
  p.before.length ≤ 24 ∧ p.sizes.length = p.after.length ∧
  p.sizes.sum ≤ p.budget ∧ p.budget ≤ 16000 ∧
  (∀ k ∈ p.locked, k ∈ p.before ∧ k ∈ p.after) ∧
  (∀ k ∈ p.after, k ∈ p.before ∨ k ∈ p.leads.map Lead.uid) ∧
  (∀ x ∈ p.leads, valid p x) ∧ p.leads.length ≤ 4 ∧
  (p.leads.filter (·.side == 0)).length ≤ 2 ∧
  (p.leads.filter (·.side == 1)).length ≤ 2)

theorem limits (p : Pack) (h : safe p) :
    p.after.length ≤ p.before.length ∧ p.after.length ≤ 24 ∧
    p.sizes.sum ≤ p.budget ∧ p.sizes.sum ≤ 16000 := by
  simp only [safe, decide_eq_true_eq] at h
  omega

theorem preserve (p : Pack) (h : safe p) (k : Nat) (hk : k ∈ p.locked) :
    k ∈ p.before ∧ k ∈ p.after := by
  simp only [safe, decide_eq_true_eq] at h
  exact h.2.2.2.2.2.2.2.1 k hk

theorem bounded (p : Pack) (h : safe p) :
    p.after.Nodup ∧ p.leads.length ≤ 4 ∧
    (p.leads.filter (·.side == 0)).length ≤ 2 ∧
    (p.leads.filter (·.side == 1)).length ≤ 2 := by
  simp only [safe, decide_eq_true_eq] at h
  exact ⟨h.2.1, h.2.2.2.2.2.2.2.2.2.2⟩

theorem traceable (p : Pack) (h : safe p) (k : Nat) (ha : k ∈ p.after)
    (new : k ∉ p.before) : ∃ x ∈ p.leads, x.uid = k ∧
    x.scope = p.scope ∧ x.seed ∈ p.after ∧ x.shared > 0 := by
  have keep := preserve p h
  simp only [safe, decide_eq_true_eq] at h
  have hh := h.2.2.2.2.2.2.2.2
  obtain ⟨x,hx,he⟩ := List.mem_map.mp ((hh.1 k ha).resolve_left new)
  have v := hh.2.1 x hx
  simp only [valid, decide_eq_true_eq] at v
  exact ⟨x,hx,he,v.1,(keep _ v.2.2.1).2,v.2.2.2.1⟩

structure Report where
  target : String
  witness : String
  received : Nat
  cut : Nat
  relay : Bool
  symbols : Nat
  uniqueTag : Bool
  feasible : Bool
  deriving Lean.FromJson

def permit (r : Report) : Bool := decide (
  r.target ≠ r.witness ∧ r.received ≤ r.cut ∧ r.relay = false ∧
  2 ≤ r.symbols ∧ r.uniqueTag ∧ r.feasible)

theorem independent (r : Report) (h : permit r) :
    r.target ≠ r.witness ∧ r.received ≤ r.cut ∧ r.relay = false ∧
    2 ≤ r.symbols ∧ r.uniqueTag ∧ r.feasible := by
  simpa only [permit, decide_eq_true_eq] using h

def assign (before kept : List Nat) : Option Nat :=
  match kept with
  | [v] => if v ∈ before then some v else none
  | _ => none

theorem noInvention (before kept : List Nat) (v : Nat) (h : assign before kept = some v) :
    v ∈ before ∧ kept = [v] := by
  unfold assign at h
  split at h
  · split at h <;> simp_all
  · contradiction

end Requery

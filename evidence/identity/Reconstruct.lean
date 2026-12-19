import Lean
namespace Reconstruct

structure Claim where
  -- A key identifies a single action slot within a source window.
  key : Nat
  owner : Nat
  actor : Nat
  action : Nat
  role : Nat
  year : Nat
  grounded : Bool
  direct : Bool
  safe : Bool
  relay : Bool
  aliasHint : Nat
  deriving Lean.FromJson

def allowed (c : Claim) : Bool := decide (
  0 < c.key ∧ c.owner = c.key ∧ 0 < c.action ∧ c.grounded ∧
  c.direct ∧ c.safe ∧ ¬c.relay ∧
  ((c.role = 1 ∧ 0 < c.actor ∧ c.actor ≠ c.action) ∨ c.role = 2 ∨ c.role = 3))

def happened (c : Claim) : Bool := decide (allowed c ∧ c.role = 1)
def dated (c : Claim) : Bool := decide (happened c ∧ 0 < c.year)

theorem own (c : Claim) (h : allowed c) : c.owner = c.key ∧ 0 < c.key := by
  simp only [allowed,decide_eq_true_eq] at h
  exact ⟨h.2.1,h.1⟩

theorem oneOwner (a b : Claim) (same : a.owner = b.owner) (ha : allowed a) (hb : allowed b) :
    a.key = b.key := (own a ha).1.symm.trans (same.trans (own b hb).1)

theorem supported (c : Claim) (h : allowed c) :
    0 < c.action ∧ c.grounded ∧ c.direct ∧ c.safe ∧ ¬c.relay := by
  simp only [allowed,decide_eq_true_eq] at h
  obtain ⟨_,_,a,b,d,e,f,_⟩ := h
  exact ⟨a,b,d,e,f⟩

theorem subjects (c : Claim) (h : happened c) : 0 < c.actor ∧ c.actor ≠ c.action := by
  simp only [happened,allowed,decide_eq_true_eq] at h
  obtain ⟨⟨_,_,_,_,_,_,_,r⟩,same⟩ := h
  simp [same] at r
  exact r

theorem nonOccurrence (c : Claim) (h : c.role ≠ 1) : happened c = false := by
  simp [happened,h]

theorem yearRequired (c : Claim) (h : dated c) : happened c ∧ 0 < c.year := by
  simpa [dated] using h

theorem noAliasVote (c : Claim) (n : Nat) :
    allowed {c with aliasHint := n} = allowed c := rfl

theorem noRelay (c : Claim) (h : c.relay) : allowed c = false := by
  simp [allowed,h]

theorem positive : dated ⟨1,1,2,3,1,2026,true,true,true,false,0⟩ = true := by decide
end Reconstruct

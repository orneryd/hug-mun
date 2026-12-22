import Std

/- Addresses, prices and the authorized snapshot are external inputs.
   A reservation covers the complete, previously unseen obligation.
   Header bytes are included in total, never charged twice. -/
namespace EarlyBinding

structure Plan where
  old : List Nat
  pin : List Nat
  allowed : List Nat
  need : List Nat
  page : List Nat
  reserved : Nat
  total : Nat

def covers (xs ys : List Nat) : Bool := xs.all fun x => ys.contains x

def accept (p : Plan) : Bool :=
  p.reserved <= 2000 && p.total <= 32000 && covers p.pin p.page &&
    covers p.need p.page && covers p.page p.allowed

def output (p : Plan) := if accept p then p.page else p.old

theorem included {xs ys : List Nat} (h : covers xs ys = true)
    {x : Nat} (hx : x ∈ xs) : x ∈ ys := by
  simp [covers] at h
  exact h x hx

theorem protectedAddress (p : Plan) (prior : covers p.pin p.old = true)
    (x : Nat) (pin : x ∈ p.pin) : x ∈ output p := by
  unfold output
  split
  next h =>
    simp [accept] at h
    exact included h.1.1.2 pin
  next => exact included prior pin

theorem wholeObligation (p : Plan) (ok : accept p = true)
    (x : Nat) (req : x ∈ p.need) : x ∈ output p := by
  simp only [output, ok, if_true]
  simp [accept] at ok
  exact included ok.1.2 req

theorem authorized (p : Plan) (prior : covers p.old p.allowed = true)
    (x : Nat) (returned : x ∈ output p) : x ∈ p.allowed := by
  unfold output at returned
  split at returned
  next h =>
    simp [accept] at h
    exact included h.2 returned
  next => exact included prior returned

theorem fallback (p : Plan) (reject : accept p = false) : output p = p.old := by
  simp [output, reject]

theorem overflow (p : Plan) (tooMuch : 2000 < p.reserved ∨ 32000 < p.total) :
    output p = p.old := by
  apply fallback
  by_cases ok : accept p = true
  · simp [accept] at ok
    omega
  · exact Bool.eq_false_iff.mpr ok

theorem refill (charge used extra : Nat) (fits : charge + used ≤ 32000)
    (room : extra ≤ 32000 - charge - used) :
    charge + used + extra ≤ 32000 := by omega

theorem lostSet (p : Plan) (x : Nat) (old : x ∈ p.old)
    (missing : x ∉ output p) (prior : covers p.pin p.old = true) :
    accept p = true ∧ x ∉ p.pin := by
  constructor
  · by_cases ok : accept p = true
    · exact ok
    · rw [fallback p (Bool.eq_false_iff.mpr ok)] at missing
      exact False.elim (missing old)
  · exact fun h => missing (protectedAddress p prior x h)

end EarlyBinding

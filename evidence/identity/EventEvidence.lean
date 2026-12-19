import Lean
open Lean
namespace EventEvidence

-- Event keys are scope-specific hypotheses. Only previously eligible evidence enters.
structure Report where
  uid : Nat
  event : Nat
  role : Nat
  stamp : Nat
  fits : Bool
  deriving FromJson, DecidableEq

def relevant (xs : List Report) (focus : Bool) (x : Report) : Bool :=
  !focus || !(xs.any (·.fits)) || xs.any (fun y => y.fits && y.event == x.event)

def retained (xs : List Report) (focus : Bool) :=
  xs.filter (relevant xs focus)

def agrees (group : Bool) (x y : Report) : Bool :=
  decide ((group = true ∨ x.uid = y.uid) ∧ x.event = y.event ∧
    x.role = y.role ∧ x.stamp = y.stamp)

def consensus (xs : List Report) (group : Bool) : Bool :=
  xs.any (fun x => xs.all (agrees group x))

def resolves (xs : List Report) (group focus : Bool) (k : Nat) : Bool :=
  let ys := retained xs focus
  consensus ys group && ys.any (fun x => x.uid == k)

theorem originalEvidence (xs : List Report) (g f : Bool) (k : Nat)
    (h : resolves xs g f k = true) : ∃ x ∈ xs, x.uid = k := by
  simp only [resolves, Bool.and_eq_true] at h
  obtain ⟨x,hx,he⟩ := List.any_eq_true.mp h.2
  exact ⟨x,(List.mem_filter.mp hx).1,eq_of_beq he⟩

theorem noHiddenDispute (xs : List Report) (f : Bool) (x y : Report)
    (hx : x ∈ retained xs f) (hy : y ∈ xs) (he : x.event = y.event) :
    y ∈ retained xs f := by
  apply List.mem_filter.mpr
  refine ⟨hy, ?_⟩
  have a := (List.mem_filter.mp hx).2
  unfold relevant at *
  rw [← he]
  exact a

theorem unanimous (xs : List Report) (g : Bool) (x y : Report)
    (hx : x ∈ xs) (hy : y ∈ xs) (h : consensus xs g = true) :
    x.event = y.event ∧ x.role = y.role ∧ x.stamp = y.stamp := by
  obtain ⟨z,_,ha⟩ := List.any_eq_true.mp h
  have a := of_decide_eq_true (show decide _ = true from List.all_eq_true.mp ha x hx)
  have b := of_decide_eq_true (show decide _ = true from List.all_eq_true.mp ha y hy)
  exact ⟨a.2.1.symm.trans b.2.1, a.2.2.1.symm.trans b.2.2.1,
         a.2.2.2.symm.trans b.2.2.2⟩

theorem differentEvents (xs : List Report) (g : Bool) (x y : Report)
    (hx : x ∈ xs) (hy : y ∈ xs) (he : x.event ≠ y.event) :
    consensus xs g = false := by
  cases hc : consensus xs g with
  | false => rfl
  | true => exact False.elim (he (unanimous xs g x y hx hy hc).1)

theorem conflictVeto (xs : List Report) (g f : Bool) (x y : Report)
    (hx : x ∈ retained xs f) (hy : y ∈ xs) (he : x.event = y.event)
    (hc : x.role ≠ y.role ∨ x.stamp ≠ y.stamp) :
    consensus (retained xs f) g = false := by
  cases h : consensus (retained xs f) g with
  | false => rfl
  | true =>
    have a := unanimous _ g x y hx (noHiddenDispute xs f x y hx hy he) h
    exact False.elim (hc.elim (· a.2.1) (· a.2.2))

theorem repeatedAgreement (x y : Report) (he : x.event = y.event)
    (hr : x.role = y.role) (hs : x.stamp = y.stamp) :
    consensus [x,y] true = true := by
  simp [consensus, agrees, he, hr, hs]

def intervalAllowed (left right : Nat) : Bool :=
  decide (0 < left ∧ 0 < right ∧ left ≠ right)

theorem noSelfInterval (e : Nat) : intervalAllowed e e = false := by
  simp [intervalAllowed]

end EventEvidence

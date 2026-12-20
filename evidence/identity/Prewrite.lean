namespace Prewrite

structure Epoch where
  lo : Nat
  hi : Nat

def active (w : Epoch) (t : Nat) : Prop :=
  w.lo ≤ t ∧ t < w.hi

theorem earlier {w : Epoch} {t cut : Nat} (h : active w t) (seen : t ≤ cut) :
    w.lo ≤ cut := Nat.le_trans h.1 seen

theorem exclusive {w v : Epoch} {t : Nat} (h : w.hi ≤ v.lo) (a : active w t) :
    ¬active v t := by unfold active at *; omega

theorem halfOpen (w : Epoch) : ¬active w w.hi := by
  unfold active
  omega

theorem retained {old new : Epoch} {t : Nat}
    (lo : new.lo ≤ old.lo) (hi : old.hi ≤ new.hi) (h : active old t) :
    active new t := by unfold active at *; omega

theorem bounded {a b : Nat} (first : a ≤ 16000) (extra : b ≤ 16000) :
    a + b ≤ 32000 := by omega

def admit (supported ranked : List Nat) := (supported ++ ranked).take 3

theorem offer {x : Nat} {xs ys : List Nat} :
    x ∈ admit (x :: xs) ys := by simp [admit]

theorem capacity (xs ys : List Nat) : (admit xs ys).length ≤ 3 := by
  simp [admit]
  omega

/-- Indistinguishable inputs cannot force two different identities. -/
theorem ambiguity {History Input Identity : Type} (observe : History → Input)
    (identity : History → Identity) {a b : History}
    (same : observe a = observe b) (different : identity a ≠ identity b)
    (predict : Input → Identity) :
    ¬(predict (observe a) = identity a ∧ predict (observe b) = identity b) := by
  intro both
  exact different (both.1.symm.trans ((congrArg predict same).trans both.2))

end Prewrite

namespace OperationRouter

def admit (kind matchTerms unique risk : Bool) : Bool :=
  kind && matchTerms && unique && !risk

def compareTime (relay both : Bool) : Bool := !relay && both

def ordered (left right : Int) : Int :=
  if left - right < 0 then -1 else if left - right > 0 then 1 else 0

theorem operationRequired (m u r : Bool) : admit false m u r = false := by
  simp [admit]

theorem evidenceRequired (k u r : Bool) : admit k false u r = false := by
  simp [admit]

theorem ambiguityVeto (k m r : Bool) : admit k m false r = false := by
  simp [admit]

theorem cautionVeto (k m u : Bool) : admit k m u true = false := by
  simp [admit]

theorem directOnly (b : Bool) : compareTime true b = false := by
  simp [compareTime]

theorem requireClocks (r : Bool) : compareTime r false = false := by
  simp [compareTime]

theorem earlier (x y : Int) : ordered x y = -1 ↔ x < y := by
  unfold ordered
  (repeat' split) <;> omega

theorem tie (x y : Int) : ordered x y = 0 ↔ x = y := by
  unfold ordered
  (repeat' split) <;> omega

theorem reverseOrder (x y : Int) : ordered x y = -ordered y x := by
  unfold ordered
  (repeat' split) <;> omega

def bounds (a b c d : Int) : Int :=
  if b < c then -1 else if d < a then 1 else if a = b ∧ c = d ∧ a = c then 0 else 2

theorem definiteEarlier (a b c d x y : Int)
    (hx : a ≤ x ∧ x ≤ b) (hy : c ≤ y ∧ y ≤ d)
    (h : bounds a b c d = -1) : x < y := by
  unfold bounds at h
  (repeat' split at h) <;> omega

theorem definiteLater (a b c d x y : Int)
    (hx : a ≤ x ∧ x ≤ b) (hy : c ≤ y ∧ y ≤ d)
    (h : bounds a b c d = 1) : x > y := by
  unfold bounds at h
  (repeat' split at h) <;> omega

theorem definiteTie (a b c d x y : Int)
    (hx : a ≤ x ∧ x ≤ b) (hy : c ≤ y ∧ y ≤ d)
    (h : bounds a b c d = 0) : x = y := by
  unfold bounds at h
  (repeat' split at h) <;> omega

theorem abstainOverlap (a b c d : Int) (h : b ≥ c ∧ d ≥ a)
    (vary : a < b ∨ c < d) : bounds a b c d = 2 := by
  unfold bounds
  (repeat' split) <;> omega

end OperationRouter

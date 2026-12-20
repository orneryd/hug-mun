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

end OperationRouter

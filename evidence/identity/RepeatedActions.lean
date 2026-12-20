import ActorContext

namespace RepeatedActions

def weight (scope verb blocked conflict : Bool) (score : Nat) : Nat :=
  if scope && verb && !blocked && !conflict then score else 0

theorem positive {s v b c n} :
    0 < weight s v b c n ↔
    s = true ∧ v = true ∧ b = false ∧ c = false ∧ 0 < n := by
  cases s <;> cases v <;> cases b <;> cases c <;> simp [weight]

theorem blocked {s v c n} : weight s v true c n = 0 := by simp [weight]
theorem conflict {s v b n} : weight s v b true n = 0 := by simp [weight]
theorem outside {v b c n} : weight false v b c n = 0 := by simp [weight]

def promote (xs : List Nat) (best winners id : Nat) : List Nat :=
  if best > 0 ∧ winners = 1 then ActorContext.protect xs id else xs

theorem conserved (xs best winners id) : (promote xs best winners id).Perm xs := by
  unfold promote
  split
  · exact ActorContext.inventory xs id
  · exact List.Perm.refl _

theorem noSupport {xs w i} : promote xs 0 w i = xs := by simp [promote]
theorem tied {xs b w i} (h : w ≠ 1) : promote xs b w i = xs := by simp [promote,h]

end RepeatedActions

import Std

namespace JointPages

-- Surviving addresses are independent of their placement on either page.
variable {α : Type}
def delivered (old drop add : α → Prop) (x : α) : Prop :=
  (old x ∧ ¬ drop x) ∨ add x

def guarded (old pin : α → Prop) (edge : α → α → Prop) (x : α) : Prop :=
  pin x ∨ ∃ y, old y ∧ (edge x y ∨ edge y x)

theorem connected {old pin drop add : α → Prop} {edge : α → α → Prop}
    (safe : ∀ x, guarded old pin edge x → ¬ drop x)
    {x y : α} (a : old x) (b : old y) (h : edge x y) :
    delivered old drop add x ∧ delivered old drop add y :=
  ⟨Or.inl ⟨a, safe x (.inr ⟨y, b, .inl h⟩)⟩,
    Or.inl ⟨b, safe y (.inr ⟨x, a, .inr h⟩)⟩⟩

theorem pinned {old pin drop add : α → Prop} {edge : α → α → Prop}
    (safe : ∀ x, guarded old pin edge x → ¬ drop x)
    {x : α} (a : old x) (h : pin x) : delivered old drop add x :=
  Or.inl ⟨a, safe x (.inl h)⟩

theorem noLoss {old add : α → Prop} {x : α} (h : old x) :
    delivered old (fun _ => False) add x := .inl ⟨h, id⟩

theorem noInvention {old drop add : α → Prop} {x : α}
    (h : delivered old drop add x) : old x ∨ add x :=
  h.imp And.left id

theorem anchors {visible left right : α → Prop} {x : α}
    (h : visible x ∨ left x) (disjoint : ∀ y, left y → ¬ right y)
    (fixed : ∀ y, visible y → ¬ right y) : ¬ right x :=
  h.elim (fixed x) (disjoint x)

theorem earlier {x y : Nat} (frozen : min x 4 = min y 4)
    (h : x < 4 ∨ y < 4) : x = y := by omega

theorem fallback {ok : Prop} [Decidable ok] {old candidate : α}
    (h : ¬ok) : (if ok then candidate else old) = old := if_neg h

theorem stronger {r : α → Nat} {x k : α} (h : r x < r k) : r x ≠ r k :=
  Nat.ne_of_lt h

theorem combinedNecessary {l r h g n cap : Nat}
    (a : l + h ≤ cap) (b : r + g + n ≤ cap) :
    l + r + h + g + n ≤ 2 * cap := by omega

-- For a fixed drop and fixed anchors, a feasible split implies a feasible
-- maximum-left split, assuming both preserve all required rows.
theorem fullestLeft {l r l' r' h g n cap : Nat}
    (mass : l + r = l' + r') (larger : l ≤ l')
    (legal : l' + h ≤ cap) (fits : r + g + n ≤ cap) :
    l' + h ≤ cap ∧ r' + g + n ≤ cap := by omega

theorem fragmentation : 3 * 6 ≤ 2 * 10 ∧
    ¬ ∃ i j : Nat, i + j = 3 ∧ 6 * i ≤ 10 ∧ 6 * j ≤ 10 := by omega

-- In one subset-sum step a size was either reachable before or uses the new row.
theorem step {rows : List Nat} {cost n : Nat} :
    n ∈ rows ++ rows.map (· + cost) ↔ n ∈ rows ∨ ∃ s ∈ rows, s + cost = n := by
  simp only [List.mem_append, List.mem_map]

end JointPages

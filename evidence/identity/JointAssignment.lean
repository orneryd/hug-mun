namespace JointAssignment

abbrev Edge := Nat × Nat
abbrev Graph := List Edge

def feasible (edges picks : Graph) : Prop :=
  picks ⊆ edges ∧ (picks.map Prod.fst).Nodup ∧ (picks.map Prod.snd).Nodup

def covers (edges : Graph) (l r : List Nat) : Prop :=
  ∀ e ∈ edges, e.1 ∈ l ∨ e.2 ∈ r

theorem bound (picks : Graph) (l r : List Nat)
    (hl : (picks.map Prod.fst).Nodup) (hr : (picks.map Prod.snd).Nodup)
    (h : covers picks l r) : picks.length ≤ l.length + r.length := by
  induction picks generalizing l r with
  | nil => simp
  | cons e xs ih =>
    simp only [List.map_cons,List.nodup_cons] at hl hr
    rcases h e (by simp) with left | right
    · have next : covers xs (l.erase e.1) r := by
        intro x hx
        have ne : x.1 ≠ e.1 := by
          intro eq
          exact hl.1 (eq ▸ List.mem_map_of_mem hx)
        exact (h x (by simp [hx])).imp_left (List.mem_erase_of_ne ne).mpr
      have small := ih _ _ hl.2 hr.2 next
      have pos := List.length_pos_of_mem left
      rw [List.length_erase_of_mem left] at small
      simp only [List.length_cons]
      omega
    · have next : covers xs l (r.erase e.2) := by
        intro x hx
        have ne : x.2 ≠ e.2 := by
          intro eq
          exact hr.1 (eq ▸ List.mem_map_of_mem hx)
        exact (h x (by simp [hx])).imp_right (List.mem_erase_of_ne ne).mpr
      have small := ih _ _ hl.2 hr.2 next
      have pos := List.length_pos_of_mem right
      rw [List.length_erase_of_mem right] at small
      simp only [List.length_cons]
      omega

def check (edges picks : Graph) (l r : List Nat) : Bool :=
  picks.all (fun e => decide (e ∈ edges)) &&
  decide (picks.map Prod.fst).Nodup && decide (picks.map Prod.snd).Nodup &&
  edges.all (fun e => decide (e.1 ∈ l ∨ e.2 ∈ r)) &&
  decide (picks.length = l.length + r.length)

theorem valid (edges picks : Graph) (l r : List Nat) (ok : check edges picks l r) :
    feasible edges picks := by
  simp only [check, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at ok
  exact ⟨fun {_} hx => ok.1.1.1.1 _ hx, ok.1.1.1.2, ok.1.1.2⟩

theorem maximum (edges picks : Graph) (l r : List Nat) (ok : check edges picks l r)
    (other : Graph) (ho : feasible edges other) : other.length ≤ picks.length := by
  simp only [check, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at ok
  rw [ok.2]
  exact bound other l r ho.2.1 ho.2.2 (fun e he => ok.1.2 e (ho.1 he))

theorem indispensable (edges : Graph) (e : Edge) (k : Nat)
    (smaller : ∀ p, feasible (edges.filter (· != e)) p → p.length < k)
    (p : Graph) (hp : feasible edges p) (size : p.length = k) : e ∈ p := by
  by_cases miss : e ∈ p
  · exact miss
  have sub : p ⊆ edges.filter (· != e) := by
    intro a ha
    exact List.mem_filter.mpr ⟨hp.1 ha, by
      simp
      exact fun eq => miss (eq ▸ ha)⟩
  have hlt := smaller p ⟨sub,hp.2⟩
  omega

end JointAssignment

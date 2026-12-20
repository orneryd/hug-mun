namespace Intact

variable {W F I : Type}
-- W represents the possible histories after applying the same cutoff and registry.
def possible (read : W → F → Prop) (entity : W → I) (seen : F → Prop) (x : I) : Prop :=
  ∃ w, entity w = x ∧ ∀ f, seen f → read w f

variable {read : W → F → Prop} {entity : W → I}
  {few many middle : F → Prop} {x y : I}

theorem restrict (sub : ∀ f, few f → many f) (h : possible read entity many x) :
    possible read entity few x := by
  obtain ⟨w, hx, agree⟩ := h
  exact ⟨w, hx, fun f s => agree f (sub f s)⟩

theorem ambiguity (sub : ∀ f, few f → many f)
    (hx : possible read entity many x) (hy : possible read entity many y)
    (ne : x ≠ y) : ¬ ∃ z, ∀ i, possible read entity few i → i = z := by
  rintro ⟨z, sole⟩
  exact ne ((sole x (restrict sub hx)).trans (sole y (restrict sub hy)).symm)

theorem sufficient (left : ∀ f, few f → middle f) (right : ∀ f, middle f → many f)
    (equiv : ∀ i, possible read entity few i ↔ possible read entity many i) :
    possible read entity middle x ↔ possible read entity many x :=
  ⟨fun h => (equiv x).mp (restrict left h), restrict right⟩

theorem preservedIdentity (sub : ∀ f, few f → many f)
    (sole : ∀ i, possible read entity few i → i = x)
    (consistent : possible read entity many y) : y = x :=
  sole y (restrict sub consistent)

-- A completed source retains its original handle. Only its new text is charged.
theorem charge {start stop length left : Nat} (valid : start ≤ stop)
    (inside : stop ≤ length) (fits : length - (stop - start) ≤ left) :
    length + (left - (length - (stop - start))) = (stop - start) + left := by
  omega

end Intact

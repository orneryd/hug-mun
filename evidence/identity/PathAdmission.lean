/- A snapshot gives each report a sighting identifier in each admissible
   history. Reviewing a proposal cannot alter that assignment. -/
namespace PathAdmission

variable {H R S : Type} (valid : H → Prop) (read : H → R → S) (a b c : R)
def Supports (h : H) := read h a = read h b ∧ read h b = read h c
def Possible := ∃ h, valid h ∧ Supports read a b c h
def Admit := (∃ h, valid h) ∧ ∀ h, valid h → Supports read a b c h

theorem no_empty_publication (empty : ∀ h, ¬ valid h) : ¬ Admit valid read a b c := by
  rintro ⟨⟨h,hv⟩,_⟩
  exact empty h hv

theorem admission_needs_witness (ok : Admit valid read a b c) : Possible valid read a b c := by
  obtain ⟨h,hv⟩ := ok.1
  exact ⟨h,hv,ok.2 h hv⟩

theorem rejected_stays_out (bad : ¬ Possible valid read a b c) : ¬ Admit valid read a b c :=
  fun ok => bad (admission_needs_witness valid read a b c ok)

theorem actual_endpoints {actual : H} (real : valid actual) (ok : Admit valid read a b c) :
    read actual a = read actual c := by
  obtain ⟨ab,bc⟩ := ok.2 actual real
  exact ab.trans bc

theorem narrowing_cannot_repair (later : H → Prop) (narrow : ∀ h, later h → valid h)
    (bad : ¬ Possible valid read a b c) : ¬ Possible later read a b c := by
  rintro ⟨h,hv,p⟩
  exact bad ⟨h,narrow h hv,p⟩

theorem revision_requires_change (later : H → Prop) (revised : H → R → S)
    (bad : ¬ Possible valid read a b c) (ok : Admit later revised a b c) :
    ∃ h, later h ∧ ¬ (valid h ∧ Supports read a b c h) := by
  obtain ⟨h,hv⟩ := ok.1
  exact ⟨h,hv,fun old => bad ⟨h,old⟩⟩

theorem every_pair_still_insufficient :
    ∃ f : Nat → Nat → Nat,
      (∃ h, f h 0 = f h 1) ∧ (∃ h, f h 1 = f h 2) ∧
      (∃ h, f h 0 = f h 2) ∧ ¬ Possible (fun _ => True) f 0 1 2 := by
  let f : Nat → Nat → Nat := fun h i =>
    if i = 0 then 0 else if i = 1 then (if h = 0 then 0 else 1)
    else if h = 2 then 0 else 1
  refine ⟨f, ⟨0,rfl⟩, ⟨1,rfl⟩, ⟨2,rfl⟩, ?_⟩
  rintro ⟨h,_,ab,bc⟩
  by_cases hz : h = 0
  · subst h
    contradiction
  · simp [f,hz] at ab

end PathAdmission

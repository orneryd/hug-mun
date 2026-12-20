/- In a fixed history two reports describe the same sighting exactly when
   the assigned entity, place and occurrence time all agree. -/
namespace SightingAgreement
variable {History Report Entity Place Time : Type}
abbrev Assignment (H R E P T : Type) := H → R → E × P × T
variable (read : Assignment History Report Entity Place Time) (valid : History → Prop)
def Candidate (x y : Report) := ∃ h, valid h ∧ read h x = read h y
def Certain (x y : Report) := (∃ h, valid h) ∧ ∀ h, valid h → read h x = read h y

variable {x y z : Report} {actual : History}

theorem actual_recalled (feasible : valid actual) (same : read actual x = read actual y) :
    Candidate read valid x y := ⟨actual, feasible, same⟩

theorem certain_sound (feasible : valid actual) (all : Certain read valid x y) :
    read actual x = read actual y := all.2 actual feasible

theorem candidate_implies_possible_identity (pair : Candidate read valid x y) :
    ∃ h, valid h ∧ (read h x).1 = (read h y).1 := by
  obtain ⟨h, ok, eq⟩ := pair
  exact ⟨h, ok, congrArg Prod.fst eq⟩

theorem conflicting_histories_block (ok : valid actual) (diff : read actual x ≠ read actual y) :
    ¬ Certain read valid x y := fun c => diff (c.2 actual ok)

theorem certain_transitive (a : Certain read valid x y) (b : Certain read valid y z) :
    Certain read valid x z :=
  ⟨a.1, fun h hv => (a.2 h hv).trans (b.2 h hv)⟩

theorem candidates_not_transitive :
    ∃ f : Assignment Bool Nat Bool Unit Unit,
      Candidate f (fun _ => True) 0 1 ∧ Candidate f (fun _ => True) 1 2 ∧
      ¬ Candidate f (fun _ => True) 0 2 := by
  let f : Assignment Bool Nat Bool Unit Unit :=
    fun h i => (if i = 0 then false else if i = 1 then h else true, (), ())
  refine ⟨f, ⟨false, trivial, rfl⟩, ⟨true, trivial, rfl⟩, ?_⟩
  rintro ⟨h, _, eq⟩
  have e : false = true := congrArg Prod.fst eq
  contradiction
end SightingAgreement

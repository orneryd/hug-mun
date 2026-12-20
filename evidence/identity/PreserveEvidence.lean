/- Source constraints are fixed for this snapshot. A history assigns one
identity to each target. These definitions do not certify extraction. -/
namespace PreserveEvidence
variable {H R T V : Type} (ok : H → Prop) (fits : H → R → Prop) (value : H → T → V)
def Allows (p : R → Prop) (t : T) (v : V) :=
  ∃ h, ok h ∧ (∀ r, p r → fits h r) ∧ value h t = v
def Covers (x y : R → Prop) := ∀ r, y r → x r
def Enough (full packet : R → Prop) (t : T) :=
  ∀ v, Allows ok fits value full t v ↔ Allows ok fits value packet t v
variable {a b c : R → Prop} {t : T} {v : V}

theorem removal_widens (h : Covers a b) (x : Allows ok fits value a t v) :
    Allows ok fits value b t v := by
  obtain ⟨w,hw,all,eq⟩ := x
  exact ⟨w,hw,fun r hr => all r (h r hr),eq⟩

theorem retain_sufficient (top : Covers a b) (bottom : Covers b c)
    (known : Enough ok fits value a c t) : Enough ok fits value a b t := by
  intro x
  exact ⟨removal_widens ok fits value top,
    fun hx => (known x).mpr (removal_widens ok fits value bottom hx)⟩

theorem sequential_removal (ab : Enough ok fits value a b t)
    (bc : Enough ok fits value b c t) : Enough ok fits value a c t :=
  fun x => (ab x).trans (bc x)

theorem true_option_survives (h : H) (real : ok h)
    (valid : ∀ r, a r → fits h r) (sub : Covers a b) :
    Allows ok fits value b t (value h t) :=
  removal_widens ok fits value sub ⟨h,real,valid,rfl⟩

theorem unique_preserved (full : ∀ x, Allows ok fits value a t x ↔ x = v)
    (keep : Enough ok fits value a b t) :
    ∀ x, Allows ok fits value b t x ↔ x = v :=
  fun x => (keep x).symm.trans (full x)

theorem parallel_deletion_unsafe :
    ∃ f : Bool → Bool → Prop,
      Enough (fun _ => True) f (fun h (_ : Unit) => h) (fun _ => True) (fun r => r = true) () ∧
      Enough (fun _ => True) f (fun h (_ : Unit) => h) (fun _ => True) (fun r => r = false) () ∧
      ¬ Enough (fun _ => True) f (fun h (_ : Unit) => h) (fun _ => True) (fun _ => False) () := by
  let f : Bool → Bool → Prop := fun h _ => h = true
  have single (r : Bool) :
      Enough (fun _ => True) f (fun h (_ : Unit) => h) (fun _ => True) (fun k => k = r) () := by
    intro x
    constructor
    · rintro ⟨w,hw,all,e⟩
      exact ⟨w,hw,fun k _ => all k trivial,e⟩
    · rintro ⟨w,hw,all,e⟩
      exact ⟨w,hw,fun _ _ => all r rfl,e⟩
  refine ⟨f,single true,single false,?_⟩
  intro both
  obtain ⟨w,_,all,e⟩ := (both false).mpr ⟨false,trivial,fun _ h => False.elim h,rfl⟩
  have invalid : false = true := e.symm.trans (all true trivial)
  contradiction
end PreserveEvidence

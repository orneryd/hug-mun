import Lean
namespace Attributes

-- Empty strings represent unobserved values. Keys are aligned by the importer.
structure Field where
  name : String
  left : String
  right : String
  required : Bool
  deriving Lean.FromJson

def clash (f : Field) : Bool := decide (f.left ≠ "" ∧ f.right ≠ "" ∧ f.left ≠ f.right)
def gap (f : Field) : Bool := decide (f.required ∧ f.left ≠ f.right ∧
  (f.left = "" ∨ f.right = ""))

structure Evidence where
  fields : List Field
  independent : Bool
  anchored : Bool
  unresolved : Bool
  denied : Bool
  rivals : Nat
  deriving Lean.FromJson

def blocked (e : Evidence) : Bool :=
  e.denied || e.fields.any clash

def enough (e : Evidence) : Bool :=
  decide (e.independent ∧ e.anchored ∧ ¬e.unresolved ∧ e.rivals = 0 ∧ ¬e.fields.any gap)

-- 0 blocks this link, 1 retains a provisional link, 2 supports occurrence only.
def status (e : Evidence) : Nat :=
  if blocked e then 0 else if enough e then 2 else 1

def joint (e : Evidence) (v : String) : Bool :=
  decide (status e = 2 ∧ v = "S")

theorem missing_not_conflict (f : Field) (miss : f.left = "" ∨ f.right = "") :
    ¬clash f := by
  rcases miss with h|h <;> simp [clash,h]

theorem contradiction_blocks (e : Evidence) (f : Field) (mem : f ∈ e.fields)
    (bad : clash f) : status e = 0 := by
  have a : e.fields.any clash := List.any_eq_true.mpr ⟨f,mem,bad⟩
  simp [status,blocked,a]

theorem missing_required (e : Evidence) (f : Field) (mem : f ∈ e.fields)
    (miss : gap f) (ok : ¬blocked e) : status e = 1 := by
  have a : e.fields.any gap := List.any_eq_true.mpr ⟨f,mem,miss⟩
  simp [status,ok,enough,a]

theorem optional_omission (e : Evidence) (f : Field) (opt : f.required = false)
    (miss : f.left = "" ∨ f.right = "") :
    status {e with fields := f :: e.fields} = status e := by
  have a := missing_not_conflict f miss
  have b : gap f = false := by simp [gap,opt]
  simp [status,blocked,enough,a,b]

theorem denial_blocks (e : Evidence) (h : e.denied) : status e = 0 := by
  simp [status,blocked,h]

theorem verified (e : Evidence) (h : status e = 2) :
    ¬blocked e ∧ e.independent ∧ e.anchored ∧ ¬e.unresolved ∧ e.rivals = 0 ∧ ¬e.fields.any gap := by
  by_cases b : blocked e
  · simp [status,b] at h
  · have a : enough e := by
      apply Classical.byContradiction
      intro t
      simp [status,b,t] at h
    exact ⟨b,of_decide_eq_true a⟩

theorem no_tiebreak (e : Evidence) (r : 0 < e.rivals) (v : String) : ¬joint e v := by
  intro h
  have s : status e = 2 ∧ v = "S" := of_decide_eq_true h
  have z := (verified e s.1).2.2.2.2.1
  exact (Nat.ne_of_gt r) z

theorem joint_requires_both (e : Evidence) (v : String) (h : joint e v) :
    status e = 2 ∧ v = "S" := of_decide_eq_true h

theorem no_conflicting_extension (e : Evidence) (f : Field) (bad : clash f) (v : String) :
    ¬joint {e with fields := f :: e.fields} v := by
  intro h
  have z := contradiction_blocks {e with fields := f :: e.fields} f (by simp) bad
  have s := (joint_requires_both _ _ h).1
  simp [z] at s

-- Compatibility through an unspecified intermediary is not transitive.
theorem missing_bridge :
    ∃ a b c : String, ¬clash ⟨"key",a,b,true⟩ ∧ ¬clash ⟨"key",b,c,true⟩ ∧
        clash ⟨"key",a,c,true⟩ := by
  exact ⟨"a","","c",by decide⟩
end Attributes

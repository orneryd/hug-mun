import Std

namespace OpenEvidence
variable {α : Type}

inductive Reach (seed : α → Prop) (edge : α → α → Prop) : α → Prop where
  | start {x} : seed x → Reach seed edge x
  | follow {x y} : Reach seed edge x → edge x y → Reach seed edge y

variable {seed seen scope : α → Prop} {edge : α → α → Prop}

theorem exhaustive (admit : ∀ x, seed x → seen x)
    (closed : ∀ x y, seen x → edge x y → seen y)
    {x : α} (h : Reach seed edge x) : seen x := by
  induction h with
  | start hx => exact admit _ hx
  | follow _ e ih => exact closed _ _ ih e

theorem exactScope (admit : ∀ x, seed x → seen x)
    (closed : ∀ x y, seen x → edge x y → seen y)
    (trace : ∀ x, seen x → Reach seed edge x) :
    ∀ x, seen x ↔ Reach seed edge x :=
  fun x => ⟨trace x, exhaustive admit closed⟩

theorem retained {more : α → Prop} (incl : ∀ x, seed x → more x)
    {x : α} (h : Reach seed edge x) : Reach more edge x :=
  exhaustive (fun _ s => .start (incl _ s)) (fun _ _ p e => .follow p e) h

theorem inScope (admit : ∀ x, seed x → scope x)
    (ends : ∀ x y, edge x y → scope y) {x : α} (h : Reach seed edge x) :
    scope x := exhaustive admit (fun a b _ e => ends a b e) h

theorem noSeed (empty : ∀ x, ¬ seed x) (x : α) : ¬ Reach seed edge x :=
  fun h => exhaustive (seen := fun _ => False) empty (fun _ _ e _ => e) h

theorem finiteProgress {available visits fresh : Nat}
    (positive : 0 < fresh) (within : visits + fresh ≤ available) :
    available - (visits + fresh) < available - visits := by omega

theorem canMiss : ¬ Reach (fun b : Bool => b = true) (fun _ _ => False) false :=
  fun h => Bool.false_ne_true (exhaustive (seen := fun b => b = true)
    (fun _ s => s) (fun _ _ _ e => e.elim) h)

end OpenEvidence

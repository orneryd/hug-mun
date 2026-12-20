import Lean

namespace EventPrecision

-- An asserted event can have incomplete coordinates. Exactness is relative
-- to the input representation (calendar day or named map landmark).
structure Evidence where
  asserted : Bool
  occurred : Bool
  timeLinked : Bool
  timeSharp : Bool
  full : Bool
  siteLinked : Bool
  siteSharp : Bool
  deriving Lean.FromJson

def event (e : Evidence) := e.asserted && e.occurred
def day (e : Evidence) := event e && e.timeLinked && e.timeSharp && e.full
def site (e : Evidence) := event e && e.siteLinked && e.siteSharp

-- One row per possible joint (place, minute), one flag per available anchor.
-- No anchor or no candidate witness cannot establish feasibility.
def fits (w : List Bool) := !w.isEmpty && w.all id
def possible (e : Evidence) (ws : List (List Bool)) :=
  event e && e.timeLinked && e.siteLinked && ws.any fits

theorem coordinates (e : Evidence) (a b c d f : Bool) :
    event {e with timeLinked := a, timeSharp := b, full := c, siteLinked := d, siteSharp := f} = event e := rfl

theorem dateIgnoresPlace (e : Evidence) (x y : Bool) :
    day {e with siteLinked := x, siteSharp := y} = day e := rfl

theorem placeIgnoresTime (e : Evidence) (x y z : Bool) :
    site {e with timeLinked := x, timeSharp := y, full := z} = site e := rfl

theorem dateRequiresEvidence (e : Evidence) (h : day e) :
    event e ∧ e.timeLinked ∧ e.timeSharp ∧ e.full := by
  simpa [day,and_assoc] using h

theorem incompleteDate (e : Evidence) (h : e.full = false ∨ e.timeSharp = false) :
    day e = false := by
  rcases h with a | a <;> simp [day,a]

theorem proximity (e : Evidence) (h : e.siteSharp = false) : site e = false := by
  simp [site,h]

theorem noEvent (e : Evidence) (h : event e = false) (ws : List (List Bool)) :
    day e = false ∧ site e = false ∧ possible e ws = false := by
  simp [day,site,possible,h]

theorem commonWitness (e : Evidence) (ws : List (List Bool)) (h : possible e ws) :
    ∃ w ∈ ws, w ≠ [] ∧ ∀ f ∈ w, f = true := by
  obtain ⟨_,a⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨w,hw,p⟩ := List.any_eq_true.mp a
  refine ⟨w,hw,?_,?_⟩
  · intro z
    simp [z,fits] at p
  · exact List.all_eq_true.mp (Bool.and_eq_true_iff.mp p).2

theorem widening (e : Evidence) (ws more : List (List Bool)) (h : possible e ws) :
    possible e (ws ++ more) := by
  simp only [possible, Bool.and_eq_true] at h
  simp [possible,h.1.1.1,h.1.1.2,h.1.2,h.2]

theorem additionalAnchor (w : List Bool) (h : w ≠ []) (v : Bool)
    (a : fits (v :: w)) : fits w := by
  cases w with
  | nil => contradiction
  | cons b bs => simp [fits] at a ⊢; exact a.2

end EventPrecision

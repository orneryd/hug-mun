import Lean
namespace PlateWord

structure Test where
  literal : Bool
  outside : Bool
  context : Bool
  fits : Bool
  deriving Lean.FromJson

def admit (t : Test) := t.literal && t.outside && t.context && t.fits

theorem grounded (t : Test) (h : admit t) :
    t.literal ∧ t.outside ∧ t.context ∧ t.fits := by
  simpa [admit,and_assoc] using h

theorem conflicting (t : Test) (h : t.fits = false) : admit t = false := by
  simp [admit,h]

end PlateWord

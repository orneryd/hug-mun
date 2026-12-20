import Lean
namespace QualifierScope

-- Inside one claim, 1 denotes its action, 2 its temporal relation.
-- 3 is a separate assertion with an independently checked boundary.
-- Zero, malformed attachments and unsupported separations are unresolved.
structure Modifier where
  target : Nat
  witnessed : Bool
  deriving Lean.FromJson

def blocks (field : Nat) (m : Modifier) : Bool := decide (
  m.witnessed = false ∨ m.target = 0 ∨ m.target > 3 ∨ m.target = field)

structure Reading where
  grounded : Bool
  actionClear : Bool
  dateClear : Bool
  mods : List Modifier
  deriving Lean.FromJson

def free (field : Nat) (r : Reading) := !(r.mods.any (blocks field))

def admit (r : Reading) :=
  r.grounded && r.actionClear && r.dateClear && free 1 r && free 2 r

def together (a b : Reading) := admit a && admit b

theorem unknown (m : Modifier) (h : m.target = 0 ∨ m.witnessed = false) (n : Nat) :
    blocks n m := by
  rcases h with z|z <;> simp [blocks,z]

theorem ownField (m : Modifier) : blocks m.target m := by
  simp [blocks]

theorem separate (m : Modifier) (h : m.target = 3) (w : m.witnessed) :
    blocks 1 m = false ∧ blocks 2 m = false := by
  simp [blocks,h,w]

theorem localDate (m : Modifier) (h : m.target = 2) (w : m.witnessed) :
    blocks 1 m = false ∧ blocks 2 m := by
  simp [blocks,h,w]

theorem localAction (m : Modifier) (h : m.target = 1) (w : m.witnessed) :
    blocks 1 m ∧ blocks 2 m = false := by
  simp [blocks,h,w]

theorem requirement (r : Reading) (h : admit r) :
    r.grounded ∧ r.actionClear ∧ r.dateClear ∧ free 1 r ∧ free 2 r := by
  simpa [admit,and_assoc] using h

theorem objection (r : Reading) (m : Modifier) (p : m ∈ r.mods)
    (h : blocks 1 m ∨ blocks 2 m) : admit r = false := by
  rcases h with x|x
  · have e : r.mods.any (blocks 1) := List.any_eq_true.mpr ⟨m,p,x⟩
    simp [admit,free,e]
  · have e : r.mods.any (blocks 2) := List.any_eq_true.mpr ⟨m,p,x⟩
    simp [admit,free,e]

theorem noninterference (r : Reading) (m : Modifier) (t : m.target = 3) (w : m.witnessed) :
    admit {r with mods := m :: r.mods} = admit r := by
  obtain ⟨a,b⟩ := separate m t w
  simp [admit,free,a,b]

theorem intersection (a b : Reading) (h : together a b) : admit a ∧ admit b := by
  simpa [together] using h

end QualifierScope

/- A source field is evidence, even when it has no action. A challenge applies
   to an exact mention. No rank can grant external clearance. -/
namespace ObservationReview

structure Address where
  source : Nat
  lo : Nat
  hi : Nat
  deriving DecidableEq

structure Evidence where
  field : Address
  known : Nat
  expires : Option Nat
  action : Option Address

def current (t : Nat) (e : Evidence) : Prop :=
  e.known ≤ t ∧ ∀ stop, e.expires = some stop → t < stop

def challenged (holds : List Address) (e : Evidence) : Prop := e.field ∈ holds

def cleared (external : Address → Prop) (holds : List Address) (t : Nat)
    (e : Evidence) : Prop :=
  current t e ∧ external e.field ∧ ¬ challenged holds e

theorem noSelfApproval {auth : Address → Prop} {holds : List Address} {t : Nat}
    {e : Evidence} (missing : ¬ auth e.field) : ¬ cleared auth holds t e :=
  fun h => missing h.2.1

theorem unrelatedField {a : Address} {e : Evidence} (other : e.field ≠ a) :
    ¬ challenged [a] e := by
  simpa [challenged] using other

theorem heldEvenWithApproval {auth : Address → Prop} {holds : List Address} {t : Nat}
    {e : Evidence} (held : challenged holds e) : ¬ cleared auth holds t e :=
  fun h => h.2.2 held

theorem expired {t stop : Nat} {e : Evidence}
    (ends : e.expires = some stop) (late : stop ≤ t) : ¬ current t e :=
  fun h => Nat.not_lt_of_le late (h.2 stop ends)

theorem retainBothSides (rows : List Evidence) (n : Nat) :
    rows.take n ++ rows.drop n = rows := List.take_append_drop n rows

theorem preserveMembership {rows : List Evidence} {n : Nat} {e : Evidence} :
    e ∈ rows ↔ e ∈ rows.take n ∨ e ∈ rows.drop n := by
  rw [← List.mem_append, retainBothSides]

end ObservationReview

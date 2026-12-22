import Std

namespace SubjectClocks
inductive Axis where | report | event | unknown
inductive Match where | inside | outside | unknown | multiple
  deriving DecidableEq

structure Query where
  subject : List String
  axis : Axis
  lo : Nat
  hi : Nat

def make (left right : List String) (a : Axis) (lo hi : Nat) : Query :=
  ⟨left ++ right, a, lo, hi⟩

def pick {α} (a : Axis) (report event : List α) : List α :=
  match a with
  | .report => report
  | .event => event
  | .unknown => []

def classify (q : Query) (r e : List Nat) : Match :=
  match pick q.axis r e with
  | [] => .unknown
  | [x] => if q.lo ≤ x ∧ x ≤ q.hi then .inside else .outside
  | _ :: _ :: _ => .multiple

def candidate (subject : Prop) (m : Match) := subject ∧ m ≠ .outside

theorem independent (l r : List String) (a b : Axis) (x y u v : Nat) :
    (make l r a x y).subject = (make l r b u v).subject := rfl

theorem preserveWords (l r : List String) (a : Axis) (x y : Nat) (w : String) :
    w ∈ (make l r a x y).subject ↔ w ∈ l ∨ w ∈ r := List.mem_append

theorem reportOnly (s : List String) (lo hi : Nat) (r e e' : List Nat) :
    classify ⟨s,.report,lo,hi⟩ r e = classify ⟨s,.report,lo,hi⟩ r e' := rfl

theorem eventOnly (s : List String) (lo hi : Nat) (r r' e : List Nat) :
    classify ⟨s,.event,lo,hi⟩ r e = classify ⟨s,.event,lo,hi⟩ r' e := rfl

theorem noSubstitution (s : List String) (lo hi : Nat) (r e : List Nat) :
    classify ⟨s,.event,lo,hi⟩ r [] = .unknown ∧
    classify ⟨s,.report,lo,hi⟩ [] e = .unknown ∧
    classify ⟨s,.unknown,lo,hi⟩ r e = .unknown := ⟨rfl,rfl,rfl⟩

theorem insideExactly (q : Query) (r e : List Nat) (x : Nat)
    (h : pick q.axis r e = [x]) :
    classify q r e = .inside ↔ q.lo ≤ x ∧ x ≤ q.hi := by
  unfold classify
  rw [h]
  simp

theorem preserveAlternatives (q : Query) (r e : List Nat) (x y : Nat) (tail : List Nat)
    (h : pick q.axis r e = x :: y :: tail) : classify q r e = .multiple := by
  unfold classify
  rw [h]

theorem provisional (p : Prop) (hp : p) :
    candidate p .unknown ∧ candidate p .multiple :=
  ⟨⟨hp, by decide⟩, ⟨hp, by decide⟩⟩

theorem requiresSubject (p : Prop) (m : Match) (h : candidate p m) : p := h.1

theorem beforeIff (a b c d : Nat) (l : a ≤ b) (r : c ≤ d) :
    b < c ↔ ∀ x y, a ≤ x → x ≤ b → c ≤ y → y ≤ d → x < y := by
  constructor
  · intro x y z u v w t
    omega
  · intro all
    exact all b c l (Nat.le_refl _) (Nat.le_refl _) r

theorem equalIff (a b c d : Nat) (l : a ≤ b) (r : c ≤ d) :
    (a = b ∧ b = c ∧ c = d) ↔
    ∀ x y, a ≤ x → x ≤ b → c ≤ y → y ≤ d → x = y := by
  constructor
  · intro h x y p q u v
    omega
  · intro h
    have ac := h a c (Nat.le_refl _) l (Nat.le_refl _) r
    have bd := h b d l (Nat.le_refl _) r (Nat.le_refl _)
    have bc := h b c l (Nat.le_refl _) (Nat.le_refl _) r
    omega

theorem reversal : ∃ ra rb ea eb : Nat, ea ≤ ra ∧ eb ≤ rb ∧ ea < eb ∧ rb < ra :=
  ⟨20, 6, 1, 5, by decide⟩
end SubjectClocks

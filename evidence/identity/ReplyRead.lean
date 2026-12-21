namespace ReplyRead

-- A hit is an observed term, never a conclusion about an event.
abbrev Terms := Nat → Prop

def gap (query reply covered : Terms) : Terms :=
  fun t => query t ∧ reply t ∧ ¬ covered t

def observe (seen msg : Terms) (opened : Bool) : Terms :=
  fun t => seen t ∨ (opened = true ∧ msg t)

theorem inBoth {q r c : Terms} {t : Nat} (h : gap q r c t) :
    q t ∧ r t := ⟨h.1,h.2.1⟩

theorem noRepeat {q r c : Terms} {t : Nat} (h : c t) :
    ¬ gap q r c t := fun g => g.2.2 h

theorem unseen (s m : Terms) : observe s m false = s := by
  funext t
  simp [observe]

theorem monotone {s m : Terms} {b : Bool} {t : Nat} (h : s t) :
    observe s m b t := Or.inl h

theorem fewerGaps {q r s m : Terms} {b : Bool} {t : Nat}
    (h : gap q r (observe s m b) t) : gap q r s t :=
  ⟨h.1, h.2.1, fun hs => h.2.2 (monotone hs)⟩

theorem openedRemoves {q r s m : Terms} {t : Nat} (h : m t) :
    ¬ gap q r (observe s m true) t :=
  fun g => g.2.2 (Or.inr ⟨rfl,h⟩)

-- A parent bonus multiplies the reply's own gap mass.
def boost (own parent : Nat) := own * (1+parent)

theorem noTransfer (parent : Nat) : boost 0 parent = 0 := Nat.zero_mul _

theorem coverageInsufficient :
    ∃ (query reply : Terms) (occurred : Prop),
       (∀ t, query t → reply t) ∧ (∃ t, query t) ∧ ¬ occurred := by
  exact ⟨fun t => t = 1, fun t => t = 1, False, fun _ h => h, ⟨1,rfl⟩, id⟩

-- Within a single history an address has one role.
def retain (starter : Nat → Bool) (original suffix : List Nat) :=
  original.filter starter ++ suffix

theorem starterKept {a : Nat} {starter : Nat → Bool} {original suffix : List Nat}
    (ha : a ∈ original) (hs : starter a = true) :
    a ∈ retain starter original suffix :=
  List.mem_append_left _ (List.mem_filter.mpr ⟨ha,hs⟩)

theorem allStarters (wanted original suffix : List Nat) (starter : Nat → Bool)
    (eligible : ∀ a ∈ wanted, starter a = true)
    (baseline : ∀ a ∈ wanted, a ∈ original) :
    ∀ a ∈ wanted, a ∈ retain starter original suffix :=
  fun a h => starterKept (baseline a h) (eligible a h)

end ReplyRead

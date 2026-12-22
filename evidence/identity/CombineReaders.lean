import Std

namespace CombineReaders

structure Signal where
  parent : Nat
  reply : Nat
  anyReply : Nat
  localized : reply ≤ anyReply

def eligible (s : Signal) := 2 ≤ s.reply ∨ (1 ≤ s.reply ∧ 1 ≤ s.parent)
def protectedWord (s : Signal) := 0 < s.parent ∨ 0 < s.anyReply
def score (s : Signal) := min 4 s.parent + min 4 s.reply

theorem incomingProtected (s : Signal) (h : eligible s) : protectedWord s := by
  have := s.localized
  unfold eligible at h
  unfold protectedWord
  omega

theorem retentionIsWeaker : ∃ s, protectedWord s ∧ ¬ eligible s := by
  exact ⟨⟨1, 0, 0, by decide⟩, Or.inl (by decide), by simp [eligible]⟩

def before (a b : Signal) (cueA cueB : Nat) :=
  score a > score b ∨ (score a = score b ∧ cueA > cueB)

theorem noOverride (a b : Signal) (x y : Nat) (h : score a < score b) :
    ¬ before a b x y := by
  unfold before
  omega

theorem breakTie (a b : Signal) (x y : Nat) (h : score a = score b) :
    before a b x y ↔ x > y := by
  simp [before, h]

-- An abstract replacement. The host supplies actual sets, fees, link checks and pins.
structure Page where
  contains : Nat → Prop
  size : Nat
  spent : Nat

structure Input where
  first : Nat → Prop
  pin : Nat → Prop
  allowed : Nat → Prop
  signal : Nat → Signal
  pageLimit : Nat
  spendLimit : Nat

structure Step (i : Input) (a b : Page) where
  add : Nat
  drop : Nat → Prop
  fee : Nat
  refund : Nat
  linked : i.allowed add
  qualifies : eligible (i.signal add)
  removable : ∀ k, drop k → ¬ i.first k ∧ ¬ i.pin k ∧ ¬ protectedWord (i.signal k)
  update : ∀ k, b.contains k ↔ k = add ∨ (a.contains k ∧ ¬ drop k)
  receipt : b.spent = a.spent + fee
  charge : b.size + refund = a.size + fee
  cap : a.spent + fee ≤ i.spendLimit
  room : a.size + fee ≤ i.pageLimit + refund

def bounded (i : Input) (a : Page) := a.spent ≤ i.spendLimit ∧ a.size ≤ i.pageLimit
def keep (i : Input) (k : Nat) := i.first k ∨ i.pin k ∨ protectedWord (i.signal k)

theorem stepBudget {i a b} (s : Step i a b) : bounded i b := by
  have h := s.receipt
  have c := s.charge
  have m := s.cap
  have r := s.room
  unfold bounded
  omega

theorem stepKeeps {i a b} (s : Step i a b) (k : Nat) (p : keep i k) (h : a.contains k) :
    b.contains k := by
  apply (s.update k).mpr
  refine Or.inr ⟨h, fun d => ?_⟩
  obtain ⟨f, g, w⟩ := s.removable k d
  exact p.elim f (fun t => t.elim g w)

inductive Run (i : Input) (a : Page) : Page → Prop
| start : Run i a a
| next {b c} : Run i a b → Step i b c → Run i a c

theorem runBudget {i a b} (r : Run i a b) (h : bounded i a) : bounded i b := by
  cases r with
  | start => exact h
  | next _ s => exact stepBudget s

theorem noCredit {i a b} (r : Run i a b) : a.spent ≤ b.spent := by
  induction r with
  | start => exact Nat.le_refl _
  | next _ s ih => rw [s.receipt]; exact Nat.le_trans ih (Nat.le_add_right _ _)

theorem runKeeps {i a b} (r : Run i a b) (k : Nat) (p : keep i k) (h : a.contains k) :
    b.contains k := by
  induction r with
  | start => exact h
  | next _ s ih => exact stepKeeps s k p ih

theorem additionsStay {i a b c} (s : Step i a b) (r : Run i b c) :
    c.contains s.add := by
  apply runKeeps r _ (Or.inr (Or.inr (incomingProtected _ s.qualifies)))
  exact (s.update _).mpr (Or.inl rfl)

theorem runLinked {i a b} (r : Run i a b) (k : Nat) (h : b.contains k) :
    a.contains k ∨ (i.allowed k ∧ eligible (i.signal k)) := by
  induction r with
  | start => exact Or.inl h
  | next _ s ih =>
    rcases (s.update k).mp h with e | old
    · rw [e]
      exact Or.inr ⟨s.linked, s.qualifies⟩
    · exact ih old.1

theorem candidateCeiling {i a b} (r : Run i a b) (k : Nat)
    (missing : ¬ a.contains k) (absent : ¬ i.allowed k) : ¬ b.contains k := by
  intro h
  exact (runLinked r k h).elim missing (fun t => absent t.1)

end CombineReaders

/- Addresses and signals are local IDs on one authorized snapshot.
   A signal can denote an exact qualified alternative or a coarse field.
   Only the latter earns credit. Fees include the full message. -/
namespace FieldCover

abbrev SetOf := Nat → Prop
abbrev Index := Nat → Nat → Prop

def has (e : Index) (s : SetOf) (f : Nat) := ∃ k, s k ∧ e k f
def add (s : SetOf) (k : Nat) : SetOf := fun x => x = k ∨ s x
def erase (s : SetOf) (k : Nat) : SetOf := fun x => s x ∧ x ≠ k
def safe (e : Index) (s : SetOf) (k : Nat) :=
  ∀ f, e k f → has e (erase s k) f

variable {e : Index} {s t u fixed : SetOf} {k f : Nat}

theorem eraseKeeps (ok : safe e s k) (h : has e s f) : has e (erase s k) f := by
  obtain ⟨x,hx,hf⟩ := h
  by_cases eq : x = k
  · subst x
    exact ok f hf
  · exact ⟨x,⟨hx,eq⟩,hf⟩

theorem lastWitness (only : ∀ x, s x → e x f → x = k) (hit : e k f) :
    ¬ safe e s k := by
  intro ok
  obtain ⟨x,⟨hx,hne⟩,h⟩ := ok f hit
  exact hne (only x hx h)

-- Each removal sees the current survivors including the proposed new record.
inductive Refund (e : Index) (pins : SetOf) : SetOf → SetOf → Prop
  | done (s) : Refund e pins s s
  | step {s t k} : s k → ¬ pins k → safe e s k →
      Refund e pins (erase s k) t → Refund e pins s t

theorem survives (path : Refund e fixed s t) (h : has e s f) : has e t f := by
  induction path with
  | done => exact h
  | step _ _ ok _ ih => exact ih (eraseKeeps ok h)

theorem stays (path : Refund e fixed s t) (pin : fixed k) (h : s k) : t k := by
  induction path with
  | done => exact h
  | step _ no _ _ ih =>
    exact ih ⟨h,fun eq => no (eq ▸ pin)⟩

theorem subset (path : Refund e fixed s t) (h : t k) : s k := by
  induction path with
  | done => exact h
  | step _ _ _ _ ih => exact (ih h).1

def gain (e : Index) (reward s : SetOf) (k f : Nat) :=
  reward f ∧ e k f ∧ ¬ has e s f

theorem diminishing {reward : SetOf} (more : ∀ x, has e s x → has e t x)
    (credit : gain e reward t k f) : gain e reward s k f :=
  ⟨credit.1,credit.2.1,fun h => credit.2.2 (more f h)⟩

structure Policy where
  support : Index
  reward : SetOf
  linked : SetOf
  price : Nat → Nat
  limit : Nat
  cap : Nat

structure Page where
  delivered : SetOf
  pins : SetOf
  paid : Nat
  used : Nat

structure Swap (p : Policy) (a b : Page) (x refund : Nat) : Prop where
  link : p.linked x
  fresh : ¬ a.delivered x
  improves : ∃ f, gain p.support p.reward a.delivered x f
  keep : b.pins = add a.pins x
  removes : Refund p.support b.pins (add a.delivered x) b.delivered
  priced : refund ≤ a.paid
  fee : b.paid = a.paid - refund + p.price x
  used : b.used = a.used + p.price x
  fits : a.paid - refund + p.price x ≤ p.limit
  room : a.used + p.price x ≤ p.cap

variable {p : Policy} {a b : Page} {x r : Nat}

theorem retains (ok : Swap p a b x r) (h : has p.support a.delivered f) :
    has p.support b.delivered f := by
  obtain ⟨y,hy,hf⟩ := h
  exact survives ok.removes ⟨y,Or.inr hy,hf⟩

theorem newField (ok : Swap p a b x r) :
    ∃ f, p.reward f ∧ has p.support b.delivered f ∧ ¬ has p.support a.delivered f := by
  obtain ⟨field,reward,sup,missing⟩ := ok.improves
  exact ⟨field,reward,survives ok.removes ⟨x,Or.inl rfl,sup⟩,missing⟩

theorem fullFee (ok : Swap p a b x r) :
    b.used = a.used + p.price x ∧ b.paid ≤ p.limit ∧ b.used ≤ p.cap :=
  ⟨ok.used,ok.fee.symm ▸ ok.fits,ok.used.symm ▸ ok.room⟩

inductive Run (p : Policy) : Page → Page → Prop
  | stop (a) : Run p a a
  | more {a b c x r} : Swap p a b x r → Run p b c → Run p a c

theorem allFields (path : Run p a b) (h : has p.support a.delivered f) :
    has p.support b.delivered f := by
  induction path with
  | stop => exact h
  | more ok _ ih => exact ih (retains ok h)

theorem pinHistory (path : Run p a b) (pin : a.pins k) (h : a.delivered k) :
    b.delivered k := by
  induction path with
  | stop => exact h
  | more ok _ ih =>
    have next := ok.keep.symm ▸ (show add _ _ k from Or.inr pin)
    exact ih next (stays ok.removes next (Or.inr h))

theorem onlyLinked (path : Run p a b) (h : b.delivered k) :
    a.delivered k ∨ p.linked k := by
  induction path with
  | stop => exact Or.inl h
  | more ok _ ih =>
    rcases ih h with prev | linked
    · rcases subset ok.removes prev with eq | old
      · exact Or.inr (eq.symm ▸ ok.link)
      · exact Or.inl old
    · exact Or.inr linked

theorem limits (path : Run p a b) (start : a.paid ≤ p.limit ∧ a.used ≤ p.cap) :
    b.paid ≤ p.limit ∧ b.used ≤ p.cap := by
  induction path with
  | stop => exact start
  | more ok _ ih => exact ih (fullFee ok).2

-- Two addresses can have exactly the same signals. One may still be required.
theorem sourceCanDisappear :
    ∃ (e : Index) (s : SetOf), s 0 ∧ e 0 7 ∧ safe e s 0 ∧ ¬ erase s 0 0 := by
  refine ⟨fun _ f => f = 7,fun k => k = 0 ∨ k = 1,Or.inl rfl,rfl,?_,?_⟩
  · intro f h
    exact ⟨1,⟨Or.inr rfl,by decide⟩,h⟩
  · exact fun h => h.2 rfl

end FieldCover

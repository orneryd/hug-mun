namespace SingleEvent

structure Span where
  turn : Nat
  lo : Nat
  hi : Nat
  seen : Nat
  deriving DecidableEq

def usable (x : Span) (cut : Nat) : Prop :=
  x.lo < x.hi ∧ x.seen ≤ cut

instance (x : Span) (cut : Nat) : Decidable (usable x cut) := by
  unfold usable
  infer_instance

def choose (xs : List Span) (cut : Nat) : Nat → Option Span
  | 0 => none
  | i+1 => xs[i]?.filter (fun x => decide (usable x cut))

theorem abstain (xs : List Span) (t : Nat) : choose xs t 0 = none := rfl

theorem outside {xs : List Span} {i : Nat} (t : Nat) (h : xs.length ≤ i) :
    choose xs t (i+1) = none := by
  simp [choose, List.getElem?_eq_none h]

theorem accepted {xs : List Span} {t i : Nat} {x : Span}
    (h : choose xs t i = some x) : x ∈ xs ∧ x.lo < x.hi ∧ x.seen ≤ t := by
  cases i with
  | zero => simp [choose] at h
  | succ j =>
    cases he : xs[j]? with
    | none => simp [choose,he] at h
    | some y =>
      by_cases ok : usable y t
      · have eq : y = x := by simpa [choose,he,Option.filter,ok] using h
        subst x
        exact ⟨List.mem_of_getElem? he,ok⟩
      · simp [choose,he,Option.filter,ok] at h

theorem single {xs : List Span} {t i : Nat} {x y : Span}
    (a : choose xs t i = some x) (b : choose xs t i = some y) : x = y :=
  Option.some.inj (a.symm.trans b)

theorem noFuture {xs : List Span} {t i : Nat} {x : Span}
    (h : t < x.seen) : choose xs t i ≠ some x :=
  fun a => Nat.not_lt_of_le (accepted a).2.2 h

theorem exactSlice {s a b e : Nat} (ha : s ≤ a) (hab : a < b) (hb : b ≤ e) :
    0 < b-a ∧ a-s + (b-a) ≤ e-s := by omega

end SingleEvent

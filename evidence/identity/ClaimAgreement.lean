import Lean
open Lean
namespace ClaimAgreement

structure Key where
  scope : String
  subject : String
  role : String
  field : String
  deriving DecidableEq, FromJson

structure Claim (α : Type) where
  key : Key
  value : α
  first : Nat
  stop : Nat
  recorded : Nat
  retired : Nat
  supported : Bool
  deriving FromJson

structure View where
  key : Key
  atTime : Nat
  cut : Nat
  deriving FromJson

def visible (v : View) (x : Claim α) :=
  decide (v.key = x.key ∧ x.first ≤ v.atTime ∧ v.atTime < x.stop ∧
    x.recorded ≤ v.cut ∧ v.cut < x.retired ∧ x.supported = true)

def candidates (v : View) (xs : List (Claim α)) :=
  (xs.filter (visible v)).map Claim.value

def unique [DecidableEq α] : List α → Option α
  | [] => none
  | x :: xs => if xs.all (fun y => decide (y = x)) then some x else none

theorem localOnly (v : View) (x : Claim α) (h : visible v x = true) :
    v.key = x.key ∧ x.first ≤ v.atTime ∧ v.atTime < x.stop ∧
    x.recorded ≤ v.cut ∧ v.cut < x.retired ∧ x.supported = true := by
  exact of_decide_eq_true h

theorem ignored (v : View) (xs : List (Claim α)) (x : Claim α)
    (h : visible v x = false) :
    candidates v (xs ++ [x]) = candidates v xs := by
  simp [candidates,List.filter_append,h]

theorem isolate (v : View) (xs : List (Claim α)) (x : Claim α)
    (h : v.key ≠ x.key) :
    candidates v (xs ++ [x]) = candidates v xs := by
  apply ignored
  simp [visible,h]

theorem history (v : View) (xs : List (Claim α)) (x : Claim α)
    (h : v.cut < x.recorded) :
    candidates v (xs ++ [x]) = candidates v xs := by
  apply ignored
  simp [visible,Nat.not_le.mpr h]

theorem unsupported (v : View) (xs : List (Claim α)) (x : Claim α)
    (h : x.supported = false) :
    candidates v (xs ++ [x]) = candidates v xs := by
  apply ignored
  simp [visible,h]

theorem grounded [DecidableEq α] (xs : List α) (x : α)
    (h : unique xs = some x) : x ∈ xs ∧ ∀ y ∈ xs, y = x := by
  cases xs with
  | nil => simp [unique] at h
  | cons a tail =>
    simp only [unique] at h
    split at h
    · rename_i agree
      simp at h
      subst x
      simp [List.all_eq_true] at agree
      exact ⟨List.mem_cons_self, fun y p => (List.mem_cons.mp p).elim id (agree y)⟩
    · contradiction

theorem ambiguity [DecidableEq α] (xs : List α) (a b : α)
    (ha : a ∈ xs) (hb : b ∈ xs) (ne : a ≠ b) : unique xs = none := by
  cases h : unique xs with
  | none => rfl
  | some x =>
    have p := (grounded xs x h).2
    exact False.elim (ne ((p a ha).trans (p b hb).symm))

theorem direct [DecidableEq α] (v : View) (xs : List (Claim α)) (a : α)
    (h : unique (candidates v xs) = some a) :
    ∃ r ∈ xs, visible v r = true ∧ r.value = a := by
  have m := (grounded _ _ h).1
  simpa [candidates,List.mem_map,and_assoc] using m

-- Comparable quantities in one canonical unit, one active claim per origin.
structure Measurement where
  origin : String
  value : Int
  radius : Nat
  deriving FromJson

def total (rs : List Measurement) := (rs.map Measurement.value).sum
def inside (rs : List Measurement) (r : Measurement) :=
  decide ((r.value - r.radius) * (rs.length : Int) ≤ total rs ∧
          total rs ≤ (r.value + r.radius) * (rs.length : Int))

def close (ε : Nat) (a b : Measurement) :=
  decide (a.radius = b.radius ∧ a.value ≤ b.value + ε)

def permit (ε : Nat) (rs : List Measurement) :=
  decide (2 ≤ rs.length ∧ (rs.map Measurement.origin).Nodup) &&
  rs.all (fun a => a.origin != "" && inside rs a && rs.all (close ε a))

theorem independentIds (ε : Nat) (rs : List Measurement) (h : permit ε rs = true) :
    2 ≤ rs.length ∧ (rs.map Measurement.origin).Nodup := by
  exact of_decide_eq_true (Bool.and_eq_true_iff.mp h).1

theorem bounds (ε : Nat) (rs : List Measurement) (h : permit ε rs = true)
    (a : Measurement) (ha : a ∈ rs) :
    a.origin ≠ "" ∧ inside rs a = true ∧ ∀ b ∈ rs, close ε a b = true := by
  have p := List.all_eq_true.mp (Bool.and_eq_true_iff.mp h).2 a ha
  simp [List.all_eq_true] at p
  exact ⟨p.1.1,p.1.2,p.2⟩

theorem meanInEveryInterval (ε : Nat) (rs : List Measurement) (h : permit ε rs = true)
    (a : Measurement) (ha : a ∈ rs) :
    (a.value - a.radius) * (rs.length : Int) ≤ total rs ∧
    total rs ≤ (a.value + a.radius) * (rs.length : Int) := by
  exact of_decide_eq_true (bounds ε rs h a ha).2.1

theorem noChaining (ε : Nat) (rs : List Measurement) (h : permit ε rs = true)
    (a b : Measurement) (ha : a ∈ rs) (hb : b ∈ rs) :
    a.radius = b.radius ∧ a.value - b.value ≤ ε ∧ b.value - a.value ≤ ε := by
  have ab := of_decide_eq_true ((bounds ε rs h a ha).2.2 b hb)
  have ba := of_decide_eq_true ((bounds ε rs h b hb).2.2 a ha)
  omega

def approveAt (v : View) (ε : Nat) (xs : List (Claim Measurement)) :=
  permit ε (candidates v xs)

theorem scopedAverage (v : View) (ε : Nat) (xs : List (Claim Measurement))
    (x : Claim Measurement) (h : visible v x = false) :
    approveAt v ε (xs ++ [x]) = approveAt v ε xs := by
  simp only [approveAt,ignored v xs x h]

theorem contributors (v : View) (ε : Nat) (xs : List (Claim Measurement))
    (h : approveAt v ε xs = true) :
    ∃ a ∈ xs, ∃ b ∈ xs, visible v a = true ∧ visible v b = true ∧
    a.value.origin ≠ b.value.origin := by
  have d := independentIds ε _ h
  have pair : ∃ a ∈ candidates v xs, ∃ b ∈ candidates v xs, a.origin ≠ b.origin := by
    generalize candidates v xs = ys at d ⊢
    cases ys with
    | nil => simp at d
    | cons a tail =>
      cases tail with
      | nil => simp at d
      | cons b rest =>
        have distinct : a.origin ≠ b.origin := by
          have clean := d.2
          simp at clean
          exact clean.1.1
        exact ⟨a,by simp,b,by simp,distinct⟩
  obtain ⟨a,ha,b,hb,ne⟩ := pair
  obtain ⟨x,mx,ex⟩ := List.mem_map.mp ha
  obtain ⟨y,my,ey⟩ := List.mem_map.mp hb
  have hx := List.mem_filter.mp mx
  have hy := List.mem_filter.mp my
  exact ⟨x,hx.1,y,hy.1,hx.2,hy.2,by rw [ex,ey]; exact ne⟩

-- One possible time must fit every constraint on a candidate.
def fits (window : List Nat) (checks : List (Nat → Bool)) :=
  window.any fun t => checks.all fun p => p t

theorem commonTime (window : List Nat) (checks : List (Nat → Bool)) :
    fits window checks = true ↔ ∃ t ∈ window, ∀ p ∈ checks, p t = true := by
  simp [fits, List.any_eq_true, List.all_eq_true]

theorem narrow (window : List Nat) (prior later : List (Nat → Bool))
    (h : fits window (prior ++ later) = true) : fits window prior = true := by
  obtain ⟨t,m,ok⟩ := (commonTime _ _).mp h
  exact (commonTime _ _).mpr ⟨t,m,fun p hp => ok p (List.mem_append_left _ hp)⟩

theorem impossiblePair (window : List Nat) (checks : List (Nat → Bool))
    (p q : Nat → Bool) (hp : p ∈ checks) (hq : q ∈ checks)
    (contra : ∀ t ∈ window, p t = true → q t = false) : fits window checks = false := by
  cases h : fits window checks with
  | false => rfl
  | true =>
    obtain ⟨t,m,ok⟩ := (commonTime _ _).mp h
    have yes := ok q hq
    rw [contra t m (ok p hp)] at yes
    contradiction

end ClaimAgreement

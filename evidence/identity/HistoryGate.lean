import Referents
namespace HistoryGate
open Lean Referents

structure Key where
  scope : String
  actor : String
  action : String
  owner : String
  subject : String
  deriving FromJson, DecidableEq

structure Row where
  key : Key
  day : Nat
  id : String
  head : Version
  deriving FromJson

structure Request where
  key : Key
  day : Nat
  tick : Nat
  old : String
  fresh : String
  deriving FromJson

def eligible (q : Request) (r : Row) : Bool := decide
  (r.key = q.key ∧ r.head.tick < q.tick ∧
    (q.day = 0 ∨ r.day = 0 ∨ r.day = q.day))

def edit (q : Request) : Edit :=
  ⟨q.tick,q.old,q.fresh,1,true,true⟩

def selectOne (q : Request) : List Row → Option String
  | [r] => if decide (0 < q.day ∧ q.day = r.day) && allowed [r.head] (edit q)
           then some r.id else none
  | _ => none

def target (q : Request) (rs : List Row) :=
  selectOne q (rs.filter (eligible q))

theorem noMatch (q : Request) (rs : List Row) (h : rs.filter (eligible q) = []) :
    target q rs = none := by simp [target,h,selectOne]

theorem twoVeto (q : Request) (rs : List Row) (a b : Row) (rest : List Row)
    (h : rs.filter (eligible q) = a :: b :: rest) :
    target q rs = none := by simp [target,h,selectOne]

theorem sameKey (q : Request) (r : Row) (h : eligible q r) :
    r.key = q.key ∧ r.head.tick < q.tick := by
  simp only [eligible,decide_eq_true_eq] at h
  exact ⟨h.1,h.2.1⟩

theorem uniqueRecord (q : Request) (rs : List Row) (k : String) (h : target q rs = some k) :
    ∃ r, rs.filter (eligible q) = [r] ∧ r.id = k ∧
    0 < q.day ∧ q.day = r.day ∧ allowed [r.head] (edit q) := by
  unfold target at h
  cases he : rs.filter (eligible q) with
  | nil => simp [he,selectOne] at h
  | cons r tail =>
    cases tail with
    | cons x xs => simp [he,selectOne] at h
    | nil =>
      rw [he] at h
      simp only [selectOne] at h
      split at h
      · rename_i ok
        simp only [Bool.and_eq_true,decide_eq_true_eq] at ok
        exact ⟨r,rfl,Option.some.inj h,ok.1.1,ok.1.2,ok.2⟩
      · contradiction

theorem noMissingDay (q : Request) (rs : List Row) (h : q.day = 0) :
    target q rs = none := by
  cases hit : target q rs with
  | none => rfl
  | some k =>
    obtain ⟨_,_,_,pos,_⟩ := uniqueRecord q rs k hit
    omega

theorem stale (q : Request) (r : Row) (h : r.head.value ≠ q.old) :
    selectOne q [r] = none := by
  have veto : ¬allowed [r.head] (edit q) := by
    intro yes
    exact h (requiresWitness _ _ _ yes).2.2.2.2
  simp [selectOne,veto]

theorem unrelated (q : Request) (rs : List Row) (r : Row) (h : r.key ≠ q.key) :
    target q (r :: rs) = target q rs := by
  simp [target,List.filter,eligible,h]

theorem earlierReading (q : Request) (v : Version) (rest : History) (t : Nat)
    (h : t < q.tick) :
    asOf (revise (v :: rest) (edit q)) t = asOf (v :: rest) t :=
  prior _ _ _ h

end HistoryGate

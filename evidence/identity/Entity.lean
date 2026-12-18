import Lean

namespace Entity
open Lean

structure Point where
  scope : String
  topic : String
  field : String
  id : String
  day : Nat
  turn : Nat
  offset : Nat
  current : Bool
  deriving FromJson, DecidableEq

structure Request where
  scope : String
  topic : String
  field : String
  rank : Nat
  known : Nat
  head : String
  path : List Point
  deriving FromJson

def valid (q : Request) (x : Point) : Bool :=
  x.scope == q.scope && x.topic == q.topic && x.field == q.field &&
  x.id != "" && 0 < x.turn && x.turn ≤ q.known &&
  if q.field == "report" then x.day == 0
  else (q.field == "occurrence" || q.field == "start") && x.current && x.day > 0

def older (q : Request) (x y : Point) : Bool :=
  if q.field == "report" then
    y.turn < x.turn || (y.turn == x.turn && y.offset < x.offset)
  else y.day < x.day

def ordered (q : Request) : List Point → Bool
  | [] => true
  | x :: xs => xs.all (fun y => x.id != y.id && older q x y) && ordered q xs

def allow (q : Request) : Bool :=
  q.scope != "" && q.topic != "" && q.rank > 0 && q.rank ≤ 24 &&
  q.path.length ≤ 4 && (q.path.head?.map Point.id == some q.head) &&
  q.path.all (valid q) && ordered q q.path

theorem bounded (q : Request) (h : allow q) :
    0 < q.rank ∧ q.rank ≤ 24 ∧ q.path.length ≤ 4 := by
  simp [allow] at h
  grind

theorem anchored (q : Request) (h : allow q) :
    ∃ x xs, q.path = x :: xs ∧ x.id = q.head := by
  cases hp : q.path <;> simp [allow,hp] at h ⊢
  grind

theorem checked {q : Request} (h : allow q) {x : Point} (m : x ∈ q.path) :
    valid q x := by
  simp only [allow,Bool.and_eq_true,List.all_eq_true] at h
  exact h.1.2 x m

theorem sameParticipant {q : Request} (h : allow q) {x : Point} (m : x ∈ q.path) :
    x.scope = q.scope ∧ x.topic = q.topic ∧ x.field = q.field ∧ x.turn ≤ q.known := by
  have p := checked h m
  simp [valid] at p
  grind

theorem neverDatesReport {q : Request} (h : allow q) {x : Point}
    (m : x ∈ q.path) (f : q.field = "report") : x.day = 0 := by
  have p := checked h m
  simp [valid,f] at p
  exact p.2

theorem currentDay {q : Request} (h : allow q) {x : Point}
    (m : x ∈ q.path) (f : q.field ≠ "report") :
    (q.field = "occurrence" ∨ q.field = "start") ∧ x.current ∧ x.day > 0 := by
  have p := checked h m
  simp [valid,f] at p
  grind

theorem pairOrder {q : Request} {xs : List Point} (h : ordered q xs) :
    xs.Pairwise (fun x y => x.id ≠ y.id ∧ older q x y = true) := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp [ordered] at h
    exact List.pairwise_cons.mpr ⟨h.1,ih h.2⟩

theorem noRepeat {q : Request} (h : allow q) : (q.path.map Point.id).Nodup := by
  simp only [allow,Bool.and_eq_true] at h
  unfold List.Nodup
  rw [List.pairwise_map]
  exact (pairOrder h.2).imp (fun p => p.1)

theorem dayOrder {q : Request} (h : allow q) (f : q.field ≠ "report") :
    q.path.Pairwise (fun x y => y.day < x.day) := by
  simp only [allow,Bool.and_eq_true] at h
  exact (pairOrder h.2).imp (fun p => by simpa [older,f] using p.2)

theorem reportOrder {q : Request} (h : allow q) (f : q.field = "report") :
    q.path.Pairwise (fun x y => y.turn < x.turn ∨
      (y.turn = x.turn ∧ y.offset < x.offset)) := by
  simp only [allow,Bool.and_eq_true] at h
  exact (pairOrder h.2).imp (fun p => by simpa [older,f] using p.2)

end Entity

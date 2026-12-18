import Lean

namespace Clocks
open Lean

structure Claim where
  scope : String
  topic : String
  field : String
  id : String
  day : Nat
  turn : Nat
  revises : String
  action : String
  correction : Bool
  deriving FromJson, DecidableEq

def track (a b : Claim) : Bool :=
  a.scope == b.scope && a.topic == b.topic && a.field == b.field

def slot (a b : Claim) : Bool := track a b && a.day == b.day

def before (a b : Claim) : Bool :=
  track a b && a.id != b.id && a.day < b.day

def replaces (a b : Claim) : Bool :=
  slot a b && a.id != b.id && a.turn > b.turn && a.correction &&
  a.action != "" && a.action == b.action && a.revises == b.id

-- The history supplied at admission is the previously admitted track.
def admit (a : Claim) (xs : List Claim) : Bool :=
  a.id != "" && a.topic != "" && a.scope != "" && a.field != "" &&
  a.day > 0 && a.turn > 0 &&
  xs.all (fun b => track a b && a.id != b.id && b.turn ≤ a.turn) &&
  if xs.any (slot a) then
    xs.any (fun b => replaces a b &&
      xs.all (fun c => !(slot a c) || c.turn ≤ b.turn))
  else !a.correction && a.revises == ""

def visible (day known : Nat) (a : Claim) : Bool :=
  a.day ≤ day && a.turn ≤ known

def later (a b : Claim) : Bool :=
  a.day > b.day || (a.day == b.day && a.turn > b.turn)

def winner (xs : List Claim) (day known : Nat) (a : Claim) : Bool :=
  visible day known a &&
    xs.all (fun b => !(visible day known b) || !(later b a))

def view (xs : List Claim) (day known : Nat) : List String :=
  (xs.filter (winner xs day known)).map Claim.id

theorem eventOrder {a b : Claim} (h : before a b) :
    track a b ∧ a.day < b.day := by simp [before] at h; grind

theorem transitive {a b c : Claim} (h : before a b) (k : before b c)
    (ids : a.id ≠ c.id) : before a c := by
  simp [before, track] at *
  grind

theorem revisionOrder {a b : Claim} (h : replaces a b) :
    slot a b ∧ a.turn > b.turn ∧ a.correction ∧ a.revises = b.id ∧
    a.action = b.action ∧ a.action ≠ "" := by
  simp [replaces] at h
  grind

theorem disjoint {a b : Claim} (h : replaces a b) :
    before a b = false ∧ before b a = false := by
  simp [replaces, slot] at h
  simp [before,h.1.1.1.1.1.1.2]

theorem fresh {a : Claim} {xs : List Claim} (h : admit a xs)
    {b : Claim} (k : b ∈ xs) : track a b ∧ a.id ≠ b.id ∧ b.turn ≤ a.turn := by
  simp only [admit, Bool.and_eq_true, List.all_eq_true] at h
  have hh := h.1.2 b k
  simpa [and_assoc] using hh

theorem currentOnly {a : Claim} {xs : List Claim} (h : admit a xs)
    {old : Claim} (m : old ∈ xs) (s : slot a old) :
    ∃ b ∈ xs, replaces a b ∧ ∀ c ∈ xs, slot a c → c.turn ≤ b.turn := by
  have ex : xs.any (slot a) = true := List.any_eq_true.mpr ⟨old,m,s⟩
  simp [admit, ex] at h
  obtain ⟨b,hb,r,u⟩ := h.2
  exact ⟨b,hb,r,fun c hc sc => by simpa [sc] using u c hc⟩

theorem noOrphan {a : Claim} {xs : List Claim} (h : admit a xs)
    (noneHere : xs.any (slot a) = false) : a.correction = false ∧ a.revises = "" := by
  simp [admit, noneHere] at h
  exact h.2

theorem bounded {a : Claim} {xs : List Claim} {d k : Nat} (h : winner xs d k a) :
    a.day ≤ d ∧ a.turn ≤ k := by simp [winner,visible] at h; exact h.1

theorem maximal {a b : Claim} {xs : List Claim} {d k : Nat} (h : winner xs d k a)
    (m : b ∈ xs) (v : visible d k b) : later b a = false := by
  simp [winner] at h
  simpa [v] using h.2 b m

theorem hidden {a : Claim} (xs : List Claim) {d k : Nat}
    (h : visible d k a = false) : view (a :: xs) d k = view xs d k := by
  have same : winner (a :: xs) d k = winner xs d k := by
    funext b
    simp [winner,h]
  unfold view
  rw [same]
  simp [winner,h]

theorem unchangedHistory {a : Claim} (xs : List Claim) {d k : Nat}
    (h : k < a.turn) : view (a :: xs) d k = view xs d k :=
  hidden xs (by simp [visible, Nat.not_le.mpr h])

theorem futureDay {a : Claim} (xs : List Claim) {d k : Nat}
    (h : d < a.day) : view (a :: xs) d k = view xs d k :=
  hidden xs (by simp [visible, Nat.not_le.mpr h])

theorem correctionHidesOld {a b : Claim} {xs : List Claim} {d k : Nat}
    (h : replaces a b) (m : a ∈ xs) (v : visible d k a) :
    winner xs d k b = false := by
  cases bad : winner xs d k b with
  | false => rfl
  | true =>
   have impossible := maximal bad m v
   simp [replaces,slot] at h
   simp [later] at impossible
   grind

-- Edges use founding versions. A correction never creates a second slot.
def adjacent (xs : List Claim) (a b : Claim) : Bool :=
  before a b && a.revises == "" && b.revises == "" &&
  xs.all (fun c => !(before a c && before c b))

theorem noSkip {a b c : Claim} {xs : List Claim} (h : adjacent xs a b)
    (m : c ∈ xs) (e : before a c) : before c b = false := by
  simp [adjacent] at h
  simpa [e] using h.2 c m

theorem lateInsertion {a b c : Claim} (xs : List Claim)
    (ac : before a c) (cb : before c b) :
    adjacent (c :: xs) a b = false := by
  simp [adjacent,ac,cb]

theorem sameDayNoStep {a b : Claim} (xs : List Claim) (h : a.day = b.day) :
    adjacent xs a b = false := by simp [adjacent,before,h]

theorem revisionNoStep {a b c : Claim} (xs : List Claim)
    (r : replaces a b) (valid : b.id ≠ "") :
    adjacent xs a c = false ∧ adjacent xs c a = false := by
  have p := (revisionOrder r).2.2.2.1
  simp [adjacent,p,valid]

structure Request where
  item : Claim
  history : List Claim
  day : Nat
  known : Nat
  deriving FromJson

def check (q : Request) :=
  (admit q.item q.history, (q.history.filter (adjacent q.history q.item)).map Claim.id,
   (q.history.filter (replaces q.item)).map Claim.id, view q.history q.day q.known)
end Clocks

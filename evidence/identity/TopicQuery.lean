/- A record has already passed the caller's access check. A display count is
   not an epistemic constraint. An explicit correction may change the domain. -/
namespace TopicQuery

structure Request where
  key : Nat
  known : Nat
  displayCount : Option Nat
  searchText : String

structure Domain where
  key : Nat
  since : Nat
  stop : Option Nat
  choices : List Int

def visible (q : Request) (d : Domain) : Prop :=
  d.key = q.key ∧ d.since ≤ q.known ∧ ∀ s, d.stop = some s → q.known < s

def answer (xs : List Int) : Option Int :=
  match xs with
  | [a] => some a
  | _ => none

def read (q : Request) (d : Domain) (_h : visible q d) :=
  (answer d.choices, d.choices)

theorem sameBinding {q : Request} {d : Domain} (count : Option Nat) (s : String) :
    visible {q with displayCount := count, searchText := s} d ↔ visible q d := Iff.rfl

theorem allOptions {q : Request} {d : Domain} (h : visible q d) (n : Nat) (s : String) :
    read {q with displayCount := some n, searchText := s} d h = read q d h := rfl

theorem noPromotion {a b : Int} {rest : List Int} :
    answer (a :: b :: rest) = none := rfl

theorem reversed (xs : List Int) :
    answer (xs.map (fun x => -x)) = (answer xs).map (fun x => -x) := by
  match xs with
  | [] => rfl
  | [_] => rfl
  | _ :: _ :: _ => rfl

theorem expire {q : Request} {old : Domain} (stop : old.stop = some q.known) :
    ¬ visible q old := fun h => Nat.lt_irrefl _ (h.2.2 q.known stop)

theorem coverage {α : Type} {targets prior extra : List α}
    (before : ∀ x ∈ targets, x ∈ prior) : ∀ x ∈ targets, x ∈ prior ++ extra :=
  fun x hx => List.mem_append_left extra (before x hx)

theorem extensionCanReopen :
    ∃ xs ys : List Int, answer xs = some 1 ∧ answer (xs ++ ys) = none :=
  ⟨[1], [2], rfl, rfl⟩

end TopicQuery

/- Receipt order and field validity are separate inputs. The cursor is scoped
   to one caller-visible, immutable permutation of paired exchanges. -/
namespace ChainReader

structure Entry where
  report : Nat
  reply : Option Nat
  episode : Nat
  challenges : List Nat

def supports (r : Entry) (x : Nat) : Prop :=
  r.report = x ∨ r.reply = some x

def retrieved (rows : List Entry) (x : Nat) : Prop :=
  ∃ r ∈ rows, supports r x

def covered (rows : List Entry) (needed : List Nat) : Prop :=
  ∀ x ∈ needed, retrieved rows x

theorem replyIsNotSpeaker {r : Entry} {x : Nat} (other : r.report ≠ x)
    (h : supports r x) : r.reply = some x := h.resolve_left other

theorem immutableChallenge {xs ys : List Entry} {r : Entry} {x : Nat}
    (seen : r ∈ xs) (held : x ∈ r.challenges) :
    ∃ e ∈ xs ++ ys, e.report = r.report ∧ x ∈ e.challenges :=
  ⟨r, List.mem_append_left _ seen, rfl, held⟩

theorem morePages {xs ys : List Entry} {needed : List Nat}
    (ok : covered xs needed) : covered (xs ++ ys) needed := by
  intro x hx
  obtain ⟨r, present, h⟩ := ok x hx
  exact ⟨r, List.mem_append_left _ present, h⟩

theorem exhaustive {original order : List Entry} {needed : List Nat}
    (same : List.Perm original order) (ok : covered original needed) :
    covered order needed := by
  intro x hx
  obtain ⟨r, present, h⟩ := ok x hx
  exact ⟨r, same.mem_iff.mp present, h⟩

theorem missingOnFirst {rows : List Entry} {x n : Nat}
    (allSeen : retrieved rows x) (missing : ¬ retrieved (rows.take n) x) :
    retrieved (rows.drop n) x := by
  obtain ⟨r,mem,h⟩ := allSeen
  rw [← List.take_append_drop n rows, List.mem_append] at mem
  exact ⟨r, mem.resolve_left (fun p => missing ⟨r,p,h⟩), h⟩

theorem incompletePrefix {xs ys : List Entry} {needed : List Nat}
    (missing : ¬ covered (xs ++ ys) needed) : ¬ covered xs needed :=
  fun h => missing (morePages h)

end ChainReader

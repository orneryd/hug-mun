namespace SourceCursor

-- An address and its speaker and time are scoped to one immutable history.
structure Record where
  address : Nat
  speaker : Nat
  time : Nat
  body : List UInt8

structure Response where
  index : List Nat
  opened : List Record
  used : Nat

def readGroup (s : Response) (cap cost : Nat) (group : List Record) : Response :=
  if s.used + cost ≤ cap then
    { s with opened := s.opened ++ group, used := s.used + cost }
  else s

def delivered (s : Response) (r : Record) := r ∈ s.opened

theorem indexOnly (idx : List Nat) (n : Nat) (r : Record) :
    ¬ delivered ⟨idx, [], n⟩ r := by simp [delivered]

theorem atomic (s : Response) (cap cost : Nat) (g : List Record) :
    readGroup s cap cost g = s ∨
    ∀ r ∈ g, delivered (readGroup s cap cost g) r := by
  unfold readGroup
  split
  · exact Or.inr (fun _ h => List.mem_append_right _ h)
  · exact Or.inl rfl

theorem unchanged (s : Response) (cap cost : Nat) (g : List Record)
    (h : cap < s.used + cost) : readGroup s cap cost g = s := by
  unfold readGroup
  rw [if_neg (Nat.not_le_of_lt h)]

def send (cap : Nat) (s : Response) (item : Nat × List Record) :=
  readGroup s cap item.1 item.2

theorem bounded (s : Response) (cap : Nat) (items : List (Nat × List Record))
    (h : s.used ≤ cap) : (items.foldl (send cap) s).used ≤ cap := by
  induction items generalizing s with
  | nil => exact h
  | cons x xs ih =>
    apply ih
    unfold send readGroup
    split
    · next fit => exact fit
    · exact h

theorem keepsPrefix (s : Response) (cap : Nat) (items : List (Nat × List Record))
    (r : Record) (h : delivered s r) :
    delivered (items.foldl (send cap) s) r := by
  induction items generalizing s with
  | nil => exact h
  | cons x xs ih =>
    apply ih
    unfold send readGroup
    split
    · exact List.mem_append_left _ h
    · exact h

-- A text reference reuses only an earlier body. Its metadata stays local.
def restore (s : Response) (target prior : Record) : Option Record :=
  if s.opened.any (fun x => x.address == prior.address && x.body == prior.body)
  then some { target with body := prior.body } else none

theorem aliasPreserves (s : Response) (r p : Record) (same : p.body = r.body)
    (ok : restore s r p ≠ none) : restore s r p = some r := by
  unfold restore at *
  split
  · rw [same]
  · next unavailable => exact False.elim (ok (if_neg unavailable))

theorem noForward (idx : List Nat) (used : Nat) (r p : Record) :
    restore ⟨idx, [], used⟩ r p = none := by simp [restore]

theorem separateAddresses (s : Response) (a b : Record) (ha : s.opened = [a])
    (different : b.address ≠ a.address) : ¬ delivered s b := by
  unfold delivered
  rw [ha, List.mem_singleton]
  exact fun eq => different (congrArg Record.address eq)

end SourceCursor

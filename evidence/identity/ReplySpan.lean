namespace ReplySpan

-- Addresses are local to a fixed immutable history. Offsets are half-open.
structure Span where
  source : Nat
  first : Nat
  last : Nat

def covers (sent wanted : Span) :=
  sent.source = wanted.source ∧ sent.first ≤ wanted.first ∧
  wanted.first < wanted.last ∧ wanted.last ≤ sent.last

theorem sameSource {s w : Span} (h : covers s w) :
    s.source = w.source := h.1

theorem partialEnd {s w : Span} (h : s.last < w.last) : ¬ covers s w :=
  fun c => Nat.not_le_of_lt h c.2.2.2

theorem partialStart {s w : Span} (h : w.first < s.first) : ¬ covers s w :=
  fun c => Nat.not_le_of_lt h c.2.1

theorem context {s w larger : Span} (h : covers s w)
    (parent : covers larger s) : covers larger w :=
  ⟨parent.1.trans h.1, Nat.le_trans parent.2.1 h.2.1,
   h.2.2.1, Nat.le_trans h.2.2.2 parent.2.2.2⟩

structure Reads where
  originals : List Nat
  snippets : List Span
  used : Nat

def preview (r : Reads) (s : Span) (fee : Nat) : Reads :=
  { r with snippets := s :: r.snippets, used := r.used + fee }

def reopen (r : Reads) (source fee : Nat) : Reads :=
  { r with originals := source :: r.originals, used := r.used + fee }

theorem noOriginalCredit (r : Reads) (s : Span) (fee : Nat) :
    (preview r s fee).originals = r.originals := rfl

theorem paidTwice (r : Reads) (s : Span) (p f : Nat) :
    (reopen (preview r s p) s.source f).used = r.used + p + f := rfl

theorem bounded (r : Reads) (s : Span) (p f cap : Nat)
    (ok : r.used ≤ cap) (pq : p ≤ (cap - r.used)/4)
    (left : f ≤ cap - (r.used + p)) :
    (reopen (preview r s p) s.source f).used ≤ cap := by
  rw [paidTwice]
  omega

theorem reopened (r : Reads) (s : Span) (p f : Nat) :
    s.source ∈ (reopen (preview r s p) s.source f).originals := by
  exact List.mem_cons_self

end ReplySpan

namespace LineEvidence

abbrev Span := Nat × Nat

def chain (stop : Nat) : Nat → List Span → Bool
  | a, [] => a == stop
  | a, (lo,hi)::xs => a == lo && lo ≤ hi && chain stop hi xs

def width (xs : List Span) := (xs.map (fun p => p.2 - p.1)).sum

theorem total (stop start : Nat) (xs : List Span) (h : chain stop start xs) :
    start + width xs = stop := by
  induction xs generalizing start with
  | nil => simpa [chain,width] using h
  | cons head tail ih =>
    obtain ⟨lo,hi⟩ := head
    simp [chain] at h
    have last := ih hi h.2
    have add : width ((lo,hi)::tail) = hi-lo + width tail := by simp [width]
    omega

theorem within (stop start : Nat) (xs : List Span) (h : chain stop start xs)
    (s : Span) (mem : s ∈ xs) : start ≤ s.1 ∧ s.1 ≤ s.2 ∧ s.2 ≤ stop := by
  induction xs generalizing start with
  | nil => simp at mem
  | cons head tail ih =>
    obtain ⟨lo,hi⟩ := head
    simp [chain] at h
    rcases List.mem_cons.mp mem with eq | rest
    · subst s
      have last := total stop hi tail h.2
      simp only
      omega
    · have sub := ih hi h.2 rest
      omega

theorem noBacktrack (stop start lo hi : Nat) (tail : List Span)
    (h : chain stop start ((lo,hi)::tail)) (s : Span) (mem : s ∈ tail) :
    hi ≤ s.1 := by
  simp [chain] at h
  exact (within stop hi tail h.2 s mem).1

theorem rejoin (xs : List Nat) (atPos : Nat) :
    xs.take atPos ++ xs.drop atPos = xs := List.take_append_drop atPos xs

def quote (xs : List Nat) (lo n : Nat) := (xs.drop lo).take n

theorem quoteSource (xs : List Nat) (lo n c : Nat) (h : c ∈ quote xs lo n) :
    c ∈ xs := by
  exact List.mem_of_mem_drop (List.mem_of_mem_take h)

structure Report where
  origin : Nat
  received : Nat
  words : List Nat

def cut (r : Report) (pos : Nat) :=
  ({ r with words := r.words.take pos }, { r with words := r.words.drop pos })

theorem oneWitness (r : Report) (pos : Nat) :
    (cut r pos).1.origin = r.origin ∧ (cut r pos).2.origin = r.origin := ⟨rfl,rfl⟩

theorem noEarlierAccess (r : Report) (pos t : Nat) (h : t < r.received) :
    t < (cut r pos).1.received ∧ t < (cut r pos).2.received := ⟨h,h⟩

theorem contextual (r : Report) (pos : Nat) :
    (cut r pos).1.words ++ (cut r pos).2.words = r.words := rejoin _ _

end LineEvidence

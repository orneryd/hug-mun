/- An Entry is (recorded tick, unique report address). The index is assumed to
   enumerate the immutable caller-visible scope in recording order. "seen" holds
   validated bodies, not search hits. Broken paths stop before the broken link
   with no end marker. Do not supply a suffix reached over an invalid link. -/
namespace ScopeEnd

abbrev Entry := Nat × Nat

def ordered : List Entry → Prop
  | [] => True
  | r :: rs => (∀ e ∈ rs, r.1 ≤ e.1) ∧ ordered rs

def required (cut : Nat) (rs : List Entry) : List Nat :=
  (rs.filter fun e => decide (e.1 ≤ cut)).map Prod.snd

def scan (cut : Nat) (seen : List Nat) (ended : Bool) : List Entry → Option (List Nat)
  | [] => if ended then some [] else none
  | r :: rs =>
    if cut < r.1 then some []
    else if r.2 ∈ seen then (scan cut seen ended rs).map (r.2 :: ·)
    else none

variable {cut : Nat} {seen ids : List Nat} {ended : Bool} {rs : List Entry}

theorem beyond {r : Entry} (late : cut < r.1) (ord : ordered (r :: rs)) :
    required cut (r :: rs) = [] := by
  have h : ∀ e ∈ r :: rs, ¬ e.1 ≤ cut := by
    intro e he
    rcases List.mem_cons.mp he with eq | hm
    · exact eq ▸ Nat.not_le.mpr late
    · exact Nat.not_le.mpr (Nat.lt_of_lt_of_le late (ord.1 e hm))
  have empty : ((r :: rs).filter fun e => decide (e.1 ≤ cut)) = [] := by
    apply List.eq_nil_iff_forall_not_mem.mpr
    intro e hem
    obtain ⟨mem,ok⟩ := List.mem_filter.mp hem
    exact h e mem (of_decide_eq_true ok)
  simp [required, empty]

theorem exactScope (ord : ordered rs) (success : scan cut seen ended rs = some ids) :
    ids = required cut rs := by
  induction rs generalizing ids with
  | nil =>
    cases ended <;> simp_all [scan, required]
  | cons r rs ih =>
    by_cases late : cut < r.1
    · rw [beyond late ord]
      simpa [scan, late] using success.symm
    have le := Nat.le_of_not_gt late
    by_cases hit : r.2 ∈ seen
    · cases h : scan cut seen ended rs with
      | none => simp [scan, late, hit, h] at success
      | some tail =>
        have eq := ih ord.2 h
        simp [scan, late, hit, h] at success
        rw [← success, eq]
        simp [required, le]
    · simp [scan, late, hit] at success

theorem delivered (success : scan cut seen ended rs = some ids) :
    ∀ id ∈ ids, id ∈ seen := by
  induction rs generalizing ids with
  | nil => cases ended <;> simp_all [scan]
  | cons r rs ih =>
    by_cases late : cut < r.1
    · simp [scan, late] at success
      simp [success]
    by_cases hit : r.2 ∈ seen
    · cases h : scan cut seen ended rs with
      | none => simp [scan, late, hit, h] at success
      | some tail =>
        simp [scan, late, hit, h] at success
        rw [← success]
        intro k hk
        rcases List.mem_cons.mp hk with eq | mem
        · exact eq ▸ hit
        · exact ih h k mem
    · simp [scan, late, hit] at success

theorem missingBlocks {k : Nat} (ord : ordered rs) (wanted : k ∈ required cut rs)
    (absent : k ∉ seen) : scan cut seen ended rs = none := by
  cases h : scan cut seen ended rs with
  | none => rfl
  | some result =>
    rw [← exactScope ord h] at wanted
    exact False.elim (absent (delivered h k wanted))

theorem noSeal (allDue : ∀ r ∈ rs, r.1 ≤ cut) :
    scan cut seen false rs = none := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    have le := allDue r (by simp)
    have tail := ih (fun e he => allDue e (List.mem_cons_of_mem r he))
    simp [scan, Nat.not_lt.mpr le, tail]

theorem enough (ord : ordered rs) (present : ∀ k ∈ required cut rs, k ∈ seen) :
    scan cut seen true rs = some (required cut rs) := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    by_cases late : cut < r.1
    · rw [beyond late ord]
      simp [scan, late]
    have le := Nat.le_of_not_gt late
    have req : required cut (r :: rs) = r.2 :: required cut rs := by simp [required, le]
    rw [req] at present ⊢
    have tail := ih ord.2 (fun k hk => present k (List.mem_cons_of_mem _ hk))
    simp [scan, late, present r.2 (by simp), tail]

theorem atCutoff {r : Entry} (same : r.1 = cut) (absent : r.2 ∉ seen) :
    scan cut seen ended (r :: rs) = none := by simp [scan, same, absent]

-- No function of visible bodies alone can distinguish these two underlying scopes.
theorem unseenTail (complete : List Nat → Bool) (accept : complete [1] = true) :
    ∃ xs : List Entry, ordered xs ∧ complete [1] = true ∧ 2 ∈ required 3 xs ∧ 2 ∉ ([1] : List Nat) :=
  ⟨[(1,1),(2,2)], by simp [ordered], accept, by decide, by decide⟩

-- Optional receipt check. Stop on the first mismatch, including a premature seal.
-- The ordered admission projection is now the trusted reference.
def guarded (cut : Nat) (seen : List Nat) (ended : Bool) :
    List Entry → List Entry → Option (List Nat)
  | [], [] => if ended then some [] else none
  | a :: xs, b :: ys =>
    if a = b then
      if cut < a.1 then some []
      else if a.2 ∈ seen then (guarded cut seen ended xs ys).map (a.2 :: ·)
      else none
    else none
  | _, _ => none

theorem receiptAgreement (index : List Entry)
    (ok : guarded cut seen ended index rs = some ids) :
    scan cut seen ended rs = some ids := by
  induction index generalizing rs ids with
  | nil =>
    cases rs with
    | nil => simpa [guarded,scan] using ok
    | cons => simp [guarded] at ok
  | cons a xs ih =>
    cases rs with
    | nil => simp [guarded] at ok
    | cons b ys =>
      by_cases same : a = b
      · subst b
        by_cases late : cut < a.1
        · simpa [guarded,scan,late] using ok
        by_cases hit : a.2 ∈ seen
        · cases h : guarded cut seen ended xs ys with
          | none => simp [guarded,late,hit,h] at ok
          | some rest =>
            simp [guarded,late,hit,h] at ok
            simp [scan,late,hit,ih h,ok]
        · simp [guarded,late,hit] at ok
      · simp [guarded,same] at ok

theorem guardedExact {index : List Entry} (ord : ordered rs)
    (ok : guarded cut seen ended index rs = some ids) : ids = required cut rs :=
  exactScope ord (receiptAgreement index ok)

theorem prematureEnd (a : Entry) : guarded cut seen ended [] (a :: rs) = none := rfl

theorem mismatch {a b : Entry} (diff : a ≠ b) (xs : List Entry) :
    guarded cut seen ended (a :: xs) (b :: rs) = none := by simp [guarded,diff]

end ScopeEnd

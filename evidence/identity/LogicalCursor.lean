import ScopeEnd

/- A single authorized, immutable admission projection is the reference.
   Entry = (recorded tick, immutable report address). Natural numbers encode
   times and addresses in their original order, including the ID tie-break.
   The projection must be independent of the traversal being checked.
   An accepted row has already passed source, version and visibility checks.
   This model does not establish those checks or completeness before admission.
   A cursor page contains rows acknowledged in cursor order. Earlier reads
   count only when the cursor reaches them. A gap cannot stand in for END. -/
namespace LogicalCursor
open ScopeEnd

structure Binding where
  scope : Nat
  caller : Nat
  revision : Nat
  snapshot : Nat
  cut : Nat
  deriving DecidableEq

structure Page where
  bound : Binding
  checked : Bool
  rows : List Entry

inductive Boundary where
  | gap
  | sealed
  | next (e : Entry)

def sorted (xs : List Entry) : Prop :=
  xs.Pairwise (fun a b => a.1 < b.1 ∨ (a.1 = b.1 ∧ a.2 < b.2))

def advance (b : Binding) (ledger : List Entry) (p : Page) : Option (List Entry) :=
  if p.bound = b ∧ p.checked = true ∧ ledger.take p.rows.length = p.rows ∧
     p.rows.all (fun r => decide (r.1 ≤ b.cut)) = true then
    some (ledger.drop p.rows.length)
  else none

def readPages (b : Binding) : List Page → List Entry → Option (List Entry)
  | [], xs => some xs
  | p :: ps, xs => (advance b xs p).bind (readPages b ps)

def stop (cut : Nat) : Boundary → List Entry → Prop
  | .sealed, [] => True
  | .next h, e :: _ => h = e ∧ cut < e.1
  | _, _ => False

def complete (b closing : Binding) (xs : List Entry) (ps : List Page)
    (marker : Boundary) : Prop :=
  closing = b ∧ ∃ rest, readPages b ps xs = some rest ∧ stop b.cut marker rest

def deliveredRows (ps : List Page) := ps.flatMap Page.rows

variable {b closing : Binding} {xs rest : List Entry} {ps : List Page}
  {p : Page} {marker : Boundary}

theorem recordingOrder (h : sorted xs) : ordered xs := by
  induction xs with
  | nil => exact True.intro
  | cons e es ih =>
    obtain ⟨head, tail⟩ := List.pairwise_cons.mp h
    refine ⟨?_, ih tail⟩
    intro f hf
    rcases head f hf with lt | ⟨eq, _⟩
    · exact Nat.le_of_lt lt
    · exact Nat.le_of_eq eq

theorem compose (left right : List Page) (ledger : List Entry) (bind : Binding) :
    readPages bind (left ++ right) ledger =
      (readPages bind left ledger).bind (readPages bind right) := by
  induction left generalizing ledger with
  | nil => rfl
  | cons a as ih =>
    simp only [List.cons_append, readPages]
    cases advance bind ledger a with
    | none => rfl
    | some tail => exact ih tail

theorem unchanged (ok : advance b xs p = some rest) :
    p.bound = b ∧ p.checked = true ∧ xs = p.rows ++ rest ∧
    ∀ r ∈ p.rows, r.1 ≤ b.cut := by
  unfold advance at ok
  split at ok
  · rename_i gate
    obtain ⟨same, checked, matchesRows, due⟩ := gate
    have tail := Option.some.inj ok
    refine ⟨same, checked, ?_, ?_⟩
    · rw [← tail]
      exact (List.take_append_drop p.rows.length xs).symm.trans
        (congrArg (· ++ xs.drop p.rows.length) matchesRows)
    · intro r hr
      exact of_decide_eq_true (List.all_eq_true.mp due r hr)
  · contradiction

theorem prefixInvariant (ok : readPages b ps xs = some rest) :
    xs = deliveredRows ps ++ rest ∧
    (∀ r ∈ deliveredRows ps, r.1 ≤ b.cut) ∧
    (∀ page ∈ ps, page.bound = b ∧ page.checked = true) := by
  induction ps generalizing xs with
  | nil => simp [readPages] at ok; simp [deliveredRows, ok]
  | cons a as ih =>
    cases step : advance b xs a with
    | none => simp [readPages, step] at ok
    | some mid =>
      obtain ⟨same,checked,h,first⟩ := unchanged step
      obtain ⟨more,due,stamps⟩ := ih (xs := mid) (by simpa [readPages, step] using ok)
      rw [more] at h
      simp only [deliveredRows, List.flatMap_cons] at *
      refine ⟨by simpa only [List.append_assoc] using h, ?_, ?_⟩
      · intro x hx
        exact (List.mem_append.mp hx).elim (first x) (due x)
      · intro q hq
        rcases List.mem_cons.mp hq with rfl | tail
        · exact ⟨same,checked⟩
        · exact stamps q tail

theorem suffixOrdered (front : List Entry) (ord : ordered (front ++ rest)) :
    ordered rest := by
  induction front with
  | nil => exact ord
  | cons _ _ ih => exact ih ord.2

theorem noOutstanding (ord : ordered rest) (stopOK : stop b.cut marker rest) :
    required b.cut rest = [] := by
  cases marker <;> cases rest <;> simp [stop] at stopOK
  · rfl
  · exact beyond stopOK.2 ord

theorem exactCoverage (ord : sorted xs) (ok : complete b closing xs ps marker) :
    (deliveredRows ps).map Prod.snd = required b.cut xs := by
  obtain ⟨_, tail, read, stopped⟩ := ok
  obtain ⟨splitRows,due,_⟩ := prefixInvariant read
  have order := recordingOrder ord
  rw [splitRows] at order ⊢
  have empty := noOutstanding (suffixOrdered (deliveredRows ps) order) stopped
  have allRows : (deliveredRows ps).filter (fun e => decide (e.1 ≤ b.cut)) =
      deliveredRows ps := List.filter_eq_self.mpr (fun e he => decide_eq_true (due e he))
  simp only [required, List.filter_append, List.map_append, allRows]
  unfold required at empty
  rw [empty, List.append_nil]

theorem omitted {id : Nat} (ord : sorted xs) (due : id ∈ required b.cut xs)
    (missing : id ∉ (deliveredRows ps).map Prod.snd) :
    ¬ complete b closing xs ps marker := by
  intro ok
  exact missing ((exactCoverage ord ok).symm ▸ due)

theorem boundaryTie {e : Entry} {es : List Entry} (tie : e.1 = b.cut) :
    ¬ stop b.cut marker (e :: es) := by
  cases marker <;> simp [stop, tie]

theorem stale (bad : p.bound ≠ b) : advance b xs p = none := by
  simp [advance, bad]

theorem mismatch (bad : xs.take p.rows.length ≠ p.rows) : advance b xs p = none := by
  simp [advance, bad]

theorem noGap : ¬ complete b closing xs ps .gap := by
  rintro ⟨_, tail, _, stopped⟩
  cases tail <;> simp [stop] at stopped

theorem premature {e : Entry} : ¬ stop b.cut .sealed (e :: rest) := by
  simp [stop]

-- A fully covered scope can contain contradictory reports. Two distinct
-- addresses at the cutoff both survive. No inference about truth follows.
theorem completeConflict (bind : Binding) (conflict : Nat → Nat → Prop)
    (disagree : conflict 1 2) :
    ∃ reports : List Entry, sorted reports ∧
      complete bind bind reports [⟨bind,true,reports⟩] .sealed ∧
      ∃ i ∈ required bind.cut reports, ∃ j ∈ required bind.cut reports, conflict i j := by
  refine ⟨[(bind.cut,1),(bind.cut,2)], ?_, ?_, 1, ?_, 2, ?_, disagree⟩
  · simp [sorted]
  · refine ⟨rfl, [], ?_, True.intro⟩
    simp [readPages, advance]
  · simp [required]
  · simp [required]

end LogicalCursor

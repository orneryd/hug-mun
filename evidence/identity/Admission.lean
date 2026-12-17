import Lean

/- Only the vote is a model output. References and attestations come from
   the importing application, outside the untrusted text channel. -/
namespace Admission
open Lean

structure Ref where
  scope : String
  owner : String
  source : String
  kind : String
  binding : String
  deriving FromJson, ToJson, DecidableEq

structure Pair where
  a : Ref
  b : Ref
  ambiguous : Bool
  vote : String
  deriving FromJson, ToJson

inductive Verdict where
  | reject | review | candidate | verified
  deriving DecidableEq, Repr

def decidePair (p : Pair) : Verdict :=
  if p.a.scope = "" ∨ p.a.scope ≠ p.b.scope ∨ p.a.owner ≠ p.b.owner ∨
     p.a.source = "" ∨ p.b.source = "" ∨ p.a.source = p.b.source ∨
     p.a.kind ≠ p.b.kind ∨ p.vote = "different" then .reject
  else if p.a.owner = "" ∨ p.a.kind = "" ∨ p.ambiguous = true ∨ p.vote ≠ "same" then .review
  else if p.a.binding = "" ∨ p.b.binding = "" then .candidate
  else if p.a.binding = p.b.binding then .verified else .reject

def linked (p : Pair) : Prop :=
  decidePair p = .verified ∨ decidePair p = .candidate

theorem linkGuard (p : Pair) (h : linked p) :
    p.a.scope = p.b.scope ∧ p.a.scope ≠ "" ∧
    p.a.owner = p.b.owner ∧ p.a.owner ≠ "" ∧
    p.a.kind = p.b.kind ∧ p.a.kind ≠ "" ∧
    p.a.source ≠ "" ∧ p.b.source ≠ "" ∧ p.a.source ≠ p.b.source ∧
    p.vote = "same" ∧ p.ambiguous = false := by
  unfold linked decidePair at h
  split at h <;> simp_all
  split at h <;> simp_all
  grind

theorem bindingGuard (p : Pair) (h : decidePair p = .verified) :
    p.a.binding ≠ "" ∧ p.a.binding = p.b.binding := by
  unfold decidePair at h
  split at h <;> simp_all
  split at h <;> simp_all
  split at h <;> simp_all

theorem distinctBindings (p : Pair) (a : p.a.binding ≠ "") (b : p.b.binding ≠ "")
    (ne : p.a.binding ≠ p.b.binding) : ¬linked p := by
  unfold linked decidePair
  simp [a,b,ne]
  split <;> simp_all
  split <;> simp_all

structure Change where
  id : String
  scope : String
  owner : String
  subject : String
  field : String
  value : String
  source : String
  since : Nat
  recorded : Nat
  revises : String
  deriving DecidableEq, FromJson, ToJson

abbrev History := List Change

def sameSlot (x y : Change) : Bool :=
  x.scope == y.scope && x.owner == y.owner && x.subject == y.subject &&
  x.field == y.field && x.since == y.since

def latest (xs : History) (c : Change) : Option Change :=
  xs.find? fun x => sameSlot x c

def fresh (xs : History) (c : Change) : Bool :=
  match latest xs c with
  | none => c.revises == ""
  | some old => c.revises == old.id && decide (old.recorded < c.recorded)

def commit (approved : List Change) (p : Pair) (c : Change) (xs : History) : History :=
  if xs.any (fun x => x.id == c.id) then xs
  else if decidePair p = .verified ∧ c ∈ approved ∧
      c.scope = p.b.scope ∧ c.owner = p.b.owner ∧ c.source = p.b.source ∧
      c.subject = p.b.binding ∧ c.id ≠ "" ∧ c.field ≠ "" ∧ c.value ≠ "" ∧
      c.since ≤ c.recorded ∧ fresh xs c = true then c :: xs
  else xs

variable (auth : List Change) (p : Pair) (c : Change) (xs : History)

theorem commitGuard (changed : commit auth p c xs ≠ xs) :
    commit auth p c xs = c :: xs ∧ decidePair p = .verified ∧ c ∈ auth ∧
    c.scope = p.b.scope ∧ c.owner = p.b.owner ∧ c.source = p.b.source ∧
    c.subject = p.b.binding ∧ c.since ≤ c.recorded ∧ fresh xs c = true := by
  unfold commit at *
  split at changed <;> simp_all

theorem replay : commit auth p c (commit auth p c xs) = commit auth p c xs := by
  by_cases h : commit auth p c xs = xs
  · rw [h,h]
  · rw [(commitGuard auth p c xs h).1]
    simp [commit]

theorem tentativeNoWrite (h : decidePair p ≠ .verified) : commit auth p c xs = xs := by
  simp [commit,h]

theorem unapprovedNoWrite (h : c ∉ auth) : commit auth p c xs = xs := by
  simp [commit,h]

theorem correction (old : Change) (prev : latest xs c = some old)
    (changed : commit auth p c xs ≠ xs) :
    c.revises = old.id ∧ old.recorded < c.recorded := by
  have g := commitGuard auth p c xs changed
  have h := g.2.2.2.2.2.2.2.2
  simp [fresh,prev] at h
  exact h

structure Request where
  pair : Pair
  change : Change
  deriving FromJson

def ingest (approved : History) (start : History) (batch : List Request) : History :=
  batch.foldl (fun acc r => commit approved r.pair r.change acc) start

theorem batchIsolation (batch : List Request)
    (safe : ∀ r ∈ batch, decidePair r.pair ≠ .verified ∨ r.change ∉ auth) :
    ingest auth xs batch = xs := by
  induction batch generalizing xs with
  | nil => rfl
  | cons r tail ih =>
    have noWrite : commit auth r.pair r.change xs = xs := by
      cases safe r (by simp) with
      | inl h => exact tentativeNoWrite _ _ _ _ h
      | inr h => exact unapprovedNoWrite _ _ _ _ h
    change ingest auth (commit auth r.pair r.change xs) tail = xs
    rw [noWrite]
    exact ih xs (fun z hz => safe z (List.mem_cons_of_mem _ hz))

/-- A trusted import may add a new ID or leave the log alone.
    It cannot change a previous entry. -/
theorem historyShape (batch : List Request) :
    ∃ added, ingest auth xs batch = added ++ xs ∧ ∀ e ∈ added, e ∈ auth := by
  induction batch generalizing xs with
  | nil => exact ⟨[], rfl, by simp⟩
  | cons r tail ih =>
    let ys := commit auth r.pair r.change xs
    obtain ⟨zs, eq, ok⟩ := ih ys
    change ∃ added, ingest auth ys tail = added ++ xs ∧ _
    by_cases h : ys = xs
    · exact ⟨zs, by rw [eq,h], ok⟩
    · have g := commitGuard auth r.pair r.change xs h
      refine ⟨zs ++ [r.change], ?_, ?_⟩
      · rw [eq, show ys = r.change :: xs from g.1, List.append_assoc]
        rfl
      · intro x hx
        simp at hx
        rcases hx with h|h
        · exact ok x h
        · exact h.symm ▸ g.2.2.1

theorem uniqueIds (batch : List Request) (valid : (xs.map Change.id).Nodup) :
    ((ingest auth xs batch).map Change.id).Nodup := by
  induction batch generalizing xs with
  | nil => exact valid
  | cons r tail ih =>
    apply ih
    change ((commit auth r.pair r.change xs).map Change.id).Nodup
    unfold commit
    split
    · exact valid
    · rename_i absent
      split
      · simp at absent
        simp [valid, List.mem_map]
        exact absent
      · exact valid

def Ordered (log : History) : Prop :=
  log.Pairwise fun newer older => sameSlot older newer = true → older.recorded < newer.recorded

theorem latestBounds (valid : Ordered xs) (x : Change) (mem : x ∈ xs)
    (same : sameSlot x c = true) :
    ∃ head, latest xs c = some head ∧ x.recorded ≤ head.recorded := by
  induction xs with
  | nil => simp at mem
  | cons y ys ih =>
    obtain ⟨first,rest⟩ := List.pairwise_cons.mp valid
    by_cases h : sameSlot y c = true
    · refine ⟨y, by simp [latest,h], ?_⟩
      rcases List.mem_cons.mp mem with eq|tail
      · exact eq ▸ Nat.le_refl _
      · have xy : sameSlot x y = true := by
          simp [sameSlot] at *
          grind
        exact Nat.le_of_lt (first x tail xy)
    · have tail : x ∈ ys := by
        rcases List.mem_cons.mp mem with eq|tail
        · subst x
          contradiction
        · exact tail
      simpa [latest,h] using ih rest tail

/-- Corrections to a single slot are strictly ordered by recording time,
    even when events on other tracks interleave. -/
theorem orderedBatch (batch : List Request) (valid : Ordered xs) :
    Ordered (ingest auth xs batch) := by
  induction batch generalizing xs with
  | nil => exact valid
  | cons r tail ih =>
    apply ih
    change Ordered (commit auth r.pair r.change xs)
    by_cases h : commit auth r.pair r.change xs = xs
    · rw [h]
      exact valid
    · rw [(commitGuard _ _ _ _ h).1]
      apply List.pairwise_cons.mpr
      refine ⟨?_, valid⟩
      intro old mem same
      obtain ⟨head,prev,le⟩ := latestBounds r.change xs valid old mem same
      exact Nat.lt_of_le_of_lt le (correction auth r.pair r.change xs head prev h).2

/-- Dry-run exactly one retry before publishing. A batch whose interpretation
    would change on retry stays pending. No extra changes are silently applied. -/
def unstable (approved start : History) (batch : List Request) : Prop :=
  let first := ingest approved start batch
  ingest approved first batch ≠ first

instance (approved start : History) (batch : List Request) :
    Decidable (unstable approved start batch) := by
  unfold unstable
  infer_instance

def publish (approved start : History) (batch : List Request) : History :=
  if unstable approved start batch then start else ingest approved start batch

theorem batchReplay (batch : List Request) :
    publish auth (publish auth xs batch) batch = publish auth xs batch := by
  by_cases h : unstable auth xs batch
  · have eq : publish auth xs batch = xs := if_pos h
    rw [eq,eq]
  · have eq : publish auth xs batch = ingest auth xs batch := if_neg h
    have fixed : ingest auth (ingest auth xs batch) batch = ingest auth xs batch := by
      exact Classical.byContradiction h
    rw [eq]
    unfold publish
    split <;> simp_all

theorem publishIsolation (batch : List Request)
    (safe : ∀ r ∈ batch, decidePair r.pair ≠ .verified ∨ r.change ∉ auth) :
    publish auth xs batch = xs := by
  simp [publish, batchIsolation auth xs batch safe]

theorem publishPreserves (batch : List Request) (valid : Ordered xs)
    (ids : (xs.map Change.id).Nodup) :
    let result := publish auth xs batch
    Ordered result ∧ (result.map Change.id).Nodup ∧
    ∃ added, result = added ++ xs ∧ ∀ e ∈ added, e ∈ auth := by
  dsimp only [publish]
  split
  · exact ⟨valid, ids, [], rfl, by simp⟩
  · exact ⟨orderedBatch auth xs batch valid, uniqueIds auth xs batch ids, historyShape auth xs batch⟩

end Admission

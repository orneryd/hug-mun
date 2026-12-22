-- Finite evidence and citation checks. A document is one address and its bytes.
namespace Recheck

structure Doc where
  id : Nat
  body : List UInt8
  deriving DecidableEq

structure Ref where
  id : Nat
  quote : List UInt8

def allowed (scope : Option Nat) (id : Nat) : Prop :=
  scope = none ∨ scope = some id

def extend (base extra : List Doc) (scope : Option Nat) :=
  base ++ extra.filter (fun d => decide (scope = none ∨ scope = some d.id) && !base.contains d)

theorem preserve (base extra : List Doc) (scope : Option Nat) (d : Doc)
    (h : d ∈ base) : d ∈ extend base extra scope := by
  exact List.mem_append.mpr (Or.inl h)

theorem narrow (base extra : List Doc) (k : Nat) (d : Doc)
    (before : ∀ r ∈ base, r.id = k) (h : d ∈ extend base extra (some k)) : d.id = k := by
  rcases List.mem_append.mp h with original | fresh
  · exact before d original
  · have ok := (List.mem_filter.mp fresh).2
    simp at ok
    exact ok.1.symm

-- Offsets are existential because quotes may repeat in the same document.
def located (docs : List Doc) (r : Ref) : Prop :=
  r.quote ≠ [] ∧ ∃ d ∈ docs, d.id = r.id ∧ ∃ a b, d.body = a ++ r.quote ++ b

structure Claim where
  text : List UInt8
  refs : List Ref

def checked (docs : List Doc) (scope : Option Nat) (cs : List Claim) : Prop :=
  cs ≠ [] ∧ ∀ c ∈ cs, c.refs ≠ [] ∧ ∀ r ∈ c.refs, allowed scope r.id ∧ located docs r

-- The host checks the same authorized records again after generation.
-- This abstracts the order-independent equality check on unique keys.
def release (delivered fresh : List Doc) (scope : Option Nat) (cs : List Claim) : Prop :=
  (∀ d, d ∈ delivered ↔ d ∈ fresh) ∧ checked delivered scope cs ∧ checked fresh scope cs

theorem everyCitation (given now : List Doc) (scope : Option Nat) (cs : List Claim)
    (ok : release given now scope cs) (c : Claim) (hc : c ∈ cs) (r : Ref) (hr : r ∈ c.refs) :
    allowed scope r.id ∧ located given r ∧ located now r := by
  have old := (ok.2.1.2 c hc).2 r hr
  exact ⟨old.1, old.2, ((ok.2.2.2 c hc).2 r hr).2⟩

theorem missingRefStopsAnswer (given now : List Doc) (scope : Option Nat) (cs : List Claim)
    (c : Claim) (hc : c ∈ cs) (missing : c.refs = []) : ¬ release given now scope cs := by
  intro ok
  exact (ok.2.1.2 c hc).1 missing

theorem changedStopsAnswer (given now : List Doc) (scope : Option Nat) (cs : List Claim)
    (d : Doc) (old : d ∈ given) (gone : d ∉ now) : ¬ release given now scope cs := by
  intro ok
  exact gone ((ok.1 d).mp old)

theorem noBorrowing (given now : List Doc) (scope : Option Nat) (cs : List Claim)
    (c : Claim) (hc : c ∈ cs) (r : Ref) (hr : r ∈ c.refs)
    (absent : ∀ d ∈ given, d.id ≠ r.id) : ¬ release given now scope cs := by
  intro ok
  obtain ⟨d, hd, id, _⟩ := (everyCitation given now scope cs ok c hc r hr).2.1.2
  exact absent d hd id

-- A follow-up is automatic on an observed gap. A retry consumes the allowance.
def retry (gap used : Bool) : Bool := gap && !used
theorem automatic : retry true false = true := rfl
theorem bounded (gap : Bool) : retry gap true = false := by simp [retry]

-- Negative result for citation checking in isolation. Changing the text
-- while keeping its references cannot change the location-only decision.
theorem sameRefsSameLocationCheck (ds : List Doc) (scope : Option Nat)
    (a b : List UInt8) (refs : List Ref) :
    checked ds scope [⟨a, refs⟩] ↔ checked ds scope [⟨b, refs⟩] := by
  simp [checked]

-- The model assumes that a parser has already established the endpoint
-- ordinals (days or aligned calendar periods). A missing year gives none.
def gapOK (a b : Option Nat) (n : Nat) : Bool :=
  match a, b with
  | some x, some y => decide (max x y - min x y = n)
  | _, _ => false

theorem explicitEndpoints (a b : Option Nat) (n : Nat) (ok : gapOK a b n = true) :
    ∃ x y, a = some x ∧ b = some y ∧ max x y - min x y = n := by
  cases a with
  | none => contradiction
  | some x =>
    cases b with
    | none => contradiction
    | some y => exact ⟨x, y, rfl, rfl, of_decide_eq_true ok⟩

theorem noAssumedYear (a : Option Nat) (n : Nat) :
    gapOK a none n = false ∧ gapOK none a n = false := by
  cases a <;> exact ⟨rfl, rfl⟩

-- An address repeated in the prose needs a witness in this claim. The
-- caller classifies source tokens and quoted content before applying this.
def inlineOK (c : Claim) (ids : List Nat) :=
  ids.all (fun k => c.refs.any (fun r => r.id == k))

theorem repeatedID (c : Claim) (ids : List Nat) (k : Nat)
    (ok : inlineOK c ids = true) (member : k ∈ ids) :
    ∃ r ∈ c.refs, r.id = k := by
  have hit := List.all_eq_true.mp ok k member
  obtain ⟨r, hr, same⟩ := List.any_eq_true.mp hit
  exact ⟨r, hr, eq_of_beq same⟩

#print axioms explicitEndpoints
#print axioms noAssumedYear
#print axioms repeatedID
#print axioms sameRefsSameLocationCheck
#print axioms preserve
#print axioms narrow
#print axioms everyCitation
#print axioms missingRefStopsAnswer
#print axioms changedStopsAnswer
#print axioms noBorrowing
#print axioms automatic
#print axioms bounded
end Recheck

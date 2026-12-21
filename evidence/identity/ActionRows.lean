/- Coordinates count Unicode code points. An action found by retrieval is
   only a candidate and can never supply a verified occurrence on its own. -/
namespace ActionRows

structure Span where
  source : Nat
  lo : Nat
  hi : Nat
  deriving DecidableEq

def covers (parent child : Span) : Prop :=
  parent.source = child.source ∧ parent.lo ≤ child.lo ∧
  child.lo < child.hi ∧ child.hi ≤ parent.hi

structure Mention where
  quote : Span
  verb : Option Span
  recorded : Nat

def eligible (doc : Span) (known cap : Nat) (m : Mention) : Prop :=
  m.recorded ≤ known ∧ covers doc m.quote ∧ m.quote.hi - m.quote.lo ≤ cap ∧
  ∀ v, m.verb = some v → covers m.quote v

theorem nested {a b c : Span} (ab : covers a b) (bc : covers b c) : covers a c :=
  ⟨ab.1.trans bc.1, Nat.le_trans ab.2.1 bc.2.1, bc.2.2.1,
    Nat.le_trans bc.2.2.2 ab.2.2.2⟩

theorem sourceBound {m : Mention} {d v : Span} {k n : Nat}
    (ok : eligible d k n m) (verb : m.verb = some v) : covers d v :=
  nested ok.2.1 (ok.2.2.2 v verb)

theorem futureHidden {m : Mention} {d : Span} {k n : Nat} (future : k < m.recorded) :
    ¬ eligible d k n m := fun h => Nat.not_le_of_lt future h.1

theorem cannotBorrow {m : Mention} {d v : Span} {k n : Nat}
    (other : d.source ≠ v.source) (verb : m.verb = some v) : ¬ eligible d k n m :=
  fun h => other (sourceBound h verb).1

theorem withoutVerb {d q : Span} {k n : Nat} (subset : covers d q)
    (fits : q.hi - q.lo ≤ n) : eligible d k n ⟨q,none,k⟩ :=
  ⟨Nat.le_refl k, subset, fits, fun _ bad => nomatch bad⟩

theorem repeatedSource {d v : Span} (h : covers d v) : ¬ (d.source < v.source) := by
  rw [h.1]
  exact Nat.lt_irrefl _

end ActionRows

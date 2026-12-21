/- A snapshot maps an action span to a report. The host supplies compatible
   matches, scores, source links, provisional role labels and full wire costs.
   This file makes no assumption that a report establishes an occurrence. -/
namespace QuestionEvent

structure Match where
  allowed : Nat → Prop
  score : Nat → Nat

def unique (m : Match) (a : Nat) :=
  m.allowed a ∧ ∀ b, m.allowed b → b ≠ a → m.score b < m.score a

variable {m : Match} {a b : Nat}

theorem incompatible (denied : ¬m.allowed a) : ¬unique m a :=
  fun win => denied win.1

theorem tie (other : m.allowed b) (ne : b ≠ a) (eq : m.score b = m.score a) :
    ¬unique m a := by
  intro win
  have lt := win.2 b other ne
  exact (Nat.ne_of_lt lt) eq

theorem oneSpan (x : unique m a) (y : unique m b) : a = b := by
  by_cases eq : a = b
  · exact eq
  · exact False.elim (Nat.lt_asymm (x.2 b y.1 (Ne.symm eq)) (y.2 a x.1 eq))

structure Request where
  candidates : Match
  linked : Nat → Nat → Prop
  admitted : Nat → Prop
  informative : Nat → Prop
  seen : Nat → Prop
  lexical : Nat → Prop
  pin : Nat → Prop
  fixed : Nat → Prop
  price : Nat → Nat
  paid : Nat
  limit : Nat
  cap : Nat

def missing (q : Request) (i k : Nat) :=
  unique q.candidates i ∧ q.linked i k ∧ q.admitted k ∧ q.informative k ∧ ¬q.seen k

def earns (q : Request) (event : Bool) (i k : Nat) :=
  missing q i k ∧ (event = true ∨ q.lexical k)

variable {q : Request} {i k : Nat} {event : Bool}

theorem repeatCredit (fresh : missing q i k) (old : ¬q.lexical k) :
    earns q true i k ∧ ¬earns q false i k := by
  refine ⟨⟨fresh, Or.inl rfl⟩, ?_⟩
  intro h
  rcases h.2 with impossible | yes
  · cases impossible
  · exact old yes

theorem alreadyCovered (present : q.seen k) : ¬earns q event i k :=
  fun h => h.1.2.2.2.2 present

theorem requiresLink (h : earns q event i k) : q.linked i k ∧ q.admitted k :=
  ⟨h.1.2.1,h.1.2.2.1⟩

theorem echoBlocked (no : ¬q.informative k) : ¬earns q event i k :=
  fun h => no h.1.2.2.2.1

def deliver (q : Request) (k : Nat) (drop : List Nat) (j : Nat) :=
  j = k ∨ (q.seen j ∧ j ∉ drop)

def refund (q : Request) (drop : List Nat) := (drop.map q.price).sum

structure Exchange (q : Request) (i k : Nat) (event : Bool) (drop : List Nat) : Prop where
  eligible : earns q event i k
  once : drop.Nodup
  removable : ∀ j, j ∈ drop → q.seen j ∧ ¬q.pin j ∧ ¬q.fixed j
  available : refund q drop ≤ q.paid
  fits : q.price k ≤ q.cap ∧ q.paid + q.price k ≤ q.limit + refund q drop

variable {drop : List Nat} {j : Nat}

theorem survives (h : Exchange q i k event drop) (had : q.seen j)
    (held : q.pin j ∨ q.fixed j) : deliver q k drop j := by
  refine Or.inr ⟨had,?_⟩
  intro gone
  have ok := h.removable j gone
  exact held.elim ok.2.1 ok.2.2

theorem onlyAddition (inPage : deliver q k drop j) (new : ¬q.seen j) : j = k :=
  inPage.elim id (fun x => False.elim (new x.1))

theorem charge (h : Exchange q i k event drop) :
    q.paid - refund q drop + q.price k ≤ q.limit ∧ q.price k ≤ q.cap := by
  obtain ⟨cap,ok⟩ := h.fits
  have safe := h.available
  exact ⟨by omega,cap⟩

theorem noDoubleCredit (after : Request) (present : ∀ x, deliver q k drop x → after.seen x) :
    ¬earns after event i k := alreadyCovered (present k (Or.inl rfl))

theorem abstainOnTie (other : q.candidates.allowed b) (ne : b ≠ i)
    (eq : q.candidates.score b = q.candidates.score i) : ¬Exchange q i k event drop :=
  fun h => tie other ne eq h.eligible.1.1

end QuestionEvent

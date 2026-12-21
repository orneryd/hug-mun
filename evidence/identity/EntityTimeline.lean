import LogicalCursor

/- The ledger is a caller-authorized snapshot with immutable report addresses.
   Each address has fixed metadata. Tokens encode exact normalized values,
   including their kind. Extraction, normalization, admission completeness and
   the mapping from allocated scope IDs to keys are trusted inputs. Session
   boundaries do not cut a timeline. A shared key is a provisional lead. -/
namespace EntityTimeline
open ScopeEnd LogicalCursor

inductive Token where
  | name (value : Nat)
  | fragment (value : Nat)
  deriving DecidableEq

structure Key where
  history : Nat
  role : Nat
  token : Token

structure Report where
  history : Nat
  session : Nat
  tags : List (Nat × Token)

def matchesKey (k : Key) (r : Report) : Bool :=
  decide (r.history = k.history ∧ (k.role, k.token) ∈ r.tags)

def timeline (info : Nat → Report) (k : Key) (ledger : List Entry) :=
  ledger.filter fun row => matchesKey k (info row.2)

structure Context where
  history : Nat
  binding : Binding
  keyOf : Nat → Key

structure Stream where
  scope : Nat
  closing : Binding
  pages : List Page
  marker : Boundary

def closed (ctx : Context) (info : Nat → Report) (ledger : List Entry) (s : Stream) :=
  let k := ctx.keyOf s.scope
  k.history = ctx.history ∧
    complete { ctx.binding with scope := s.scope } s.closing
      (timeline info k ledger) s.pages s.marker

def addresses (s : Stream) := (deliveredRows s.pages).map Prod.snd

variable {info : Nat → Report} {k : Key} {ledger : List Entry} {e : Entry}
  {ctx : Context} {s : Stream} {id : Nat} {streams : List Stream}

theorem exactIndex : e ∈ timeline info k ledger ↔
    e ∈ ledger ∧ (info e.2).history = k.history ∧ (k.role, k.token) ∈ (info e.2).tags := by
  simp [timeline, matchesKey]

theorem crossSession (r : Report) (session : Nat) :
    matchesKey k {r with session := session} = matchesKey k r := rfl

theorem otherHistory (foreign : (info e.2).history ≠ k.history) :
    e ∉ timeline info k ledger := fun h => foreign (exactIndex.mp h).2.1

-- A report tagged in multiple roles can enter under each actual role.
theorem otherRole (wrong : ∀ role, (role, k.token) ∈ (info e.2).tags → role ≠ k.role) :
    e ∉ timeline info k ledger :=
  fun h => wrong k.role (exactIndex.mp h).2.2 rfl

theorem orderPreserved (ord : sorted ledger) : sorted (timeline info k ledger) :=
  List.Pairwise.filter _ ord

theorem exactTimeline (ord : sorted ledger) (ok : closed ctx info ledger s) :
    addresses s = required ctx.binding.cut (timeline info (ctx.keyOf s.scope) ledger) :=
  exactCoverage (b := { ctx.binding with scope := s.scope }) (orderPreserved ord) ok.2

theorem eligible (ord : sorted ledger) (ok : closed ctx info ledger s) :
    id ∈ addresses s ↔
      id ∈ required ctx.binding.cut ledger ∧ matchesKey (ctx.keyOf s.scope) (info id) = true := by
  rw [exactTimeline ord ok]
  constructor
  · intro mem
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp mem
    obtain ⟨ht, due⟩ := List.mem_filter.mp hr
    obtain ⟨had, key⟩ := List.mem_filter.mp ht
    exact ⟨List.mem_map.mpr ⟨r, List.mem_filter.mpr ⟨had,due⟩, rfl⟩, key⟩
  · rintro ⟨mem, key⟩
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp mem
    obtain ⟨had,due⟩ := List.mem_filter.mp hr
    exact List.mem_map.mpr
      ⟨r, List.mem_filter.mpr ⟨List.mem_filter.mpr ⟨had,key⟩,due⟩, rfl⟩

theorem scopedResult (ord : sorted ledger) (ok : closed ctx info ledger s)
    (hit : id ∈ addresses s) :
    (info id).history = ctx.history ∧
      ((ctx.keyOf s.scope).role, (ctx.keyOf s.scope).token) ∈ (info id).tags := by
  have key := of_decide_eq_true ((eligible ord ok).mp hit).2
  exact ⟨key.1.trans ok.1, key.2⟩

def selected (ctx : Context) (info : Nat → Report) (streams : List Stream) (id : Nat) :=
  ∃ s ∈ streams, matchesKey (ctx.keyOf s.scope) (info id) = true

def covers (need : List Nat) (streams : List Stream) :=
  ∀ id ∈ need, id ∈ streams.flatMap addresses

theorem questionCoverage (need : List Nat) (ord : sorted ledger)
    (allClosed : ∀ s ∈ streams, closed ctx info ledger s)
    (admitted : ∀ id ∈ need, id ∈ required ctx.binding.cut ledger)
    (assigned : ∀ id ∈ need, selected ctx info streams id) : covers need streams := by
  intro i hi
  obtain ⟨t, ht, key⟩ := assigned i hi
  exact List.mem_flatMap.mpr
    ⟨t, ht, (eligible ord (allClosed t ht)).mpr ⟨admitted i hi,key⟩⟩

theorem unboundBlocks {need : List Nat} (ord : sorted ledger)
    (allClosed : ∀ s ∈ streams, closed ctx info ledger s)
    (relevant : id ∈ need) (absent : ¬ selected ctx info streams id) :
    ¬ covers need streams := by
  intro done
  obtain ⟨t, ht, mem⟩ := List.mem_flatMap.mp (done id relevant)
  exact absent ⟨t,ht,((eligible ord (allClosed t ht)).mp mem).2⟩

-- Two reports with the same tags and different referents are consistent
-- with every index constraint. The referent is external to the index.
theorem namesakes :
    ∃ (reports : Nat → Report) (key : Key) (referent : Nat → Nat),
      reports 1 = reports 2 ∧ matchesKey key (reports 1) = true ∧
      matchesKey key (reports 2) = true ∧ referent 1 ≠ referent 2 := by
  exact ⟨(fun _ => ⟨1,0,[(3,.name 7)]⟩), ⟨1,3,.name 7⟩,
    (fun address => address), rfl, rfl, rfl, by decide⟩

def overlaps (a b : Report) :=
  ∃ key, matchesKey key a = true ∧ matchesKey key b = true

theorem overlapNotTransitive :
    ∃ a b c, overlaps a b ∧ overlaps b c ∧ ¬ overlaps a c := by
  refine ⟨⟨1,0,[(3,.name 7)]⟩, ⟨1,1,[(3,.name 7),(3,.fragment 8)]⟩,
    ⟨1,2,[(3,.fragment 8)]⟩, ⟨⟨1,3,.name 7⟩,rfl,rfl⟩,
    ⟨⟨1,3,.fragment 8⟩,rfl,rfl⟩, ?_⟩
  rintro ⟨key, left, right⟩
  simp [matchesKey] at left right
  exact Token.noConfusion (left.2.2.symm.trans right.2.2)

end EntityTimeline

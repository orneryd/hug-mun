import Lean

namespace Questions
open Lean

inductive Intent where
  | mentions | timeline | status | returns | count | elapsed | cause
  deriving DecidableEq, Repr

open Intent

-- Lexical slots are bound as parameters outside this syntax. Unknown token
-- sequences have no program.
def parse : List String → Option Intent
  | ["when","did","i","mention","#"] => some mentions
  | ["what","happened","to","#"] => some timeline
  | ["what","was","the","status","of","#","on","@"] => some status
  | ["when","did","i","get","#","back"] => some returns
  | ["how","many","turns","mention","#"] => some count
  | ["how","many","days","between","#","and","#"] => some elapsed
  | ["what","caused","#"] => some cause
  | _ => none

def canonical : Intent → List String
  | mentions => ["when","did","i","mention","#"]
  | timeline => ["what","happened","to","#"]
  | status => ["what","was","the","status","of","#","on","@"]
  | returns => ["when","did","i","get","#","back"]
  | count => ["how","many","turns","mention","#"]
  | elapsed => ["how","many","days","between","#","and","#"]
  | cause => ["what","caused","#"]

inductive Op where
  | reportOrder | eventOrder | latest | singleton | distinctTurns | difference
  deriving DecidableEq

structure Plan where
  kind : String
  op : Op
  deriving DecidableEq

def compile : Intent → Plan
  | mentions => ⟨"report",.reportOrder⟩
  | timeline => ⟨"event",.eventOrder⟩
  | status => ⟨"status",.latest⟩
  | returns => ⟨"return",.singleton⟩
  | count => ⟨"report",.distinctTurns⟩
  | elapsed => ⟨"milestone",.difference⟩
  | cause => ⟨"cause",.reportOrder⟩

structure Row where
  scope : String
  subject : String
  kind : String
  turn : Nat
  untilTurn : Option Nat
  day : Option Nat

structure Params where
  scope : String
  keys : List String
  known : Nat
  day : Nat

def common (p : Params) (x : Row) : Bool :=
  x.scope == p.scope && p.keys.contains x.subject && x.turn ≤ p.known &&
    x.untilTurn.all (fun u => p.known < u)

def dated (p : Params) (x : Row) : Bool := x.day.any (fun d => d ≤ p.day)

-- Declarative specification of which rows may contribute to each answer.
def needs (i : Intent) (p : Params) (x : Row) : Bool :=
  common p x && match i with
  | mentions | count => x.kind == "report"
  | cause => x.kind == "cause"
  | timeline => x.kind == "event" && dated p x
  | status => x.kind == "status" && dated p x
  | returns => x.kind == "return" && dated p x
  | elapsed => x.kind == "milestone" && dated p x

def filterPlan (plan : Plan) (p : Params) (x : Row) : Bool :=
  common p x && (x.kind == plan.kind &&
  match plan.op with
  | .reportOrder | .distinctTurns => true
  | _ => dated p x)

theorem roundTrip (i : Intent) : parse (canonical i) = some i := by
  cases i <;> rfl

theorem parseExact {ts : List String} {i : Intent} (h : parse ts = some i) :
    ts = canonical i := by
  unfold parse at h
  split at h <;> simp at h <;> subst i <;> rfl

theorem filterPreserved (i : Intent) (p : Params) (xs : List Row) :
    xs.filter (filterPlan (compile i) p) = xs.filter (needs i p) := by
  apply List.filter_congr
  intro x _
  cases i <;> simp [compile,filterPlan,needs]

theorem scopedRows {plan : Plan} {p : Params} {x : Row} (h : filterPlan plan p x) :
    x.scope = p.scope ∧ x.subject ∈ p.keys ∧ x.turn ≤ p.known := by
  simp [filterPlan,common] at h
  grind

theorem retiredHidden {plan : Plan} {p : Params} {x : Row} {u : Nat}
    (ret : x.untilTurn = some u) (old : u ≤ p.known) :
    filterPlan plan p x = false := by
  simp [filterPlan,common,ret,Nat.not_lt.mpr old]

theorem missingDate {i : Intent} (p : Params) (x : Row)
    (h : x.day = none) (d : i = timeline ∨ i = returns ∨ i = status ∨ i = elapsed) :
    filterPlan (compile i) p x = false := by
  rcases d with rfl|rfl|rfl|rfl <;> simp [filterPlan,compile,dated,h]

theorem explicitCause {x : Row} {p : Params} (h : filterPlan (compile cause) p x) :
    x.kind = "cause" := by simp [filterPlan,compile] at h; exact h.2

def bind (candidates : List String) (proposed : String) : Option String :=
  if candidates == [proposed] && proposed != "" then some proposed else none

theorem uniqueBinding {ids : List String} {a b : String} (h : bind ids a = some b) :
    ids = [b] ∧ a = b ∧ b ≠ "" := by
  unfold bind at h
  split at h <;> simp_all

def reports := include_str "../questionprobe/reports.cypher"
def events := include_str "../questionprobe/events.cypher"
def counts := include_str "../questionprobe/count.cypher"

def emit (p : Plan) : String :=
  match p.op with
  | .reportOrder => reports
  | .distinctTurns => counts
  | _ => events

theorem onlyTemplates (p : Plan) :
    emit p = reports ∨ emit p = counts ∨ emit p = events := by
  unfold emit
  split <;> simp

structure Request where
  words : List String
  aliases : List String
  proposal : String
  deriving FromJson

def translate (q : Request) : List String :=
  match parse q.words with
  | none => []
  | some i =>
     let p := compile i
     match bind q.aliases q.proposal with
     | none => []
     | some key => [p.kind, emit p, key]

theorem unresolvedStops {q : Request} (h : bind q.aliases q.proposal = none) :
    translate q = [] := by
  cases e : parse q.words <;> simp [translate,e,h]

theorem acceptedRead {q : Request} {i : Intent} {key : String}
    (h : parse q.words = some i) (b : bind q.aliases q.proposal = some key)
    (p : Params) (xs : List Row) :
    translate q = [(compile i).kind, emit (compile i), key] ∧
    q.words = canonical i ∧ q.aliases = [key] ∧
    xs.filter (filterPlan (compile i) p) = xs.filter (needs i p) := by
  exact ⟨by simp [translate,h,b], parseExact h, (uniqueBinding b).1, filterPreserved i p xs⟩

theorem unknownStops {q : Request} (h : parse q.words = none) :
    translate q = [] := by simp [translate,h]
end Questions

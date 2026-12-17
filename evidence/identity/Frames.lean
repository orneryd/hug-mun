import Lean
namespace Frames
open Lean

structure Span where
  lo : Nat
  text : String
  deriving FromJson, ToJson

structure Proposal where
  scope : String
  source : String
  quote : String
  mode : String
  role : String
  subject : Span
  action : String
  numeric : Bool
  quantities : Nat
  property : Span
  value : Span
  unit : Span
  deriving FromJson

def grounded (q : String) (s : Span) : Bool :=
  !s.text.trim.isEmpty && decide (s.lo + s.text.length ≤ q.length) &&
  (q.drop s.lo).take s.text.length == s.text

def disjoint (x y : Span) : Bool :=
  decide (x.lo + x.text.length ≤ y.lo) || decide (y.lo + y.text.length ≤ x.lo)

def base (p : Proposal) : Bool :=
  p.mode == "report" && p.scope != "" && p.source != "" &&
  ["actor","target","scope"].contains p.role && grounded p.quote p.subject

def measured (p : Proposal) : Bool :=
  p.quantities == 1 && grounded p.quote p.property && grounded p.quote p.value &&
  grounded p.quote p.unit && disjoint p.subject p.property &&
  disjoint p.subject p.value && disjoint p.subject p.unit &&
  disjoint p.property p.value && disjoint p.property p.unit &&
  disjoint p.value p.unit && p.subject.text.toLower != p.property.text.toLower

def family (verb : String) : String :=
  if ["begin","start","launch","initiate"].contains verb then "start"
  else if ["finish","complete","conclude","end"].contains verb then "finish"
  else if ["fix","repair","restore","resolve"].contains verb then "repair"
  else if ["update","change","modify","revise","adjust"].contains verb then "change"
  else if ["buy","purchase","obtain","acquire"].contains verb then "acquire"
  else if ["create","build","make","develop"].contains verb then "create"
  else if ["visit","attend","join","participate"].contains verb then "attend"
  else "verb/" ++ verb

structure Key where
  scope : String
  subject : String
  role : String
  measurement : Bool
  category : String
  unit : String
  deriving ToJson, DecidableEq

def classify (p : Proposal) : Option Key :=
  if base p then
    if p.numeric then
      if measured p then some ⟨p.scope,p.subject.text.toLower,p.role,true,
        p.property.text.toLower,p.unit.text⟩ else none
    else if p.quantities == 0 && p.action != "" then
      some ⟨p.scope,p.subject.text.toLower,p.role,false,family p.action,""⟩
    else none
  else none

def linked (a b : Proposal) : Prop :=
  ∃ k, classify a = some k ∧ classify b = some k

variable {p a b : Proposal} {k : Key}
theorem eligible (ok : classify p = some k) : base p = true := by
  unfold classify at ok
  split at ok <;> simp_all

theorem sourceBound (ok : classify p = some k) :
    p.mode = "report" ∧ p.scope ≠ "" ∧ p.source ≠ "" ∧
    grounded p.quote p.subject = true := by
  have h := eligible ok
  simp [base] at h
  grind

theorem spanExact {q : String} {s : Span} (h : grounded q s = true) :
    s.lo + s.text.length ≤ q.length ∧ (q.drop s.lo).take s.text.length = s.text := by
  simp [grounded] at h
  exact ⟨h.1.2,h.2⟩

theorem noNonReport (h : p.mode ≠ "report") : classify p = none := by
  simp [classify,base,h]

theorem keyFields (ok : classify p = some k) :
    k.scope = p.scope ∧ k.subject = p.subject.text.toLower ∧
    k.role = p.role ∧ k.measurement = p.numeric := by
  cases n : p.numeric <;> simp [classify,eligible ok,n] at ok <;> grind

theorem compatible (h : linked a b) :
    a.scope = b.scope ∧ a.subject.text.toLower = b.subject.text.toLower ∧
    a.role = b.role ∧ a.numeric = b.numeric := by
  obtain ⟨_,x,y⟩ := h
  have hx := keyFields x
  have hy := keyFields y
  grind

theorem checked (ok : classify p = some k) (n : p.numeric = true) :
    measured p = true ∧ k.category = p.property.text.toLower ∧ k.unit = p.unit.text := by
  simp [classify,eligible ok,n] at ok
  grind

theorem measurementBound (ok : classify p = some k) (n : p.numeric = true) :
    p.quantities = 1 ∧ grounded p.quote p.property = true ∧
    grounded p.quote p.value = true ∧ grounded p.quote p.unit = true ∧
    disjoint p.subject p.property = true ∧ disjoint p.value p.unit = true := by
  have h := (checked ok n).1
  simp only [measured,Bool.and_eq_true,beq_iff_eq] at h
  grind

theorem sameMeasure (h : linked a b) (n : a.numeric = true) :
    a.property.text.toLower = b.property.text.toLower ∧ a.unit.text = b.unit.text := by
  have m := (compatible h).2.2.2
  obtain ⟨_,x,y⟩ := h
  have hx := checked x n
  have hy := checked y (m ▸ n)
  grind

theorem noAmbiguous (h : p.quantities > 1) : classify p = none := by
  have h1 : p.quantities ≠ 1 := by omega
  have h0 : p.quantities ≠ 0 := by omega
  simp [classify,measured,h1,h0]

theorem actionBound (ok : classify p = some k) (n : p.numeric = false) :
    p.quantities = 0 ∧ p.action ≠ "" ∧ k.category = family p.action := by
  simp [classify,eligible ok,n] at ok
  grind

theorem sameFamily (h : linked a b) (n : a.numeric = false) :
    family a.action = family b.action := by
  have m := (compatible h).2.2.2
  obtain ⟨_,x,y⟩ := h
  have hx := actionBound x n
  have hy := actionBound y (m ▸ n)
  grind

theorem changedValue (x : base a = true) (y : base b = true)
    (na : a.numeric = true) (nb : b.numeric = true)
    (ma : measured a = true) (mb : measured b = true)
    (s : a.scope = b.scope) (u : a.subject.text.toLower = b.subject.text.toLower)
    (r : a.role = b.role) (t : a.property.text.toLower = b.property.text.toLower)
    (v : a.unit.text = b.unit.text) : linked a b := by
  simp [linked,classify,x,y,na,nb,ma,mb,s,u,r,t,v]

end Frames

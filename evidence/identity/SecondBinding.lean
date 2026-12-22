import Std

/- Labels and scope are host inputs. Claims are indexed by source, ledger
   position, event, action and role. No lexical inference is a premise. -/
namespace SecondBinding

structure Field where
  event : Nat
  action : Nat
  role : Nat
  before : Nat

structure Claim where
  source : Nat
  event : Nat
  action : Nat
  role : Nat
  tick : Nat
  value : Nat
  eligible : Bool

def fits (f : Field) (c : Claim) :=
  c.eligible = true ∧ c.event = f.event ∧ c.action = f.action ∧
  c.role = f.role ∧ c.tick < f.before

def observed (f : Field) (cs : List Claim) (v : Nat) :=
  ∃ c ∈ cs, fits f c ∧ c.value = v

def supported (complete : Bool) (f : Field) (cs : List Claim) (v : Nat) :=
  complete = true ∧ observed f cs v ∧ ∀ w, observed f cs w → w = v

def conflict (f : Field) (cs : List Claim) :=
  ∃ x y, observed f cs x ∧ observed f cs y ∧ x ≠ y

def unknown (complete : Bool) (f : Field) (cs : List Claim) :=
  ¬ conflict f cs ∧ ¬ ∃ v, supported complete f cs v

theorem requiresEvidence (b : Bool) (f : Field) (cs : List Claim) (v : Nat)
    (h : supported b f cs v) : ∃ c ∈ cs, fits f c ∧ c.value = v := h.2.1

theorem singletonInsufficient (f : Field) (cs : List Claim) (v : Nat) :
    ¬ supported false f cs v := by simp [supported]

theorem incompleteUnknown (f : Field) (cs : List Claim) (h : ¬ conflict f cs) :
    unknown false f cs := by simp [unknown, h, supported]

theorem incompatible (b : Bool) (f : Field) (cs : List Claim) (v : Nat)
    (h : conflict f cs) : ¬ supported b f cs v := by
  obtain ⟨x,y,hx,hy,d⟩ := h
  intro ok
  exact d ((ok.2.2 x hx).trans (ok.2.2 y hy).symm)

theorem noWitness (b : Bool) (f : Field) : unknown b f [] := by
  simp [unknown, conflict, observed, supported]

theorem laterBlocked (f : Field) (c : Claim) (h : f.before ≤ c.tick) :
    ¬ fits f c := fun g => Nat.not_lt.mpr h g.2.2.2.2

theorem irrelevant (f : Field) (cs : List Claim) (c : Claim) (v : Nat)
    (h : ¬ fits f c) : observed f (c :: cs) v ↔ observed f cs v := by
  simp [observed,h]

theorem separateRole (b : Bool) (f : Field) (cs : List Claim) (c : Claim) (v : Nat)
    (h : c.role ≠ f.role) :
    supported b f (c :: cs) v ↔ supported b f cs v := by
  have miss : ¬ fits f c := fun g => h g.2.2.2.1
  simp only [supported,irrelevant f cs c _ miss]

theorem otherEvent (f : Field) (cs : List Claim) (c : Claim) (h : c.event ≠ f.event) :
    conflict f (c :: cs) ↔ conflict f cs := by
  have miss : ¬ fits f c := fun g => h g.2.1
  simp only [conflict,irrelevant f cs c _ miss]

theorem orderIndependent (b : Bool) (f : Field) (cs : List Claim) (v : Nat) :
    supported b f cs.reverse v ↔ supported b f cs v := by
  simp [supported,observed]

theorem sameValue (b : Bool) (f : Field) (cs : List Claim) (x y : Nat)
    (hx : supported b f cs x) (hy : supported b f cs y) : x = y :=
  hy.2.2 x hx.2.1

theorem newWitness (b : Bool) (f : Field) (cs : List Claim) (c : Claim) (x : Nat)
    (prior : supported b f cs x) (hit : fits f c) (other : c.value ≠ x) :
    conflict f (c :: cs) := by
  obtain ⟨d,hd,fd,vd⟩ := prior.2.1
  exact ⟨c.value, x, ⟨c,by simp,hit,rfl⟩, ⟨d,List.mem_cons_of_mem _ hd,fd,vd⟩,other⟩

theorem retained (old extra : List Nat) (k : Nat) (h : k ∈ old) :
    k ∈ old ++ extra := List.mem_append_left _ h

end SecondBinding

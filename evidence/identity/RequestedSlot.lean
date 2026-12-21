namespace RequestedSlot

-- Abstract leads, after parsing and after page admission. No oracle of truth.
structure Lead where
  rank : Nat
  exchangeSubject : Prop
  localSubject : Prop
  field : Prop
  user : Prop

def Local (p : Lead) : Prop := p.exchangeSubject ∧ p.localSubject ∧ p.field

def Offered (parsed : Prop) (page : Lead → Prop) : Prop :=
  parsed ∧ ∃ x, page x ∧ Local x

def Warn (parsed : Prop) (page : Lead → Prop) : Prop :=
  parsed ∧ ¬ Offered parsed page

variable {parsed : Prop} {page larger : Lead → Prop} {x : Lead}

theorem lacksField (miss : ¬ x.field) : ¬ Local x :=
  fun h => miss h.2.2

theorem differentSubject (miss : ¬ x.localSubject) : ¬ Local x :=
  fun h => miss h.2.1

theorem loose (h : Local x) : x.exchangeSubject ∧ x.field :=
  ⟨h.1, h.2.2⟩

theorem unknown (h : ¬ parsed) : ¬ Warn parsed page ∧ ¬ Offered parsed page :=
  ⟨fun w => h w.1, fun o => h o.1⟩

theorem widen (incl : ∀ p, page p → larger p)
    (h : Offered parsed page) : Offered parsed larger := by
  obtain ⟨a, p, hp, m⟩ := h
  exact ⟨a, p, incl p hp, m⟩

theorem includeReplies (h : Offered parsed (fun p => page p ∧ p.user)) :
    Offered parsed page := widen (fun _ hp => hp.1) h

theorem warningAndLead (w : Warn parsed page) : ¬ Offered parsed page := w.2

def afterMask (page : Lead → Prop) (removed : Nat → Prop) (p : Lead) :=
  page p ∧ ¬ removed p.rank

theorem mask (a : parsed) (removed : Nat → Prop) :
    Warn parsed (afterMask page removed) ↔
      ∀ p, page p → Local p → ¬ ¬ removed p.rank := by
  constructor
  · exact fun w p h m keep => w.2 ⟨a, p, ⟨h, keep⟩, m⟩
  · intro loss
    refine ⟨a, ?_⟩
    rintro ⟨_, p, ⟨h, keep⟩, m⟩
    exact loss p h m keep

-- A possible reply with a local match may be unsupported by the user.
theorem replyAlone :
    ∃ visible : Lead → Prop, Offered True visible ∧
      ¬ Offered True (fun p => visible p ∧ p.user) := by
  let reply : Lead := ⟨0, True, True, True, False⟩
  refine ⟨fun p => p = reply, ⟨trivial, reply, rfl, trivial, trivial, trivial⟩, ?_⟩
  rintro ⟨_, p, ⟨rfl, hu⟩, _⟩
  exact hu

end RequestedSlot

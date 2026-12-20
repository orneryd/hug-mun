namespace ObservationChoice

variable {History Observation Identity Field Value : Type}

-- Even a deterministic reader of the complete available observation
-- cannot recover two unequal answers from exactly the same input.
theorem indistinguishable (read : History → Observation)
    (target : History → Identity) (a b : History)
    (same : read a = read b) (different : target a ≠ target b)
    (answer : Observation → Identity) :
    ¬ (answer (read a) = target a ∧ answer (read b) = target b) := by
  rintro ⟨ha,hb⟩
  exact different (ha.symm.trans ((congrArg answer same).trans hb))

def Determines (see : History → Observation) (target : History → Identity) :=
  ∀ a b, see a = see b → target a = target b

theorem uniqueIfSeparates (see : History → Observation)
    (target : History → Identity) (h : Determines see target)
    (reply : Observation) (a b : History) (ha : see a = reply) (hb : see b = reply) :
    target a = target b := h a b (ha.trans hb.symm)

theorem cannotOmit (ask : Field → Prop) (report : Field → Prop)
    (read : History → Field → Value) (target : History → Identity)
    (sufficient : ∀ a b, (∀ f, ask f → read a f = read b f) → target a = target b)
    (a b : History) (diff : target a ≠ target b)
    (same : ∀ f, ¬ report f → read a f = read b f) :
    ∃ f, ask f ∧ report f := by
  apply Classical.byContradiction
  intro none
  apply diff
  apply sufficient
  intro f hf
  exact same f (fun h => none ⟨f,hf,h⟩)

-- Two individually distinguishing observations of the same identity.
-- If the first is wrong and the second is exact, no candidate fits both.
theorem oneBadReading (first second : Identity → Value)
    (unique : ∀ a b, second a = second b → a = b)
    (actual : Identity) (reported : Value) (bad : reported ≠ first actual) :
    ¬ ∃ candidate, first candidate = reported ∧ second candidate = second actual := by
  rintro ⟨candidate, h1,h2⟩
  exact bad (h1.symm.trans (congrArg first (unique _ _ h2)))

theorem commonMistakeCanPass (first second : Identity → Value) (wrong : Identity) :
    ∃ candidate, first candidate = first wrong ∧ second candidate = second wrong :=
  ⟨wrong,rfl,rfl⟩

inductive Route where
  | hold
  | ask
  | check
  deriving DecidableEq

def route (authorized possible : Bool) (_vote : Route) :=
  if !authorized then Route.hold else if possible then Route.check else Route.ask

theorem rumorHeld (possible : Bool) (vote : Route) :
    route false possible vote = Route.hold := by rfl

theorem noHistoryAsks (vote : Route) :
    route true false vote = Route.ask := by rfl

theorem checkNeedsBoth (authorized possible : Bool) (vote : Route) :
    route authorized possible vote = Route.check ↔ authorized = true ∧ possible = true := by
  cases authorized <;> cases possible <;> simp [route]

theorem voteIndependent (authorized possible : Bool) (a b : Route) :
    route authorized possible a = route authorized possible b := rfl

end ObservationChoice

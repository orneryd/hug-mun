namespace TopicPages

structure Message where
  key : Nat
  episode : Nat
  reply : Bool
  bytes : Nat
deriving DecidableEq

def covers (need seen : List Message) : Prop :=
  ∀ m ∈ need, m ∈ seen

def represented (need seen : List Message) : Prop :=
  ∀ m ∈ need, ∃ n ∈ seen, n.episode = m.episode

def cost (xs : List Message) := (xs.map Message.bytes).sum

theorem coverageNeeded {need seen : List Message} (h : covers need seen) :
    represented need seen :=
  fun m hm => ⟨m,h m hm,rfl⟩

theorem sameEpisodeMayMiss :
    ∃ need seen : List Message, represented need seen ∧ ¬ covers need seen := by
  let u : Message := ⟨1,5,false,10⟩
  let a : Message := ⟨2,5,true,10⟩
  exact ⟨[a],[u],by simp [represented,a,u],by simp [covers,a,u]⟩

theorem pageBound (fixed old fresh : List Message) (h : cost fresh ≤ cost old) :
    cost (fixed ++ fresh) ≤ cost (fixed ++ old) := by
  simpa [cost] using Nat.add_le_add_left h (cost fixed)

theorem userEvidence {need fixed old : List Message}
    (fresh : List Message) (user : ∀ m ∈ need, m.reply = false)
    (onlyReplies : ∀ m ∈ old, m.reply = true)
    (h : covers need (fixed ++ old)) : covers need (fixed ++ fresh) := by
  intro m hm
  rcases List.mem_append.mp (h m hm) with left | right
  · exact List.mem_append_left _ left
  · have bad := (user m hm).symm.trans (onlyReplies m right)
    contradiction

theorem lostWitness {need fixed old fresh : List Message}
    (h : covers need (fixed ++ old)) (loss : ¬ covers need (fixed ++ fresh)) :
    ∃ m ∈ need, m ∈ old ∧ m ∉ fresh := by
  apply Classical.byContradiction
  intro missing
  apply loss
  intro m hm
  rcases List.mem_append.mp (h m hm) with left | right
  · exact List.mem_append_left _ left
  · apply List.mem_append_right
    apply Classical.byContradiction
    intro absent
    exact missing ⟨m,hm,right,absent⟩

theorem sameCostMayLose :
    ∃ need fixed old fresh : List Message,
      cost fresh = cost old ∧ covers need (fixed ++ old) ∧
      ¬ covers need (fixed ++ fresh) := by
  let a : Message := ⟨1,2,true,8⟩
  let b : Message := ⟨2,2,true,8⟩
  exact ⟨[a],[],[a],[b],rfl,by simp [covers],by simp [covers,a,b]⟩

end TopicPages

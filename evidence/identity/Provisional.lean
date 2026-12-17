import Minimum

/- One immutable source table per (scope, owner, kind). A group label is local
   to that table. Only identical *typed* targets link two visible mentions. -/
namespace Provisional
open Lean

structure Source where
  id : String
  digest : String
  day : Nat
  seen : Nat
  deriving FromJson, ToJson, DecidableEq

structure Registry where
  scope : String
  owner : String
  kind : String
  sources : List Source
  deriving FromJson

structure Target where
  key : String
  named : Bool
  deriving FromJson, ToJson, DecidableEq

structure Edit where
  source : String
  target : Target
  certificate : Option Minimum.Mention
  deriving FromJson

structure Revision where
  recorded : Nat
  start : Nat
  stop : Option Nat
  reason : String
  edits : List Edit
  deriving FromJson

abbrev Log := List Revision

def validRegistry (r : Registry) : Bool :=
  r.scope != "" && r.owner != "" && r.kind != "" &&
  r.sources.all (fun s => s.id != "" && s.digest != "") &&
  decide (r.sources.map Source.id).Nodup

def certifies (r : Registry) (s : Source) (e : Edit) (m : Minimum.Mention) : Bool :=
  m.context.scope == r.scope && m.context.owner == r.owner &&
  m.context.kind == r.kind && m.context.source == s.id && m.context.day == s.day &&
  Minimum.identify m == some e.target.key

def permitted (r : Registry) (t : Nat) (e : Edit) : Bool :=
  e.target.key != "" && r.sources.any fun s =>
    s.id == e.source && decide (s.seen ≤ t) &&
    if e.target.named then e.certificate.any (certifies r s e)
    else e.certificate.isNone

def clock (log : Log) : Nat := (log.head?.map Revision.recorded).getD 0

def accepts (r : Registry) (log : Log) (v : Revision) : Bool :=
  validRegistry r && decide (clock log < v.recorded) && v.reason != "" &&
  v.stop.all (v.start < ·) && !v.edits.isEmpty &&
  decide (v.edits.map Edit.source).Nodup && v.edits.all (permitted r v.recorded)

def post (r : Registry) (log : Log) (v : Revision) : Log :=
  if accepts r log v then v :: log else log

def ingest (r : Registry) (log : Log) (vs : List Revision) : Log :=
  vs.foldl (post r) log

def covers (v : Revision) (day known : Nat) : Bool :=
  decide (v.recorded ≤ known) && decide (v.start ≤ day) && v.stop.all (day < ·)

def assignment (v : Revision) (id : String) : Option Target :=
  ((v.edits.find? fun e => e.source == id).map Edit.target)

def read : Log → String → Nat → Nat → Option Target
  | [], _, _, _ => none
  | v :: vs, id, day, known =>
    if covers v day known then (assignment v id).orElse (fun _ => read vs id day known)
    else read vs id day known

def together (log : Log) (x y : String) (day known : Nat) : Prop :=
  ∃ t, read log x day known = some t ∧ read log y day known = some t

variable (r : Registry) (log : Log) (v : Revision)

theorem retainHistory (vs : List Revision) :
    ∃ added, ingest r log vs = added ++ log := by
  induction vs generalizing log with
  | nil => exact ⟨[],rfl⟩
  | cons x xs ih =>
    obtain ⟨ys,h⟩ := ih (post r log x)
    change ∃ added, ingest r (post r log x) xs = added ++ log
    rw [h]
    unfold post
    split
    · exact ⟨ys ++ [x], by simp⟩
    · exact ⟨ys,rfl⟩

theorem advances (h : accepts r log v = true) : clock log < v.recorded := by
  simp [accepts] at h
  exact h.1.1.1.1.1.2

theorem nondecreasing : clock log ≤ clock (post r log v) := by
  unfold post
  split
  · rename_i h
    exact Nat.le_of_lt (advances r log v h)
  · exact Nat.le_refl _

theorem replay : post r (post r log v) v = post r log v := by
  by_cases h : accepts r log v = true
  · have no : accepts r (v :: log) v ≠ true := by
      intro bad
      exact Nat.lt_irrefl v.recorded (advances _ _ _ bad)
    simp [post,h,no]
  · simp [post,h]

theorem earlier (id : String) (day known : Nat) (past : known < v.recorded) :
    read (post r log v) id day known = read log id day known := by
  simp [post]
  split <;> simp [read,covers,Nat.not_le.mpr past]

/-- Any number of later edits, including backdated corrections, preserve
    every view at or before the old knowledge watermark. -/
theorem pastStable (vs : List Revision) (id : String) (day known : Nat)
    (past : known ≤ clock log) :
    read (ingest r log vs) id day known = read log id day known := by
  induction vs generalizing log with
  | nil => rfl
  | cons x xs ih =>
    change read (ingest r (post r log x) xs) id day known = _
    rw [ih _ (Nat.le_trans past (nondecreasing r log x))]
    by_cases h : accepts r log x = true
    · exact earlier _ _ _ _ _ _ (Nat.lt_of_le_of_lt past (advances _ _ _ h))
    · simp [post,h]

theorem outside (id : String) (day known : Nat) (off : covers v day known = false) :
    read (post r log v) id day known = read log id day known := by
  unfold post
  split <;> simp [read,off]

theorem untouched (id : String) (day known : Nat) (off : assignment v id = none) :
    read (post r log v) id day known = read log id day known := by
  unfold post
  split <;> simp [read,off]

theorem latest (id : String) (day known : Nat) (t : Target)
    (ok : accepts r log v = true) (inside : covers v day known = true)
    (edit : assignment v id = some t) :
    read (post r log v) id day known = some t := by
  simp [post,ok,read,inside,edit]

theorem merge (x y : String) (day known : Nat) (t : Target)
    (ok : accepts r log v = true) (inside : covers v day known = true)
    (left : assignment v x = some t) (right : assignment v y = some t) :
    together (post r log v) x y day known :=
  ⟨t,latest _ _ _ _ _ _ _ ok inside left,latest _ _ _ _ _ _ _ ok inside right⟩

theorem separate (x y : String) (day known : Nat) (a b : Target)
    (ok : accepts r log v = true) (inside : covers v day known = true)
    (left : assignment v x = some a) (right : assignment v y = some b) (ne : a ≠ b) :
    ¬together (post r log v) x y day known := by
  rw [together,latest _ _ _ _ _ _ _ ok inside left,latest _ _ _ _ _ _ _ ok inside right]
  grind

theorem noBridge (x y : String) (day known : Nat)
    (apart : ¬together log x y day known) :
    ¬∃ z, together log x z day known ∧ together log z y day known := by
  unfold together at *
  grind

theorem acceptedEdit (ok : accepts r log v = true) (e : Edit) (mem : e ∈ v.edits) :
    ∃ s ∈ r.sources, s.id = e.source ∧ s.seen ≤ v.recorded ∧
      (e.target.named = true → ∃ m, e.certificate = some m ∧ certifies r s e m = true) := by
  have valid : permitted r v.recorded e = true := by
    simp only [accepts,Bool.and_eq_true,List.all_eq_true] at ok
    exact ok.2 e mem
  simp only [permitted,Bool.and_eq_true,List.any_eq_true] at valid
  obtain ⟨s,src,h⟩ := valid.2
  simp only [beq_iff_eq,decide_eq_true_eq] at h
  refine ⟨s,src,h.1.1,h.1.2,?_⟩
  intro yes
  cases eq : e.certificate <;> simp [yes,eq] at * <;> grind

theorem namedEvidence (ok : accepts r log v = true) (e : Edit)
    (mem : e ∈ v.edits) (named : e.target.named = true) :
    ∃ m, e.certificate = some m ∧ m.context.scope = r.scope ∧
    m.context.owner = r.owner ∧ m.context.kind = r.kind ∧
    m.context.source = e.source ∧ Minimum.identify m = some e.target.key := by
  obtain ⟨s,_,source,_,guard⟩ := acceptedEdit _ _ _ ok e mem
  obtain ⟨m,eq,valid⟩ := guard named
  simp [certifies] at valid
  exact ⟨m,eq,by grind⟩

theorem historyLinks (vs : List Revision) (x y : String) (day known : Nat)
    (past : known ≤ clock log) :
    together (ingest r log vs) x y day known ↔ together log x y day known := by
  simp only [together,pastStable r log vs _ day known past]

def Supported (r : Registry) (log : Log) : Prop :=
  ∀ id day known key, read log id day known = some ⟨key, true⟩ →
    ∃ s ∈ r.sources, s.id = id ∧ s.seen ≤ known ∧
    ∃ m : Minimum.Mention, m.context.scope = r.scope ∧ m.context.owner = r.owner ∧
    m.context.kind = r.kind ∧ m.context.source = id ∧ m.context.day = s.day ∧
    Minimum.identify m = some key

theorem postSupported (before : Supported r log) : Supported r (post r log v) := by
  unfold post
  split
  · rename_i ok
    intro id day known key result
    simp only [read] at result
    split at result
    · rename_i inside
      unfold assignment at result
      cases found : v.edits.find? (fun e => e.source == id) with
      | none =>
        simp [found] at result
        exact before _ _ _ _ result
      | some e =>
        simp [found] at result
        have member := List.mem_of_find?_eq_some found
        have src := List.find?_some found
        obtain ⟨s,mem,hs,seen,proof⟩ := acceptedEdit r log v ok e member
        obtain ⟨m,_,claim⟩ := proof (by rw [result])
        simp [certifies, result] at claim
        simp [covers] at inside
        simp at src
        exact ⟨s,mem,hs.trans src, Nat.le_trans seen inside.1.1, m, by grind⟩
    · exact before _ _ _ _ result
  · exact before

theorem visibleEvidence (vs : List Revision) : Supported r (ingest r [] vs) := by
  suffices ∀ l, Supported r l → Supported r (ingest r l vs) from
    this [] (by simp [Supported, read])
  induction vs with
  | nil => exact fun _ h => h
  | cons v vs ih =>
    intro l h
    exact ih (post r l v) (postSupported r l v h)

theorem ingestClock (vs : List Revision) : clock log ≤ clock (ingest r log vs) := by
  induction vs generalizing log with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    exact Nat.le_trans (nondecreasing r log x) (ih (post r log x))

/-- The admission conditions other than the clock depend only on the fixed
    registry and the revision itself. A retry cannot unlock a rejected edit. -/
theorem batchReplay (vs : List Revision) (later : Log)
    (bound : clock (ingest r log vs) ≤ clock later) :
    ingest r later vs = later := by
  induction vs generalizing log with
  | nil => rfl
  | cons x xs ih =>
    have le := Nat.le_trans (ingestClock r (post r log x) xs) bound
    have no : accepts r later x ≠ true := by
      intro yes
      have lt := advances r later x yes
      have orig : accepts r log x = true := by
        have h := Nat.lt_of_le_of_lt (Nat.le_trans (nondecreasing r log x) le) lt
        simp only [accepts,Bool.and_eq_true,decide_eq_true_eq] at yes ⊢
        grind
      simp only [post,orig,if_true] at le
      exact Nat.not_le.mpr lt le
    change ingest r (post r later x) xs = later
    rw [show post r later x = later by simp [post,no]]
    exact ih (post r log x) bound

end Provisional

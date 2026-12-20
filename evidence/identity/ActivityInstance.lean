namespace ActivityInstance

def allow (same conflict uncertain shared soft strict : Bool) : Bool :=
  !(same || conflict) && (!strict || (!uncertain && (shared || soft)))

def admit (eligible full anchored unique strict : Bool) : Bool :=
  eligible && full && unique && (!strict || anchored)

theorem distinctHandles (c u h s t : Bool) : allow true c u h s t = false := by
  simp [allow]

theorem conflictVeto (a u h s t : Bool) : allow a true u h s t = false := by
  simp [allow]

theorem uncertainVeto (a c h s : Bool) : allow a c true h s true = false := by
  simp [allow]

theorem strictNeedsSupport (a c u : Bool) : allow a c u false false true = false := by
  simp [allow]

theorem strictSubset (a c u h s : Bool) (ok : allow a c u h s true = true) :
    allow a c u h s false = true := by
  simp [allow] at *
  exact ok.1

theorem missingYear (e h u t : Bool) : admit e false h u t = false := by
  simp [admit]

theorem ambiguousGap (e f h t : Bool) : admit e f h false t = false := by
  simp [admit]

theorem supportInsufficient (f h u t : Bool) : admit false f h u t = false := by
  simp [admit]

theorem requiresAnchor (e f u : Bool) : admit e f false u true = false := by
  simp [admit]

theorem noExpansion (e f h u : Bool) (ok : admit e f h u true = true) :
    admit e f h u false = true := by
  simp [admit] at *
  exact ok.1

end ActivityInstance

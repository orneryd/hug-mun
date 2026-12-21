namespace EpisodeContext

-- Distinctness here means source identity, never string equality.
def firstOrigins (seen : List Nat) : List Nat → List Nat
  | [] => []
  | k :: ks =>
    if k ∈ seen then firstOrigins seen ks
    else k :: firstOrigins (k :: seen) ks

theorem represented (k : Nat) (seen xs : List Nat) :
    k ∈ firstOrigins seen xs ↔ k ∈ xs ∧ k ∉ seen := by
  induction xs generalizing seen with
  | nil => simp [firstOrigins]
  | cons x xs ih =>
    by_cases h : x ∈ seen
    · simp only [firstOrigins, if_pos h, ih, List.mem_cons]
      by_cases e : k = x
      · subst k; simp [h]
      · simp [e]
    · simp only [firstOrigins, if_neg h, List.mem_cons, ih]
      by_cases e : k = x
      · subst k; simp [h]
      · simp [e]

theorem once (seen xs : List Nat) : (firstOrigins seen xs).Nodup := by
  induction xs generalizing seen with
  | nil => simp [firstOrigins]
  | cons x xs ih =>
    by_cases h : x ∈ seen
    · simpa only [firstOrigins,if_pos h] using ih seen
    · simp only [firstOrigins, if_neg h,List.nodup_cons]
      exact ⟨by simp [represented], ih _⟩

theorem knownEcho (k : Nat) (seen xs : List Nat) (h : k ∈ seen) :
    firstOrigins seen (k :: xs) = firstOrigins seen xs := by
  simp [firstOrigins,h]

theorem sameShortlist (k : Nat) (seen xs : List Nat) (h : k ∈ seen) (n : Nat) :
    (firstOrigins seen (k :: xs)).take n = (firstOrigins seen xs).take n := by
  rw [knownEcho k seen xs h]

-- Integers represent scaled scores. This models only the final strict cutoff.
theorem visibleAtFloor (score floor cutoff : Nat) (h : cutoff ≤ floor) :
    ¬ max score floor < cutoff := by omega

end EpisodeContext

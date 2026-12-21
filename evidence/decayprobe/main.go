// Command decayprobe exports a calibrated score table using a fixed report clock.
package main

import (
	"context"
	"fmt"
	"io"
	"math"
	"os"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/storage"
)

func writeTable(ctx context.Context, out io.Writer) error {
	db, err := storage.NewBadgerEngineInMemory()
	if err != nil {
		return err
	}
	defer db.Close()
	db.SetDecayEnabled(true)
	store := storage.NewNamespacedEngine(db, "study")
	exec := cypher.NewStorageExecutor(store)
	for _, stmt := range []string{
		"CREATE DECAY PROFILE soft_age OPTIONS {halfLifeSeconds:604800, function:'exponential', scoreFrom:'CREATED', scope:'NODE', scoreFloor:0.25, visibilityThreshold:0.10}",
		"CREATE DECAY PROFILE auxiliary FOR (n:Passage:ContextOnly) APPLY { DECAY PROFILE 'soft_age' }",
	} {
		if _, err = exec.Execute(ctx, stmt, nil); err != nil {
			return err
		}
	}
	// Check that real Cypher reads use the same label contract. Keep the
	// wall clock out of the exported fixture by comparing within tolerance.
	created := time.Now().Add(-7 * 24 * time.Hour)
	for i, labels := range [][]string{{"Passage", "ContextOnly"}, {"Passage", "Anchor"}, {"Passage"}} {
		_, err = store.CreateNode(ctx, &storage.Node{ID: storage.NodeID(fmt.Sprintf("probe%d", i)), Labels: labels, CreatedAt: created, UpdatedAt: created, Properties: map[string]any{"idx": int64(i), "tags": []string{"ContextOnly"}}})
		if err != nil {
			return err
		}
	}
	result, err := exec.Execute(ctx, "MATCH (p:Passage) RETURN p.idx AS idx, decayScore(p) AS weight", nil)
	if err != nil {
		return err
	}
	if len(result.Rows) != 3 {
		return fmt.Errorf("visibility changed: %v", result.Rows)
	}
	seen := map[int64]bool{}
	for _, row := range result.Rows {
		i, ok := row[0].(int64)
		if !ok || seen[i] || i < 0 || i > 2 {
			return fmt.Errorf("unexpected id: %v", row)
		}
		seen[i] = true
		expected := 1.0
		if i == 0 {
			expected = 0.5
		}
		score, ok := row[1].(float64)
		if !ok || math.IsNaN(score) || math.Abs(score-expected) > 0.001 {
			return fmt.Errorf("Cypher score mismatch: %v", row)
		}
	}
	scorer := db.ScorerForNamespace("study")
	if scorer == nil {
		return fmt.Errorf("scorer unavailable")
	}
	now := time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC).UnixNano()
	if _, err := fmt.Fprintln(out, "bin,context,retained,propertyOnly"); err != nil {
		return err
	}
	for i := 0; i <= 256; i++ {
		stamp := now - int64(i)*int64(7*24*time.Hour)/64
		scores := [3]float64{}
		for j, labels := range [][]string{{"ContextOnly", "Passage"}, {"Passage", "Anchor"}, {"Passage"}} {
			props := map[string]any{"tags": []string{"ContextOnly"}}
			got := scorer.ScoreNodeWithProperties("sample", labels, props, nil, stamp, stamp, now)
			want := 1.0
			if j == 0 {
				want = math.Max(0.25, math.Exp2(-float64(i)/64))
				if got.ResolvedDecayProfileID != "soft_age" || got.EffectiveThreshold != 0.10 || got.EffectiveFloor != 0.25 {
					return fmt.Errorf("wrong binding at bin %d: %+v", i, got)
				}
			}
			if math.Abs(got.FinalScore-want) > 1e-10 || math.IsNaN(got.FinalScore) || got.SuppressionEligible {
				return fmt.Errorf("unexpected resolution at bin %d for %v: %+v", i, labels, got)
			}
			scores[j] = got.FinalScore
		}
		if _, err := fmt.Fprintf(out, "%d,%.12f,%.12f,%.12f\n", i, scores[0], scores[1], scores[2]); err != nil {
			return err
		}
	}
	return nil
}

func main() {
	if err := writeTable(context.Background(), os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

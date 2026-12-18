// Command accessprobe separates access metadata and score changes from stored evidence.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"reflect"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	kp "github.com/orneryd/nornicdb/pkg/knowledgepolicy"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type sample struct {
	Phase        string
	Reads, Count int64
	Profile      string
	Base, Score  float64
	Unchanged    bool
}

var policy = []string{
	`CREATE DECAY PROFILE evidence_curve OPTIONS {halfLifeSeconds:86400,function:'exponential',scope:'NODE',scoreFrom:'CREATED',visibilityThreshold:0.001}`,
	`CREATE DECAY PROFILE evidence_binding FOR (n:Candidate) APPLY { DECAY PROFILE 'evidence_curve' }`,
	`CREATE PROMOTION PROFILE review_tier OPTIONS {scope:'NODE',multiplier:1.5,scoreFloor:0.0,scoreCap:1.0}`,
	`CREATE PROMOTION POLICY review_candidates FOR (n:Candidate) APPLY {
    ON ACCESS { SET n.accessCount = coalesce(n.accessCount, 0) + 1 }
    WHEN n.accessCount >= 3 APPLY PROFILE 'review_tier'
 }`,
}

func probe(ctx context.Context) ([]sample, error) {
	db, err := storage.NewBadgerEngineInMemory()
	if err != nil {
		return nil, err
	}
	defer db.Close()
	db.SetDecayEnabled(true)
	acc := kp.NewAccessAccumulator(true, 0)
	db.SetAccessAccumulator(acc)
	flusher := kp.NewAccessFlusher(acc, db, time.Hour)
	exec := cypher.NewStorageExecutor(storage.NewNamespacedEngine(db, "probe"))
	for _, ddl := range policy {
		if _, err := exec.Execute(ctx, ddl, nil); err != nil {
			return nil, fmt.Errorf("%s: %w", ddl, err)
		}
	}
	const id = "probe:claim"
	created := time.Now().Add(-24 * time.Hour)
	props := map[string]any{"source": "one", "text": "The red bike is fixed.", "verified": false}
	labels := []string{"Candidate"}
	_, err = db.CreateNode(ctx, &storage.Node{ID: id, Labels: labels, CreatedAt: created, UpdatedAt: created, Properties: map[string]any{"source": "one", "text": "The red bike is fixed.", "verified": false}})
	if err != nil {
		return nil, err
	}
	scorer := db.ScorerForNamespace("probe")
	if scorer == nil {
		return nil, fmt.Errorf("missing policy scorer")
	}
	var samples []sample
	for _, step := range []struct {
		name, stmt string
		times      int
	}{
		{"cold", "", 0},
		{"scalar", "MATCH (n:Candidate) RETURN n.text", 1},
		{"one", "MATCH (n:Candidate) RETURN n", 1},
		{"two", "MATCH (n:Candidate) RETURN n", 1},
		{"threshold", "MATCH (n:Candidate) RETURN n", 1},
		{"repeated", "MATCH (n:Candidate) RETURN n", 97},
	} {
		for range step.times {
			res, err := exec.Execute(ctx, step.stmt, nil)
			if err != nil {
				return nil, err
			}
			if len(res.Rows) != 1 {
				return nil, fmt.Errorf("%s got %d rows", step.name, len(res.Rows))
			}
			flusher.Flush()
		}
		entry, err := db.ReadAccessMeta(kp.AccessMetaReadRequest{Mode: kp.AccessMetaReadPoint, EntityID: id})
		if err != nil {
			return nil, err
		}
		var count int64
		if entry.Entry != nil {
			count = entry.Entry.Fixed.AccessCount
		}
		n, err := db.GetNode(ctx, id)
		if err != nil {
			return nil, err
		}
		score := scorer.ScoreNodeWithProperties(id, labels, n.Properties, entry.Entry, created.UnixNano(), created.UnixNano(), created.Add(24*time.Hour).UnixNano())
		samples = append(samples, sample{step.name, int64(step.times), count, score.AppliedPromotionProfileName, score.BaseScore, score.FinalScore, reflect.DeepEqual(props, n.Properties)})
	}
	return samples, nil
}

func main() {
	rows, err := probe(context.Background())
	if err != nil {
		panic(err)
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
